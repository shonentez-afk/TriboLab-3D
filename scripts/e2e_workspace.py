"""Exercise the same built UI via loopback QA or the actual installed WebView2.
The debug port is enabled only for this test process, never in the app config.
"""
import argparse,json,os,re,socket,subprocess,sys,time,tempfile,traceback,math,struct,hashlib
from contextlib import contextmanager
from urllib.request import build_opener, ProxyHandler
from pathlib import Path
from io import BytesIO
from PIL import Image
from playwright.sync_api import sync_playwright,expect
ROOT=Path(__file__).resolve().parents[1]

def cad_fixture(path,scale=1,bad_index=False,external=False):
    """Own synthetic annular geometry; not archive or OEM CAD evidence."""
    n=32;vertices=[]
    for y,r in [(-.008,.031),(-.008,.015),(.008,.031),(.008,.015)]:
        vertices.extend((scale*r*math.cos(2*math.pi*i/n),scale*y,scale*r*math.sin(2*math.pi*i/n)) for i in range(n))
    indices=[]
    for a,b in [(0,1),(2,3),(0,2),(1,3)]:
        for i in range(n):
            j=(i+1)%n;indices.extend([a*n+i,b*n+i,b*n+j,a*n+i,b*n+j,a*n+j])
    if bad_index:indices[0]=len(vertices)
    pos=struct.pack('<'+'f'*(len(vertices)*3),*(x for v in vertices for x in v))
    ind=struct.pack('<'+'H'*len(indices),*indices);binary=pos+ind
    doc={'asset':{'version':'2.0','generator':'TriboLab original synthetic QA fixture'},'scene':0,'scenes':[{'nodes':[0]}],
         'nodes':[{'translation':[.01,0,0],'children':[1]},{'name':'Test annulus','mesh':0}],
         'meshes':[{'primitives':[{'attributes':{'POSITION':0},'indices':1,'mode':4}]}],
         'buffers':[{'byteLength':len(binary)}],
         'bufferViews':[{'buffer':0,'byteLength':len(pos)},{'buffer':0,'byteOffset':len(pos),'byteLength':len(ind)}],
         'accessors':[{'bufferView':0,'componentType':5126,'count':len(vertices),'type':'VEC3'},
                      {'bufferView':1,'componentType':5123,'count':len(indices),'type':'SCALAR'}]}
    if external:doc['buffers'][0]['uri']='https://example.invalid/forbidden.bin'
    j=json.dumps(doc,separators=(',',':')).encode();j+=b' '*(-len(j)%4);binary+=b'\0'*(-len(binary)%4)
    raw=struct.pack('<III',0x46546c67,2,12+8+len(j)+8+len(binary))+struct.pack('<II',len(j),0x4e4f534a)+j+struct.pack('<II',len(binary),0x004e4942)+binary
    path.write_bytes(raw);return hashlib.sha256(raw).hexdigest()

def free_port():
    with socket.socket() as s:s.bind(('127.0.0.1',0));return s.getsockname()[1]

@contextmanager
def webview_policy(exe, args):
    """Microsoft documented per-executable policy, only on disposable CI runners.

    Recent WebView2/Wry may not honor the environment variable alone. Do not
    add debug-port code or arguments to the released application. Restore any
    previous registry value, including on failure.
    """
    if not exe:
        yield;return
    if os.name!='nt' or os.environ.get('GITHUB_ACTIONS')!='true':
        raise RuntimeError('Native automation with temporary registry policy is CI-only')
    import winreg
    path=r'Software\Policies\Microsoft\Edge\WebView2\AdditionalBrowserArguments'
    with winreg.CreateKeyEx(winreg.HKEY_CURRENT_USER,path,0,winreg.KEY_QUERY_VALUE|winreg.KEY_SET_VALUE) as key:
        try:old=winreg.QueryValueEx(key,exe.name)
        except FileNotFoundError:old=None
        winreg.SetValueEx(key,exe.name,0,winreg.REG_SZ,args)
        try:yield
        finally:
            if old is None:
                try:winreg.DeleteValue(key,exe.name)
                except FileNotFoundError:pass
            else:winreg.SetValueEx(key,exe.name,0,old[1],old[0])


def diagnostic_endpoint(port):
    opener=build_opener(ProxyHandler({}))
    with opener.open(f'http://127.0.0.1:{port}/json/version',timeout=2) as res:
        data=json.loads(res.read(65536))
    return data


def assert_visual_fit(page,illustration,canvas,output,name,narrow=False):
    scene=illustration.get_by_test_id('scene')
    expect(scene).to_have_attribute('data-auto-fit','true')
    # A previous false-positive had an 1120px canvas at a 780px viewport.
    # Check CSS layout and actual renderer resize before taking the image.
    page.wait_for_function("""() => {
      const el=document.querySelector('[data-testid="method-illustration"] .scene');
      if(!el)return false;
      const r=el.getBoundingClientRect();
      return document.documentElement.scrollWidth<=innerWidth+2 && r.width<=innerWidth && r.left>=-1 && r.right<=innerWidth+1 &&
       Math.abs(Number(el.dataset.renderWidth)-el.clientWidth)<=1 &&
       Number(el.dataset.projectedOccupancy)>=.75 && Number(el.dataset.projectedOccupancy)<=.95;
    }""",timeout=15000)
    print('Visual check: '+name,flush=True)
    data=canvas.screenshot(path=str(output/name),timeout=45000)
    im=Image.open(BytesIO(data)).convert('RGB')
    # The unlit yellow feed overlay must actually remain visible after transparent casing.
    feed=sum(1 for r,g,b in im.getdata() if r>=245 and 210<=g<=240 and 55<=b<=110)
    assert feed>=20,(name,feed)
    if narrow:
        assert im.width<=780*1.5+2,(name,im.size)
        assert canvas.bounding_box()['width']<=780,(name,canvas.bounding_box())
    return data

def work_tab(page,id):
    tab=page.locator('[data-work-tab="'+id+'"]')
    if not tab.count():
        # Home distinguishes resuming the editable draft from returning to
        # the already opened immutable passport. Keep the latter for QA.
        passport=page.get_by_role('button',name='К открытому паспорту',exact=True)
        if passport.is_visible():passport.click()
        else:page.get_by_test_id('continue-calculation').click()
    tab.click()

def work_secondary(page,id):
    work_tab(page,'compare')
    scope=page.get_by_test_id('comparison-workspace')
    if id=='scenarios':
        scope.get_by_role('button',name='К независимым сценариям A/B',exact=False).click()
    else:
        scope.get_by_role('button',name='К 3D текущего узла',exact=True).click()

def assert_unoccluded(page, selector):
    # A rectangle inside the viewport can still be hidden by sticky controls.
    # Do not scroll or change the page here; test the application's own jump.
    page.wait_for_function("""selector => {
      const e=document.querySelector(selector);if(!e)return false;
      const b=e.getBoundingClientRect();
      if(b.width<=0||b.height<=0||b.top<0||b.left<0||b.bottom>innerHeight+1||b.right>innerWidth+1)return false;
      const tabs=document.querySelector('[data-testid=work-tabs]');
      if(tabs&&getComputedStyle(tabs).position==='sticky'){
        const t=tabs.getBoundingClientRect();
        if(t.bottom>0&&t.top<innerHeight&&b.left<t.right&&b.right>t.left&&b.top<t.bottom&&b.bottom>t.top)return false;
      }
      for(const x of [b.left+b.width*.2,b.left+b.width*.5,b.left+b.width*.8])
        for(const y of [b.top+b.height*.2,b.top+b.height*.5,b.top+b.height*.8]){
          const hit=document.elementFromPoint(x,y);if(!hit||!e.contains(hit))return false;
        }
      return true;
    }""",arg=selector)

def focus_method(page,mid):
    detail=page.get_by_test_id('focused-method-'+mid)
    if not detail.is_visible():
        if not page.get_by_test_id('method-list-pane').is_visible():
            page.get_by_role('button',name='К списку',exact=True).click()
        row=page.locator('[data-method-row="'+mid+'"]')
        # Search matches ID, name and source text. An exact ID may occur
        # on a later page because candidates are grouped by preflight.
        # Traverse the same visible pagination controls as a user; do not
        # bypass the card, hide blocked rows, or select a method to open it.
        if not row.is_visible():
            previous=page.get_by_role('button',name='Предыдущие методы',exact=True)
            following=page.get_by_role('button',name='Следующие методы',exact=True)
            for _ in range(13):  # 100 cards / 8 rows per page
                if not previous.is_visible() or not previous.is_enabled():break
                previous.click()
            for _ in range(13):
                if row.is_visible() or not following.is_visible() or not following.is_enabled():break
                following.click()
        expect(row).to_be_visible()
        row.get_by_role('button',name='Открыть методику '+mid,exact=True).click()
    expect(detail).to_be_visible()
    expect(page.locator('[data-focused-editor]')).to_have_count(1)
    return detail

def confirmation(page,mid):
    return focus_method(page,mid).get_by_label('Условия и источник применимы к этому сценарию')

def row_approval(page,mid):
    return page.get_by_test_id('selected-method-'+mid).get_by_test_id('row-confirmation')

def exercise_recovery_transport(page,output):
    # Diagnostic HTTP only. Inject a single transport failure before commit
    # and a lost reply after commit. Native stdio recovery remains unchanged.
    if page.evaluate("('__TAURI_INTERNALS__' in window)"):return
    status=page.get_by_test_id('draft-autosave')
    expect(status).to_have_attribute('data-state','saved',timeout=30000)
    name=page.get_by_label('Название рабочего черновика',exact=True)
    records=[]
    for mode in ('before','after'):
        target='QA transport '+mode
        seen=[]
        def intercept(route):
            if route.request.method!='POST':
                route.continue_();return
            data=route.request.post_data_json
            if data.get('draft',{}).get('name')!=target:
                route.continue_();return
            seen.append(data['expected_sha256'])
            if len(seen)==1:
                if mode=='after':
                    response=route.fetch()
                    assert response.ok,response.status
                route.abort('connectionreset')
            else:route.continue_()
        page.route('**/api/draft-recovery',intercept)
        try:
            name.fill(target)
            expect(status).to_have_attribute('data-state','saved',timeout=30000)
            token=page.locator('meta[name=tribolab-token]').get_attribute('content')
            response=page.request.get(page.url.split('/workspace')[0]+'/api/draft-recovery',headers={'X-Tribolab-Token':token})
            assert response.ok
            saved=response.json()['entry']
            assert saved['draft']['name']==target
            expect(status).to_contain_text(saved['sha256'][:12])
            assert len(seen)==(2 if mode=='before' else 1),(mode,seen)
            assert len(set(seen))==1,(mode,seen)
            records.append(dict(mode=mode,put_attempts=len(seen),sha256=saved['sha256'],verified=True))
        finally:page.unroute('**/api/draft-recovery',intercept)
    (output/'draft-transport-reconciliation.json').write_text(json.dumps(records,indent=2),encoding='utf-8')

def simple_calculator_acceptance(page,output):
    expect(page.get_by_role('heading',name='Калькулятор смазки',exact=True)).to_be_visible(timeout=45000)
    q=page.get_by_test_id('simple-calculator')
    select=q.get_by_label('Методика калькулятора',exact=True)
    expect(select).to_be_enabled(timeout=45000)
    expect(select).to_have_value('Q-SKF-SIDE')
    expect(q.locator('[data-simple-input]')).to_have_count(2)
    expect(q.locator('[data-simple-local]')).to_have_count(0)
    expect(page.get_by_test_id('work-tabs')).to_have_count(0)
    def enter(key,v,local=False):
        selector='[data-simple-'+('local' if local else 'input')+'="'+key+'"] input'
        q.locator(selector).fill(str(v))
    def calc(value):
        q.get_by_role('button',name='Рассчитать',exact=True).click()
        expect(q.get_by_test_id('simple-result')).to_have_attribute('data-status','arithmetic')
        expect(q.get_by_test_id('simple-result-value')).to_have_text(value)
    # Fresh startup manual path: no bearing, housing or grease required.
    expect(q.get_by_test_id('method-scope')).to_contain_text('Подшипник')
    expect(q.get_by_label('Объект смазывания')).to_have_value('bare')
    obj=q.get_by_test_id('quick-object')
    expect(obj).not_to_have_attribute('open','')
    expect(obj.locator('summary').first).to_contain_text('Узел и смазка')
    expect(q.get_by_test_id('quick-grease-selected')).to_have_count(0)
    expect(q.get_by_test_id('quick-bearing-name')).to_have_text('Ручной ввод')
    enter('outer_mm',180);enter('width_mm',46)
    calc('41,4 г')
    expect(q.get_by_test_id('simple-substitution')).to_have_text('0,005 × 180 × 46 = 41,4 г')
    # First screen, without opening catalogue, object or result details.
    original_view=page.viewport_size or page.evaluate('({width:innerWidth,height:innerHeight})')
    first_screen=[]
    for w,h in [(1280,720),(1440,900)]:
        page.set_viewport_size(dict(width=w,height=h))
        page.evaluate('window.scrollTo(0,0)')
        info=page.evaluate("""() => {const sel=['[aria-label="Методика калькулятора"]','[data-simple-input="outer_mm"] input','[data-simple-input="width_mm"] input','.simple-calculate','[data-testid="simple-result-value"]','.simple-go-compare'];return {width:innerWidth,height:innerHeight,rects:sel.map(s=>{const r=document.querySelector(s).getBoundingClientRect();return {selector:s,top:r.top,bottom:r.bottom,left:r.left,right:r.right}})}}""")
        assert all(r['top']>=0 and r['bottom']<=info['height']+1 and r['left']>=0 and r['right']<=info['width']+1 for r in info['rects']),info
        first_screen.append(info)
        page.screenshot(path=str(output/('quick-first-'+str(w)+'x'+str(h)+'.png')))
    page.set_viewport_size(original_view)
    (output/'quick-first-screen.json').write_text(json.dumps(first_screen,indent=2),encoding='utf-8')
    actual=q.get_by_test_id('simple-actual-inputs')
    expect(actual).not_to_have_attribute('open','')
    actual.locator('summary').first.click()
    expect(actual).to_be_visible()
    expect(actual.get_by_role('table')).to_contain_text('180 мм')
    expect(actual.get_by_role('table')).to_contain_text('46 мм')
    expect(actual).to_contain_text('Численные шаги ядра')
    actual.locator('summary').first.click()
    enter('width_mm',50)
    expect(q.get_by_test_id('simple-result')).to_have_count(0)
    calc('45 г')
    page.screenshot(path=str(output/'quick-manual-first.png'))
    obj.locator('summary').first.click()
    q.get_by_test_id('simple-bearing-reference').locator('summary').click()
    refs=q.get_by_test_id('reference-lookup-bearing')
    refs.get_by_label('Поиск обозначения в справочнике').fill('22220')
    refs.locator('[data-reference-id="nominal:22220"]').click()
    refs.get_by_test_id('apply-reference-bearing').click()
    expect(q.locator('[data-simple-input="outer_mm"] input')).to_have_value('180')
    expect(q.locator('[data-simple-input="width_mm"] input')).to_have_value('46')
    v=q.get_by_test_id('quick-scene')
    expect(v).to_have_attribute('data-ready','false')
    expect(v).to_have_attribute('data-family','spherical')
    expect(v.get_by_test_id('open-dgbb-view')).to_contain_text('3D-модель недоступна')
    expect(v.locator('canvas')).to_have_count(0)
    expect(v).to_have_attribute('data-bearing-fill','')
    q.get_by_test_id('simple-bearing-reference').locator('summary').click()
    calc('41,4 г')
    picker=q.get_by_test_id('method-picker')
    picker.locator('summary').first.click()
    picker.get_by_label('Операция подбора').select_option('relube')
    picker.get_by_text('Уточнить исполнение и путь подачи',exact=True).click()
    picker.get_by_label('Исполнение для подбора').select_option('open')
    picker.get_by_label('Обслуживаемость для подбора').select_option('yes')
    picker.get_by_label('Путь подачи для подбора').select_option('side')
    picker.get_by_label('Группа подбора').select_option('candidate')
    expect(picker.locator('[data-method-id="Q-SKF-SIDE"]')).to_have_attribute('data-fit','candidate')
    picker.get_by_label('Группа подбора').select_option('different')
    expect(picker.locator('[data-method-id="Q-SKF-RING"]')).to_have_attribute('data-fit','different')
    picker.locator('summary').first.click()
    graph=q.get_by_test_id('working-sensitivity')
    graph.locator('summary').first.click()
    graph.get_by_label('Параметр графика').select_option('shared:outer_mm')
    graph.get_by_label('От',exact=True).fill('100')
    graph.get_by_label('До',exact=True).fill('200')
    graph.get_by_role('button',name='Построить график',exact=True).click()
    expect(graph.get_by_test_id('sensitivity-result')).to_contain_text('9 / 9',timeout=30000)
    graph.get_by_text('Таблица рассчитанных точек',exact=True).click()
    expect(graph.get_by_test_id('sweep-point')).to_have_count(9)
    expect(graph.get_by_test_id('sweep-point').first.locator('td').nth(1)).to_have_text('23')
    expect(graph.get_by_test_id('sweep-point').last.locator('td').nth(1)).to_have_text('46')
    expect(q.get_by_test_id('simple-result-value')).to_have_text('41,4 г')
    expect(q.locator('[data-simple-input="outer_mm"] input')).to_have_value('180')
    graph.locator('summary').first.click()
    expect(q.get_by_test_id('simple-substitution')).to_have_text('0,005 × 180 × 46 = 41,4 г')
    q.get_by_test_id('simple-source').locator('summary').first.click()
    expect(q.get_by_test_id('guide-fields')).to_contain_text('Наружный диаметр')
    q.get_by_test_id('guide-example').get_by_text('Учебный пример с расчётом',exact=True).click()
    expect(q.get_by_test_id('guide-example')).to_contain_text('41,4 г')
    q.get_by_test_id('simple-source').locator('summary').first.click()
    expect(q.get_by_test_id('simple-source')).not_to_have_attribute('open','')
    q.get_by_label('Добавить результат в сравнение').check()
    select.select_option('Q-SKF-RING')
    expect(q.locator('[data-simple-input="outer_mm"] input')).to_have_value('180')
    expect(q.locator('[data-simple-input="width_mm"] input')).to_have_value('46')
    calc('16,56 г')
    q.get_by_label('Добавить результат в сравнение').check()
    expect(q.get_by_test_id('simple-compare-row')).to_have_count(2)
    expect(q.get_by_test_id('simple-comparison')).to_contain_text('коэффициент 0,005')
    expect(q.get_by_test_id('simple-comparison')).to_contain_text('коэффициент 0,002')
    expect(q.get_by_test_id('simple-comparison')).to_contain_text('Пополнение · масса')
    expect(q.get_by_test_id('simple-comparison')).to_contain_text('Открытый подшипник · боковая подача')
    jump=q.get_by_role('button',name='К сравнению (2)',exact=True)
    jump.press('Enter')
    assert page.evaluate("document.activeElement?.getAttribute('data-testid')")=='simple-comparison'
    page.screenshot(path=str(output/'simple-skf-comparison.png'))
    q.get_by_role('button',name='Убрать из сравнения Q-SKF-SIDE',exact=True).click()
    expect(q.get_by_test_id('simple-compare-row')).to_have_count(1)
    expect(q.get_by_role('button',name='К сравнению (1)',exact=True)).to_be_enabled()
    select.select_option('Q-SKF-SIDE')
    expect(q.get_by_test_id('simple-result-value')).to_have_text('41,4 г')
    q.get_by_label('Добавить результат в сравнение').check()
    select.select_option('Q-SKF-RING')
    expect(q.get_by_test_id('simple-compare-row')).to_have_count(2)
    # Both selected cards should fit the same row at desktop widths.
    rects=q.get_by_test_id('simple-compare-row').evaluate_all('(rows)=>rows.map(e=>{const r=e.getBoundingClientRect();return {top:r.top,left:r.left,right:r.right}})')
    assert abs(rects[0]['top']-rects[1]['top'])<2 and rects[0]['right']<=rects[1]['left'],rects
    enter('width_mm',50)
    expect(q.locator('[data-testid=simple-compare-row][data-state=stale]')).to_have_count(2)
    expect(q.get_by_test_id('simple-result')).to_have_count(0)
    calc('18 г')
    select.select_option('Q-FILL')
    expect(q.locator('[data-simple-input]')).to_have_count(1)
    expect(q.locator('[data-simple-input="density"]')).to_be_visible()
    expect(q.locator('[data-simple-input="outer_mm"]')).to_have_count(0)
    expect(q.locator('[data-simple-local]')).to_have_count(2)
    q.get_by_test_id('simple-bearing-reference').locator('summary').click()
    refs.get_by_label('Поиск обозначения в справочнике').fill('6205')
    refs.locator('[data-reference-id="oem:NSK:6205"]').click()
    refs.get_by_test_id('apply-reference-bearing').click()
    q.get_by_test_id('simple-bearing-reference').locator('summary').click()
    helper=q.get_by_test_id('bearing-volume-assistant')
    helper.locator('summary').click()
    expect(helper.get_by_label('Оценка: масса подшипника, кг')).to_have_value('0.129')
    helper.get_by_role('checkbox').check()
    helper.get_by_role('button',name='Рассчитать и подставить объём').click()
    expect(q.get_by_test_id('reference-applied')).to_contain_text('Оценка SKF')
    cap=q.locator('[data-simple-local="capacity"] input')
    expect(cap).to_have_value(re.compile(r'^\d+(?:[.,]\d+)?$'))
    assert abs(float(cap.input_value().replace(',','.'))-(3.141592653589793*15*(52**2-25**2)/4000-.129/.0078))<1e-8
    helper.get_by_label('Оценка: масса подшипника, кг').fill('0,13')
    expect(cap).to_have_value('')
    expect(q.get_by_test_id('reference-applied')).to_have_count(0)
    helper.locator('summary').click()
    enter('density','0,9');enter('capacity',200,True);enter('fraction',30,True)
    calc('54 г')
    expect(v).to_have_attribute('data-bearing-fill','')
    expect(v).to_have_attribute('data-fill-inconsistent','true')
    expect(v.get_by_test_id('quick-volume-warning')).to_be_visible()
    enter('capacity',10,True)
    calc('2,7 г')
    expect(v).to_have_attribute('data-bearing-fill','30')
    expect(v).to_have_attribute('data-fill-inconsistent','false')
    expect(q.get_by_test_id('simple-substitution')).to_have_text('0,9 × 10 × 0,3 = 2,7 г')
    page.screenshot(path=str(output/'simple-fill.png'))
    # A real TDS row with unknown density must clear the previous manual density.
    grease=q.get_by_test_id('quick-material')
    grease.locator('summary').first.click()
    grease.get_by_label('Поиск смазки в калькуляторе').fill('Shell Gadus S2 V220 2')
    grease.get_by_label('Карточка смазки в калькуляторе').select_option(label='Shell Gadus S2 V220 2 · Встроенная карточка')
    grease.get_by_role('button',name='Использовать смазку',exact=True).click()
    expect(q.locator('[data-simple-input="density"] input')).to_have_value('1')
    expect(grease.get_by_test_id('gadus-evidence')).to_contain_text('15 °C')
    calc('3 г')
    grease.get_by_label('Поиск смазки в калькуляторе').fill('Gadus S2 V220AC 1,5')
    grease.get_by_label('Карточка смазки в калькуляторе').select_option(label='Shell Gadus S2 V220AC 1.5 · Встроенная карточка')
    grease.get_by_role('button',name='Использовать смазку',exact=True).click()
    expect(q.locator('[data-simple-input="density"] input')).to_have_value('')
    expect(grease.get_by_test_id('quick-grease-selected')).to_contain_text('1.5 (по маркировке / источнику)')
    # Non-bearing-only products must not be in the built-in selection at all.
    for term in ('OGMS','S4 OG Multi-Season','Wirerope','High Speed Coupling','S2 A320 2','Fifth Wheel'):
        grease.get_by_label('Поиск смазки в калькуляторе').fill(term)
        expect(grease.get_by_label('Карточка смазки в калькуляторе').locator('option')).to_have_count(1)
    grease.get_by_label('Поиск смазки в калькуляторе').fill('S5 V42P 2,5')
    grease.get_by_label('Карточка смазки в калькуляторе').select_option(label='Shell Gadus S5 V42P 2.5 · Встроенная карточка')
    grease.get_by_role('button',name='Использовать смазку',exact=True).click()
    expect(grease.get_by_test_id('gadus-evidence')).to_contain_text('Подшипники')
    expect(q.locator('[data-simple-input="density"] input')).to_have_value('')
    grease.get_by_label('Поиск смазки в калькуляторе').fill('Mobilith SHC 220')
    grease.get_by_label('Карточка смазки в калькуляторе').select_option(label='Mobilith SHC 220 — web 2026-12-03 · Встроенная карточка')
    grease.get_by_role('button',name='Использовать смазку',exact=True).click()
    expect(grease.get_by_test_id('quick-grease-selected')).to_contain_text('30,3')
    expect(q.locator('[data-simple-input="density"] input')).to_have_value('')
    grease.get_by_label('Поиск смазки в калькуляторе').fill('LGHP 2')
    grease.get_by_label('Карточка смазки в калькуляторе').select_option(label='SKF LGHP 2 — web 2026-12-01 · Встроенная карточка')
    grease.get_by_role('button',name='Использовать смазку',exact=True).click()
    expect(q.locator('[data-simple-input="density"] input')).to_have_value('')
    expect(q.get_by_test_id('simple-result')).to_have_count(0)
    expect(grease.get_by_test_id('quick-grease-selected')).to_contain_text('Плотность неизвестна')
    grease.get_by_role('button',name='Новая смазка',exact=True).click()
    editor=grease.get_by_test_id('quick-grease-edit')
    editor.get_by_label('Марка новой смазки').fill('QA quick material')
    editor.get_by_label('Новая смазка: плотность, г/см³').fill('0,92')
    editor.get_by_label('Базовое масло новой смазки').fill('Минеральное')
    editor.get_by_label('Источник новой смазки').fill('QA synthetic manual material; not OEM')
    editor.get_by_role('button',name='Сохранить смазку в мой справочник').click()
    expect(grease.get_by_test_id('quick-grease-selected')).to_contain_text('QA quick material')
    expect(q.locator('[data-simple-input="density"] input')).to_have_value('0.92')
    calc('2,76 г')
    grease.get_by_role('button',name='Снять выбор смазки',exact=True).click()
    expect(q.locator('[data-simple-input="density"] input')).to_have_value('')
    grease.get_by_label('Поиск смазки в калькуляторе').fill('QA quick material')
    expect(grease.get_by_label('Карточка смазки в калькуляторе').locator('option').filter(has_text='QA quick material')).to_have_count(1)
    opt=grease.get_by_label('Карточка смазки в калькуляторе').locator('option').filter(has_text='QA quick material').get_attribute('value')
    grease.get_by_label('Карточка смазки в калькуляторе').select_option(opt)
    grease.get_by_role('button',name='Использовать смазку',exact=True).click()
    expect(q.locator('[data-simple-input="density"] input')).to_have_value('0.92')
    grease.get_by_role('button',name='Снять выбор смазки',exact=True).click()
    grease.locator('summary').first.click()
    # User-defined bearing and housing are revisions, not a second DB.
    manual=q.get_by_test_id('quick-manual')
    manual.locator('summary').click()
    manual.get_by_label('Обозначение для 3D').fill('QA-QUICK-6205')
    own=q.get_by_test_id('quick-save-reference')
    own.locator('summary').click()
    own.get_by_label('Источник собственной карточки').fill('QA synthetic geometry, not OEM')
    own.get_by_role('button',name='Сохранить подшипник',exact=True).click()
    expect(own.get_by_role('status')).to_contain_text('QA-QUICK-6205')
    q.get_by_label('Объект смазывания',exact=True).select_option('split')
    manual.get_by_label('Обозначение корпуса для 3D').fill('QA-QUICK-HOUSING')
    expect(own.get_by_label('Источник собственной карточки')).to_have_value('')
    own.get_by_label('Источник собственной карточки').fill('QA synthetic housing geometry, not OEM')
    own.get_by_role('button',name='Сохранить узел',exact=True).click()
    expect(own.get_by_role('status')).to_contain_text('QA-QUICK-HOUSING')
    own.locator('summary').click()
    manual.locator('summary').click()
    q.get_by_test_id('simple-housing-reference').locator('summary').click()
    ownh=q.get_by_test_id('reference-lookup-housing')
    ownh.get_by_label('Поиск обозначения в справочнике').fill('QA-QUICK-HOUSING')
    ownh.locator('[data-reference-id^="user:"]').click()
    expect(ownh.get_by_test_id('reference-detail')).to_contain_text('QA-QUICK-6205')
    ownh.get_by_test_id('apply-reference-object').click()
    expect(v).to_have_attribute('data-ready','true')
    expect(v).to_have_attribute('data-bore-mm','25')
    expect(v).to_have_attribute('data-outer-mm','52')
    q.get_by_test_id('simple-housing-reference').locator('summary').click()
    q.get_by_label('Объект смазывания',exact=True).select_option('bare')
    q.get_by_test_id('simple-bearing-reference').locator('summary').click()
    refs.get_by_label('Поиск обозначения в справочнике').fill('QA-QUICK-6205')
    refs.locator('[data-reference-id^="user:"]').click()
    refs.get_by_test_id('apply-reference-bearing').click()
    expect(q.get_by_test_id('quick-bearing-name')).to_contain_text('QA-QUICK-6205')
    q.get_by_test_id('simple-bearing-reference').locator('summary').click()
    select.select_option('T-NKE-LIFE')
    expect(q.locator('[data-simple-input]')).to_have_count(3)
    expect(q.locator('[data-simple-input="family"]')).to_have_count(0)
    expect(q.locator('[data-simple-input="density"]')).to_have_count(0)
    enter('bore_mm',100);enter('rpm',500);enter('temperature_c',70)
    q.locator('[data-simple-local="series"] select').select_option('spherical:222')
    expect(q.get_by_test_id('simple-nke-coefficients')).to_contain_text('a = 20; b = 7')
    calc('3\u00a0300 ч')
    expect(q.get_by_test_id('simple-substitution')).to_contain_text('20 × 10⁶ / (500 × √100) − 7 × 100')
    page.screenshot(path=str(output/'simple-nke.png'))
    # Exact OEM initial grease quantity is used as a quantity, never a capacity.
    select.select_option('Q-OEM-INITIAL')
    q.get_by_test_id('simple-housing-reference').locator('summary').click()
    h=q.get_by_test_id('reference-lookup-housing')
    h.get_by_label('Поиск обозначения в справочнике').fill('SNL 512-610 VU')
    h.locator('[data-reference-id="existing:SKF:SNL 512-610 VU"]').click()
    h.get_by_role('button',name='Взять каталожное количество',exact=True).first.click()
    expect(q.locator('[data-simple-local="value"] input')).to_have_value('80')
    expect(q.get_by_test_id('reference-applied')).to_contain_text('20% корпуса')
    q.get_by_test_id('simple-housing-reference').locator('summary').click()
    # Exact catalogue quantity and explicitly selected material in one workflow.
    grease.locator('summary').first.click()
    grease.get_by_label('Поиск смазки в калькуляторе').fill('Shell Gadus S2 V220 2')
    grease.get_by_label('Карточка смазки в калькуляторе').select_option(label='Shell Gadus S2 V220 2 · Встроенная карточка')
    grease.get_by_role('button',name='Использовать смазку',exact=True).click()
    expect(grease.get_by_test_id('quick-grease-selected')).to_contain_text('Shell Gadus S2 V220 2')
    calc('80 г')
    page.screenshot(path=str(output/'quick-catalogue-material.png'))
    expect(v).to_have_attribute('data-housing-fill','')
    expect(v).to_have_attribute('data-bearing-fill','')
    grease.get_by_role('button',name='Снять выбор смазки',exact=True).click()
    grease.locator('summary').first.click()
    # Real catalogue GLB in the same calculator, not a separate demo viewer.
    q.get_by_label('Объект смазывания',exact=True).select_option('bare')
    select.select_option('Q-SKF-SIDE')
    cp=q.get_by_test_id('open-dgbb-catalog')
    cp.locator('summary').click()
    choice=cp.get_by_label('Подшипник каталога 3D',exact=True)
    view=v.get_by_test_id('open-dgbb-view')
    rows=json.loads((ROOT/'apps/desktop/src/CATALOG_OPEN_DGBB.json').read_text(encoding='utf-8'))['models']
    rows={r['id']:r for r in rows}
    checked=[];switches=0
    def choose_model(mid):
        choice.select_option(mid)
        cp.get_by_role('button',name='Выбрать каталожное исполнение',exact=True).click()
    def no_model():
        expect(view).to_have_attribute('data-state','unavailable')
        expect(view).to_contain_text('3D-модель недоступна')
        expect(v.locator('canvas')).to_have_count(0)
    for mid,value in [('DGBB-6000','1,04 г'),('DGBB-6205','3,9 г'),('DGBB-62-22','3,5 г'),('DGBB-6326','81,2 г'),('DGBB-TIMKEN-6326MB','81,2 г'),('DGBB-SKF-6326-M','81,2 г')]:
        row=rows[mid];choose_model(mid);switches+=1
        expect(view).to_have_attribute('data-model-id',mid)
        expect(view).to_have_attribute('data-state','ready',timeout=30000)
        expect(view).to_have_attribute('data-sha256',row['sha256']['glb'])
        expect(view.locator('canvas')).to_be_visible()
        expect(view).to_contain_text('Габариты по каталогу; внутренняя геометрия показана схематически')
        calc(value)
        total=row['ball_count']+(3 if row.get('reference_brand') else 4)
        counts=[]
        for label,mode,parts in [('Без наружного кольца','no_outer',total-1),('Только сепаратор','cage',1 if row.get('reference_brand') else 2),('В сборе','all',total)]:
            view.get_by_role('button',name=label,exact=True).click();switches+=1
            expect(view).to_have_attribute('data-mode',mode)
            expect(view).to_have_attribute('data-parts',str(parts))
            expect(view).to_have_attribute('data-state','ready')
            assert int(view.get_attribute('data-triangles'))>0
            expect(q.get_by_test_id('simple-result-value')).to_have_text(value)
            counts.append(parts)
            if mid in ('DGBB-TIMKEN-6326MB','DGBB-SKF-6326-M') and mode=='cage':
                page.screenshot(path=str(output/(mid+'-cage.png')))
        checked.append({'id':mid,'sha256':row['sha256']['glb'],'result':value,'parts':counts})
        page.screenshot(path=str(output/(mid+'.png')))
    assert switches>=20
    # Wrong dimensions and all sealed/suffixed variants must not load a legacy model.
    choose_model('DGBB-6205')
    expect(view).to_have_attribute('data-state','ready',timeout=30000)
    enter('width_mm',16);no_model();calc('4,16 г')
    manual=q.get_by_test_id('quick-manual')
    manual.locator('summary').click()
    manual.get_by_label('Обозначение для 3D').fill('6205-2RS')
    manual.get_by_label('3D: ширина, мм').fill('15')
    manual.get_by_label('Подтверждаю открытый однорядный радиальный с цилиндрическим отверстием',exact=True).check()
    no_model();calc('3,9 г')
    manual.get_by_label('Обозначение для 3D').fill('6205-ZZ')
    manual.get_by_label('Подтверждаю открытый однорядный радиальный с цилиндрическим отверстием',exact=True).check()
    no_model()
    choose_model('DGBB-TIMKEN-6326MB')
    expect(view).to_have_attribute('data-state','ready',timeout=30000)
    manual.get_by_label('Обозначение для 3D').fill('6326MB-test')
    manual.get_by_label('Обозначение для 3D').fill('6326MB')
    manual.get_by_label('Производитель для 3D').select_option('SKF')
    manual.get_by_label('Подтверждаю открытый однорядный радиальный с цилиндрическим отверстием',exact=True).check()
    no_model();calc('81,2 г')
    manual.get_by_label('Производитель для 3D').select_option('Timken')
    expect(view).to_have_attribute('data-model-id','DGBB-TIMKEN-6326MB')
    expect(view).to_have_attribute('data-state','ready',timeout=30000)
    expect(q.get_by_test_id('simple-result-value')).to_have_text('81,2 г')
    # Inject exactly one local asset fault in each case. Native WebView2 uses
    # its actual fetch implementation for the real files above and below.
    for fault in ('missing','corrupt'):
        choose_model('DGBB-6000')
        expect(view).to_have_attribute('data-state','ready',timeout=30000)
        page.evaluate("(function(){window.__qaOriginalFetch=window.fetch;const fault="+json.dumps(fault)+";window.fetch=function(input,init){if(String(input).endsWith('/DGBB-6205.glb'))return Promise.resolve(fault==='missing'?new Response('',{status:404}):new Response(new Uint8Array([0,1,2,3]),{status:200}));return window.__qaOriginalFetch.call(this,input,init)};return true})()")
        try:
            choose_model('DGBB-6205')
            expect(view).to_have_attribute('data-state','error',timeout=30000)
            expect(view).to_contain_text('3D-модель недоступна')
            expect(v.locator('canvas')).to_have_count(0)
            calc('3,9 г')
        finally:page.evaluate("(function(){window.fetch=window.__qaOriginalFetch;delete window.__qaOriginalFetch;return true})()")
    choose_model('DGBB-6000')
    expect(view).to_have_attribute('data-state','ready',timeout=30000)
    choose_model('DGBB-6205')
    expect(view).to_have_attribute('data-state','ready',timeout=30000)
    q.get_by_label('Объект смазывания',exact=True).select_option('split')
    expect(v.get_by_test_id('open-dgbb-view')).to_have_count(0)
    # Original housing catalogue: explicit complete execution, no G1 fallback.
    manual.get_by_label('Тип для 3D').select_option('spherical')
    manual.get_by_label('3D: d, мм',exact=True).fill('100')
    manual.get_by_label('3D: D, мм',exact=True).fill('180')
    manual.get_by_label('3D: ширина, мм',exact=True).fill('46')
    manual.get_by_label('Обозначение для 3D').fill('22220 E')
    manual.get_by_label('Обозначение корпуса для 3D').fill('SNL 520-617')
    choose_cad=v.get_by_test_id('quick-cad-select')
    cad=v.get_by_test_id('quick-exact-cad')
    expect(choose_cad).to_have_value('')
    expect(v.locator('canvas')).to_have_count(0)
    def confirm_cad(key,shaft,adapter,seal):
        choose_cad.select_option(key)
        expect(cad).to_have_attribute('data-cad-key',key)
        expect(cad).to_have_attribute('data-state','ready',timeout=30000)
        expect(cad.get_by_test_id('cad-mesh')).to_have_attribute('data-state','ready',timeout=30000)
        expect(cad).to_have_attribute('data-shaft',str(shaft))
        expect(cad).to_have_attribute('data-adapter',adapter)
        expect(cad).to_have_attribute('data-seal',seal)
        expect(cad.locator('canvas')).to_be_visible()
    confirm_cad('SKF:SNL520_617__B22220_E:none',100,'','')
    calc('41,4 г')
    page.screenshot(path=str(output/'snl520-direct-100.png'))
    manual.get_by_label('Обозначение для 3D').fill('22220 EK')
    expect(choose_cad).to_have_value('')
    expect(v.locator('canvas')).to_have_count(0)
    sleeve_key='SKF:SNL520_617__B22220_EK:TSN520L_SNL520_617_90'
    confirm_cad(sleeve_key,90,'H 320','TSN 520 L')
    calc('41,4 г')
    page.screenshot(path=str(output/'snl520-sleeve-90.png'))
    for fault in ('missing','corrupt'):
        choose_cad.select_option('')
        page.evaluate("(function(){window.__qaOriginalFetch=window.fetch;const fault="+json.dumps(fault)+";window.fetch=function(input,init){if(String(input).endsWith('/SNL520_617__B22220_EK.glb'))return Promise.resolve(fault==='missing'?new Response('',{status:404}):new Response(new Uint8Array([0,1,2,3]),{status:200}));return window.__qaOriginalFetch.call(this,input,init)};return true})()")
        try:
            choose_cad.select_option(sleeve_key)
            expect(cad).to_have_attribute('data-state','error',timeout=30000)
            expect(cad).to_contain_text('Расчёт доступен без 3D')
            expect(v.locator('canvas')).to_have_count(0)
            calc('41,4 г')
        finally:page.evaluate("(function(){window.fetch=window.__qaOriginalFetch;delete window.__qaOriginalFetch;return true})()")
    choose_cad.select_option('')
    confirm_cad(sleeve_key,90,'H 320','TSN 520 L')
    manual.get_by_label('Обозначение корпуса для 3D').fill('SNL 520-617-unknown')
    expect(choose_cad).to_have_count(0)
    expect(v.get_by_test_id('quick-cad-unavailable')).to_contain_text('Расчёт доступен без 3D')
    expect(v.locator('canvas')).to_have_count(0)
    calc('41,4 г')
    q.get_by_label('Объект смазывания',exact=True).select_option('bare')
    expect(cp).to_be_visible()
    # Reset to manual geometry so the following transfer test is unchanged.
    manual.get_by_label('Обозначение для 3D').fill('')
    manual.get_by_label('Тип для 3D').select_option('')
    manual.get_by_label('3D: d, мм',exact=True).fill('')
    manual.locator('summary').click()
    (output/'open-dgbb-calculator.json').write_text(json.dumps({'status':'success','checked':checked,'switches':switches,'negative':['wrong_dimensions','6205-2RS','6205-ZZ','wrong_brand','missing','corrupt','housing'],'physical_offline_amd_test':False},ensure_ascii=False,indent=2),encoding='utf-8')
    # No ordinary simple calculation changed the full working draft.
    # Transfer is explicit and retains only actual inputs, no evidence/approval.
    select.select_option('Q-SKF-RING')
    enter('outer_mm',180);enter('width_mm',50)
    q.get_by_role('button',name='Перенести введённые данные',exact=True).click()
    expect(page.get_by_role('heading',name='Инженерный мультикалькулятор',exact=True)).to_be_visible()
    work_tab(page,'node')
    expect(page.get_by_label('D, мм',exact=True)).to_have_value('180')
    expect(page.get_by_label('B, мм',exact=True)).to_have_value('50')
    expect(page.get_by_label('d, мм',exact=True)).to_have_value('')
    expect(page.get_by_label('Обозначение',exact=True)).to_have_value('')
    work_tab(page,'grease')
    expect(page.get_by_label('Обороты, об/мин',exact=True)).to_have_value('')
    expect(page.get_by_label('Рабочая T, °C',exact=True)).to_have_value('')
    expect(page.get_by_label('Плотность, г/см³',exact=True)).to_have_value('')
    page.get_by_role('button',name='Проекты',exact=True).click()
    exercise_recovery_transport(page,output)
    page.get_by_label('Подтверждаю замену текущего черновика и открытого результата (не архива, каталога или A/B).',exact=True).check()
    page.get_by_role('button',name='Новый расчёт',exact=True).click()
    page.get_by_role('button',name='Проекты',exact=True).click()

def scenario(page,output):
    page.set_default_timeout(20000)
    failed_requests=[]
    def on_failed(req):
        # Record local path + failure only, not tokens or request bodies.
        failed_requests.append(dict(method=req.method,path=req.url.split('?',1)[0].split('/api/',1)[-1],failure=req.failure))
        (output/'request-failures.json').write_text(json.dumps(failed_requests[-100:],ensure_ascii=False,indent=2),encoding='utf-8')
    page.on('requestfailed',on_failed)
    expect(page.get_by_text('Ядро подключено',exact=False).first).to_be_visible(timeout=45000)
    simple_calculator_acceptance(page,output)
    expect(page.get_by_role('heading',name='Рабочее место',exact=True)).to_be_visible()
    operations=[('Первичная заправка','initial'),('Пополнение','relube'),('Замена смазки','renewal'),('Периодичность','interval'),('Ресурс заводской смазки','life'),('Автоматическая подача','auto')]
    expect(page.get_by_test_id('continue-calculation')).to_be_visible()
    expect(page.get_by_role('button',name='Новый расчёт',exact=True)).to_be_visible()
    page.screenshot(path=str(output/'17-ux-home.png'))
    page.get_by_test_id('continue-calculation').click()
    expect(page.get_by_role('heading',name='Инженерный мультикалькулятор',exact=True)).to_be_visible()
    expect(page.get_by_test_id('calculator-full-context')).not_to_have_attribute('open','')
    page.screenshot(path=str(output/'method-first-blank.png'))
    work_tab(page,'node')
    expect(page.get_by_role('heading',name='Карточка подшипникового узла',exact=True)).to_be_visible()
    expect(page.get_by_label('Обозначение',exact=True)).to_have_value('')
    expect(page.get_by_label('B, мм',exact=True)).to_have_value('')
    expect(page.locator('aside [data-page="calc"]')).to_have_count(0)
    expect(page.get_by_test_id('work-tabs').get_by_role('button')).to_have_count(4)
    work_tab(page,'calc')
    expect(page.get_by_test_id('operation-grid')).to_have_count(0)
    expect(page.get_by_label('Операция смазывания',exact=True).locator('option')).to_have_count(7)
    for label,op in operations:
        page.get_by_label('Операция смазывания',exact=True).select_option(op)
        page.get_by_label('Поиск метода',exact=True).fill('')
        expect(page.get_by_label('Операция смазывания',exact=True)).to_have_value(op)
        expect(page.get_by_test_id('method-filter-count')).to_contain_text('выбрано: 0')
        expect(page.locator('#results')).to_have_count(0)
        candidates=page.get_by_test_id('method-candidates')
        assert candidates.locator('.method').count()<=8
        target={'initial':'Q-FILL','relube':'Q-SKF-SIDE','renewal':'Q-PURGE','interval':'T-DUTY','life':'L-NSK-GENERAL','auto':'PLAN-AUTO'}[op]
        page.get_by_label('Поиск метода',exact=True).fill(target)
        expect(candidates.get_by_test_id('candidate-method-'+target)).to_be_visible()
        if op=='relube':
            expect(page.locator('.method').filter(has_text='T-NKE-LIFE')).to_have_count(0)
            page.get_by_label('Поиск метода',exact=True).fill('Q-STLE-W')
            expect(candidates.get_by_test_id('candidate-method-Q-STLE-W').locator('.methodlabel input')).to_be_disabled()
            blocked=focus_method(page,'Q-STLE-W')
            expect(blocked.get_by_role('button',name='Рассчитать',exact=True)).to_be_disabled()
            expect(blocked.get_by_role('button',name='Выбрать для расчёта',exact=True)).to_be_disabled()
            expect(page.locator('#results')).to_have_count(0)
        if op=='renewal':
            page.get_by_label('Поиск метода',exact=True).fill('Q-SKF-SIDE')
            expect(candidates.locator('.method')).to_have_count(0)
    # The node editor is a single shared draft, with explicit record selection.
    work_tab(page,'node')
    page.get_by_label('Поиск подшипника',exact=True).fill('nu210')
    options=page.get_by_test_id('bearing-picker-option')
    expect(options).to_have_count(1)
    expect(page.get_by_label('Обозначение',exact=True)).to_have_value('')
    options.first.click()
    expect(page.get_by_label('Обозначение',exact=True)).to_have_value('NU 210')
    expect(page.get_by_label('d, мм',exact=True)).to_have_value('50')
    expect(page.get_by_label('Обслуживаемый',exact=True)).to_have_value('?')
    page.get_by_label('Поиск подшипника',exact=True).fill('no-such-bearing')
    expect(options).to_have_count(0)
    expect(page.get_by_label('Обозначение',exact=True)).to_have_value('NU 210')
    expect(page.get_by_label('Поиск смазки',exact=True)).to_have_count(0)
    work_tab(page,'grease')
    expect(page.get_by_label('Обозначение',exact=True)).to_have_count(0)
    page.get_by_label('Та же заводская смазка',exact=True).select_option('true')
    page.get_by_label('Материал применим к модели',exact=True).select_option('true')
    page.get_by_label('Поиск смазки',exact=True).fill('lghp2')
    grease_options=page.get_by_test_id('grease-picker-option')
    expect(grease_options).to_have_count(1)
    grease_options.first.click()
    expect(page.get_by_label('Плотность, г/см³',exact=True)).to_have_value('')
    expect(page.get_by_label('NLGI',exact=True)).to_have_value('2-3')
    expect(page.get_by_label('Та же заводская смазка',exact=True)).to_have_value('?')
    expect(page.get_by_label('Материал применим к модели',exact=True)).to_have_value('?')
    page.screenshot(path=str(output/'18-ux-node.png'))
    page.get_by_role('button',name='К расчёту',exact=True).click()
    expect(page.get_by_test_id('node-summary')).to_contain_text('NU 210')
    expect(page.get_by_test_id('node-summary')).to_contain_text('SKF LGHP 2')
    expect(page.get_by_label('Обозначение',exact=True)).to_have_count(0)
    expect(page.locator('#results')).to_have_count(0)
    page.get_by_role('button',name='Проекты',exact=True).click()
    expect(page.get_by_role('button',name='Учебный пример 22220',exact=True)).to_be_disabled()
    page.get_by_text('Подтверждаю замену текущего черновика и открытого результата',exact=False).click()
    page.get_by_role('button',name='Учебный пример 22220',exact=True).click()
    expect(page.get_by_text('Инженерный мультикалькулятор',exact=True)).to_be_visible()
    expect(page.locator('fieldset.workspace')).to_be_enabled(timeout=30000)
    expect(page.get_by_test_id('selected-methods').locator('.method')).to_have_count(4)
    expect(page.get_by_test_id('method-form-check')).to_contain_text('Незаполненных полей: 2')
    assert page.get_by_test_id('calc-actionbar').evaluate('(el) => !!(el.compareDocumentPosition(document.querySelector("[data-testid=method-candidates]")) & Node.DOCUMENT_POSITION_FOLLOWING)')
    page.get_by_label('Поиск метода',exact=True).fill('no-such-method')
    expect(page.get_by_test_id('method-candidates').locator('.method')).to_have_count(0)
    expect(page.get_by_test_id('selected-methods').locator('.method')).to_have_count(4)
    page.get_by_role('button',name='Показать все методы',exact=True).click()
    expect(page.get_by_test_id('method-filter-count')).to_contain_text('Найдено: 100 из 100')
    expect(page.get_by_test_id('method-candidates').locator('.method')).to_have_count(8)
    page.get_by_role('button',name='Следующие методы',exact=True).click()
    expect(page.get_by_test_id('candidate-page')).to_contain_text('Страница 2')
    page.get_by_role('button',name='Предыдущие методы',exact=True).click()
    expect(page.get_by_test_id('candidate-page')).to_contain_text('Страница 1')
    # H5b: return through direct/indirect work paths, same filter and method.
    page.get_by_label('Операция смазывания',exact=True).select_option('relube')
    extra_filter=page.get_by_test_id('calc-extra-filter')
    if not extra_filter.evaluate('(el)=>el.open'):extra_filter.locator('summary').click()
    page.get_by_label('Вид результата',exact=True).select_option('relube_mass')
    page.get_by_label('Поиск метода',exact=True).fill('SKF')
    h5_focus=focus_method(page,'Q-SKF-SIDE')
    h5_selected=page.get_by_test_id('selected-methods').locator('[data-method-row]').evaluate_all('(els)=>els.map(el=>el.dataset.methodRow)')
    page.evaluate('window.scrollTo(0,Math.min(600,document.documentElement.scrollHeight-innerHeight))')
    original_y=page.evaluate('scrollY')
    assert original_y>100
    work_tab(page,'grease')
    work_tab(page,'calc')
    expect(h5_focus).to_be_visible()
    expect(page.get_by_label('Операция смазывания',exact=True)).to_have_value('relube')
    expect(page.get_by_label('Поиск метода',exact=True)).to_have_value('SKF')
    expect(page.get_by_label('Вид результата',exact=True)).to_have_value('relube_mass')
    page.wait_for_function('(y)=>Math.abs(scrollY-y)<=3',arg=original_y)
    page.get_by_test_id('calc-actionbar').get_by_role('button',name='Открыть 3D узла',exact=True).click()
    expect(page.get_by_test_id('node-stand')).to_be_visible()
    page.get_by_test_id('node-stand').get_by_role('button',name='К расчёту',exact=True).click()
    expect(h5_focus).to_be_visible()
    expect(page.get_by_label('Поиск метода',exact=True)).to_have_value('SKF')
    assert page.get_by_test_id('selected-methods').locator('[data-method-row]').evaluate_all('(els)=>els.map(el=>el.dataset.methodRow)')==h5_selected
    assert page.locator('#results').count()==0
    page.get_by_role('button',name='Проекты',exact=True).click()
    expect(page.get_by_test_id('continue-context')).to_contain_text('Инженерный мультикалькулятор')
    page.get_by_test_id('continue-calculation').click()
    expect(h5_focus).to_be_visible()
    expect(page.get_by_label('Поиск метода',exact=True)).to_have_value('SKF')
    h5_view=page.viewport_size or page.evaluate('({width:innerWidth,height:innerHeight})')
    page.set_viewport_size(dict(width=390,height=844))
    h5_focus.get_by_role('button',name='К списку',exact=True).click()
    expect(page.get_by_test_id('method-list-pane')).to_be_visible()
    row=page.locator('[data-method-row="Q-SKF-RING"]')
    row_button=row.get_by_role('button',name='Открыть методику Q-SKF-RING',exact=True)
    row_button.scroll_into_view_if_needed()
    before_list=page.evaluate('scrollY')
    row_button.click()
    detail=page.get_by_test_id('focused-method-Q-SKF-RING')
    expect(detail).to_be_visible()
    detail.get_by_role('button',name='К списку',exact=True).click()
    expect(page.get_by_test_id('method-list-pane')).to_be_visible()
    page.wait_for_function('(y)=>Math.abs(scrollY-y)<=3',arg=before_list)
    page.wait_for_function('document.activeElement?.getAttribute("aria-label")==="Открыть методику Q-SKF-RING"')
    expect(page.get_by_label('Поиск метода',exact=True)).to_have_value('SKF')
    page.screenshot(path=str(output/'h5b-mobile-return.png'))
    page.set_viewport_size(h5_view)
    page.get_by_label('Операция смазывания',exact=True).select_option('')
    page.get_by_label('Поиск метода',exact=True).fill('')
    extra_filter=page.get_by_test_id('calc-extra-filter')
    if not extra_filter.evaluate('(el)=>el.open'):extra_filter.locator('summary').click()
    page.get_by_label('Вид результата',exact=True).select_option('')
    side=row_approval(page,'Q-SKF-SIDE')
    ring=row_approval(page,'Q-SKF-RING')
    confirmation(page,'Q-SKF-SIDE').check();confirmation(page,'Q-SKF-RING').check()
    # Changing a shared dimension must invalidate approvals and the previous number.
    page.get_by_role('button',name='Редактировать узел',exact=True).click()
    page.get_by_label('B, мм',exact=True).fill('50')
    page.get_by_role('button',name='К расчёту',exact=True).click()
    expect(side).to_have_attribute('data-confirmed','false');expect(ring).to_have_attribute('data-confirmed','false')
    page.get_by_role('button',name='Рассчитать выбранные методы').click()
    expect(page.locator('[data-method="Q-SKF-SIDE"] h3')).to_contain_text('—')
    expect(page.get_by_test_id('selected-method-Q-SKF-SIDE').get_by_test_id('method-inline-result')).to_have_attribute('data-status','missing_input')
    expect(page.get_by_test_id('selected-method-Q-SKF-SIDE').get_by_test_id('method-inline-result')).to_contain_text('Подтвердите применимость')
    expect(page.locator('fieldset.workspace')).to_be_enabled(timeout=30000)
    page.get_by_role('button',name='Редактировать узел',exact=True).click()
    page.get_by_label('B, мм',exact=True).fill('46')
    page.get_by_role('button',name='К расчёту',exact=True).click()
    confirmation(page,'Q-SKF-SIDE').check();confirmation(page,'Q-SKF-RING').check()
    # A method-specific input only invalidates that method's confirmation.
    nke_first=focus_method(page,'T-NKE-LIFE')
    nke_check=nke_first.get_by_label('Условия и источник применимы к этому сценарию')
    nke_check.check()
    nke_first.get_by_label('Серия по таблице NKE 9.5',exact=True).select_option('spherical:222')
    expect(nke_check).not_to_be_checked();expect(side).to_have_attribute('data-confirmed','true');expect(ring).to_have_attribute('data-confirmed','true')
    nke_first.get_by_label('Серия по таблице NKE 9.5',exact=True).select_option('')
    # Filtering is not selection or domain validation.
    page.get_by_label('Операция смазывания',exact=True).select_option('interval')
    expect(page.get_by_text('За пределами фильтра выбрано:',exact=False)).to_be_visible()
    expect(side).to_be_visible();expect(ring).to_be_visible()
    expect(side).to_have_attribute('data-confirmed','true');expect(ring).to_have_attribute('data-confirmed','true')
    page.get_by_role('button',name='Показать все методы',exact=True).click()
    expect(side).to_have_attribute('data-confirmed','true');expect(ring).to_have_attribute('data-confirmed','true')
    confirmation(page,'Q-SKF-SIDE').check()
    confirmation(page,'Q-SKF-RING').check()
    page.get_by_role('button',name='Рассчитать выбранные методы').click()
    expect(page.locator('[data-method="Q-SKF-SIDE"] h3')).to_contain_text('41,4')
    expect(page.locator('[data-method="Q-SKF-RING"] h3')).to_contain_text('16,56')
    expect(page.get_by_test_id('selected-method-Q-SKF-SIDE').get_by_test_id('method-inline-result')).to_contain_text('41,4')
    expect(page.get_by_test_id('selected-method-Q-SKF-RING').get_by_test_id('method-inline-result')).to_contain_text('16,56')
    # Opening another method is a view operation, not a selection or calculation.
    focused_view_before=page.viewport_size or page.evaluate('({width:innerWidth,height:innerHeight})')
    before_count=page.get_by_test_id('selected-methods').locator('.method').count()
    # Both original methods must expose their own source-bound inputs and
    # actual numerical result at all four supported CSS viewport sizes.
    for mid,expected,coefficient in [('Q-SKF-SIDE','41,4','0,005'),('Q-SKF-RING','16,56','0,002')]:
        opened=focus_method(page,mid)
        expect(opened.get_by_test_id('focused-preflight')).to_have_attribute('data-state','known')
        for w,h in [(1366,768),(1024,768),(780,844),(390,844)]:
            page.set_viewport_size(dict(width=w,height=h))
            opened.get_by_role('button',name='Рассчитать',exact=True).click()
            expect(page.locator('fieldset.workspace')).to_be_enabled(timeout=30000)
            expect(opened.get_by_test_id('focused-result-value')).to_contain_text(expected)
            assert_unoccluded(page,'[data-testid=focused-result-value]')
            assert_unoccluded(page,'[data-testid=focused-inline-result] > small')
            overview=opened.get_by_test_id('focused-input-overview')
            expect(overview).to_contain_text('180 мм')
            expect(overview).to_contain_text('46 мм')
            expect(overview).to_contain_text(coefficient)
            assert_unoccluded(page,'[data-testid=focused-input-overview]')
            expect(opened.get_by_test_id('focused-inline-result')).to_contain_text('не утверждённая норма')
            expect(page.locator('#results .result')).to_have_count(1)
            expect(page.get_by_test_id('selected-methods').locator('.method')).to_have_count(before_count)
            page.screenshot(path=str(output/f'p2-final-{mid}-{w}.png'))
            if mid=='Q-SKF-RING':page.screenshot(path=str(output/f'h3-focused-result-{w}.png'))
        page.set_viewport_size(focused_view_before)
    page.set_viewport_size(focused_view_before)
    opened.get_by_test_id('formula-explanation').locator('summary').click()
    expect(opened.get_by_test_id('formula-substitution')).to_contain_text('0,002')
    expect(opened.get_by_test_id('actual-method-trace')).to_be_visible()
    page.screenshot(path=str(output/'h3-skf-symbols.png'))
    opened.get_by_role('button',name='К списку',exact=True).click()
    page.get_by_role('button',name='Рассчитать выбранные методы').click()
    expect(page.locator('[data-method="Q-SKF-SIDE"] h3')).to_contain_text('41,4')
    expect(page.locator('[data-method="Q-SKF-RING"] h3')).to_contain_text('16,56')
    # The visible result, not only the calculation button, must be inside
    # the viewport after an actual calculation in both window sizes.
    old_view=page.viewport_size or page.evaluate('({width:innerWidth,height:innerHeight})')
    for w,h in [(1366,768),(390,844)]:
        page.set_viewport_size(dict(width=w,height=h))
        page.get_by_role('button',name='Рассчитать выбранные методы').click()
        quick=page.get_by_test_id('quick-result')
        expect(quick.get_by_test_id('quick-result-value')).to_contain_text('41,4')
        assert_unoccluded(page,'[data-testid=quick-result-value]')
        expect(quick).to_contain_text('не утверждённая норма')
        quick.get_by_label('Быстрый результат метода',exact=True).select_option('Q-SKF-RING')
        expect(quick.get_by_test_id('quick-result-value')).to_contain_text('16,56')
        page.screenshot(path=str(output/f'handoff-result-{w}.png'))
        quick.get_by_label('Быстрый результат метода',exact=True).select_option('Q-SKF-SIDE')
    page.set_viewport_size(old_view)
    page.get_by_test_id('calc-actionbar').scroll_into_view_if_needed()
    page.screenshot(path=str(output/'19-ux-compact-calculation.png'),full_page=False)
    page.screenshot(path=str(output/'01-calculator.png'),full_page=False)
    # UX-5: separate comparison page must use exactly the report's groups,
    # including no grouping of SKF side and ring just because both are grams.
    with page.expect_download() as compared_dl:
        page.get_by_role('button',name='Экспорт JSON',exact=True).click()
    compared_path=output/'comparison-base.json';compared_dl.value.save_as(str(compared_path))
    compared=json.loads(compared_path.read_text(encoding='utf-8'))
    page.get_by_role('button',name='Сравнить методы',exact=True).click()
    work=page.get_by_test_id('comparison-workspace')
    expect(work.get_by_test_id('comparison-empty')).to_be_visible()
    expect(work.get_by_test_id('comparison-result-row')).to_have_count(0)
    work.get_by_role('button',name='К расчёту и паспорту',exact=True).click()
    before_selected=page.get_by_test_id('selected-methods').locator('[data-method-row]').evaluate_all('(els)=>els.map(x=>x.dataset.methodRow)')
    for mid in ['Q-SKF-SIDE','Q-SKF-RING']:
        detail=focus_method(page,mid)
        detail.get_by_role('checkbox',name='Добавить в сравнение '+mid,exact=True).check()
    assert page.get_by_test_id('selected-methods').locator('[data-method-row]').evaluate_all('(els)=>els.map(x=>x.dataset.methodRow)')==before_selected
    page.get_by_role('button',name='Сравнить методы',exact=True).click()
    expect(work.get_by_test_id('comparison-result-row')).to_have_count(2)
    expect(work.locator('[data-method-id="Q-SKF-RING"][data-state="current"]')).to_have_count(1)
    for mid,phrase,coefficient in [('Q-SKF-SIDE','боковой подачи','0,005'),('Q-SKF-RING','подачи через кольцо','0,002')]:
        row=work.locator('[data-testid=comparison-result-row][data-method-id="'+mid+'"]')
        explanation=row.get_by_test_id('comparison-explanation')
        expect(explanation).to_contain_text(phrase)
        expect(explanation).to_contain_text(coefficient)
        expect(row.get_by_test_id('comparison-state-label')).to_have_text('Актуальный ответ ядра')
        expect(row.locator('[data-column=status]')).to_contain_text('Условно')
    page.screenshot(path=str(output/'p2-final-comparison-reasons.png'))
    # The checked row is removed from the selected-only table on click.
    # Playwright uncheck() requires a still-mounted input after the click.
    remove=work.get_by_role('checkbox',name='Добавить в сравнение Q-SKF-RING',exact=True)
    expect(remove).to_be_checked()
    remove.click()
    expect(work.locator('[data-method-id="Q-SKF-RING"][data-testid="comparison-result-row"]')).to_have_count(0)
    expect(work.get_by_test_id('comparison-selected-count')).to_have_text('Отмечено: 1')
    expect(work.get_by_test_id('comparison-result-row')).to_have_count(1)
    work.get_by_role('button',name='К расчёту и паспорту',exact=True).click()
    for item in compared['results']:
        page.locator('#results [data-method="'+item['method_id']+'"]').get_by_role('checkbox',name='Добавить в сравнение '+item['method_id'],exact=True).check()
    page.get_by_role('button',name='Сравнить методы',exact=True).click()
    expect(work.get_by_test_id('comparison-sha')).to_have_text(compared['sha256'])
    expect(work.get_by_test_id('comparison-result-row')).to_have_count(len(compared['results']))
    groups=work.get_by_test_id('compatible-group')
    expect(groups).to_have_count(len(compared['comparisons']))
    for i,g in enumerate(compared['comparisons']):
        row=groups.nth(i)
        assert [row.get_attribute('data-'+k) for k in ('kind','basis','unit')]==[g[k] for k in ('kind','basis','unit')]
        assert [rr.get_attribute('data-method-id') for rr in row.get_by_test_id('compatible-row').all()]==g['methods']
    assert not any({'Q-SKF-SIDE','Q-SKF-RING'}.issubset(set(g['methods'])) for g in compared['comparisons'])
    page.screenshot(path=str(output/'22-ux-comparison.png'))
    work.get_by_role('button',name='К 3D текущего узла',exact=True).click()
    node_stand=page.get_by_test_id('node-stand')
    expect(node_stand.get_by_test_id('node-stand-sha')).to_have_text(compared['sha256'])
    node_stand.get_by_label('Метод на 3D-стенде',exact=True).select_option('Q-SKF-RING')
    expect(node_stand.get_by_test_id('node-stand-result')).to_contain_text('16,56')
    expect(node_stand.get_by_test_id('method-illustration')).to_have_attribute('data-route','ring')
    expect(node_stand.locator('canvas')).to_have_count(1)
    page.screenshot(path=str(output/'23-ux-node-stand.png'))
    node_stand.get_by_role('button',name='К расчёту',exact=True).click()
    expect(page.locator('[data-method="Q-SKF-SIDE"] h3')).to_contain_text('41,4')
    page.get_by_role('button',name='Зафиксировать сценарий A',exact=True).click()
    page.get_by_role('button',name='Сохранить паспорт',exact=True).click()
    expect(page.get_by_role('status')).to_contain_text('Паспорт сохранён')
    # Final P2 user acceptance: an actual scalar input, not an unrelated field.
    # Both original rows must lose current values and 3D access. Recalculate
    # only after explicit confirmation; reopen the original saved report.
    page.get_by_role('button',name='Редактировать узел',exact=True).click()
    manual=page.locator('.manual-bearing details')
    if not manual.evaluate('(el)=>el.open'):manual.locator('summary').click()
    width=page.get_by_label('B, мм',exact=True)
    expect(width).to_have_value('46')
    width.fill('50')
    work_tab(page,'compare')
    for mid in ['Q-SKF-SIDE','Q-SKF-RING']:
        row=work.locator('[data-testid=comparison-result-row][data-method-id="'+mid+'"]')
        expect(row).to_have_attribute('data-state','stale')
        expect(row.get_by_role('checkbox')).to_be_checked()
        expect(row.get_by_test_id('comparison-value')).to_have_text('—')
        expect(row.get_by_test_id('comparison-reason')).to_contain_text('ширина B')
        expect(row.get_by_test_id('comparison-reason')).to_contain_text('входит в число')
        expect(row.get_by_role('button',name='3D результата '+mid,exact=True)).to_have_count(0)
        expect(row.get_by_test_id('comparison-explanation')).to_have_count(0)
    expect(work.get_by_test_id('compatible-row')).to_have_count(0)
    page.screenshot(path=str(output/'p2-final-width-stale.png'))
    work_tab(page,'calc')
    expect(page.locator('#results')).to_have_count(0)
    for mid in ['Q-SKF-SIDE','Q-SKF-RING']:
        approval=confirmation(page,mid)
        expect(approval).not_to_be_checked()
        approval.check()
    page.get_by_role('button',name='Рассчитать выбранные методы').click()
    expect(page.locator('[data-method="Q-SKF-SIDE"] h3')).to_contain_text('45')
    expect(page.locator('[data-method="Q-SKF-RING"] h3')).to_contain_text('18')
    with page.expect_download() as changed_dl:
        page.get_by_role('button',name='Экспорт JSON',exact=True).click()
    changed_path=output/'p2-final-width-recalculated.json'
    changed_dl.value.save_as(str(changed_path))
    changed=json.loads(changed_path.read_text(encoding='utf-8'))
    assert changed['input']['bearing']['width_mm']==50
    assert changed['sha256']!=compared['sha256']
    values={r['method_id']:r['value'] for r in changed['results']}
    assert values['Q-SKF-SIDE']==45 and values['Q-SKF-RING']==18,values
    page.screenshot(path=str(output/'p2-final-width-recalculated.png'))
    page.get_by_role('button',name='Архив расчётов',exact=True).click()
    page.get_by_role('button',name='Открыть паспорт').first.click()
    expect(page.locator('[data-method="Q-SKF-SIDE"] h3')).to_contain_text('41,4')
    expect(page.get_by_test_id('snapshot-view')).to_be_visible()
    expect(side).to_have_attribute('data-confirmed','false');expect(ring).to_have_attribute('data-confirmed','false')
    expect(page.get_by_role('button',name='Рассчитать выбранные методы')).to_be_disabled()
    # Export and verified import, including raw JSON tamper test.
    with page.expect_download() as dl:page.get_by_role('button',name='Экспорт JSON',exact=True).click()
    path=output/'report.json';dl.value.save_as(str(path));payload=json.loads(path.read_text(encoding='utf-8'));assert payload['approved'] is False
    assert payload==compared,'Original saved passport changed after working width edit and recalculation'
    page.screenshot(path=str(output/'p2-final-original-reopened.png'))
    page.get_by_role('button',name='Архив расчётов',exact=True).click()
    expect(page.get_by_role('status')).to_contain_text('Архив расчётов загружен')
    # set_input_files bypasses the enabled actionability check. Wait for the archive load.
    expect(page.locator('fieldset.workspace')).to_be_enabled(timeout=30000)
    expect(page.locator('input[type=file]').first).to_be_enabled()
    page.locator('input[type=file]').first.set_input_files(str(path))
    expect(page.get_by_role('status')).to_contain_text('Паспорт проверен')
    payload['results'][0]['value']=999;bad=output/'tampered.json';bad.write_text(json.dumps(payload,ensure_ascii=False),encoding='utf-8')
    page.get_by_role('button',name='Архив расчётов',exact=True).click()
    expect(page.get_by_role('status')).to_contain_text('Архив расчётов загружен')
    # set_input_files bypasses the enabled actionability check. Wait for the archive load.
    expect(page.locator('fieldset.workspace')).to_be_enabled(timeout=30000)
    expect(page.locator('input[type=file]').first).to_be_enabled()
    page.locator('input[type=file]').first.set_input_files(str(bad))
    expect(page.get_by_role('status')).to_contain_text('Ошибка')
    # The rejected import leaves the archive open. Do not start a competing archive reload.
    expect(page.locator('fieldset.workspace')).to_be_enabled(timeout=30000)
    legacy_input=page.get_by_label('Импорт паспорта JSON',exact=True)
    expect(legacy_input).to_be_enabled()
    legacy_input.set_input_files(str(ROOT/'tests/fixtures/p2_dev1_ci_report.json'))
    expect(page.get_by_role('status')).to_contain_text('Паспорт проверен')
    expect(page.locator('[data-method="Q-SKF-SIDE"] h3')).to_contain_text('41,4')
    # dev2 exact replay after the handbook expansion.
    page.get_by_role('button',name='Архив расчётов',exact=True).click()
    expect(page.get_by_role('status')).to_contain_text('Архив расчётов загружен')
    expect(page.locator('fieldset.workspace')).to_be_enabled(timeout=30000)
    legacy_input=page.get_by_label('Импорт паспорта JSON',exact=True)
    legacy_input.set_input_files(str(ROOT/'tests/fixtures/p2_dev2_reference.json'))
    expect(page.get_by_role('status')).to_contain_text('Паспорт проверен')
    # Historical passports are read-only; explicitly copy before editing.
    expect(page.get_by_role('button',name='Снять выбор',exact=True)).to_be_disabled()
    page.get_by_role('button',name='Копировать в черновик',exact=True).click()
    # New handbook card: grams and cm3 remain separate; no implicit density.
    page.get_by_role('button',name='Снять выбор',exact=True).click()
    page.get_by_label('Поиск метода',exact=True).fill('Q-KLUBER')
    newmethod=page.locator('.method').filter(has=page.get_by_text('Klüber/GfT: объём по категории интервала',exact=True))
    newmethod.locator('.methodlabel input').click();expect(newmethod.locator('.methodlabel input')).to_be_checked()
    newmethod=focus_method(page,'Q-KLUBER')
    newmethod.get_by_label('Категория интервала',exact=True).select_option('month')
    newmethod.get_by_label('Интервал обоснован',exact=True).select_option('yes')
    newmethod.get_by_label('Источник: редакция, страница, строка/график и условия',exact=True).fill('QA §14 Klüber B013002002 p.13, synthetic exercise')
    newmethod.get_by_label('Условия и источник применимы к этому сценарию').check()
    page.get_by_role('button',name='Рассчитать выбранные методы').click()
    expect(page.locator('[data-method="Q-KLUBER"] h3')).to_contain_text('24,84')
    page.screenshot(path=str(output/'06-handbook-volume.png'))
    page.get_by_role('button',name='Каталоги',exact=True).click();grease=page.locator('.panel').filter(has_text='Смазочные материалы')
    grease.get_by_label('Марка',exact=True).fill('QA NLGI 2');grease.get_by_label('NLGI',exact=True).select_option('2');grease.get_by_label('Пенетрация 60 ходов, 0,1 мм',exact=True).fill('280');grease.get_by_label('Паспорт / TDS / источник',exact=True).fill('QA synthetic user revision');grease.get_by_role('button',name='Сохранить ревизию').click()
    expect(page.get_by_role('status')).to_contain_text('Ревизия материала сохранена')
    expect(grease.get_by_role('button',name='QA NLGI 2',exact=True)).to_be_visible()
    grease.get_by_role('button',name='SKF LGHP 2 — web 2026-12-01',exact=True).click()
    expect(grease.get_by_label('NLGI',exact=True)).to_have_value('2-3')
    expect(grease.get_by_label('Паспортная пенетрация от, 0,1 мм',exact=True)).to_have_value('245')
    expect(grease.get_by_label('Пенетрация 60 ходов, 0,1 мм',exact=True)).to_have_value('')
    expect(grease.get_by_label('Плотность, г/см³',exact=True)).to_have_value('')
    # Export user catalogue and import identical package; then import a new revision.
    with page.expect_download() as dl:page.get_by_role('button',name='Экспорт каталога JSON',exact=True).click()
    catpath=output/'catalog.json';dl.value.save_as(str(catpath));cat=json.loads(catpath.read_text(encoding='utf-8'));assert len(cat['items'])>=1
    catfile=page.get_by_label('Импорт каталога JSON',exact=True)
    expect(catfile).to_be_enabled();catfile.set_input_files(str(catpath))
    expect(page.get_by_role('status')).to_contain_text('добавлено 0')
    assert any(i['kind']=='bearing' and i['data']['designation']=='QA-QUICK-6205' for i in cat['items'])
    assert any(i['kind']=='assembly' and i['data']['designation']=='QA-QUICK-HOUSING' and i['data']['bearing_ref']['designation']=='QA-QUICK-6205' for i in cat['items'])
    assert any(i['kind']=='grease' and i['data']['name']=='QA quick material' and i['data']['density']==.92 for i in cat['items'])
    new=dict(next(i['data'] for i in cat['items'] if i['kind']=='grease' and i['data']['name']=='QA NLGI 2'));new['name']='QA imported revision';new['reference']='QA catalogue export/import'
    cat['items']=[dict(kind='grease',data=new)];catpath=output/'catalog-import.json';catpath.write_text(json.dumps(cat,ensure_ascii=False),encoding='utf-8')
    expect(catfile).to_be_enabled();catfile.set_input_files(str(catpath));expect(page.get_by_role('status')).to_contain_text('добавлено 1')
    expect(grease.get_by_role('button',name='QA imported revision',exact=True)).to_be_visible()
    page.screenshot(path=str(output/'05-catalog.png'))
    # Read-only exact OEM product evidence must not authorize a real assembly.
    search_oem=page.get_by_label('Поиск точного исполнения OEM',exact=True)
    search_oem.fill('snl532')
    expect(page.get_by_test_id('oem-SNL 532').locator('summary')).to_contain_text('1300 / 2000')
    expect(page.get_by_test_id('oem-SNL 512-610 VU')).to_have_count(0)
    search_oem.fill('no-such-oem')
    expect(page.get_by_test_id('oem-housing-references')).to_contain_text('Точное исполнение не найдено')
    search_oem.fill('511–609')
    expect(page.get_by_test_id('oem-SNL 511-609').locator('summary')).to_contain_text('55 / 90')
    search_oem.fill('')
    oem=page.get_by_test_id('oem-SNL 512-610 VU')
    expect(oem.locator('summary')).to_contain_text('80 / 135')
    oem.locator('summary').click()
    expect(oem).to_contain_text('90 / 150')
    expect(oem).to_contain_text('Состояние неизвестно')
    page.screenshot(path=str(output/'16-oem-reference.png'))
    oem.get_by_role('button',name='Создать черновик узла SNL 512-610 VU',exact=True).click()
    form=page.locator('.assembly-form')
    expect(form.get_by_label('Корпус / точное исполнение',exact=True)).to_have_value('SNL 512-610 VU')
    expect(form.get_by_label('Происхождение данных узла',exact=True)).to_have_value('unknown')
    expect(form.get_by_label('Полость корпуса слева, см³',exact=True)).to_have_value('')
    expect(form.get_by_label('Состояние: Отвод старой смазки',exact=True)).to_have_value('unknown')
    expect(form).to_contain_text('Связь: не подтверждена')
    form.get_by_label('Конструкция узла',exact=True).select_option('bare')
    # P2-B: one actual assembly, explicit side/ring paths, independent capacities.
    form.get_by_label('Конструкция узла',exact=True).select_option('split')
    form.get_by_label('Корпус / точное исполнение',exact=True).fill('QA split 22220')
    form.get_by_label('Происхождение данных узла',exact=True).select_option('assumed')
    form.get_by_label('Источник узла / допущение',exact=True).fill('Synthetic illustration test; not OEM')
    form.get_by_role('button',name='Подтвердить связь с текущим подшипником').click()
    form.get_by_label('Уплотнения корпуса',exact=True).select_option('labyrinth')
    form.get_by_label('Предпочтительный маршрут к подшипнику',exact=True).select_option('side_left')
    form.get_by_label('Свободный объём подшипника, см³',exact=True).fill('200')
    form.get_by_label('Полость корпуса слева, см³',exact=True).fill('40')
    form.get_by_label('Полость корпуса справа, см³',exact=True).fill('60')
    for route in ['Боковой вход · левый','Через кольцо','Отвод старой смазки']:
        form.get_by_label('Источник: '+route,exact=True).fill('Synthetic fixture: internal route confirmed')
        form.get_by_label('Состояние: '+route,exact=True).select_option('installed')
    expect(form.get_by_test_id('assembly-binding')).to_have_attribute('data-state','matching')
    # Exact association mismatch preserves the previous data, but cannot apply it.
    page.get_by_label('B, мм',exact=True).fill('47')
    expect(form.get_by_test_id('assembly-binding')).to_have_attribute('data-state','mismatch')
    expect(form.get_by_label('Свободный объём подшипника, см³',exact=True)).to_have_value('200')
    expect(form.get_by_role('button',name='Подставить известные объёмы в выбранные методы')).to_be_disabled()
    expect(form.get_by_role('button',name='Сохранить ревизию узла')).to_be_disabled()
    page.get_by_label('B, мм',exact=True).fill('46')
    expect(form.get_by_test_id('assembly-binding')).to_have_attribute('data-state','matching')
    page.get_by_role('button',name='К расчёту',exact=True).click()
    page.get_by_role('button',name='Снять выбор',exact=True).click()
    page.get_by_label('Поиск метода',exact=True).fill('Q-HOUSING-')
    for mid in ['Q-HOUSING-SIDE','Q-HOUSING-RING']:
        card=page.locator('.method').filter(has_text=mid)
        card.locator('.methodlabel input').click();expect(card.locator('.methodlabel input')).to_be_checked()
    page.get_by_role('button',name='Редактировать узел',exact=True).click()
    form.get_by_role('button',name='Подставить известные объёмы в выбранные методы').click()
    page.get_by_role('button',name='К расчёту',exact=True).click()
    for mid in ['Q-HOUSING-SIDE','Q-HOUSING-RING']:
        confirmation(page,mid).check()
    page.get_by_role('button',name='Рассчитать выбранные методы').click()
    expect(page.locator('[data-method="Q-HOUSING-SIDE"] h3')).to_contain_text('216')
    expect(page.locator('[data-method="Q-HOUSING-RING"] h3')).to_contain_text('198')
    illustration=page.get_by_test_id('method-illustration')
    page.get_by_label('Методика для 3D-иллюстрации',exact=True).select_option('Q-HOUSING-SIDE')
    expect(illustration).to_have_attribute('data-template','split')
    expect(illustration).to_have_attribute('data-route','side_left')
    canvas=illustration.locator('canvas');expect(canvas).to_be_visible();page.wait_for_timeout(500)
    before=assert_visual_fit(page,illustration,canvas,output,'07-housing-side.png')
    page.get_by_label('Методика для 3D-иллюстрации',exact=True).select_option('Q-HOUSING-RING')
    expect(illustration).to_have_attribute('data-route','ring');page.wait_for_timeout(500)
    after=assert_visual_fit(page,illustration,canvas,output,'08-housing-ring.png');assert after!=before,'Different routes must alter render'
    expect(illustration.get_by_test_id('scene')).to_have_attribute('data-auto-fit','true')
    # Responsive render check (browser viewport/emulation, not Radeon hardware).
    original_view=page.viewport_size or page.evaluate("({width:innerWidth,height:innerHeight})")
    page.set_viewport_size({"width":780,"height":920})
    expect(illustration.get_by_test_id('scene')).to_have_attribute('data-auto-fit','true')
    assert_visual_fit(page,illustration,canvas,output,'09-housing-ring-narrow.png',True)
    page.screenshot(path=str(output/'09a-full-window-narrow.png'))
    page.get_by_label('Методика для 3D-иллюстрации',exact=True).select_option('Q-HOUSING-SIDE')
    expect(illustration).to_have_attribute('data-route','side_left')
    expect(illustration.get_by_test_id('scene')).to_have_attribute('data-auto-fit','true')
    assert_visual_fit(page,illustration,canvas,output,'10-housing-side-narrow.png',True)
    page.screenshot(path=str(output/'10a-full-window-narrow.png'))
    page.set_viewport_size(original_view)
    # Compare genuinely different assemblies, not just two methods/port states.
    page.get_by_role('button',name='Зафиксировать сценарий B',exact=True).click()
    work_secondary(page,'scenarios')
    page.get_by_label('Метод сценария A',exact=True).select_option('Q-SKF-SIDE')
    page.get_by_label('Метод сценария B',exact=True).select_option('Q-HOUSING-RING')
    expect(page.get_by_test_id('scenario-result-A')).to_contain_text('41,4')
    expect(page.get_by_test_id('scenario-result-B')).to_contain_text('198')
    expect(page.locator('.scenario-pair [data-template="bare"] canvas')).to_have_count(1)
    expect(page.locator('.scenario-pair [data-template="split"] canvas')).to_have_count(1)
    expect(page.get_by_test_id('scenario-relation')).to_have_attribute('data-relation','different_basis')
    scenes=page.locator('.scenario-pair').get_by_test_id('method-illustration')
    expect(scenes).to_have_count(2)
    for scene in scenes.all():expect(scene).to_have_attribute('data-linked','true')
    page.get_by_role('button',name='Убрать общий разрез',exact=True).click()
    for scene in scenes.all():expect(scene).to_have_attribute('data-cut','false')
    page.get_by_role('button',name='Включить общий разрез',exact=True).click()
    for scene in scenes.all():expect(scene).to_have_attribute('data-cut','true')
    # Wheel interaction comes from the real Three.js canvas. Both view props
    # must change, without modifying either saved report.
    old_zoom=scenes.first.get_attribute('data-camera-zoom')
    scenes.first.locator('canvas').hover();page.mouse.wheel(0,150)
    expect(scenes.first).not_to_have_attribute('data-camera-zoom',old_zoom)
    expect(scenes.last).to_have_attribute('data-camera-zoom',scenes.first.get_attribute('data-camera-zoom'))
    page.get_by_role('button',name='Сброс общего ракурса',exact=True).click()
    for scene in scenes.all():expect(scene).to_have_attribute('data-camera-zoom','4.7')
    page.get_by_label('Связать ракурсы A/B',exact=True).uncheck()
    for scene in scenes.all():expect(scene).to_have_attribute('data-linked','false')
    page.get_by_label('Связать ракурсы A/B',exact=True).check()
    page.screenshot(path=str(output/'11a-bare-vs-split.png'))
    work_tab(page,'calc')
    page.get_by_role('button',name='Зафиксировать сценарий A',exact=True).click()
    # A plugged route must block the calculation even with a visible illustration.
    for mid in ['Q-HOUSING-SIDE','Q-HOUSING-RING']:
        page.locator('#results [data-method="'+mid+'"]').get_by_role('checkbox',name='Добавить в сравнение '+mid,exact=True).check()
    work_tab(page,'compare')
    cmp=page.get_by_test_id('comparison-workspace')
    for mid in ['Q-HOUSING-SIDE','Q-HOUSING-RING']:
        expect(cmp.locator('[data-method-id="'+mid+'"][data-state="current"]')).to_have_count(1)
    # A per-row result stand must not expose another row from that report.
    cmp.get_by_role('button',name='3D результата Q-HOUSING-SIDE',exact=True).click()
    restricted=page.get_by_test_id('node-stand')
    expect(restricted.get_by_test_id('node-stand-restricted')).to_contain_text('Q-HOUSING-SIDE')
    expect(restricted.get_by_label('Метод на 3D-стенде',exact=True)).to_have_count(0)
    expect(restricted.get_by_test_id('node-stand-result')).to_contain_text('Q-HOUSING-SIDE')
    expect(restricted.get_by_test_id('node-stand-result')).not_to_contain_text('Q-HOUSING-RING')
    page.screenshot(path=str(output/'h5c-restricted-stand.png'))
    restricted.get_by_role('button',name='К сравнению',exact=True).click()
    expect(cmp.get_by_test_id('comparison-result-row')).to_have_count(2)
    work_tab(page,'calc')
    page.get_by_role('button',name='Редактировать узел',exact=True).click()
    form.get_by_label('Состояние: Через кольцо',exact=True).select_option('plugged')
    work_tab(page,'compare')
    for mid in ['Q-HOUSING-SIDE','Q-HOUSING-RING']:
        row=cmp.locator('[data-method-id="'+mid+'"][data-state="stale"]')
        expect(row.get_by_role('checkbox')).to_be_checked()
        expect(row.get_by_test_id('comparison-value')).to_have_text('—')
        expect(row.get_by_test_id('comparison-reason')).to_contain_text('подача через кольцо: состояние')
        expect(row.get_by_role('button',name='3D результата '+mid,exact=True)).to_have_count(0)
    expect(cmp.get_by_test_id('compatible-row')).to_have_count(0)
    page.screenshot(path=str(output/'h4-stale-route.png'))
    work_tab(page,'calc')
    expect(page.locator('#results')).to_have_count(0)
    for mid in ['Q-HOUSING-SIDE','Q-HOUSING-RING']:
        control=confirmation(page,mid)
        expect(control).not_to_be_checked()
        control.check()
    page.get_by_role('button',name='Рассчитать выбранные методы').click()
    expect(page.locator('[data-method="Q-HOUSING-RING"]')).to_contain_text('Вне области')
    expect(page.locator('[data-method="Q-HOUSING-SIDE"] h3')).to_contain_text('216')
    work_tab(page,'compare')
    for mid in ['Q-HOUSING-SIDE','Q-HOUSING-RING']:
        row=cmp.locator('[data-method-id="'+mid+'"][data-state="current"]')
        expect(row.get_by_role('checkbox')).to_be_checked()
    expect(cmp.locator('[data-method-id="Q-HOUSING-RING"]').get_by_test_id('comparison-value')).to_have_text('—')
    expect(cmp.locator('[data-method-id="Q-HOUSING-SIDE"]').get_by_test_id('comparison-value')).to_contain_text('216')
    work_tab(page,'calc')
    page.get_by_role('button',name='Зафиксировать сценарий B',exact=True).click()
    work_secondary(page,'scenarios')
    page.get_by_label('Метод сценария A',exact=True).select_option('Q-HOUSING-RING')
    page.get_by_label('Метод сценария B',exact=True).select_option('Q-HOUSING-RING')
    # The canonical engine status is independent of localized UI labels.
    scenario_a=page.get_by_test_id('scenario-result-A')
    scenario_b=page.get_by_test_id('scenario-result-B')
    expect(scenario_a).to_have_attribute('data-status','conditional')
    expect(scenario_a.get_by_test_id('scenario-result-status')).to_have_text('Условно')
    expect(scenario_a.locator('h3')).to_contain_text('198')
    expect(scenario_b).to_have_attribute('data-status','out_of_domain')
    expect(scenario_b.get_by_test_id('scenario-result-status')).to_have_text('Вне области')
    expect(scenario_b.locator('h3')).to_have_text('—')
    expect(scenario_b).to_contain_text('Точка ring не является действующим входом/выходом')
    expect(page.get_by_test_id('scenario-relation')).to_have_attribute('data-relation','not_numeric')
    page.get_by_text('Точные различия и совпадения исходных данных',exact=True).click()
    expect(page.locator('[data-testid="scenario-input-difference"][data-key="assembly"]')).to_have_attribute('data-equal','false')
    page.get_by_text('Точные различия и совпадения исходных данных',exact=True).click()
    page.screenshot(path=str(output/'11-independent-scenarios.png'))
    with page.expect_download() as pair_dl:page.get_by_role('button',name='Экспорт пары A/B JSON',exact=True).click()
    pair_path=output/'scenario-pair.json';pair_dl.value.save_as(str(pair_path))
    pair=json.loads(pair_path.read_text(encoding='utf-8'))
    assert pair['A']['sha256']!=pair['B']['sha256']
    ra=next(r for r in pair['A']['results'] if r['method_id']=='Q-HOUSING-RING')
    rb=next(r for r in pair['B']['results'] if r['method_id']=='Q-HOUSING-RING')
    assert ra['status']=='conditional' and abs(ra['value']-198)<1e-8,ra
    assert rb['status']=='out_of_domain' and rb['value'] is None,rb
    page.get_by_role('button',name='Очистить A',exact=True).click()
    page.get_by_label('Импорт пары A/B JSON',exact=True).set_input_files(str(pair_path))
    expect(page.get_by_role('status')).to_contain_text('Оба паспорта A/B проверены')
    page.get_by_label('Метод сценария A',exact=True).select_option('Q-HOUSING-RING')
    expect(page.get_by_test_id('scenario-result-A')).to_contain_text('198')
    # Copy A then B explicitly. The active draft changes but the two original
    # snapshots, saved results, and JSON export must remain byte-equivalent.
    confirm_replace=page.get_by_text('Подтверждаю замену открытого черновика или результата при открытии/копировании A/B',exact=False)
    expect(page.get_by_role('button',name='Копировать A в черновик',exact=True)).to_be_disabled()
    confirm_replace.click()
    page.get_by_role('button',name='Копировать A в черновик',exact=True).click()
    expect(page.locator('#results')).to_have_count(0)
    for mid in ['Q-HOUSING-SIDE','Q-HOUSING-RING']:
        expect(row_approval(page,mid)).to_have_attribute('data-confirmed','false')
    work_tab(page,'node')
    expect(form.get_by_label('Состояние: Через кольцо',exact=True)).to_have_value('installed')
    work_tab(page,'grease')
    expect(page.get_by_label('Материал применим к модели',exact=True)).to_have_value('?')
    work_secondary(page,'scenarios')
    expect(page.get_by_role('button',name='Копировать B в черновик',exact=True)).to_be_disabled()
    confirm_replace.click()
    page.get_by_role('button',name='Копировать B в черновик',exact=True).click()
    expect(page.locator('#results')).to_have_count(0)
    work_tab(page,'node')
    expect(form.get_by_label('Состояние: Через кольцо',exact=True)).to_have_value('plugged')
    work_secondary(page,'scenarios')
    with page.expect_download() as unchanged_dl:
        page.get_by_role('button',name='Экспорт пары A/B JSON',exact=True).click()
    unchanged=output/'scenario-pair-after-copy.json';unchanged_dl.value.save_as(str(unchanged))
    assert json.loads(unchanged.read_text(encoding='utf-8'))==pair
    work_tab(page,'node')
    form.get_by_role('button',name='Сохранить ревизию узла').click()
    expect(page.get_by_role('status')).to_contain_text('Ревизия узла сохранена')
    page.get_by_role('button',name='Каталоги',exact=True).click()
    expect(page.get_by_role('button',name='QA split 22220 · 22220',exact=True)).to_be_visible()
    work_tab(page,'node')
    page.get_by_label('B, мм',exact=True).fill('47')
    form.get_by_role('button',name='Связать заново и очистить старые объёмы и маршруты').click()
    expect(form.get_by_test_id('assembly-binding')).to_have_attribute('data-state','matching')
    expect(form.get_by_label('Свободный объём подшипника, см³',exact=True)).to_have_value('')
    expect(form.get_by_label('Полость корпуса слева, см³',exact=True)).to_have_value('')
    expect(form.get_by_label('Состояние: Через кольцо',exact=True)).to_have_value('unknown')
    expect(form.get_by_label('Происхождение данных узла',exact=True)).to_have_value('unknown')
    page.get_by_label('B, мм',exact=True).fill('46')
    form.get_by_label('Выбор сохранённого узла',exact=True).select_option(label='QA split 22220 · ревизия 1')
    expect(form.get_by_label('Свободный объём подшипника, см³',exact=True)).to_have_value('200')
    expect(form.get_by_test_id('assembly-binding')).to_have_attribute('data-state','matching')
    page.get_by_label('Конструкция узла',exact=True).select_option('bare')
    page.get_by_role('button',name='К расчёту',exact=True).click()
    page.get_by_role('button',name='Снять выбор',exact=True).click()
    page.get_by_label('Поиск метода',exact=True).fill('T-NKE-LIFE')
    nke=page.locator('.method').filter(has_text='T-NKE-LIFE')
    nke.locator('.methodlabel input').click();expect(nke.locator('.methodlabel input')).to_be_checked()
    nke=focus_method(page,'T-NKE-LIFE')
    nke.get_by_label('Серия по таблице NKE 9.5',exact=True).select_option('spherical:223')
    nke.get_by_label('Условия и источник применимы к этому сценарию').check()
    expect(nke.get_by_test_id('focused-preflight')).to_have_attribute('data-state','incompatible')
    expect(nke.get_by_test_id('nke-row-conflict')).to_be_visible()
    expect(nke.locator('[data-row="spherical:223"]')).to_have_attribute('data-selected','true')
    page.get_by_role('button',name='Рассчитать выбранные методы').click()
    expect(page.locator('[data-method="T-NKE-LIFE"]')).to_contain_text('не соответствует обозначению')
    nke.get_by_label('Серия по таблице NKE 9.5',exact=True).select_option('spherical:222')
    nke.get_by_label('Условия и источник применимы к этому сценарию').check()
    page.get_by_role('button',name='Рассчитать выбранные методы').click()
    expect(nke.get_by_test_id('focused-preflight')).to_have_attribute('data-state','known')
    assert page.locator('[data-method="T-NKE-LIFE"] h3').inner_text().replace('\u00a0','').replace('\u202f','').replace(' ','').startswith('3300')
    row=nke.locator('[data-row="spherical:222"]')
    expect(row).to_have_attribute('data-selected','true')
    expect(row.locator('td').nth(1)).to_have_text('20')
    expect(row.locator('td').nth(2)).to_have_text('7')
    nke.get_by_test_id('formula-explanation').locator('summary').click()
    expect(nke.get_by_test_id('formula-substitution')).to_contain_text('20')
    expect(nke.get_by_test_id('actual-method-trace')).to_be_visible()
    page.screenshot(path=str(output/'h3-nke-table.png'))
    page.get_by_label('Начало диапазона',exact=True).fill('250')
    page.get_by_label('Конец диапазона',exact=True).fill('1000')
    page.get_by_label('Количество точек',exact=True).fill('4')
    page.get_by_text('Подтверждаю фиксированные прочие условия',exact=False).click()
    page.get_by_role('button',name='Построить график чувствительности',exact=True).click()
    expect(page.get_by_test_id('sweep-result')).to_be_visible(timeout=30000)
    expect(page.get_by_test_id('sweep-result').locator('tbody tr')).to_have_count(4)
    page.get_by_test_id('sweep-result').screenshot(path=str(output/'12-sensitivity.png'))
    with page.expect_download() as study_dl:page.get_by_role('button',name='Экспорт исследования JSON',exact=True).click()
    study_path=output/'sensitivity.json';study_dl.value.save_as(str(study_path))
    # Exact transport check: a one-ULP drift in the native Rust bridge used
    # to invalidate this file although the UI rounded it to the same number.
    from tribolab.multicalc import verify_report
    from tribolab.workspace import StudyImport,import_study
    from tribolab.protocol import parse
    with page.expect_download() as base_dl:page.get_by_role('button',name='Экспорт JSON',exact=True).click()
    base_path=output/'sensitivity-base.json';base_dl.value.save_as(str(base_path))
    base=verify_report(parse(base_path.read_bytes()))
    raw_study=study_path.read_text(encoding='utf-8')
    restored=import_study(StudyImport(report=base,raw=raw_study))
    assert restored['points'][2]['report']['results'][0]['value']==1966.6666666666665
    assert all(verify_report(pt['report'])==pt['report'] for pt in restored['points'])
    print('Exact exported sensitivity verified by independent Python process',flush=True)
    page.get_by_label('Начало диапазона',exact=True).fill('300')
    expect(page.get_by_test_id('sweep-result')).to_have_count(0)
    page.get_by_label('Импорт исследования JSON',exact=True).set_input_files(str(study_path))
    expect(page.get_by_test_id('sweep-result').locator('tbody tr')).to_have_count(4)
    expect(page.get_by_label('Начало диапазона',exact=True)).to_have_value('250')
    study=json.loads(study_path.read_text(encoding='utf-8'));study['points'][0]['x']=999
    bad_study=output/'sensitivity-tampered.json';bad_study.write_text(json.dumps(study),encoding='utf-8')
    page.get_by_label('Импорт исследования JSON',exact=True).set_input_files(str(bad_study))
    expect(page.locator('.study-panel [role="alert"]')).to_be_visible()
    expect(page.get_by_test_id('sweep-result').locator('tbody tr')).to_have_count(4)
    with page.expect_download() as xlsx_dl:page.get_by_role('button',name='Паспорт XLSX',exact=True).click()
    xlsx_path=output/'passport.xlsx';xlsx_dl.value.save_as(str(xlsx_path))
    from zipfile import ZipFile
    from xml.etree import ElementTree as ET
    with ZipFile(xlsx_path) as z:
        assert z.testzip() is None
        assert len(ET.fromstring(z.read('xl/workbook.xml')).findall('.//{http://schemas.openxmlformats.org/spreadsheetml/2006/main}sheet'))==5
    with page.expect_download() as pdf_dl:page.get_by_role('button',name='Паспорт PDF',exact=True).click()
    pdf_path=output/'passport.pdf';pdf_dl.value.save_as(str(pdf_path))
    from pypdf import PdfReader
    reader=PdfReader(pdf_path);pdf_text='\n'.join(p.extract_text() for p in reader.pages)
    assert 'Инженерный паспорт расчёта' in pdf_text and 'T-NKE-LIFE' in pdf_text
    assert base['sha256'] in pdf_text and '3300' in pdf_text and 'НЕ УТВЕРЖДЁННАЯ НОРМА' in pdf_text
    print('Offline PDF exported and parsed independently: '+str(len(reader.pages))+' pages',flush=True)
    # The bundle includes all currently verified snapshots. Navigation must
    # preserve the study; reject tamper before changing any current state.
    page.get_by_role('button',name='Пакет проекта',exact=True).click()
    with page.expect_download() as package_dl:page.get_by_role('button',name='Экспорт пакета проекта JSON',exact=True).click()
    package_path=output/'project.json';package_dl.value.save_as(str(package_path))
    from tribolab.project_bundle import ProjectImport,open_project
    package=open_project(ProjectImport(raw=package_path.read_text(encoding='utf-8')))
    assert package['current']['sha256']==base['sha256'] and package['sweep']['sha256']==restored['sha256']
    assert package['A'] and package['B'] and package['stand']
    bad_package=output/'project-tampered.json';bad_data=json.loads(package_path.read_text(encoding='utf-8'));bad_data['A']['approved']=True;bad_package.write_text(json.dumps(bad_data),encoding='utf-8')
    page.get_by_text('Заменить текущие рабочие снимки импортируемым пакетом',exact=False).click()
    page.get_by_label('Импорт пакета проекта JSON',exact=True).set_input_files(str(bad_package))
    expect(page.get_by_role('status')).to_contain_text('Ошибка:',timeout=30000)
    expect(page.get_by_role('heading',name='Пакет проверенных снимков рабочего места')).to_be_visible()
    expect(page.locator('fieldset.workspace')).to_be_enabled(timeout=30000)
    page.get_by_label('Импорт пакета проекта JSON',exact=True).set_input_files(str(package_path))
    expect(page.get_by_role('status')).to_contain_text('Пакет проекта проверен и открыт',timeout=30000)
    expect(page.get_by_test_id('sweep-result').locator('tbody tr')).to_have_count(4)
    expect(page.get_by_label('Начало диапазона',exact=True)).to_have_value('250')
    # Separate calendar operation, never use a sealed grease life as an
    # approved replenishment interval. All input values explicitly synthetic.
    page.get_by_role('button',name='Копировать в черновик',exact=True).click()
    page.get_by_role('button',name='Снять выбор',exact=True).click()
    page.get_by_label('Поиск метода',exact=True).fill('PLAN-WORK')
    plan=page.locator('.method').filter(has_text='PLAN-WORK');plan.locator('.methodlabel input').click();expect(plan.locator('.methodlabel input')).to_be_checked()
    plan=focus_method(page,'PLAN-WORK')
    for label,value in [('Интервал в моточасах · h','600'),('Средняя наработка в сутки · h','16'),('Годовая наработка · h','5000'),('Доза одной опоры · g','12'),('Число одинаковых опор · 1','2'),('Цикл ППР, календарные сутки · day','14'),('Основание дозы и интервала','Synthetic arithmetic QA only')]:
        plan.get_by_label(label,exact=True).fill(value)
    page.get_by_role('button',name='Рассчитать выбранные методы').click()
    expect(page.locator('[data-method="PLAN-WORK"] h3')).to_contain_text('600')
    page.get_by_label('Дата последнего обслуживания',exact=True).fill('2026-01-01')
    page.get_by_label('Горизонт, календарных дней',exact=True).fill('150')
    page.get_by_text('Подтверждаю допущения календарного сценария.',exact=True).click()
    page.get_by_role('button',name='Построить календарь',exact=True).click()
    cal=page.get_by_test_id('calendar-result')
    expect(cal).to_contain_text('Операций: 8',timeout=30000)
    expect(cal).to_contain_text('расход 96 г')
    expect(cal.locator('tbody tr')).to_have_count(4)
    page.get_by_label('Режим планирования',exact=True).select_option('ppr')
    page.get_by_text('Подтверждаю допущения календарного сценария.',exact=True).click()
    page.get_by_role('button',name='Построить календарь',exact=True).click()
    expect(cal).to_contain_text('Операций: 10',timeout=30000)
    expect(cal).to_contain_text('расход 120 г')
    expect(cal.locator('tbody tr')).to_have_count(5)
    cal.screenshot(path=str(output/'13-calendar-ppr.png'))
    with page.expect_download() as calendar_dl:page.get_by_role('button',name='Экспорт календаря JSON',exact=True).click()
    cal_path=output/'calendar.json';calendar_dl.value.save_as(str(cal_path))
    cal_data=json.loads(cal_path.read_text(encoding='utf-8'));assert cal_data['total_g']==120 and cal_data['schedule_spacing_days']==28
    page.get_by_label('Горизонт, календарных дней',exact=True).fill('100')
    expect(cal).to_have_count(0)
    page.get_by_label('Импорт календаря JSON',exact=True).set_input_files(str(cal_path))
    expect(cal.locator('tbody tr')).to_have_count(5,timeout=30000)
    expect(page.get_by_label('Горизонт, календарных дней',exact=True)).to_have_value('150')
    work_secondary(page,'stand')
    page.get_by_role('button',name='Учебный стенд подачи',exact=True).click()
    expect(page.get_by_test_id('node-stand')).to_have_count(0)
    expect(page.locator('[data-dose=side]')).to_contain_text('41,4');expect(page.locator('[data-dose=ring]')).to_contain_text('16,56')
    expect(page.locator('.scene canvas')).to_have_count(2);page.wait_for_timeout(500)
    first=page.locator('.scene canvas').first;before=first.screenshot();page.get_by_role('button',name='Убрать разрез',exact=True).click();page.wait_for_timeout(500);after=first.screenshot();assert before!=after,'Cutaway did not change rendered scene'
    diagnostic=page.get_by_test_id('scene-diagnostics').first
    expect(diagnostic.locator('summary')).to_contain_text('WebGL2')
    diagnostic.locator('summary').click()
    page.get_by_role('button',name='Пуск',exact=True).click();expect(page.get_by_role('button',name='Пауза',exact=True)).to_be_visible()
    expect(diagnostic.get_by_test_id('render-sample')).to_contain_text('Последний завершённый замер',timeout=30000)
    page.get_by_role('button',name='Пауза',exact=True).click()
    with page.expect_download() as render_dl:diagnostic.get_by_role('button',name='Экспорт диагностики 3D JSON').click()
    render_path=output/'render-diagnostics.json';render_dl.value.save_as(str(render_path))
    rd=json.loads(render_path.read_text(encoding='utf-8'));assert rd['schema']=='tribolab-render-diagnostics/1' and rd['context']=='WebGL2' and rd['geometry']=='G1'
    assert rd['canvas_px']['width']>0 and rd['canvas_px']['height']>0 and not rd['context_lost']
    assert rd['sample']['elapsed_ms']>=3000 and rd['sample']['interval_count']>0 and rd['sample']['p95_ms']>0
    assert rd['renderer'] and rd['version']
    diagnostic.screenshot(path=str(output/'15-render-diagnostics.png'))
    diagnostic.locator('summary').click()
    page.screenshot(path=str(output/'02-stand.png'))
    page.get_by_role('button',name='Сохранить эксперимент',exact=True).click();expect(page.get_by_role('status')).to_contain_text('Снимок сохранён',timeout=30000)
    print('Stand persisted with exact nested snapshot digests',flush=True)
    page.get_by_role('button',name='Архив расчётов',exact=True).click();expect(page.get_by_role('button',name='Открыть стенд')).not_to_have_count(0)
    page.get_by_role('button',name='Открыть стенд').first.click();expect(page.locator('[data-dose=side]')).to_contain_text('41,4')
    page.screenshot(path=str(output/'03-reloaded.png'))
    page.get_by_role('button',name='Резервная копия',exact=True).click()
    with page.expect_download() as backup_dl:page.get_by_role('button',name='Экспорт резервной копии JSON',exact=True).click()
    backup_path=output/'backup.json';backup_dl.value.save_as(str(backup_path))
    from tribolab.backup import unpack
    digest,backup_rows,backup_counts=unpack(backup_path.read_text(encoding='utf-8'))
    assert all(backup_counts[k]>0 for k in ('calculations','catalog','projects'))
    page.get_by_label('Проверить резервную копию',exact=True).set_input_files(str(backup_path))
    expect(page.get_by_role('status')).to_contain_text('записи ещё не изменены',timeout=30000)
    preview=page.get_by_test_id('backup-preview')
    expect(preview.locator('tbody tr')).to_have_count(3)
    assert all(r.locator('td').nth(2).inner_text()=='0' for r in preview.locator('tbody tr').all())
    expect(page.get_by_role('button',name='Объединить резервную копию',exact=True)).to_be_disabled()
    page.screenshot(path=str(output/'14-backup-preview.png'))
    page.get_by_text('Подтверждаю объединение проверенных записей без удаления существующих.',exact=True).click()
    page.get_by_role('button',name='Объединить резервную копию',exact=True).click()
    expect(page.get_by_role('status')).to_contain_text('добавлено записей: 0',timeout=30000)
    bad_backup=output/'backup-tampered.json';obj=json.loads(backup_path.read_text(encoding='utf-8'));obj['sha256']='0'*64;bad_backup.write_text(json.dumps(obj),encoding='utf-8')
    page.get_by_label('Проверить резервную копию',exact=True).set_input_files(str(bad_backup))
    expect(page.get_by_role('status')).to_contain_text('Ошибка:',timeout=30000)
    expect(preview).to_have_count(0)
    # UX-3: actual arithmetic and domain checks through the short form of
    # each remaining operation. All are synthetic/handbook QA inputs, not OEM norms.
    page.get_by_role('button',name='Проекты',exact=True).click()
    page.get_by_text('Подтверждаю замену текущего черновика и открытого результата',exact=False).click()
    page.get_by_role('button',name='Учебный пример 22220',exact=True).click()
    expect(page.get_by_role('heading',name='Инженерный мультикалькулятор',exact=True)).to_be_visible()
    def choose_short(op,mid):
        if page.get_by_role('button',name='Снять выбор',exact=True).is_enabled():
            page.get_by_role('button',name='Снять выбор',exact=True).click()
        page.get_by_label('Операция смазывания',exact=True).select_option(op)
        page.get_by_label('Поиск метода',exact=True).fill(mid)
        page.get_by_test_id('candidate-method-'+mid).locator('.methodlabel input').click()
        card=page.get_by_test_id('selected-method-'+mid)
        expect(card.locator('.methodlabel input')).to_be_checked()
        return focus_method(page,mid)
    def run_short(mid,status,value=None):
        page.get_by_role('button',name='Рассчитать выбранные методы',exact=True).click()
        inline=page.get_by_test_id('selected-method-'+mid).get_by_test_id('method-inline-result')
        expect(inline).to_have_attribute('data-status',status)
        if value is not None:
            expect(inline).to_contain_text(value)
        expect(page.locator('fieldset.workspace')).to_be_enabled(timeout=30000)
        return inline
    fill=choose_short('initial','Q-FILL')
    fill.get_by_label('Свободная ёмкость подшипника · cm3',exact=True).fill('200,0')
    fill.get_by_label('Доля заполнения · %',exact=True).fill('30')
    run_short('Q-FILL','conditional','54')
    # Missing density is a method-specific prerequisite, not a default value.
    work_tab(page,'grease')
    page.get_by_label('Плотность, г/см³',exact=True).fill('')
    work_tab(page,'calc')
    expect(fill).to_be_visible()
    expect(fill.get_by_test_id('focused-preflight')).to_have_attribute('data-state','missing')
    expect(fill.get_by_test_id('focused-preflight')).to_contain_text('Плотность смазки')
    run_short('Q-FILL','missing_input')
    fill.get_by_test_id('focused-preflight').get_by_role('button',name='Изменить источник / условие').click()
    expect(page.get_by_label('Плотность, г/см³',exact=True)).to_be_focused()
    page.get_by_label('Плотность, г/см³',exact=True).fill('0.9')
    work_tab(page,'calc')
    expect(fill).to_be_visible()
    expect(fill.get_by_label('Свободная ёмкость подшипника · cm3',exact=True)).to_have_value('200')
    fill.get_by_label('Свободная ёмкость подшипника · cm3',exact=True).fill('')
    run_short('Q-FILL','missing_input')
    fill.get_by_label('Свободная ёмкость подшипника · cm3',exact=True).fill('200,0')
    run_short('Q-FILL','conditional','54')
    fill.get_by_test_id('formula-explanation').locator('summary').click()
    expect(fill.get_by_test_id('formula-substitution')).to_contain_text('54')
    page.screenshot(path=str(output/'h3-fill-density.png'))
    renewal=choose_short('renewal','Q-RENEW')
    renewal.get_by_label('Свободная ёмкость · cm3',exact=True).fill('200')
    renewal.get_by_label('Целевая доля заполнения · %',exact=True).fill('30')
    renewal.get_by_label('Старая смазка удалена',exact=True).select_option('no')
    expect(run_short('Q-RENEW','out_of_domain')).to_contain_text('Старую смазку нужно удалить')
    renewal.get_by_label('Старая смазка удалена',exact=True).select_option('yes')
    expect(renewal.get_by_test_id('focused-inline-result')).to_have_count(0)
    run_short('Q-RENEW','conditional','54')
    # H5c: the new source-bound balance exception is an old scalar only.
    renewal.get_by_role('checkbox',name='Добавить в сравнение Q-RENEW',exact=True).check()
    with page.expect_download() as h5c_dl:
        page.get_by_role('button',name='Экспорт JSON',exact=True).click()
    h5c_path=output/'h5c-renew-original.json';h5c_dl.value.save_as(str(h5c_path))
    h5c_report=json.loads(h5c_path.read_text(encoding='utf-8'))
    work_tab(page,'grease')
    speed=page.get_by_label('Обороты, об/мин',exact=True)
    original_speed=speed.input_value()
    speed.fill('701' if original_speed=='700' else '700')
    work_tab(page,'compare')
    h5c=page.get_by_test_id('comparison-workspace')
    row=h5c.locator('[data-testid="comparison-result-row"][data-method-id="Q-RENEW"]')
    expect(row).to_have_attribute('data-state','arithmetic')
    expect(row.get_by_test_id('comparison-value')).to_have_text('54 g')
    expect(row.get_by_test_id('comparison-reason')).to_contain_text('Их применимость к новому режиму не подтверждена')
    expect(row.get_by_role('button',name='3D результата Q-RENEW',exact=True)).to_have_count(0)
    expect(h5c.get_by_test_id('comparison-sha')).to_have_count(0)
    expect(h5c.get_by_test_id('compatible-row')).to_have_count(0)
    row.locator('details summary').click()
    expect(row).to_contain_text(h5c_report['sha256'])
    page.screenshot(path=str(output/'h5c-renew-old-arithmetic.png'))
    # Density is a real dependency even with unchanged capacity/fraction.
    work_tab(page,'grease')
    page.get_by_label('Плотность, г/см³',exact=True).fill('1.2')
    work_tab(page,'compare')
    expect(row).to_have_attribute('data-state','stale')
    expect(row.get_by_test_id('comparison-value')).to_have_text('—')
    expect(row.get_by_test_id('comparison-reason')).to_contain_text('Материал')
    work_tab(page,'grease')
    page.get_by_label('Плотность, г/см³',exact=True).fill('0.9')
    speed.fill(original_speed)
    work_tab(page,'compare')
    expect(row).to_have_attribute('data-state','stale')
    h5c.get_by_role('checkbox',name='Добавить в сравнение Q-RENEW',exact=True).click()
    expect(h5c.get_by_test_id('comparison-empty')).to_be_visible()
    work_tab(page,'calc')
    expect(page.locator('#results')).to_have_count(0)
    duty=choose_short('interval','T-DUTY')
    for label,value in [('Доля первого режима · %','60'),('Интервал первого режима · h','2000'),('Интервал второго режима · h','500'),('Источник/редакция/строка или график (проверяемая запись)','Synthetic arithmetic QA only')]:
        duty.get_by_label(label,exact=True).fill(value)
    run_short('T-DUTY','conditional','909,0909')
    auto=choose_short('auto','PLAN-AUTO')
    for label,value in [('Подтверждённая доза · g','0'),('Интервал · h','400'),('Наработка за год · h','8000'),('Масса картриджа · g','120'),('Масса за ход шприца · g','1.2'),('Источник/редакция/строка или график (проверяемая запись)','Synthetic arithmetic QA only')]:
        auto.get_by_label(label,exact=True).fill(value)
    expect(page.get_by_test_id('method-form-check')).to_contain_text('некорректных полей: 1')
    run_short('PLAN-AUTO','out_of_domain')
    auto.get_by_label('Подтверждённая доза · g',exact=True).fill('12')
    expect(page.get_by_test_id('method-form-check')).to_contain_text('некорректных полей: 0')
    run_short('PLAN-AUTO','conditional','0,03')
    # H4b: audited pump calibration arithmetic vs conservative manual-input plan.
    # Both use authentic engine responses. Changing RPM must not create a new
    # passport, and only the explicitly audited card retains its old scalar.
    auto.get_by_role('checkbox',name='Добавить в сравнение PLAN-AUTO',exact=True).check()
    page.get_by_label('Поиск метода',exact=True).fill('PLAN-STROKE')
    page.get_by_test_id('candidate-method-PLAN-STROKE').locator('.methodlabel input').click()
    stroke=focus_method(page,'PLAN-STROKE')
    for label,value in [('Масса тары до · g','100'),('Масса после серии · g','112'),('Число полных ходов при калибровке · 1','10'),('Необходимая доза · g','12'),('Допуск по массе · g','0,1')]:
        stroke.get_by_label(label,exact=True).fill(value)
    stroke.get_by_role('checkbox',name='Добавить в сравнение PLAN-STROKE',exact=True).check()
    run_short('PLAN-STROKE','conditional','10')
    with page.expect_download() as h4b_dl:
        page.get_by_role('button',name='Экспорт JSON',exact=True).click()
    h4b_path=output/'h4b-original-passport.json';h4b_dl.value.save_as(str(h4b_path))
    h4b_report=json.loads(h4b_path.read_text(encoding='utf-8'))
    work_tab(page,'grease')
    rpm_box=page.get_by_label('Обороты, об/мин',exact=True)
    old_h4b_rpm=rpm_box.input_value()
    rpm_box.fill('700')
    work_tab(page,'compare')
    h4b=page.get_by_test_id('comparison-workspace')
    stroke_row=h4b.locator('[data-testid="comparison-result-row"][data-method-id="PLAN-STROKE"]')
    auto_row=h4b.locator('[data-testid="comparison-result-row"][data-method-id="PLAN-AUTO"]')
    expect(stroke_row).to_have_attribute('data-state','arithmetic')
    expect(stroke_row.get_by_test_id('comparison-value')).to_have_text('10 1')
    expect(stroke_row.get_by_test_id('comparison-reason')).to_contain_text('Паспорт не обновлён')
    expect(stroke_row.get_by_role('button',name='3D результата PLAN-STROKE',exact=True)).to_have_count(0)
    expect(auto_row).to_have_attribute('data-state','stale')
    expect(auto_row.get_by_test_id('comparison-value')).to_have_text('—')
    expect(auto_row.get_by_test_id('comparison-reason')).to_contain_text('Обороты')
    expect(h4b.get_by_test_id('comparison-sha')).to_have_count(0)
    expect(h4b.get_by_test_id('compatible-row')).to_have_count(0)
    stroke_row.locator('details summary').click()
    expect(stroke_row).to_contain_text(h4b_report['sha256'])
    page.screenshot(path=str(output/'h4b-audited-arithmetic.png'))
    # H5a: populated stale/current arithmetic comparison with the long
    # source details open. Check local table overflow, real column widths,
    # readable values, exact row count/status and retained source SHA.
    h5_view=page.viewport_size or page.evaluate('({width:innerWidth,height:innerHeight})')
    comparison_layout=[]
    for width,height in [(1366,768),(1024,768),(780,920),(390,844)]:
        page.set_viewport_size(dict(width=width,height=height))
        page.wait_for_function("""() => {
          const wrap=document.querySelector('.comparison-wrap'), table=wrap?.querySelector('.comparison-table');
          return !!table && document.documentElement.scrollWidth<=innerWidth+2 && wrap.scrollWidth<=wrap.clientWidth+2 && table.scrollWidth<=table.clientWidth+2;
        }""")
        expect(stroke_row.get_by_test_id('comparison-value')).to_have_text('10 1')
        expect(auto_row.get_by_test_id('comparison-value')).to_have_text('—')
        expect(stroke_row).to_have_attribute('data-state','arithmetic')
        expect(auto_row).to_have_attribute('data-state','stale')
        expect(h4b.get_by_test_id('comparison-result-row')).to_have_count(2)
        expect(stroke_row).to_contain_text(h4b_report['sha256'])
        metrics=h4b.locator('.comparison-table').evaluate("""table=>{
          const rect=e=>{const r=e.getBoundingClientRect();return {width:r.width,left:r.left,right:r.right,top:r.top,bottom:r.bottom,scroll:e.scrollWidth,client:e.clientWidth}};
          const rows=[...table.querySelectorAll('tbody tr')].map(tr=>({mode:getComputedStyle(tr).display,cells:[...tr.cells].map(td=>({column:td.dataset.column,label:getComputedStyle(td,'::before').content,...rect(td)}))}));
          return {width:innerWidth,table:rect(table),rows,headers:[...table.querySelectorAll('th')].map(rect)};
        }""")
        for row in metrics['rows']:
            cells=row['cells']
            assert len(cells)==5 and all(c['left']>=-1 and c['right']<=width+2 and c['scroll']<=c['client']+2 for c in cells),(width,row)
            assert all(c['width']>=95 for c in cells),(width,row)
            if width==1366:
                assert row['mode']=='table-row' and cells[1]['width']>=105 and cells[3]['width']>=135,(width,row)
            else:
                assert row['mode']=='grid' and all(c['label'] not in ('none','normal','""') for c in cells),(width,row)
            if width==390:
                assert all(abs(c['left']-cells[0]['left'])<=2 for c in cells),(width,row)
                assert all(a['bottom']<=b['top']+2 for a,b in zip(cells,cells[1:])),(width,row)
        comparison_layout.append(metrics)
        h4b.get_by_test_id('comparison-result-row').first.scroll_into_view_if_needed()
        page.screenshot(path=str(output/f'h5a-comparison-{width}.png'))
    (output/'h5a-comparison-layout.json').write_text(json.dumps(comparison_layout,ensure_ascii=False,indent=2),encoding='utf-8')
    page.set_viewport_size(h5_view)
    stroke_row.get_by_role('button',name='К методике PLAN-STROKE',exact=True).click()
    expect(stroke.get_by_test_id('focused-arithmetic')).to_be_visible()
    expect(page.locator('#results')).to_have_count(0)
    stroke.get_by_label('Необходимая доза · g',exact=True).fill('15')
    stroke.get_by_label('Необходимая доза · g',exact=True).fill('12')
    work_tab(page,'compare')
    expect(stroke_row).to_have_attribute('data-state','stale')
    expect(stroke_row.get_by_test_id('comparison-reason')).to_contain_text('Необходимая доза')
    expect(stroke_row.get_by_test_id('comparison-value')).to_have_text('—')
    stroke_row.get_by_role('button',name='К методике PLAN-STROKE',exact=True).click()
    stroke.get_by_role('button',name='Рассчитать',exact=True).click()
    expect(stroke.get_by_test_id('focused-result-value')).to_contain_text('10')
    work_tab(page,'compare')
    expect(stroke_row).to_have_attribute('data-state','current')
    expect(auto_row).to_have_attribute('data-state','stale')
    # H5c thermal: bounds must be explicit, source unchanged, old scalar only.
    work_tab(page,'grease')
    thermal_min=page.get_by_label('Мин. T, °C',exact=True)
    thermal_max=page.get_by_label('Макс. T, °C',exact=True)
    thermal_t=page.get_by_label('Рабочая T, °C',exact=True)
    old_thermal=(thermal_min.input_value(),thermal_max.input_value(),thermal_t.input_value())
    thermal_min.fill('-20');thermal_max.fill('80');thermal_t.fill('60')
    work_tab(page,'compare')
    stroke_row.get_by_role('button',name='К методике PLAN-STROKE',exact=True).click()
    stroke.get_by_role('button',name='Рассчитать',exact=True).click()
    expect(stroke.get_by_test_id('focused-result-value')).to_contain_text('10')
    with page.expect_download() as h5thermal_dl:
        page.get_by_role('button',name='Экспорт JSON',exact=True).click()
    h5thermal_path=output/'h5c-thermal-original.json';h5thermal_dl.value.save_as(str(h5thermal_path))
    h5thermal_report=json.loads(h5thermal_path.read_text(encoding='utf-8'))
    work_tab(page,'grease')
    thermal_t.fill('70')
    work_tab(page,'compare')
    expect(stroke_row).to_have_attribute('data-state','arithmetic')
    expect(stroke_row.get_by_test_id('comparison-value')).to_have_text('10 1')
    expect(stroke_row.get_by_test_id('comparison-reason')).to_contain_text('внутри указанного диапазона')
    expect(stroke_row.get_by_role('button',name='3D результата PLAN-STROKE',exact=True)).to_have_count(0)
    expect(h4b.get_by_test_id('comparison-sha')).to_have_count(0)
    expect(h4b.get_by_test_id('compatible-row')).to_have_count(0)
    stroke_row.locator('details summary').click()
    expect(stroke_row).to_contain_text(h5thermal_report['sha256'])
    page.screenshot(path=str(output/'h5c-thermal-bounded.png'))
    work_tab(page,'grease')
    thermal_t.fill('81')
    work_tab(page,'compare')
    expect(stroke_row).to_have_attribute('data-state','stale')
    expect(stroke_row.get_by_test_id('comparison-reason')).to_contain_text('вне указанного диапазона смазки')
    expect(stroke_row.get_by_test_id('comparison-value')).to_have_text('—')
    work_tab(page,'grease')
    thermal_t.fill('70')
    work_tab(page,'compare')
    expect(stroke_row).to_have_attribute('data-state','stale')
    # Unknown temperature bounds do not authorize any temperature exemption.
    work_tab(page,'grease')
    thermal_min.fill('');thermal_max.fill('');thermal_t.fill('60')
    work_tab(page,'compare')
    stroke_row.get_by_role('button',name='К методике PLAN-STROKE',exact=True).click()
    stroke.get_by_role('button',name='Рассчитать',exact=True).click()
    expect(stroke.get_by_test_id('focused-result-value')).to_contain_text('10')
    work_tab(page,'grease')
    thermal_t.fill('65')
    work_tab(page,'compare')
    expect(stroke_row).to_have_attribute('data-state','stale')
    expect(stroke_row.get_by_test_id('comparison-reason')).to_contain_text('полный диапазон не подтверждён')
    work_tab(page,'grease')
    thermal_min.fill(old_thermal[0]);thermal_max.fill(old_thermal[1]);thermal_t.fill(old_thermal[2])
    work_tab(page,'compare')
    # H5c bearing: even a calibration scalar that does not read d/D/B
    # cannot migrate to a different bearing or silently revive on revert.
    stroke_row.get_by_role('button',name='К методике PLAN-STROKE',exact=True).click()
    stroke.get_by_role('button',name='Рассчитать',exact=True).click()
    expect(stroke.get_by_test_id('focused-result-value')).to_contain_text('10')
    with page.expect_download() as h5bearing_dl:
        page.get_by_role('button',name='Экспорт JSON',exact=True).click()
    h5bearing_path=output/'h5c-bearing-original.json';h5bearing_dl.value.save_as(str(h5bearing_path))
    h5bearing_report=json.loads(h5bearing_path.read_text(encoding='utf-8'))
    work_tab(page,'node')
    if not page.locator('.manual-bearing details').evaluate('(el)=>el.open'):page.locator('.manual-bearing summary').click()
    bore=page.get_by_label('d, мм',exact=True);before_bore=bore.input_value()
    bore.fill(str(float(before_bore)+1))
    work_tab(page,'compare')
    expect(stroke_row).to_have_attribute('data-state','stale')
    expect(stroke_row.get_by_test_id('comparison-value')).to_have_text('—')
    expect(stroke_row.get_by_test_id('comparison-reason')).to_contain_text('внутренний диаметр d')
    expect(stroke_row.get_by_test_id('comparison-reason')).to_contain_text('сверка узла и условий')
    expect(stroke_row.get_by_role('button',name='3D результата PLAN-STROKE',exact=True)).to_have_count(0)
    expect(h4b.get_by_test_id('comparison-sha')).to_have_count(0)
    stroke_row.locator('details summary').click()
    expect(stroke_row).to_contain_text(h5bearing_report['sha256'])
    page.screenshot(path=str(output/'h5c-bearing-stale.png'))
    work_tab(page,'node')
    if not page.locator('.manual-bearing details').evaluate('(el)=>el.open'):page.locator('.manual-bearing summary').click()
    bore.fill(before_bore)
    work_tab(page,'compare')
    expect(stroke_row).to_have_attribute('data-state','stale')
    for mid in ['PLAN-STROKE','PLAN-AUTO']:
        h4b.get_by_role('checkbox',name='Добавить в сравнение '+mid,exact=True).click()
        expect(h4b.locator('[data-testid="comparison-result-row"][data-method-id="'+mid+'"]')).to_have_count(0)
    expect(h4b.get_by_test_id('comparison-empty')).to_be_visible()
    work_tab(page,'grease')
    rpm_box.fill(old_h4b_rpm)
    work_tab(page,'calc')
    page.get_by_role('button',name='Редактировать узел',exact=True).click()
    page.get_by_label('Поиск подшипника',exact=True).fill('6206')
    page.get_by_test_id('bearing-picker-option').first.click()
    page.get_by_label('Исполнение',exact=True).select_option('sealed')
    page.get_by_label('Обслуживаемый',exact=True).select_option('false')
    page.get_by_label('Однорядный радиальный шариковый',exact=True).select_option('true')
    work_tab(page,'grease')
    page.get_by_label('Обороты, об/мин',exact=True).fill('3600')
    page.get_by_label('Рабочая T, °C',exact=True).fill('90')
    page.get_by_label('Материал применим к модели',exact=True).select_option('true')
    page.get_by_role('button',name='К расчёту',exact=True).click()
    life=choose_short('life','L-NSK-GENERAL')
    life.get_by_label('Предельные обороты по каталогу · rpm',exact=True).fill('10000')
    life.get_by_label('P/C · 1',exact=True).fill('0.08')
    life.get_by_label('Условия и источник применимы к этому сценарию').check()
    run_short('L-NSK-GENERAL','conditional')
    life_number=page.locator('[data-method="L-NSK-GENERAL"] h3').inner_text().replace('\u00a0','').replace('\u202f','').replace(' ','')
    assert '5530,9534' in life_number,life_number
    page.get_by_test_id('calc-actionbar').scroll_into_view_if_needed()
    page.screenshot(path=str(output/'20-ux-closed-grease-life.png'),full_page=False)
    # UX-4: the library browses the actual registry, not a second method dataset.
    from tribolab.multicalc import METHODS
    with page.expect_download() as dl_before:
        page.get_by_role('button',name='Экспорт JSON',exact=True).click()
    before_library=output/'library-before.json';dl_before.value.save_as(str(before_library))
    before_report=json.loads(before_library.read_text(encoding='utf-8'))
    page.get_by_role('button',name='Реестр методов',exact=True).click()
    library=page.get_by_test_id('method-library')
    expect(library.get_by_test_id('library-total')).to_have_text('100')
    expect(library.get_by_test_id('library-active')).to_have_text('89')
    expect(library.get_by_test_id('library-blocked-count')).to_have_text('11')
    expect(library.get_by_test_id('library-selected-count')).to_have_text('1')
    expect(library.get_by_test_id('library-count')).to_have_text('Найдено: 100 из 100')
    # Traverse all pages and compare IDs to the real engine; no omitted cards.
    seen=[]
    rows=library.get_by_test_id('library-row')
    for index in range(10):
        expect(library.get_by_test_id('library-page')).to_have_text(f'Страница {index+1} из 10')
        expect(rows).to_have_count(10)
        seen.extend(row.get_attribute('data-method-id') for row in rows.all())
        if index<9:library.get_by_role('button',name='Следующая страница библиотеки',exact=True).click()
    assert len(seen)==len(set(seen))==100 and set(seen)==set(METHODS)
    expect(library.get_by_role('button',name='Следующая страница библиотеки',exact=True)).to_be_disabled()
    reset=library.get_by_role('button',name='Сбросить фильтры',exact=True)
    search=library.get_by_label('Поиск по библиотеке',exact=True)
    review=library.get_by_label('Статус карточки',exact=True)
    evidence=library.get_by_label('Дополнительная сверка',exact=True)
    reset.click()
    review.select_option('page_reviewed')
    expect(library.get_by_test_id('library-count')).to_have_text('Найдено: 2 из 100')
    reset.click();evidence.select_option('page_reviewed')
    expect(library.get_by_test_id('library-count')).to_have_text('Найдено: 7 из 100')
    reset.click();review.select_option('blocked_source')
    expect(library.get_by_test_id('library-count')).to_have_text('Найдено: 11 из 100')
    search.fill('Q-STLE-W')
    expect(rows).to_have_count(1)
    library.get_by_role('button',name='Открыть карточку Q-STLE-W',exact=True).click()
    detail=library.get_by_test_id('library-detail')
    expect(detail.get_by_test_id('library-blocked')).to_be_visible()
    expect(detail.get_by_test_id('library-toggle-method')).to_be_disabled()
    expect(detail.get_by_test_id('library-card-review')).to_have_text('Нет проверенного источника')
    expect(detail.get_by_test_id('library-formula')).to_have_text(METHODS['Q-STLE-W']['formula'])
    detail.get_by_role('button',name='Закрыть карточку',exact=True).click()
    reset.click()
    library.get_by_label('Семейство источника',exact=True).select_option('skf')
    library.get_by_label('Операция в библиотеке',exact=True).select_option('relube')
    expect(library.get_by_test_id('library-count')).to_have_text('Найдено: 3 из 100')
    assert set(row.get_attribute('data-method-id') for row in rows.all())=={'Q-SKF-SIDE','Q-SKF-RING','Q-SKF-SEALED-SRB'}
    reset.click();search.fill('Q-NACHI-INIT')
    expect(library.get_by_role('button',name='Открыть карточку Q-NACHI-INIT',exact=True)).to_be_visible()
    library.get_by_role('button',name='Открыть карточку Q-NACHI-INIT',exact=True).click()
    original=METHODS['Q-NACHI-INIT']
    expect(detail.get_by_test_id('library-formula')).to_have_text(original['formula'])
    expect(detail.get_by_test_id('library-source-locator')).to_have_text(original['source_location'])
    expect(detail.get_by_label('Ссылка первоисточника',exact=True)).to_have_value(original['source_url'])
    assert detail.get_by_label('Ссылка первоисточника',exact=True).get_attribute('readonly') is not None
    expect(detail.get_by_test_id('library-fields').locator('tbody tr')).to_have_count(len(original['fields']))
    expect(detail.get_by_test_id('library-evidence')).to_be_visible()
    page.screenshot(path=str(output/'04-registry.png'),full_page=False)
    page.screenshot(path=str(output/'21-ux-method-source.png'),full_page=False)
    # Browsing alone cannot discard a valid report or alter its SHA.
    detail.get_by_role('button',name='Открыть расчёт',exact=True).click()
    with page.expect_download() as dl_after:
        page.get_by_role('button',name='Экспорт JSON',exact=True).click()
    after_library=output/'library-after.json';dl_after.value.save_as(str(after_library))
    assert json.loads(after_library.read_text(encoding='utf-8'))==before_report
    # Add an unconfirmed candidate explicitly; filters must not remove it or
    # mutate the already selected life method's own parameters/confirmation.
    page.get_by_role('button',name='Реестр методов',exact=True).click()
    search.fill('Q-SKF-SIDE')
    library.get_by_role('button',name='Открыть карточку Q-SKF-SIDE',exact=True).click()
    detail.get_by_test_id('library-toggle-method').click()
    expect(library.get_by_test_id('library-selected-count')).to_have_text('2')
    search.fill('no-such-method')
    expect(rows).to_have_count(0)
    expect(detail.get_by_test_id('library-outside-filter')).to_be_visible()
    expect(library.get_by_test_id('library-selected-count')).to_have_text('2')
    detail.get_by_role('button',name='Открыть расчёт',exact=True).click()
    expect(row_approval(page,'Q-SKF-SIDE')).to_have_attribute('data-confirmed','false')
    expect(row_approval(page,'L-NSK-GENERAL')).to_have_attribute('data-confirmed','true')
    expect(focus_method(page,'L-NSK-GENERAL').get_by_label('P/C · 1',exact=True)).to_have_value('0.08')
    expect(page.locator('#results')).to_have_count(0)
    # Opening an archived report makes selection in the library read-only.
    page.get_by_role('button',name='Архив расчётов',exact=True).click()
    page.get_by_role('button',name='Открыть паспорт').first.click()
    expect(page.get_by_test_id('snapshot-view')).to_be_visible()
    page.get_by_role('button',name='Реестр методов',exact=True).click()
    search.fill('Q-FILL')
    library.get_by_role('button',name='Открыть карточку Q-FILL',exact=True).click()
    expect(detail.get_by_test_id('library-toggle-method')).to_be_disabled()
    expect(detail).to_contain_text('только после явного создания черновика')

    # UX-6: return from immutable history to the prior working draft. No
    # stored result or confirmation becomes an authorization in recovery.
    work_tab(page,'calc')
    expect(page.get_by_role('button',name='Снять выбор',exact=True)).to_be_disabled()
    page.get_by_role('button',name='Вернуться к рабочему черновику',exact=True).click()
    expect(page.get_by_label('Обозначение',exact=True)).to_have_value('6206')
    page.get_by_label('Обозначение',exact=True).fill('QA-DRAFT-RECOVERY')
    page.get_by_label('B, мм',exact=True).fill('')
    page.get_by_role('button',name='К расчёту',exact=True).click()
    page.get_by_label('Операция смазывания',exact=True).select_option('life')
    expect(page.locator('#results')).to_have_count(0)
    detail=focus_method(page,'L-NSK-GENERAL')
    detail.get_by_role('checkbox',name='Добавить в сравнение L-NSK-GENERAL',exact=True).check()
    page.get_by_role('button',name='Проекты',exact=True).click()
    page.get_by_label('Название рабочего черновика',exact=True).fill('QA неполный черновик')
    expect(page.get_by_test_id('draft-autosave')).to_have_attribute('data-state','saved',timeout=30000)
    page.get_by_role('button',name='Сохранить контрольную копию',exact=True).click()
    expect(page.get_by_test_id('draft-checkpoint').filter(has_text='QA неполный черновик')).to_have_count(1)
    with page.expect_download() as draft_dl:
        page.get_by_role('button',name='Экспорт черновика JSON',exact=True).click()
    draft_path=output/'editable-draft.json';draft_dl.value.save_as(str(draft_path))
    from tribolab.draft_store import DraftImport,import_draft
    saved_draft=import_draft(DraftImport(raw=draft_path.read_text(encoding='utf-8')))
    assert saved_draft['draft']['input']['bearing']['width_mm'] is None
    assert saved_draft['draft']['input']['bearing']['designation']=='QA-DRAFT-RECOVERY'
    assert all(not x['conditions_confirmed'] for x in saved_draft['draft']['input']['methods'])
    assert 'results' not in saved_draft['draft']['input']
    assert 'L-NSK-GENERAL' in saved_draft['draft']['comparison_ids']
    # Browser reload also exercises backend recovery. Native test additionally
    # closes the installed EXE and starts with a fresh WebView2 profile.
    page.reload()
    expect(page.get_by_role('heading',name='Калькулятор смазки',exact=True)).to_be_visible(timeout=45000)
    page.get_by_role('button',name='Проекты',exact=True).click()
    expect(page.get_by_role('heading',name='Рабочее место',exact=True)).to_be_visible(timeout=45000)
    expect(page.get_by_label('Название рабочего черновика',exact=True)).to_have_value('QA неполный черновик',timeout=45000)
    page.get_by_test_id('continue-calculation').click()
    expect(page.get_by_label('Обозначение',exact=True)).to_have_value('QA-DRAFT-RECOVERY')
    expect(page.get_by_label('B, мм',exact=True)).to_have_value('')
    work_tab(page,'grease')
    expect(page.get_by_label('Материал применим к модели',exact=True)).to_have_value('?')
    page.get_by_role('button',name='К расчёту',exact=True).click()
    expect(page.get_by_label('Операция смазывания',exact=True)).to_have_value('life')
    expect(page.locator('#results')).to_have_count(0)
    expect(row_approval(page,'L-NSK-GENERAL')).to_have_attribute('data-confirmed','false')
    work_tab(page,'compare')
    expect(page.get_by_test_id('comparison-workspace').locator('[data-method-id="L-NSK-GENERAL"][data-state="pending"]')).to_have_count(1)
    work_tab(page,'calc')
    # Tampered import must leave both the saved copy and the active draft intact.
    page.get_by_role('button',name='Проекты',exact=True).click()
    page.get_by_text('Подтверждаю замену текущего черновика и открытого результата',exact=False).click()
    bad_draft=output/'editable-draft-tampered.json';obj=json.loads(draft_path.read_text(encoding='utf-8'));obj['draft']['input']['bearing']['designation']='TAMPER';bad_draft.write_text(json.dumps(obj,ensure_ascii=False),encoding='utf-8')
    page.get_by_label('Импорт черновика JSON',exact=True).set_input_files(str(bad_draft))
    expect(page.get_by_role('status')).to_contain_text('Ошибка')
    expect(page.get_by_label('Название рабочего черновика',exact=True)).to_have_value('QA неполный черновик')
    expect(page.locator('fieldset.workspace')).to_be_enabled()
    page.get_by_label('Импорт черновика JSON',exact=True).set_input_files(str(draft_path))
    expect(page.get_by_label('Обозначение',exact=True)).to_have_value('QA-DRAFT-RECOVERY')
    expect(page.get_by_test_id('draft-autosave')).to_have_attribute('data-state','saved',timeout=30000)
    # Named checkpoint is independent from changes in the active recovery.
    page.get_by_label('Обозначение',exact=True).fill('QA-DRAFT-CHANGED')
    page.get_by_role('button',name='Проекты',exact=True).click()
    page.get_by_label('Название рабочего черновика',exact=True).fill('QA временное изменение')
    expect(page.get_by_test_id('draft-autosave')).to_have_attribute('data-state','saved',timeout=30000)
    checkpoint=page.get_by_test_id('draft-checkpoint').filter(has_text='QA неполный черновик')
    expect(checkpoint.get_by_role('button',name='Открыть черновик',exact=True)).to_be_disabled()
    page.get_by_text('Подтверждаю замену текущего черновика и открытого результата',exact=False).click()
    checkpoint.get_by_role('button',name='Открыть черновик',exact=True).click()
    expect(page.get_by_label('Обозначение',exact=True)).to_have_value('QA-DRAFT-RECOVERY')
    expect(page.get_by_label('B, мм',exact=True)).to_have_value('')
    expect(page.get_by_test_id('draft-autosave')).to_have_attribute('data-state','saved',timeout=30000)
    page.screenshot(path=str(output/'24-ux-recovered-draft.png'))
    # UX-7: verify the positive comparison case using the current engine,
    # independently of the earlier side/ring exclusion test. All values are
    # synthetic fixtures; the graph is not an approved lubrication interval.
    from tribolab.multicalc import BEARINGS,GREASES,MultiInput,make_report
    from tribolab.assembly import Assembly
    interval_report=make_report(MultiInput.model_validate(dict(
        bearing={**BEARINGS[0],'serviceable':True,'side':True,'ring':True,'metal_cage':True,'housing_applicable':True},
        grease=GREASES[0],rpm=500,temperature_c=70,same_grease=True,grease_compatible=True,
        assembly=Assembly().model_dump(mode='json'),methods=[
          dict(id='T-SKF',params=dict(base_interval=1000,bf=2,environment_factor=1,allow_cold_extension='no',reading_ref='Synthetic arithmetic QA only'),conditions_confirmed=True),
          dict(id='T-SNR',params=dict(fb=2300,te=.5,ta=.8,tt=.3,reading_ref='Synthetic arithmetic QA only'),conditions_confirmed=True),
          dict(id='T-NKE-LIFE',params=dict(series='spherical:222'),conditions_confirmed=True),
        ])))
    assert all(r['status']=='conditional' for r in interval_report['results']),interval_report['results']
    assert [r['value'] for r in interval_report['results']]==[1000,276,3300]
    assert len(interval_report['comparisons'])==1 and interval_report['comparisons'][0]['methods']==['T-SKF','T-SNR']
    interval_path=output/'ux7-compatible-interval-report.json'
    interval_path.write_text(json.dumps(interval_report,ensure_ascii=False),encoding='utf-8')
    page.get_by_role('button',name='Архив расчётов',exact=True).click()
    expect(page.get_by_role('status')).to_contain_text('Архив расчётов загружен')
    page.get_by_label('Импорт паспорта JSON',exact=True).set_input_files(str(interval_path))
    expect(page.get_by_role('status')).to_contain_text('Паспорт проверен')
    expect(page.get_by_test_id('snapshot-view')).to_be_visible()
    # Existing HTML/CSV exports must carry the original SHA and methods.
    for button,filename,encoding in [('Паспорт HTML','ux7-passport.html','utf-8'),('Результаты CSV','ux7-results.csv','utf-8-sig')]:
        with page.expect_download() as exported:
            page.get_by_role('button',name=button,exact=True).click()
        target=output/filename;exported.value.save_as(str(target));content=target.read_text(encoding=encoding)
        assert interval_report['sha256'] in content and all(mid in content for mid in ['T-SKF','T-SNR','T-NKE-LIFE'])
    for item in interval_report['results']:
        page.locator('#results [data-method="'+item['method_id']+'"]').get_by_role('checkbox',name='Добавить в сравнение '+item['method_id'],exact=True).check()
    work_tab(page,'compare')
    work=page.get_by_test_id('comparison-workspace')
    expect(work.get_by_test_id('comparison-sha')).to_have_text(interval_report['sha256'])
    expect(work.get_by_test_id('compatible-group')).to_have_count(1)
    group=work.get_by_test_id('compatible-group').first
    expect(group.get_by_test_id('compatible-row')).to_have_count(2)
    assert [r.get_attribute('data-method-id') for r in group.get_by_test_id('compatible-row').all()]==['T-SKF','T-SNR']
    expect(work.get_by_test_id('comparison-result-row')).to_have_count(3)
    expect(work.get_by_test_id('comparison-result-row').filter(has_text='T-NKE-LIFE')).to_be_visible()
    page.screenshot(path=str(output/'25-ux7-compatible-intervals.png'))
    # The checked row is removed from the selected-only table on click.
    # Playwright uncheck() requires a still-mounted input after the click.
    remove=work.get_by_role('checkbox',name='Добавить в сравнение T-SNR',exact=True)
    expect(remove).to_be_checked()
    remove.click()
    expect(work.locator('[data-method-id="T-SNR"][data-testid="comparison-result-row"]')).to_have_count(0)
    expect(work.get_by_test_id('comparison-selected-count')).to_have_text('Отмечено: 2')
    expect(work.get_by_test_id('compatible-group')).to_have_count(0)
    expect(work.get_by_test_id('comparison-result-row')).to_have_count(2)
    work.get_by_role('button',name='К расчёту и паспорту',exact=True).click()
    page.locator('#results [data-method="T-SNR"]').get_by_role('checkbox',name='Добавить в сравнение T-SNR',exact=True).check()
    # Catalogue browsing can still be used while viewing history, but no
    # misleading apply action may mutate the read-only historical input.
    page.get_by_role('button',name='Каталоги',exact=True).click()
    expect(page.get_by_test_id('history-context')).to_be_visible()
    for control in page.get_by_role('button',name='В расчёт',exact=True).all():
        expect(control).to_be_disabled()
    page.get_by_label('Поиск точного исполнения OEM',exact=True).fill('SNL532')
    oem=page.get_by_test_id('oem-SNL 532')
    oem.locator('summary').click()
    expect(oem.get_by_role('button',name='Создать черновик узла SNL 532',exact=True)).to_be_disabled()
    expect(page.get_by_role('button',name='Создать карточку узла',exact=True)).to_be_disabled()
    work_tab(page,'node')
    expect(page.get_by_label('Обозначение',exact=True)).to_be_disabled()
    # A stand-only package never erases a separate, incomplete editable draft,
    # including when imported while looking at a different historical report.
    from tribolab.project_bundle import ProjectPack,pack_project
    stand_only=pack_project(ProjectPack(current=None,A=None,B=None,stand=package['stand'],sweep=None,calendar=None))
    stand_only_path=output/'ux7-stand-only-project.json';stand_only_path.write_text(json.dumps(stand_only,ensure_ascii=False),encoding='utf-8')
    page.get_by_role('button',name='Пакет проекта',exact=True).click()
    expect(page.get_by_test_id('transfer-hub').locator('.transfer-item')).to_have_count(6)
    expect(page.get_by_label('Импорт пакета проекта JSON',exact=True)).to_be_disabled()
    page.get_by_text('Заменить текущие рабочие снимки импортируемым пакетом',exact=False).click()
    page.get_by_label('Импорт пакета проекта JSON',exact=True).set_input_files(str(stand_only_path))
    expect(page.get_by_role('status')).to_contain_text('Пакет проекта проверен и открыт')
    expect(page.locator('[data-dose=side]')).to_contain_text('41,4')
    page.get_by_role('button',name='Проекты',exact=True).click()
    expect(page.get_by_label('Название рабочего черновика',exact=True)).to_have_value('QA неполный черновик')
    page.get_by_test_id('continue-calculation').click()
    expect(page.get_by_label('Обозначение',exact=True)).to_have_value('QA-DRAFT-RECOVERY')
    expect(page.get_by_label('B, мм',exact=True)).to_have_value('')
    expect(page.get_by_test_id('draft-autosave')).to_have_attribute('data-state','saved',timeout=30000)
    # Repeat from an editable draft rather than the historical view.
    page.get_by_role('button',name='Пакет проекта',exact=True).click()
    expect(page.get_by_label('Импорт пакета проекта JSON',exact=True)).to_be_disabled()
    page.get_by_text('Заменить текущие рабочие снимки импортируемым пакетом',exact=False).click()
    page.get_by_label('Импорт пакета проекта JSON',exact=True).set_input_files(str(stand_only_path))
    expect(page.get_by_role('status')).to_contain_text('Пакет проекта проверен и открыт')
    page.get_by_role('button',name='Проекты',exact=True).click()
    expect(page.get_by_label('Название рабочего черновика',exact=True)).to_have_value('QA неполный черновик')
    page.get_by_test_id('continue-calculation').click()
    expect(page.get_by_label('Обозначение',exact=True)).to_have_value('QA-DRAFT-RECOVERY')
    # H2: the incomplete saved draft is restored after the catalogue probe.
    # OEM facts are exact scoped rows, not asserted physical installation.
    work_tab(page,'grease')
    old_grease=page.get_by_label('Марка',exact=True).input_value()
    old_rpm=page.get_by_label('Обороты, об/мин',exact=True).input_value()
    old_temp=page.get_by_label('Рабочая T, °C',exact=True).input_value()
    work_tab(page,'node')
    search=page.get_by_label('Поиск подшипника',exact=True)
    search.fill('UCP205')
    picker=page.get_by_test_id('node-kit-picker')
    # A generic code deliberately exposes both brands, never silently
    # selects the first. Keep the original SKF scenario exact.
    expect(picker.get_by_test_id('kit-option')).to_have_count(2)
    expect(picker.get_by_test_id('kit-option').filter(has_text='SKF UCP 205')).to_have_count(1)
    expect(picker.get_by_test_id('kit-option').filter(has_text='NTN UCP205D1')).to_have_count(1)
    search.fill('SKF UCP205')
    expect(picker.get_by_test_id('kit-option')).to_have_count(1)
    picker.get_by_test_id('kit-option').first.click()
    preview=picker.get_by_test_id('kit-preview')
    expect(preview.get_by_test_id('kit-shaft-bore')).to_have_text('25 / 25 мм')
    expect(page.get_by_label('Обозначение',exact=True)).to_have_value('QA-DRAFT-RECOVERY')
    expect(preview.get_by_test_id('apply-kit')).to_be_disabled()
    preview.get_by_role('button',name='Показать условное превью G1',exact=True).click()
    expect(preview.locator('canvas')).to_have_count(1)
    page.screenshot(path=str(output/'h2-ucp205-preview.png'))
    preview.get_by_role('checkbox').check()
    preview.get_by_test_id('apply-kit').click()
    expect(page.get_by_test_id('active-kit')).to_contain_text('SKF UCP 205')
    expect(page.locator('.manual-bearing details')).not_to_have_attribute('open','')
    page.locator('.manual-bearing summary').click()
    expect(page.get_by_label('Обозначение',exact=True)).to_have_value('UC 205')
    expect(page.get_by_label('B, мм',exact=True)).to_have_value('34')
    form=page.locator('.assembly-form')
    expect(form.get_by_label('Корпус / точное исполнение',exact=True)).to_have_value('P 205')
    expect(form.get_by_test_id('assembly-binding')).to_have_attribute('data-state','unbound')
    expect(form.get_by_label('Свободный объём подшипника, см³',exact=True)).to_have_value('')
    expect(form.get_by_label('Состояние: Через кольцо',exact=True)).to_have_value('unknown')
    search.fill('SNL 528')
    expect(picker.get_by_test_id('kit-option')).to_have_count(2)
    picker.get_by_test_id('kit-option').filter(has_text='22228 CCK/W33').click()
    expect(preview.get_by_test_id('kit-shaft-bore')).to_have_text('125 / 140 мм')
    expect(preview).to_contain_text('H 3128');expect(preview).to_contain_text('FRB 15/250')
    expect(preview).to_contain_text('TSN 528 L')
    expect(preview.get_by_test_id('kit-replacement-conflict')).to_be_visible()
    preview.get_by_role('checkbox').check();preview.get_by_test_id('apply-kit').click()
    expect(page.get_by_test_id('active-kit')).to_contain_text('22228 CCK/W33')
    if not page.locator('.manual-bearing details').evaluate('(el)=>el.open'):page.locator('.manual-bearing summary').click()
    expect(page.get_by_label('Обозначение',exact=True)).to_have_value('22228 CCK/W33')
    expect(page.get_by_label('d, мм',exact=True)).to_have_value('140')
    expect(page.get_by_label('B, мм',exact=True)).to_have_value('68')
    form.get_by_role('button',name='Подтвердить связь с текущим подшипником').click()
    expect(form.get_by_label('Происхождение данных узла',exact=True)).to_have_value('unknown')
    form.get_by_label('Происхождение данных узла',exact=True).select_option('assumed')
    form.get_by_label('Свободный объём подшипника, см³',exact=True).fill('100')
    form.get_by_label('Источник: Через кольцо',exact=True).fill('Synthetic H2 route, not OEM')
    form.get_by_label('Состояние: Через кольцо',exact=True).select_option('installed')
    search.fill('23228 CCK/W33')
    expect(picker.get_by_test_id('kit-option')).to_have_count(1)
    picker.get_by_test_id('kit-option').first.click()
    expect(preview).to_contain_text('H 2328');expect(preview).to_contain_text('FRB 5/250')
    expect(preview.get_by_test_id('kit-impact')).to_contain_text('Старые свободные объёмы')
    page.screenshot(path=str(output/'h2-snl528-second-kit.png'))
    preview.get_by_role('checkbox').check();preview.get_by_test_id('apply-kit').click()
    expect(page.get_by_test_id('active-kit')).to_contain_text('23228 CCK/W33')
    if not page.locator('.manual-bearing details').evaluate('(el)=>el.open'):page.locator('.manual-bearing summary').click()
    expect(page.get_by_label('Обозначение',exact=True)).to_have_value('23228 CCK/W33')
    expect(page.get_by_label('B, мм',exact=True)).to_have_value('88')
    expect(form.get_by_label('Свободный объём подшипника, см³',exact=True)).to_have_value('')
    expect(form.get_by_label('Состояние: Через кольцо',exact=True)).to_have_value('unknown')
    expect(form.get_by_test_id('assembly-binding')).to_have_attribute('data-state','unbound')
    search.fill('SNL no-known-row')
    expect(picker.get_by_test_id('kit-option')).to_have_count(0)
    expect(picker).to_contain_text('Нет сведений, не «несовместимо»')
    work_tab(page,'grease')
    expect(page.get_by_label('Марка',exact=True)).to_have_value(old_grease)
    expect(page.get_by_label('Обороты, об/мин',exact=True)).to_have_value(old_rpm)
    expect(page.get_by_label('Рабочая T, °C',exact=True)).to_have_value(old_temp)
    expect(page.get_by_label('Материал применим к модели',exact=True)).to_have_value('?')
    # H2-C1: standard dimensions are separate from physical mounting or CAD.
    work_tab(page,'node')
    search=page.get_by_label('Поиск подшипника',exact=True)
    sizes=page.get_by_test_id('bearing-sizes')
    search.fill('30205')
    expect(sizes.get_by_role('heading')).to_contain_text('656')
    sizes.get_by_role('button',name='30205 · 25 × 52 × 16,25 мм (T)',exact=True).click()
    details=sizes.get_by_test_id('selected-bearing-size')
    expect(details).to_contain_text('Полная ширина T')
    expect(details).to_contain_text('Внутреннее кольцо B: 15 мм')
    expect(details).to_contain_text('Наружное C: 13 мм')
    expect(page.get_by_label('Обозначение',exact=True)).to_have_value('23228 CCK/W33')
    page.screenshot(path=str(output/'h2-c1-30205-preview.png'))
    # Establish synthetic old route and volume to prove atomic clearing.
    form=page.locator('.assembly-form')
    form.get_by_role('button',name='Подтвердить связь с текущим подшипником').click()
    form.get_by_label('Происхождение данных узла',exact=True).select_option('assumed')
    form.get_by_label('Свободный объём подшипника, см³',exact=True).fill('100')
    form.get_by_label('Источник: Через кольцо',exact=True).fill('Synthetic H2-C1 old route')
    form.get_by_label('Состояние: Через кольцо',exact=True).select_option('installed')
    details.get_by_role('button',name='Вставить размеры в узел',exact=True).click()
    if not page.locator('.manual-bearing details').evaluate('(el)=>el.open'):page.locator('.manual-bearing summary').click()
    expect(page.get_by_label('Обозначение',exact=True)).to_have_value('30205')
    expect(page.get_by_label('d, мм',exact=True)).to_have_value('25')
    expect(page.get_by_label('D, мм',exact=True)).to_have_value('52')
    expect(page.get_by_label('T, мм',exact=True)).to_have_value('16.25')
    expect(page.get_by_label('Исполнение',exact=True)).to_have_value('unknown')
    expect(page.get_by_label('Обслуживаемый',exact=True)).to_have_value('?')
    expect(form.get_by_label('Корпус / точное исполнение',exact=True)).to_have_value('SNL 528')
    expect(form.get_by_test_id('assembly-binding')).to_have_attribute('data-state','unbound')
    expect(form.get_by_label('Состояние: Через кольцо',exact=True)).to_have_value('unknown')
    expect(form.get_by_label('Свободный объём подшипника, см³',exact=True)).to_have_value('')
    search.fill('30205-NO-SUCH-SUFFIX')
    expect(sizes.locator('.cataloglist button')).to_have_count(0)
    expect(sizes.get_by_test_id('selected-bearing-size')).to_have_count(0)
    expect(page.get_by_label('Обозначение',exact=True)).to_have_value('30205')
    work_tab(page,'grease')
    expect(page.get_by_label('Марка',exact=True)).to_have_value(old_grease)
    expect(page.get_by_label('Обороты, об/мин',exact=True)).to_have_value(old_rpm)
    expect(page.get_by_label('Рабочая T, °C',exact=True)).to_have_value(old_temp)
    page.get_by_role('button',name='Каталоги',exact=True).click()
    sizes=page.get_by_test_id('bearing-sizes')
    expect(sizes.get_by_role('heading')).to_contain_text('656')
    sizes.get_by_label('Семейство типоразмера',exact=True).select_option('tapered')
    expect(sizes.locator('.cataloglist button')).to_have_count(30)
    expect(sizes).to_contain_text('Найдено: 85')
    sizes.get_by_label('Поиск типоразмера',exact=True).fill('30205')
    sizes.get_by_role('button',name='30205 · 25 × 52 × 16,25 мм (T)',exact=True).click()
    page.screenshot(path=str(output/'h2-c1-size-catalog.png'))
    # H2-C2: two separate catalog rows for one shell. A sleeve changes
    # shaft and seal options, not nominal bearing bore. No CAD required.
    work_tab(page,'node')
    picker=page.get_by_test_id('node-kit-picker')
    search=page.get_by_label('Поиск подшипника',exact=True)
    search.fill('SNL 520-617')
    expect(picker.get_by_test_id('kit-option')).to_have_count(2)
    picker.locator('[data-kit-id="skf-520-22220e"]').click()
    preview=picker.get_by_test_id('kit-preview')
    expect(preview.get_by_test_id('kit-shaft-bore')).to_have_text('100 / 100 мм')
    expect(preview).to_contain_text('22220 E')
    expect(preview).to_contain_text('TSN 220 L')
    expect(preview).not_to_contain_text('TSN 520')
    expect(preview).to_contain_text('2 × FRB 12/180')
    expect(preview).to_contain_text('Не предусмотрена')
    expect(preview.get_by_test_id('apply-kit')).to_be_disabled()
    expect(page.get_by_label('Обозначение',exact=True)).to_have_value('30205')
    expect(preview.locator('canvas')).to_have_count(0)
    preview.screenshot(path=str(output/'h2-c2-snl520-direct.png'))
    preview.get_by_role('checkbox').check();preview.get_by_test_id('apply-kit').click()
    expect(page.get_by_test_id('active-kit')).to_contain_text('Вал 100 мм')
    if not page.locator('.manual-bearing details').evaluate('(el)=>el.open'):page.locator('.manual-bearing summary').click()
    expect(page.get_by_label('Обозначение',exact=True)).to_have_value('22220 E')
    expect(page.get_by_label('d, мм',exact=True)).to_have_value('100')
    expect(page.get_by_label('D, мм',exact=True)).to_have_value('180')
    expect(page.get_by_label('B, мм',exact=True)).to_have_value('46')
    form=page.locator('.assembly-form')
    expect(form.get_by_test_id('assembly-binding')).to_have_attribute('data-state','unbound')
    expect(form.get_by_label('Свободный объём подшипника, см³',exact=True)).to_have_value('')
    form.get_by_role('button',name='Подтвердить связь с текущим подшипником').click()
    form.get_by_label('Происхождение данных узла',exact=True).select_option('assumed')
    form.get_by_label('Свободный объём подшипника, см³',exact=True).fill('100')
    form.get_by_label('Источник: Через кольцо',exact=True).fill('Synthetic H2-C2 direct route')
    form.get_by_label('Состояние: Через кольцо',exact=True).select_option('installed')
    search.fill('22220 EK')
    expect(picker.get_by_test_id('kit-option')).to_have_count(1)
    search.fill('H 320')
    expect(picker.get_by_test_id('kit-option')).to_have_count(1)
    picker.locator('[data-kit-id="skf-520-22220ek-h320"]').click()
    expect(preview.get_by_test_id('kit-shaft-bore')).to_have_text('90 / 100 мм')
    expect(preview).to_contain_text('H 320')
    expect(preview).to_contain_text('TSN 520 C')
    expect(preview).not_to_contain_text('TSN 220')
    expect(preview).to_contain_text('2 × FRB 12/180')
    expect(preview.get_by_test_id('kit-impact')).to_contain_text('Старые свободные объёмы')
    expect(preview.get_by_test_id('apply-kit')).to_be_disabled()
    expect(page.get_by_label('Обозначение',exact=True)).to_have_value('22220 E')
    preview.screenshot(path=str(output/'h2-c2-snl520-adapter.png'))
    preview.get_by_role('checkbox').check();preview.get_by_test_id('apply-kit').click()
    expect(page.get_by_test_id('active-kit')).to_contain_text('Вал 90 мм')
    if not page.locator('.manual-bearing details').evaluate('(el)=>el.open'):page.locator('.manual-bearing summary').click()
    expect(page.get_by_label('Обозначение',exact=True)).to_have_value('22220 EK')
    expect(page.get_by_label('d, мм',exact=True)).to_have_value('100')
    expect(page.get_by_label('D, мм',exact=True)).to_have_value('180')
    expect(page.get_by_label('B, мм',exact=True)).to_have_value('46')
    expect(form.get_by_test_id('assembly-binding')).to_have_attribute('data-state','unbound')
    expect(form.get_by_label('Состояние: Через кольцо',exact=True)).to_have_value('unknown')
    expect(form.get_by_label('Свободный объём подшипника, см³',exact=True)).to_have_value('')
    expect(form.get_by_label('Происхождение данных узла',exact=True)).to_have_value('unknown')
    # H2-C2b: brand-qualified reverse search and exact metric historical row.
    search.fill('SKF H318')
    expect(picker.get_by_test_id('kit-option')).to_have_count(1)
    picker.locator('[data-kit-id="skf-518-22218ek-h318"]').click()
    expect(preview.get_by_test_id('kit-shaft-bore')).to_have_text('80 / 90 мм')
    expect(preview).to_contain_text('22218 EK')
    expect(preview).to_contain_text('FRB 12.5/160')
    expect(preview).to_contain_text('H 194')
    expect(preview.get_by_test_id('apply-kit')).to_be_disabled()
    preview.screenshot(path=str(output/'h2-c2b-snl518.png'))
    # OEM row selection must remain unchanged while browsing.
    expect(page.get_by_test_id('active-kit')).to_contain_text('22220 EK')
    search.fill('UCFL205')
    expect(picker.get_by_test_id('kit-option')).to_have_count(2)
    expect(picker.get_by_test_id('kit-housing-option').filter(has_text='NTN FL205D1')).to_have_count(1)
    expect(picker.get_by_test_id('kit-housing-option').filter(has_text='SNR FL205').filter(has_not_text='NTN')).to_have_count(1)
    picker.get_by_test_id('kit-housing-option').filter(has_text='NTN FL205D1').click()
    expect(search).to_have_value('NTN FL205D1')
    expect(picker.get_by_test_id('kit-option')).to_have_count(1)
    expect(picker.get_by_test_id('kit-option')).to_contain_text('NTN UCFL205D1')
    search.fill('NTN UC205D1')
    expect(picker.get_by_test_id('kit-option')).to_have_count(2)
    picker.get_by_test_id('kit-bearing-option').filter(has_text='NTN UC205D1').click()
    expect(picker.get_by_test_id('kit-option')).to_have_count(2)
    picker.locator('[data-kit-id="ntn-ucp205d1"]').click()
    expect(preview).to_contain_text('NTN UC205D1')
    expect(preview).to_contain_text('25 × 52 × 34,1 мм')
    expect(preview.get_by_test_id('apply-kit')).to_be_disabled()
    expect(preview.locator('canvas')).to_have_count(0)
    preview.screenshot(path=str(output/'h2-c2b-ntn-ucp.png'))
    preview.get_by_role('checkbox').check();preview.get_by_test_id('apply-kit').click()
    expect(page.get_by_test_id('active-kit')).to_contain_text('NTN UCP205D1')
    if not page.locator('.manual-bearing details').evaluate('(el)=>el.open'):page.locator('.manual-bearing summary').click()
    expect(page.get_by_label('Обозначение',exact=True)).to_have_value('UC205D1')
    expect(page.get_by_label('B, мм',exact=True)).to_have_value('34.1')
    expect(form.get_by_label('Корпус / точное исполнение',exact=True)).to_have_value('P205D1')
    expect(form.get_by_test_id('assembly-binding')).to_have_attribute('data-state','unbound')
    search.fill('SNR UC205G2')
    expect(picker.get_by_test_id('kit-option')).to_have_count(2)
    picker.locator('[data-kit-id="snr-ucf205"]').click()
    expect(preview).to_contain_text('SNR UC205G2')
    expect(preview).to_contain_text('25 × 52 × 34 мм')
    expect(preview.get_by_test_id('apply-kit')).to_be_disabled()
    expect(page.get_by_label('Обозначение',exact=True)).to_have_value('UC205D1')
    preview.screenshot(path=str(output/'h2-c2b-snr-ucf.png'))
    preview.get_by_role('checkbox').check();preview.get_by_test_id('apply-kit').click()
    expect(page.get_by_test_id('active-kit')).to_contain_text('SNR UCF205')
    if not page.locator('.manual-bearing details').evaluate('(el)=>el.open'):page.locator('.manual-bearing summary').click()
    expect(page.get_by_label('Обозначение',exact=True)).to_have_value('UC205G2')
    expect(page.get_by_label('B, мм',exact=True)).to_have_value('34')
    expect(form.get_by_label('Корпус / точное исполнение',exact=True)).to_have_value('F205')
    expect(form.get_by_test_id('assembly-binding')).to_have_attribute('data-state','unbound')
    expect(form.get_by_label('Свободный объём подшипника, см³',exact=True)).to_have_value('')
    expect(form.get_by_label('Состояние: Через кольцо',exact=True)).to_have_value('unknown')
    search.fill('SNR FL205')
    expect(picker.get_by_test_id('kit-option')).to_have_count(1)
    expect(picker.get_by_test_id('kit-option')).to_contain_text('SNR UCFL205')
    search.fill('NTN UCF205D1')
    expect(picker.get_by_test_id('kit-option')).to_have_count(0)
    expect(page.get_by_test_id('active-kit')).to_contain_text('SNR UCF205')
    # H2-C2c: exact FAG kit is now sourced; do not infer a SES kit.
    search.fill('FAG SNV160-F-L')
    expect(picker.get_by_test_id('kit-option')).to_have_count(1)
    picker.locator('[data-kit-id="fag-snv160-22218-h318-tsv"]').click()
    expect(preview.get_by_test_id('kit-shaft-bore')).to_have_text('80 / 90 мм')
    expect(preview).to_contain_text('FAG 22218-E1-K')
    expect(preview).to_contain_text('90 × 160 × 40 мм')
    expect(preview).to_contain_text('TSV518')
    expect(preview).to_contain_text('2 × FRM160/12.5')
    expect(preview).to_contain_text('h1 201')
    expect(preview.get_by_test_id('apply-kit')).to_be_disabled()
    expect(page.get_by_test_id('active-kit')).to_contain_text('SNR UCF205')
    expect(preview.locator('canvas')).to_have_count(0)
    preview.screenshot(path=str(output/'h2-c2c-fag-snv160.png'))
    preview.get_by_role('checkbox').check();preview.get_by_test_id('apply-kit').click()
    expect(page.get_by_test_id('active-kit')).to_contain_text('FAG SNV160-F-L')
    if not page.locator('.manual-bearing details').evaluate('(el)=>el.open'):page.locator('.manual-bearing summary').click()
    expect(page.get_by_label('Обозначение',exact=True)).to_have_value('22218-E1-K')
    expect(page.get_by_label('d, мм',exact=True)).to_have_value('90')
    expect(page.get_by_label('D, мм',exact=True)).to_have_value('160')
    expect(page.get_by_label('B, мм',exact=True)).to_have_value('40')
    expect(form.get_by_test_id('assembly-binding')).to_have_attribute('data-state','unbound')
    form.get_by_role('button',name='Подтвердить связь с текущим подшипником').click()
    form.get_by_label('Происхождение данных узла',exact=True).select_option('assumed')
    form.get_by_label('Свободный объём подшипника, см³',exact=True).fill('100')
    form.get_by_label('Источник: Через кольцо',exact=True).fill('Synthetic H2-C2c old route')
    form.get_by_label('Состояние: Через кольцо',exact=True).select_option('installed')
    search.fill('FAG SES518-615-L')
    expect(picker.get_by_test_id('kit-option')).to_have_count(0)
    expect(picker.get_by_test_id('housing-reference-option')).to_have_count(1)
    picker.get_by_test_id('housing-reference-option').click()
    expect(preview.get_by_test_id('oem-fill-unknown')).to_be_visible()
    expect(preview).to_contain_text('overall_height 194')
    expect(preview.get_by_test_id('apply-kit')).to_be_disabled()
    expect(page.get_by_test_id('active-kit')).to_contain_text('FAG SNV160-F-L')
    preview.screenshot(path=str(output/'h2-c2c-ses-dimension-preview.png'))
    # Catalogue card must render nulls, never SKF masses or 0 g.
    page.get_by_role('button',name='Каталоги',exact=True).click()
    search_oem=page.get_by_label('Поиск точного исполнения OEM',exact=True)
    search_oem.fill('FAG SES518-615-L')
    ses=page.get_by_test_id('oem-SES518-615-L')
    expect(ses.locator('summary')).to_contain_text('норма смазки не подтверждена')
    ses.locator('summary').click()
    expect(ses.get_by_test_id('oem-fill-unknown')).to_contain_text('Не ноль')
    expect(ses).to_contain_text('Резьба отверстий: неизвестна')
    expect(ses).not_to_contain_text('Историческая справка')
    expect(ses.locator('tbody tr').filter(has_text='Высота').filter(has_text='194')).to_have_count(1)
    ses.screenshot(path=str(output/'h2-c2c-ses-catalog.png'))
    ses.get_by_role('button',name='Создать черновик узла SES518-615-L',exact=True).click()
    expect(form.get_by_label('Корпус / точное исполнение',exact=True)).to_have_value('SES518-615-L')
    expect(page.get_by_label('Обозначение',exact=True)).to_have_value('22218-E1-K')
    expect(form.get_by_test_id('assembly-binding')).to_have_attribute('data-state','unbound')
    expect(form.get_by_label('Свободный объём подшипника, см³',exact=True)).to_have_value('')
    expect(form.get_by_label('Состояние: Через кольцо',exact=True)).to_have_value('unknown')
    expect(form.get_by_label('Происхождение данных узла',exact=True)).to_have_value('unknown')
    work_tab(page,'grease')
    expect(page.get_by_label('Марка',exact=True)).to_have_value(old_grease)
    expect(page.get_by_label('Обороты, об/мин',exact=True)).to_have_value(old_rpm)
    expect(page.get_by_label('Рабочая T, °C',exact=True)).to_have_value(old_temp)
    expect(page.get_by_label('Материал применим к модели',exact=True)).to_have_value('?')
    page.get_by_role('button',name='Проекты',exact=True).click()
    page.get_by_text('Подтверждаю замену текущего черновика и открытого результата',exact=False).click()
    checkpoint=page.get_by_test_id('draft-checkpoint').filter(has_text='QA неполный черновик')
    checkpoint.get_by_role('button',name='Открыть черновик',exact=True).click()
    expect(page.get_by_label('Обозначение',exact=True)).to_have_value('QA-DRAFT-RECOVERY')
    expect(page.get_by_label('B, мм',exact=True)).to_have_value('')
    expect(page.get_by_test_id('draft-autosave')).to_have_attribute('data-state','saved',timeout=30000)
    # All 100 working cards are browseable, including the 11 blocked ones.
    from tribolab.multicalc import METHODS
    work_tab(page,'calc')
    page.get_by_label('Операция смазывания',exact=True).select_option('')
    extra_filter=page.get_by_test_id('calc-extra-filter')
    if not extra_filter.evaluate('(el)=>el.open'):extra_filter.locator('summary').click()
    page.get_by_label('Вид результата',exact=True).select_option('')
    selection_rows=page.get_by_test_id('selected-methods').locator('[data-method-row]')
    selected_before=selection_rows.evaluate_all('(els)=>els.map(el=>el.dataset.methodRow)')
    count_before=page.get_by_test_id('selected-methods').locator('.method').count()
    opened_ids=[]
    oem_browse=None
    comparison_before=page.locator('[data-work-tab="compare"]').inner_text()
    for mid,method in METHODS.items():
        page.get_by_label('Поиск метода',exact=True).fill(mid)
        detail=focus_method(page,mid)
        expect(detail).to_be_visible()
        if method['review']=='blocked_source':
            expect(detail.get_by_role('button',name='Рассчитать',exact=True)).to_be_disabled()
            expect(detail.get_by_role('checkbox',name='Добавить в сравнение '+mid,exact=True)).to_be_disabled()
        expect(page.locator('[data-work-tab="compare"]')).to_have_text(comparison_before)
        expect(page.locator('#results')).to_have_count(0)
        expect(page.get_by_test_id('selected-methods').locator('.method')).to_have_count(count_before)
        assert selection_rows.evaluate_all('(els)=>els.map(el=>el.dataset.methodRow)')==selected_before
        if mid=='OEM':
            # Capture the actual candidate page and group; its source is
            # blocked even though other OEM methods may be manual-source.
            row=page.locator('[data-method-row="OEM"]')
            expect(row).to_have_attribute('data-preflight','blocked')
            expect(row.get_by_role('checkbox')).to_be_disabled()
            expect(detail.get_by_role('button',name='Выбрать для расчёта',exact=True)).to_be_disabled()
            expect(detail).to_contain_text('Расчёт недоступен до проверки источника.')
            pager=page.get_by_test_id('candidate-page')
            oem_browse=dict(page=pager.inner_text() if pager.is_visible() else 'Страница 1 из 1',
                            state=row.get_attribute('data-preflight'),
                            selected_ids=selected_before)
            print('H3 OEM actual candidate: '+json.dumps(oem_browse,ensure_ascii=False),flush=True)
            detail.screenshot(path=str(output/'h3-oem-blocked-card.png'))
        opened_ids.append(mid)
    assert len(set(opened_ids))==100 and oem_browse is not None
    (output/'h3-method-browse.json').write_text(json.dumps(dict(status='success',methods=opened_ids,opened=100,blocked=sum(m['review']=='blocked_source' for m in METHODS.values()),oem=oem_browse),ensure_ascii=False,indent=2),encoding='utf-8')
    page.get_by_label('Поиск метода',exact=True).fill('')
    # Restore the saved operation, not merely the working inputs.
    page.get_by_label('Операция смазывания',exact=True).select_option('life')
    expect(page.get_by_test_id('draft-autosave')).to_have_attribute('data-state','saved',timeout=30000)
    # Restore populated A/B + teaching stand without a current passport,
    # then open the positive comparison passport for the layout matrix.
    # This leaves the editable recovery intact and exercises actual content.
    pair_only=pack_project(ProjectPack(current=None,A=package['A'],B=package['B'],stand=package['stand'],sweep=None,calendar=None))
    pair_only_path=output/'ux7-independent-snapshots.json';pair_only_path.write_text(json.dumps(pair_only,ensure_ascii=False),encoding='utf-8')
    page.get_by_role('button',name='Пакет проекта',exact=True).click()
    page.get_by_text('Заменить текущие рабочие снимки импортируемым пакетом',exact=False).click()
    page.get_by_label('Импорт пакета проекта JSON',exact=True).set_input_files(str(pair_only_path))
    expect(page.get_by_role('status')).to_contain_text('Пакет проекта проверен и открыт')
    expect(page.get_by_test_id('scenario-result-A')).to_be_visible()
    expect(page.get_by_test_id('scenario-result-B')).to_be_visible()
    page.get_by_role('button',name='Архив расчётов',exact=True).click()
    expect(page.get_by_role('status')).to_contain_text('Архив расчётов загружен')
    page.get_by_label('Импорт паспорта JSON',exact=True).set_input_files(str(interval_path))
    expect(page.get_by_role('status')).to_contain_text('Паспорт проверен')
    for item in interval_report['results']:
        page.locator('#results [data-method="'+item['method_id']+'"]').get_by_role('checkbox',name='Добавить в сравнение '+item['method_id'],exact=True).check()
    # H4c1: actual local GLB bytes, distinct reference slots and original
    # historical passport remain independent. Own synthetic QA fixture only.
    work_secondary(page,'stand')
    page.get_by_role('button',name='Справочный CAD',exact=True).click()
    cad=page.get_by_test_id('cad-reference-view')
    a=cad.get_by_test_id('cad-slot-A');b=cad.get_by_test_id('cad-slot-B')
    path_a=output/'qa-reference-a.glb';sha_a=cad_fixture(path_a)
    path_b=output/'qa-reference-b.glb';sha_b=cad_fixture(path_b,scale=2)
    invalid=output/'qa-reference-invalid.glb';cad_fixture(invalid,bad_index=True)
    external=output/'qa-reference-external.glb';cad_fixture(external,external=True)
    step=output/'qa-source-only.step';step.write_text('ISO-10303-21;\nHEADER;\nENDSEC;\nDATA;\nENDSEC;\nEND-ISO-10303-21;',encoding='ascii')
    expect(a.get_by_label('Открыть GLB A',exact=True)).to_be_disabled()
    for slot,card in [('A',a),('B',b)]:
        card.get_by_label('Источник CAD '+slot,exact=True).fill('Own synthetic QA geometry, not OEM')
        card.get_by_label('Автор CAD '+slot,exact=True).fill('TriboLab QA')
        card.get_by_label('Лицензия CAD '+slot,exact=True).select_option('CC0-1.0')
        card.get_by_label('Класс CAD '+slot,exact=True).select_option('envelope')
        card.get_by_label('Право локального просмотра CAD '+slot,exact=True).check()
    a.get_by_label('Исходный STEP A',exact=True).set_input_files(str(step))
    expect(a.get_by_test_id('cad-step')).to_contain_text(hashlib.sha256(step.read_bytes()).hexdigest())
    expect(a.get_by_test_id('cad-step')).to_contain_text('Тела не разобраны')
    expect(a.locator('canvas')).to_have_count(0)
    a.get_by_label('Ожидаемый SHA CAD A',exact=True).fill('0'*64)
    a.get_by_label('Открыть GLB A',exact=True).set_input_files(str(path_a))
    expect(a.get_by_test_id('cad-error')).to_contain_text('SHA-256 GLB не совпадает')
    expect(a.locator('canvas')).to_have_count(0)
    a.get_by_label('Ожидаемый SHA CAD A',exact=True).fill('')
    a.get_by_label('Открыть GLB A',exact=True).set_input_files(str(invalid))
    expect(a.get_by_test_id('cad-error')).to_contain_text('Индекс за пределами POSITION')
    a.get_by_label('Открыть GLB A',exact=True).set_input_files(str(external))
    expect(a.get_by_test_id('cad-error')).to_contain_text('Внешний ресурс')
    expect(a.locator('canvas')).to_have_count(0)
    a.get_by_label('Ожидаемый SHA CAD A',exact=True).fill(sha_a)
    a.get_by_label('Открыть GLB A',exact=True).set_input_files(str(path_a))
    expect(a.get_by_test_id('cad-loaded')).to_have_attribute('data-sha',sha_a)
    expect(a.get_by_test_id('cad-bounds')).to_have_text('Габариты X × Y × Z: 62 × 16 × 62 мм')
    expect(a.get_by_test_id('cad-counts')).to_have_text('Деталей: 1 · вершин: 128 · треугольников: 256')
    expect(a.get_by_test_id('cad-mesh')).to_have_attribute('data-state','ready')
    canvas=a.locator('canvas')
    before=canvas.screenshot(path=str(output/'h4c1-glb-a.png'))
    # Read actual rendered pixels, not just a canvas or WebGL context flag.
    rgb=Image.open(BytesIO(before)).convert('RGB')
    pixels=list(rgb.getdata());background=pixels[0];different=sum(any(abs(c-d)>12 for c,d in zip(px,background)) for px in pixels)
    assert different>rgb.width*rgb.height*.03,('CAD actual rendered occupancy',different,rgb.size)
    a.get_by_role('button',name='Повернуть влево',exact=True).click()
    after=canvas.screenshot(path=str(output/'h4c1-glb-a-rotated.png'));assert before!=after,'CAD rotation did not change actual pixels'
    b.get_by_label('Открыть GLB B',exact=True).set_input_files(str(path_b))
    expect(b.get_by_test_id('cad-loaded')).to_have_attribute('data-sha',sha_b)
    expect(b.get_by_test_id('cad-bounds')).to_have_text('Габариты X × Y × Z: 124 × 32 × 124 мм')
    expect(b.get_by_test_id('cad-mesh')).to_have_attribute('data-state','ready')
    expect(a.get_by_test_id('cad-loaded')).to_have_attribute('data-sha',sha_a)
    with page.expect_download() as exported:a.get_by_role('button',name='Экспорт сведений CAD A',exact=True).click()
    meta_path=output/'h4c1-reference-metadata.json';exported.value.save_as(str(meta_path));meta=json.loads(meta_path.read_text(encoding='utf-8'))
    assert meta['file']['sha256']==sha_a and meta['hash_match'] is True and meta['triangles']==256
    assert meta['original_step']['sha256']==hashlib.sha256(step.read_bytes()).hexdigest()
    assert not meta['step_glb_correspondence_verified'] and not meta['free_volume_calculated'] and not meta['production_approved']
    view=page.viewport_size or page.evaluate('({width:innerWidth,height:innerHeight})')
    for width,height in [(1366,768),(390,844)]:
        page.set_viewport_size(dict(width=width,height=height))
        page.wait_for_function('document.documentElement.scrollWidth <= innerWidth+2 && [...document.querySelectorAll(".cad-mesh canvas")].every(c=>{const r=c.getBoundingClientRect();return r.width>0&&r.left>=-1&&r.right<=innerWidth+2})')
        page.screenshot(path=str(output/f'h4c1-{width}-reference.png'))
    page.set_viewport_size(view)
    b.get_by_role('button',name='Очистить модель B',exact=True).click()
    expect(b.locator('canvas')).to_have_count(0)
    expect(a.get_by_test_id('cad-loaded')).to_have_attribute('data-sha',sha_a)
    page.get_by_role('button',name='Текущий узел',exact=True).click()
    expect(page.get_by_test_id('node-stand-sha')).to_have_text(interval_report['sha256'])
    expect(page.get_by_test_id('cad-reference-view')).to_have_count(0)
    work_tab(page,'compare')
    expect(page.get_by_test_id('comparison-sha')).to_have_text(interval_report['sha256'])
    expect(page.get_by_test_id('comparison-workspace').get_by_test_id('compatible-row')).to_have_count(2)
    work_tab(page,'calc')
    with page.expect_download() as exported:page.get_by_role('button',name='Экспорт JSON',exact=True).click()
    check_path=output/'h4c1-unchanged-passport.json';exported.value.save_as(str(check_path))
    assert json.loads(check_path.read_text(encoding='utf-8'))==interval_report
    # H4c2b: use actual files generated by isolated OCCT fixture job.
    # This gate is mandatory for GitHub Actions source and installed-native.
    fixtures=ROOT/'artifacts'/'step-preview'
    if os.environ.get('GITHUB_ACTIONS')=='true' or fixtures.exists():
        work_secondary(page,'stand')
        page.get_by_role('button',name='Справочный CAD',exact=True).click()
        cad=page.get_by_test_id('cad-reference-view');a=cad.get_by_test_id('cad-slot-A');b=cad.get_by_test_id('cad-slot-B')
        for slot,card,stem in [('A',a,'synthetic-ring-box'),('B',b,'synthetic-inch')]:
            meta_path=fixtures/(stem+'.cad.json');source=fixtures/(stem+'.step');glb=fixtures/(stem+'.glb')
            meta=json.loads(meta_path.read_text(encoding='utf-8'))
            assert hashlib.sha256(source.read_bytes()).hexdigest()==meta['step']['sha256']
            assert hashlib.sha256(glb.read_bytes()).hexdigest()==meta['glb']['sha256']
            card.get_by_label('Открыть CAD JSON '+slot,exact=True).set_input_files(str(meta_path))
            expect(card.get_by_test_id('cad-manifest')).to_contain_text('Метаданные загружены')
            expect(card.get_by_label('Источник CAD '+slot,exact=True)).to_have_value(meta['source'])
            expect(card.get_by_label('Ожидаемый SHA CAD '+slot,exact=True)).to_have_value(meta['glb']['sha256'])
            expect(card.get_by_label('Лицензия CAD '+slot,exact=True)).to_be_disabled()
            expect(card.get_by_label('Право локального просмотра CAD '+slot,exact=True)).not_to_be_checked()
            expect(card.get_by_label('Открыть GLB '+slot,exact=True)).to_be_disabled()
            card.get_by_label('Право локального просмотра CAD '+slot,exact=True).check()
            expect(card.get_by_label('Открыть GLB '+slot,exact=True)).to_be_disabled()
            if slot=='A':
                card.get_by_label('Исходный STEP A',exact=True).set_input_files(str(fixtures/'synthetic-inch.step'))
                expect(card.get_by_test_id('cad-error')).to_contain_text('STEP не совпадает')
                expect(card.get_by_label('Открыть GLB A',exact=True)).to_be_disabled()
            card.get_by_label('Исходный STEP '+slot,exact=True).set_input_files(str(source))
            expect(card.get_by_test_id('cad-step')).to_contain_text(meta['step']['sha256'])
            if slot=='A':
                card.get_by_label('Открыть GLB A',exact=True).set_input_files(str(fixtures/'synthetic-inch.glb'))
                expect(card.get_by_test_id('cad-error')).to_contain_text('SHA-256 GLB не совпадает')
                expect(card.locator('canvas')).to_have_count(0)
            card.get_by_label('Открыть GLB '+slot,exact=True).set_input_files(str(glb))
            expect(card.get_by_test_id('cad-manifest-match')).to_be_visible()
            expect(card.get_by_test_id('cad-mesh')).to_have_attribute('data-state','ready')
            expect(card.get_by_test_id('cad-loaded')).to_have_attribute('data-sha',meta['glb']['sha256'])
            canvas=card.locator('canvas')
            before=canvas.screenshot(path=str(output/f'h4c2b-real-step-{slot}.png'))
            rgb=Image.open(BytesIO(before)).convert('RGB');px=list(rgb.getdata())
            assert sum(any(abs(c-d)>12 for c,d in zip(p,px[0])) for p in px)>rgb.width*rgb.height*.03
            card.get_by_label('Разрез CAD '+slot,exact=True).check()
            expect(card.get_by_test_id('cad-cut-active')).to_be_visible()
            after=canvas.screenshot(path=str(output/f'h4c2b-real-step-cut-{slot}.png'));assert before!=after
            card.get_by_label('Разрез CAD '+slot,exact=True).uncheck()
        expect(a.get_by_test_id('cad-manifest-match')).to_be_visible()
        expect(b.get_by_test_id('cad-bounds')).to_have_text('Габариты X × Y × Z: 25,4 × 50,8 × 76,2 мм')
        with page.expect_download() as e:a.get_by_role('button',name='Экспорт сведений CAD A',exact=True).click()
        e.value.save_as(str(output/'h4c2b-export.json'));exported=json.loads((output/'h4c2b-export.json').read_text(encoding='utf-8'))
        assert exported['manifest_match']['byte_hashes_and_mesh_match'] is True
        assert exported['manifest_match']['authenticated'] is False
        assert exported['step_glb_correspondence_verified'] is False and exported['free_volume_calculated'] is False
        # Tampered manifest cannot claim a different mesh or OEM approval.
        a.get_by_role('button',name='Очистить модель A',exact=True).click()
        bad=json.loads((fixtures/'synthetic-ring-box.cad.json').read_text(encoding='utf-8'))
        bad['production_approved']=True
        p=output/'h4c2b-bad-approval.json';p.write_text(json.dumps(bad),encoding='utf-8')
        a.get_by_label('Открыть CAD JSON A',exact=True).set_input_files(str(p))
        expect(a.get_by_test_id('cad-error')).to_contain_text('не может утверждать')
        expect(a.locator('canvas')).to_have_count(0)
        expect(b.get_by_test_id('cad-manifest-match')).to_be_visible()
        page.get_by_role('button',name='Текущий узел',exact=True).click()
        expect(page.get_by_test_id('node-stand-sha')).to_have_text(interval_report['sha256'])
        work_tab(page,'calc')
        with page.expect_download() as e:page.get_by_role('button',name='Экспорт JSON',exact=True).click()
        e.value.save_as(str(output/'h4c2b-unchanged-passport.json'))
        assert json.loads((output/'h4c2b-unchanged-passport.json').read_text(encoding='utf-8'))==interval_report
    # H4c3 local reference index, no inferred match for 22220, and
    # positive library flow with actual unregistered converted fixtures.
    if os.environ.get('GITHUB_ACTIONS')=='true' or fixtures.exists():
        work_secondary(page,'stand')
        page.get_by_role('button',name='Справочный CAD',exact=True).click()
        cad=page.get_by_test_id('cad-reference-view');library=cad.get_by_test_id('cad-library')
        expect(library.get_by_role('heading')).to_contain_text('23')
        library.get_by_text('Все справочные модели (23)',exact=True).click()
        expect(library.get_by_test_id('cad-index-row')).to_have_count(23)
        library.get_by_text('Все справочные модели (23)',exact=True).click()
        a=cad.get_by_test_id('cad-slot-A');b=cad.get_by_test_id('cad-slot-B')
        expect(a.get_by_test_id('cad-context-sha')).to_contain_text(interval_report['sha256'])
        expect(a.get_by_test_id('cad-no-match')).to_be_visible()
        # Multiple-file native dialog semantics exercised by separate real
        # converted fixture group, never mislabelled as original archive.
        files=[str(fixtures/(stem+suffix)) for stem in ('synthetic-ring-box','synthetic-inch') for suffix in ('.step','.glb','.cad.json')]
        library.get_by_label('Файлы библиотеки CAD',exact=True).set_input_files(files)
        expect(library.get_by_test_id('cad-library-count')).to_have_text('Комплектов файлов: 2 · из реестра: 0')
        # Shared actual byte/mesh gate + offscreen WebGL pixel evidence
        # through the installed app itself. No original user CAD in CI.
        batch=library.get_by_test_id('cad-batch-audit')
        expect(batch.get_by_role('button',name='Проверить библиотеку',exact=True)).to_be_disabled()
        batch.get_by_label('Право проверки всей CAD-библиотеки',exact=True).check()
        batch.get_by_role('button',name='Проверить библиотеку',exact=True).click()
        expect(batch.get_by_test_id('cad-audit-summary')).to_be_visible()
        expect(batch.get_by_test_id('cad-audit-registered')).to_have_text('Реестр: геометрия 0/23 · WebGL 0/23')
        batch.get_by_text('Результаты по моделям (2)',exact=True).click()
        expect(batch.get_by_test_id('cad-audit-row')).to_have_count(2)
        # Preserve evidence even when a GPU readback assertion fails.
        with page.expect_download() as e:batch.get_by_role('button',name='Экспорт проверки CAD',exact=True).click()
        e.value.save_as(str(output/'h4c3b-library-audit.json'));audit=json.loads((output/'h4c3b-library-audit.json').read_text(encoding='utf-8'))
        print('H4c3b batch WebGL: '+json.dumps(audit['rows'],ensure_ascii=True),flush=True)
        expect(batch.get_by_test_id('cad-audit-summary')).to_have_text('Геометрия: 2/2 · WebGL: 2/2')
        assert audit['geometry_pass']==audit['render_pass']==2 and audit['registered_render_pass']==0
        assert audit['complete'] and not audit['full_registry_render_pass'] and not audit['human_visual_review'] and not audit['production_approved']
        assert all(len(row['frames'])==2 and all(.01<=f['foreground_fraction']<=.95 and f['submitted_triangles']>0 and f['baseline_uniform'] is True and len(f['baseline_rgba'])==4 for f in row['frames']) for row in audit['rows'])
        expect(a.get_by_label('Право просмотра библиотеки A',exact=True)).not_to_be_checked()
        expect(b.get_by_label('Право просмотра библиотеки B',exact=True)).not_to_be_checked()
        expect(a.locator('canvas')).to_have_count(0)
        expect(b.locator('canvas')).to_have_count(0)
        page.screenshot(path=str(output/'h4c3b-batch-audit.png'))
        for slot,card,stem in [('A',a,'synthetic-ring-box'),('B',b,'synthetic-inch')]:
            card.get_by_label('Модель библиотеки '+slot,exact=True).select_option(stem+'.cad.json')
            expect(card.get_by_role('button',name='Открыть из библиотеки '+slot,exact=True)).to_be_disabled()
            card.get_by_label('Право просмотра библиотеки '+slot,exact=True).check()
            card.get_by_role('button',name='Открыть из библиотеки '+slot,exact=True).click()
            expect(card.get_by_test_id('cad-library-association')).to_contain_text('Локальная модель вне реестра')
            expect(card.get_by_test_id('cad-library-association')).to_contain_text('Нет установленной связи')
            expect(card.get_by_test_id('cad-mesh')).to_have_attribute('data-state','ready')
        expect(a.get_by_test_id('cad-library-association')).to_contain_text(interval_report['sha256'])
        with page.expect_download() as e:a.get_by_role('button',name='Экспорт сведений CAD A',exact=True).click()
        e.value.save_as(str(output/'h4c3-library-association.json'));m=json.loads((output/'h4c3-library-association.json').read_text(encoding='utf-8'))
        assert m['library_association']['asset_id'] is None and m['library_association']['report_sha256']==interval_report['sha256']
        assert m['library_association']['relation'] is None and not m['library_association']['geometry_verified_for_oem']
        page.screenshot(path=str(output/'h4c3-local-library.png'))
        a.get_by_role('button',name='Очистить модель A',exact=True).click()
        expect(b.get_by_test_id('cad-manifest-match')).to_be_visible()
        page.get_by_role('button',name='Текущий узел',exact=True).click()
        expect(page.get_by_test_id('node-stand-sha')).to_have_text(interval_report['sha256'])
        work_tab(page,'calc')
    # Comprehensive navigation/layout regression at the four widths specified
    # in the v2 design. Tables may scroll locally, never the whole document.
    # This is CSS-viewport testing, not actual Windows display/DPI or AMD QA.
    viewport_before=page.viewport_size or page.evaluate('({width:innerWidth,height:innerHeight})')
    screens=[
      ('quick','Калькулятор','Калькулятор смазки'),('home','Проекты','Рабочее место'),('node','Узел','Карточка подшипникового узла'),
      ('grease','Смазка и режим','Смазка и режим работы'),('calc','Методики','Инженерный мультикалькулятор'),('compare','Сравнение','Сравнение результатов'),
      ('stand','3D-стенд','Инженерный 3D-стенд'),('scenarios','Сценарии A/B','Независимые инженерные сценарии A/B'),
      ('sources','Реестр методов','Реестр расчётных методов'),('catalog','Каталоги','Каталоги и свойства'),
      ('archive','Архив расчётов','Воспроизводимые расчёты'),('project','Пакет проекта','Импорт и копии'),
      ('backup','Резервная копия','Резервное копирование архива'),('roadmap','План развития','План развития'),
    ]
    layout_checks=[]
    page_errors=[];page.on('pageerror',lambda exc:page_errors.append(str(exc)))
    def nav_to(id,label,width):
        active=page.locator('aside nav [aria-current="page"]')
        if id in ('node','grease','calc','compare'):
            tab=page.locator('[data-work-tab="'+id+'"]')
            if not tab.count():
                passport=page.get_by_role('button',name='К открытому паспорту',exact=True)
                if passport.is_visible():passport.click()
                else:page.get_by_test_id('continue-calculation').click()
            tab.press('Enter') if width<=520 else tab.click()
            expect(tab).to_have_attribute('aria-current','page')
            return
        if id in ('stand','scenarios'):
            work_secondary(page,id)
            return
        if active.count()==1 and active.get_attribute('data-page')==id:return
        if width<=520:
            menu=page.get_by_role('button',name='Меню разделов',exact=True)
            if menu.get_attribute('aria-expanded')!='true':menu.press('Enter')
            expect(menu).to_have_attribute('aria-expanded','true')
            page.locator('aside nav').get_by_role('button',name=label,exact=True).press('Enter')
        else:
            page.locator('aside nav').get_by_role('button',name=label,exact=True).click()
        expect(page.locator('aside nav [aria-current="page"]')).to_have_attribute('data-page',id)
    for width,height in [(1366,768),(1024,768),(780,920),(390,844)]:
        page.set_viewport_size(dict(width=width,height=height))
        for id,label,heading in screens:
            nav_to(id,label,width)
            expect(page.get_by_role('heading',name=heading,exact=True)).to_be_visible(timeout=30000)
            expect(page.locator('fieldset.workspace')).to_be_enabled(timeout=30000)
            # Work tabs intentionally restore their previous scroll position.
            # Reset only for the viewport evidence, not in application code.
            page.evaluate('window.scrollTo(0,0)')
            page.wait_for_function('document.documentElement.scrollWidth <= innerWidth+2 && Math.abs(window.scrollX)<=1',timeout=10000)
            if id=='stand':
                page.get_by_role('button',name='Текущий узел',exact=True).click()
                expect(page.get_by_test_id('node-stand').locator('canvas')).to_have_count(1)
            if id=='scenarios':
                expect(page.get_by_test_id('scenario-result-A')).to_be_visible()
                expect(page.get_by_test_id('scenario-result-B')).to_be_visible()
            if id=='compare':
                expect(page.get_by_test_id('comparison-sha')).to_have_text(interval_report['sha256'])
                expect(page.get_by_test_id('comparison-workspace').get_by_test_id('compatible-row')).to_have_count(2)
            metrics=page.evaluate("""() => {
              const root=document.documentElement, main=document.querySelector('main');
              const r=main.getBoundingClientRect();
              return {width:innerWidth,height:innerHeight,documentWidth:root.scrollWidth,mainLeft:r.left,mainRight:r.right,scrollY:scrollY,navCount:document.querySelectorAll('nav .nav').length,
                canvases:[...main.querySelectorAll('canvas')].filter(el=>el.getClientRects().length).map(el=>{const b=el.getBoundingClientRect();return {left:b.left,right:b.right,width:b.width};})};
            }""")
            assert metrics['width']==width and metrics['height']==height and metrics['documentWidth']<=width+2,(id,width,metrics)
            assert metrics['navCount']==8 and metrics['mainLeft']>=-1 and metrics['mainRight']<=width+2,(id,width,metrics)
            assert all(c['left']>=-1 and c['right']<=width+2 and c['width']>0 for c in metrics['canvases']),(id,width,metrics)
            layout_checks.append(dict(page=id,**metrics))
            if width in (1366,390) and id in ('home','node','grease','calc','compare','stand','scenarios','sources','project','roadmap'):
                page.screenshot(path=str(output/f'ux7-{width}-{id}.png'),full_page=False)
            if id=='roadmap':
                expect(page.get_by_test_id('future-phase')).to_have_count(4)
                assert [p.get_attribute('data-phase') for p in page.get_by_test_id('future-phase').all()]==['P3','P4','P5','P6']
                expect(page.get_by_test_id('development-roadmap')).to_contain_text('P3 не начат')
                expect(page.get_by_test_id('development-roadmap').get_by_role('button')).to_have_count(1)
            if width==390:
                expect(page.get_by_role('button',name='Меню разделов',exact=True)).to_have_attribute('aria-expanded','false')
            if id=='stand':
                page.get_by_role('button',name='Учебный стенд подачи',exact=True).click()
                expect(page.locator('[data-dose=side]')).to_contain_text('41,4')
                page.wait_for_function('document.documentElement.scrollWidth <= innerWidth+2')
                canvas_bounds=page.locator('main canvas').evaluate_all('(els)=>els.map(el=>{const r=el.getBoundingClientRect();return {left:r.left,right:r.right,width:r.width};})')
                assert len(canvas_bounds)==2 and all(c['left']>=-1 and c['right']<=width+2 and c['width']>0 for c in canvas_bounds),(width,canvas_bounds)
                layout_checks[-1]['teaching_canvases']=canvas_bounds
    page.set_viewport_size(viewport_before)
    assert not page_errors,page_errors
    (output/'ux7-layout-matrix.json').write_text(json.dumps(dict(status='success',kind='CSS viewport regression, not physical display/GPU',checks=layout_checks,page_errors=page_errors),ensure_ascii=False,indent=2),encoding='utf-8')
    assert len(layout_checks)==56
    # Opening help/transfer screens never changes the recovered draft.
    page.get_by_role('button',name='Проекты',exact=True).click()
    expect(page.get_by_label('Название рабочего черновика',exact=True)).to_have_value('QA неполный черновик')
    recent=page.get_by_test_id('recent-passport').first
    expect(recent).to_be_visible()
    digest=recent.locator('small').inner_text().split(' · ')[-1]
    recent.get_by_role('button',name='Открыть недавний паспорт',exact=True).click()
    expect(page.get_by_test_id('snapshot-view')).to_be_visible()
    with page.expect_download() as downloaded:page.get_by_role('button',name='Экспорт JSON',exact=True).click()
    downloaded.value.save_as(str(output/'h5b-recent-passport.json'))
    restored=json.loads((output/'h5b-recent-passport.json').read_text(encoding='utf-8'))
    assert restored['sha256'].startswith(digest),(restored['sha256'],digest)
    page.get_by_role('button',name='Проекты',exact=True).click()
    page.get_by_test_id('continue-calculation').click()
    expect(page.get_by_label('Обозначение',exact=True)).to_have_value('QA-DRAFT-RECOVERY')
    expect(page.get_by_label('B, мм',exact=True)).to_have_value('')
    expect(page.get_by_test_id('draft-autosave')).to_have_attribute('data-state','saved',timeout=30000)
    (output/'result.json').write_text(json.dumps({'status':'success','checks':['startup','Simple calculator default: actual SKF/FILL/NKE with sparse inputs, selected comparison and stale rows, explicit transfer with no invented context','UX v2 six operation paths and blank draft','UX-3 bounded candidate pages, source-blocked selection, operation-specific candidates, selected cards remain visible under no-match/filter, local field and actual inline result status','UX-3 actual initial/renewal/domain/interval/automatic-feed/closed-grease-life short forms','UX-2 shared node editor, exact explicit catalogue selection/no-match, unknown grease, material decisions reset, association mismatch, explicit rebind clears dependent data and saved revision unchanged','explicit tutorial, scope preserves selections, shared vs per-method confirmation invalidation, historical snapshot approvals not inherited','SKF side/ring','report persistence','JSON export/import','tamper reject','catalog revision','exact OEM references and unconfirmed draft, no inferred volume/route','legacy dev1/dev2 replay','handbook Klüber volume','assembly side/ring paths and independent capacities','different route render','responsive fit wide/narrow: viewport bounds, actual bitmap resize, occupancy and visible feed pixels','independent immutable A/B scenarios (bare vs split, installed vs plugged) + export/import','NKE designation mismatch rejection, sweep through Python core and exact re-import','portable project with nested verification, tamper rejection and study restore','XLSX five-sheet export','offline searchable PDF with exact passport SHA and Cyrillic','calendar interval/PPR, discrete counts and reimport','plugged inlet rejects calculation','assembly catalogue revision','TDS range and unknown density','catalog batch export/import/dedup','Three.js scenes','cutaway change','play/pause and actual WebGL2 context/frame diagnostics JSON','stand persistence','full logical backup preview, idempotent merge, tamper rejection','UX-4 all 100 library IDs, paging, independent review/evidence filters, combined family/operation, exact source and parameter card, blocked selection','UX-4 immutable browsing, explicit new selection, filtered selection and historical read-only','UX-5 separate comparison uses report groups and exact SHA; current-node scene vs teaching stand','UX-5 linked real 3D camera/cut and independent scenarios; explicit copy resets approvals, pair unchanged','UX-6 immutable history, active draft recovery, named checkpoint and portable draft, reload and tamper rejection','UX-7 positive compatible SKF/SNR interval graph excludes NKE resource; original HTML/CSV SHA and methods','UX-7 historical catalogue apply guards and stand-only package preserves independent draft from history and edit mode','P2 handoff four work tabs without sidebar duplicates, separate grease/rpm/T, six method purposes, real result visible at 1366 and 390','H3 one focused method editor, independent browse of all 100 cards, single-method passport and visible result at wide/narrow widths','H3 NKE exact coefficients and mismatch; SKF/fill provenance, comma/empty and density preflight link with original arithmetic','H2 exact UCP205 and two SNL528 OEM rows: preview before apply, shaft vs bore, reverse search, no match, atomic route/volume reset and grease/mode preserved','H2-C1 656 separate standard dimensions, 30205 T/B/C preview and explicit apply, no CAD required, unbound route/volumes cleared, unknown suffix and family bounded search','H2-C2 SNL520 direct 100/100 vs adapter 90/100, reverse sleeve and bearing search, independent seals, explicit apply clears old route/volumes without CAD','H2-C2b exact SKF SNL518 metric row, NTN/SNR independent component search, 34.1 vs 34 mm inner widths, explicit apply and quarantine no-match','H2-C2c exact FAG SNV160 kit and distinct SES housing-only reference; nullable fill/ports, no inferred assembly, apply clears old volumes/routes','H4a independent comparison flags, persisted draft flags without results, source-bound filtered groups, stale route invalidation and recalculation','H4b audited RPM-independent calibration arithmetic, strict stale reasons, no active passport/3D/chart reuse and focused recomputation','H4c1 local GLB geometry bytes and actual WebGL pixels, independent references A/B, SHA and STEP provenance-only, rejection of external/invalid assets, responsive and original passport unchanged','H4c2b isolated OCCT converted STEP fixtures with manifest hash/size/geometry validation, independent visual clipping A/B and unchanged passport','H4c3 local CAD library index (23), no inferred exact OEM, multiple-file converted fixtures and original passport context, independent A/B','H4c3b shared geometry audit, actual two-view WebGL pixels, independent local rights and explicit non-production export','H5a responsive selected comparison with real column/cell bounds, exact values and unchanged stale/source state at four widths','H5b same-session working tab/filter/focus/scroll return, direct 3D and Home paths, mobile list position and direct immutable recent passport','H5c source-bound RPM audit of 100 methods and old Q-RENEW balance scalar only, density invalidation and no revival or 3D','H5c bounded temperature old calibration arithmetic, unknown and exceeded material bounds stale, unchanged original SHA and no new passport','H5c exact bearing dimension reason, conservative stale even for unchanged scalar, original evidence and no automatic revival','H5c assembly route reason, restricted comparison-result stand and no stale 3D access','P2-FINAL-FIX: two SKF result values and input overviews unobstructed at four viewport widths; actual hit tests and source-bound comparison reasons; B 46 to 50 invalidates both rows, actual 45/18 g and exact saved passport replay','UX-7 plus simple calculator and grease: all 14 screens at four CSS widths (56 checks), keyboard navigation, plan and transfer hub; no document overflow or JS page errors']},ensure_ascii=False,indent=2),encoding='utf-8')


def prepare_quick_restart(page,output):
    # Separate quick recovery, full draft and immutable passports remain untouched.
    page.get_by_role('button',name='Калькулятор',exact=True).click()
    q=page.get_by_test_id('simple-calculator')
    obj=q.get_by_test_id('quick-object')
    if obj.get_attribute('open') is None:obj.locator('summary').first.click()
    q.get_by_label('Объект смазывания').select_option('split')
    h=q.get_by_test_id('simple-housing-reference')
    if h.get_attribute('open') is None:h.locator('summary').click()
    h.get_by_label('Поиск обозначения в справочнике').fill('QA-QUICK-HOUSING')
    h.locator('[data-reference-id^="user:"]').click()
    h.get_by_test_id('apply-reference-object').click()
    h.locator('summary').click()
    q.get_by_label('Методика калькулятора').select_option('Q-FILL')
    g=q.get_by_test_id('quick-material')
    if g.get_attribute('open') is None:g.locator('summary').first.click()
    g.get_by_label('Поиск смазки в калькуляторе').fill('QA quick material')
    opt=g.get_by_label('Карточка смазки в калькуляторе').locator('option').filter(has_text='QA quick material').get_attribute('value')
    g.get_by_label('Карточка смазки в калькуляторе').select_option(opt)
    g.get_by_role('button',name='Использовать смазку',exact=True).click()
    q.locator('[data-simple-local="capacity"] input').fill('10')
    q.locator('[data-simple-local="fraction"] input').fill('')
    expect(q.get_by_test_id('simple-result')).to_have_count(0)
    expect(q.get_by_test_id('quick-draft-autosave')).to_have_attribute('data-state','saved',timeout=45000)
    page.screenshot(path=str(output/'quick-incomplete-saved.png'))

def verify_quick_restart(page,output):
    q=page.get_by_test_id('simple-calculator')
    expect(q.get_by_test_id('quick-draft-autosave')).to_have_attribute('data-state','saved',timeout=45000)
    expect(q.get_by_label('Методика калькулятора')).to_have_value('Q-FILL',timeout=45000)
    expect(q.get_by_label('Объект смазывания')).to_have_value('split')
    expect(q.get_by_test_id('quick-bearing-name')).to_contain_text('QA-QUICK-6205')
    expect(q.get_by_test_id('quick-object')).to_contain_text('QA-QUICK-HOUSING')
    obj=q.get_by_test_id('quick-object')
    if obj.get_attribute('open') is None:obj.locator('summary').first.click()
    expect(q.locator('[data-simple-input="density"] input')).to_have_value('0.92')
    expect(q.locator('[data-simple-local="capacity"] input')).to_have_value('10')
    expect(q.locator('[data-simple-local="fraction"] input')).to_have_value('')
    expect(q.get_by_test_id('simple-result')).to_have_count(0)
    expect(q.locator('[data-testid=simple-compare-row][data-state=current]')).to_have_count(0)
    g=q.get_by_test_id('quick-material');g.locator('summary').first.click()
    expect(g.get_by_test_id('quick-grease-selected')).to_contain_text('QA quick material')
    q.locator('[data-simple-local="fraction"] input').fill('30')
    q.get_by_role('button',name='Рассчитать',exact=True).click()
    expect(q.get_by_test_id('simple-result-value')).to_have_text('2,76 г')
    page.screenshot(path=str(output/'quick-restarted.png'))
    (output/'quick-restart.json').write_text(json.dumps({'status':'success','method':'Q-FILL','density':0.92,'volume':10,'fraction_after_restart':30,'value_g':2.76,'prior_result_restored':False},ensure_ascii=False),encoding='utf-8')

def capture_failure(page,output):
    # Preserve the actual exception before any diagnostics (a hung renderer
    # must not replace the first failure with a screenshot timeout).
    (output/'failure-traceback.txt').write_text(traceback.format_exc(),encoding='utf-8')
    print(traceback.format_exc(),flush=True)
    for name,fn in [('html',lambda:(output/'failure.html').write_text(page.content(),encoding='utf-8')),
                    ('screenshot',lambda:page.screenshot(path=str(output/'failure.png'),timeout=8000))]:
        try:fn()
        except Exception as e:print('Diagnostic '+name+' failed: '+str(e),flush=True)

def run(exe,output):
    output=output.resolve();output.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='tribolab-qa-',ignore_cleanup_errors=bool(exe)) as temp:
        env=os.environ.copy();env['PYTHONPATH']=str(ROOT/'engine');env['PYTHONUTF8']='1'
        port=free_port();flags=''
        if exe:
            flags=f'--remote-debugging-port={port} --remote-debugging-address=127.0.0.1 --use-angle=swiftshader --enable-unsafe-swiftshader'
            env['WEBVIEW2_ADDITIONAL_BROWSER_ARGUMENTS']=flags;env['WEBVIEW2_USER_DATA_FOLDER']=str(Path(temp)/'webview')
            args=[str(exe.resolve())]
        else:
            args=[sys.executable,'-m','tribolab.local_app','--no-browser','--db',str(Path(temp)/'кириллица'/'projects.sqlite3'),'--port',str(port)]
        with webview_policy(exe,flags), (output/'process.log').open('wb') as log:
            child=subprocess.Popen(args,cwd=ROOT,env=env,stdout=log,stderr=subprocess.STDOUT)
            try:
                with sync_playwright() as pw:
                    if exe:
                        deadline=time.monotonic()+120;browser=None;last_error='No attempt';endpoint=None
                        while time.monotonic()<deadline:
                            if child.poll() is not None:raise RuntimeError('Native app exited early: '+str(child.returncode))
                            try:
                                endpoint=diagnostic_endpoint(port)
                                browser=pw.chromium.connect_over_cdp(f'http://127.0.0.1:{port}',timeout=5000);break
                            except Exception as e:last_error=str(e);time.sleep(1)
                        (output/'cdp-status.json').write_text(json.dumps({'port':port,'endpoint':endpoint,'last_error':last_error,'connected':browser is not None},ensure_ascii=False,indent=2),encoding='utf-8')
                        if browser is None:
                            # Inspect only the WebView2 processes from this disposable profile.
                            diag=subprocess.run(['powershell','-NoProfile','-Command',"Get-CimInstance Win32_Process -Filter \"Name='msedgewebview2.exe'\" | Where-Object { $_.CommandLine -like '*tribolab-qa-*' } | Select-Object ProcessId,CommandLine | ConvertTo-Json -Compress"],stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=20,check=False)
                            (output/'webview-processes.txt').write_bytes(diag.stdout)
                            raise RuntimeError('WebView2 CDP unavailable: '+last_error[:1000])
                        ctx=browser.contexts[0];page=ctx.pages[0] if ctx.pages else ctx.wait_for_event('page',timeout=20000)
                        expect(page.get_by_role('status')).to_contain_text('stdio',timeout=45000)
                    else:
                        deadline=time.monotonic()+15
                        while time.monotonic()<deadline:
                            try:
                                with socket.create_connection(('127.0.0.1',port),timeout=.5):break
                            except OSError:time.sleep(.2)
                        browser=pw.chromium.launch(headless=True,args=['--use-angle=swiftshader','--enable-unsafe-swiftshader','--no-sandbox']);page=browser.new_page(viewport={'width':1440,'height':1000},accept_downloads=True);page.goto(f'http://127.0.0.1:{port}/workspace/');expect(page.get_by_role('status')).to_contain_text('HTTP',timeout=30000)
                    try:
                        scenario(page,output)
                        prepare_quick_restart(page,output)
                        if not exe:
                            page.reload()
                            verify_quick_restart(page,output)
                    except Exception:
                        capture_failure(page,output)
                        raise
                    finally:browser.close()
            finally:
                if child.poll() is None:
                    if exe:subprocess.run(['taskkill','/PID',str(child.pid),'/T','/F'],stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=20,check=False)
                    else:child.terminate()
                try:child.wait(timeout=10)
                except subprocess.TimeoutExpired:child.kill();child.wait()

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--exe',type=Path);p.add_argument('--output',type=Path,required=True);a=p.parse_args();run(a.exe,a.output)
