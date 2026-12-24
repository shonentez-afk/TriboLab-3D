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

# DEV7: the same E2E inputs, with actual group/scope navigation.
METHOD_GROUPS=json.loads((ROOT/'apps/desktop/src/method_group_map.json').read_text(encoding='utf-8'))

def choose_calculator_task(q,key):
    # Specialist tasks are available inline, but folded by default.
    button=q.locator('[data-task="'+key+'"]')
    if not button.is_visible():
        toggle=q.get_by_test_id('dev97-special-toggle')
        expect(toggle).to_have_attribute('aria-expanded','false')
        toggle.click()
        expect(toggle).to_have_attribute('aria-expanded','true')
    expect(button).to_be_visible()
    button.click()
    expect(button).to_have_attribute('aria-pressed','true')

def choose_calculator_method(select,mid):
    q=select.locator('xpath=ancestor::section[@data-testid="simple-calculator"]')
    group=q.get_by_test_id('dev7-method-filter')
    if group.count() and (group.get_attribute('data-group')!=METHOD_GROUPS[mid] or q.get_by_test_id('dev7-browse-notice').count() or not select.locator('option[value="'+mid+'"]').count()):
        choose_calculator_task(q,METHOD_GROUPS[mid])
        expect(select.locator('option[value="'+mid+'"]')).to_have_count(1)
    select.select_option(mid)

def open_lab_context(lab):
    toggle=lab.get_by_test_id('dev7-lab-context-toggle')
    if toggle.count() and toggle.get_attribute('aria-expanded')=='false':
        toggle.click()

def choose_physical(lab,key):
    lab.get_by_test_id('dev7-physical-tools').locator('[data-physical="'+key+'"]').click()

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
        # A synthetic positive service condition is explicit; never infer OEM approval
        # from a numerical result or a bearing's dimensions.
        service=q.get_by_test_id('mechanic-service-check')
        service.get_by_label('Обслуживаемость для обслуживания').select_option('yes')
        construction=service.get_by_label('Исполнение для обслуживания')
        if construction.input_value()=='unknown':construction.select_option('open')
        if select.input_value() in ('Q-SKF-SIDE','Q-SKF-RING'):
            service.get_by_label('Путь подачи для обслуживания').select_option('ring' if select.input_value()=='Q-SKF-RING' else 'side')
        q.get_by_role('button',name='Рассчитать',exact=True).click()
        expect(q.get_by_test_id('simple-result')).to_have_attribute('data-status','arithmetic')
        expect(q.get_by_test_id('simple-result-value')).to_have_text(value)
    # Fresh startup manual path: no bearing, housing or grease required.
    expect(q.get_by_test_id('method-scope')).to_contain_text('Подшипник')
    expect(q.get_by_label('Объект смазывания')).to_have_value('bare')
    obj=q.get_by_test_id('quick-object')
    expect(obj).not_to_have_attribute('open','')
    expect(obj.locator('summary').first).to_contain_text('Ручной ввод и дополнительные настройки')
    expect(q.get_by_test_id('quick-primary')).to_be_visible()
    expect(q.get_by_label('Поиск в калькуляторе')).not_to_be_visible()
    expect(q.get_by_test_id('method-picker')).not_to_be_visible()
    expect(q.locator('.simple-result-actions input[type=checkbox]')).to_have_count(0)
    expect(q.get_by_label('Найти узел или подшипник')).to_be_visible()
    expect(q.get_by_test_id('quick-grease-selected')).to_have_count(0)
    expect(q.get_by_test_id('quick-bearing-name')).to_have_text('Ручной ввод')
    # The first manual calculation is deliberately NOT a maintenance dose.
    expect(q.get_by_test_id('mechanic-task').locator('[data-task="relube"]')).to_have_attribute('aria-pressed','true')
    enter('outer_mm',180);enter('width_mm',46)
    q.get_by_role('button',name='Рассчитать',exact=True).click()
    expect(q.get_by_test_id('simple-result')).to_have_attribute('data-status','arithmetic')
    expect(q.get_by_test_id('simple-result-value')).to_have_text('Доза не назначена')
    expect(q.get_by_test_id('mechanic-dose-blocked')).to_contain_text('Не подтверждена обслуживаемость')
    page.screenshot(path=str(output/'mechanic-before-confirmation.png'),full_page=True)
    calc('41,4 г')
    expect(q.get_by_test_id('simple-substitution')).to_have_text('0,005 × 180 × 46 = 41,4 г')
    # First screen, without opening catalogue, object or result details.
    original_view=page.viewport_size or page.evaluate('({width:innerWidth,height:innerHeight})')
    first_screen=[]
    for w,h in [(1280,720),(1440,900)]:
        page.set_viewport_size(dict(width=w,height=h))
        page.evaluate('window.scrollTo(0,0)')
        info=page.evaluate("""() => {const sel=['[aria-label="Методика калькулятора"]','[data-simple-input="outer_mm"] input','[data-simple-input="width_mm"] input','.simple-calculate','[data-testid="simple-result-value"]','[data-testid="simple-compare-toggle"]'];return {width:innerWidth,height:innerHeight,rects:sel.map(s=>{const r=document.querySelector(s).getBoundingClientRect();return {selector:s,top:r.top,bottom:r.bottom,left:r.left,right:r.right}})}}""")
        # Task selection is now the primary screen. The method, fields, and
        # numerical result legitimately require scrolling (not hidden controls).
        assert page.get_by_test_id('mechanic-task').locator('[data-task="relube"]').count()==1
        first_screen.append(info)
        page.screenshot(path=str(output/('quick-first-'+str(w)+'x'+str(h)+'.png')),full_page=True)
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
    # Real catalogue path: select the exact complete node from the front page.
    # No manual geometry, no second CAD selection and no advanced panel.
    front=q.get_by_test_id('quick-node-picker')
    v=q.get_by_test_id('quick-scene')
    search=front.get_by_label('Найти узел или подшипник')
    cad=v.get_by_test_id('quick-exact-cad')
    # A standard bearing with dimensions alone must not get a CAD marker.
    search.fill('30205')
    plain=front.locator('[data-node-group="30205"]')
    expect(plain).to_have_count(1)
    expect(plain).to_have_attribute('data-node-has-cad','false')
    expect(plain.get_by_test_id('quick-3d-badge')).to_have_count(0)
    # Open bearing registry must be discoverable without entering another menu.
    search.fill('6205')
    open_group=front.locator('[data-node-group="6205"]')
    expect(open_group).to_have_attribute('data-node-has-cad','true')
    expect(open_group.get_by_test_id('quick-3d-badge').first).to_be_visible()
    page.screenshot(path=str(output/'front-search-3d-bearing.png'))
    def pick_node(term,key,shaft,d,D,B,adapter,seal):
        search.fill(term)
        if term=='SNL 520-617':
            group=front.locator('[data-node-group="snl520617"]')
            expect(group).to_have_count(1)
            expect(group.locator('[data-node-mount]')).to_have_count(6)
            expect(group.locator('[data-node-choice^="SKF:"]')).to_have_count(10)
            expect(group).to_have_attribute('data-node-has-cad','true')
            expect(group.get_by_test_id('quick-3d-badge').first).to_be_visible()
            expect(group.locator('[data-node-mount] [data-testid="quick-3d-badge"]')).to_have_count(6)
            page.screenshot(path=str(output/'front-search-3d-housing.png'))
        choice=front.locator('[data-node-choice="'+key+'"]')
        expect(choice).to_have_attribute('data-node-has-cad','true')
        choice.click()
        expect(v.get_by_test_id('quick-cad-select')).to_have_count(0)
        expect(search).to_have_value('')
        expect(obj).not_to_have_attribute('open','')
        expect(v).to_have_attribute('data-bore-mm',str(d))
        expect(v).to_have_attribute('data-outer-mm',str(D))
        expect(v).to_have_attribute('data-width',str(B))
        expect(q.locator('[data-simple-input="outer_mm"] input')).to_have_value(str(D))
        expect(q.locator('[data-simple-input="width_mm"] input')).to_have_value(str(B))
        expect(cad).to_have_attribute('data-cad-key',key)
        expect(cad).to_have_attribute('data-shaft',str(shaft))
        expect(cad).to_have_attribute('data-adapter',adapter)
        expect(cad).to_have_attribute('data-seal',seal)
        expect(cad).to_have_attribute('data-state','ready',timeout=30000)
        expect(cad.get_by_test_id('cad-mesh')).to_have_attribute('data-state','ready',timeout=30000)
        expect(cad.locator('canvas')).to_be_visible()
    pick_node('SNL 520-617','SKF:SNL520_617__B22220_E:TSN220L_SNL520_617_100',100,100,180,46,'','TSN 220 L')
    gfront=q.get_by_test_id('quick-material')
    gfront.locator('summary').first.click()
    gfront.get_by_label('Поиск смазки в калькуляторе').fill('Shell Gadus S2 V220 2')
    gfront.get_by_label('Карточка смазки в калькуляторе').select_option(label='Shell Gadus S2 V220 2 · Встроенная карточка')
    gfront.locator('summary').first.click()
    calc('41,4 г')
    assert_unoccluded(page,'[data-testid=simple-result-value]')
    page.screenshot(path=str(output/'front-snl-direct.png'))
    pick_node('SNL 520-617','SKF:SNL520_617__B22220_EK:TSN520L_SNL520_617_90',90,100,180,46,'H 320','TSN 520 L')
    expect(gfront.locator('summary').first).to_contain_text('Shell Gadus S2 V220 2')
    calc('41,4 г')
    page.screenshot(path=str(output/'front-snl-sleeve.png'))
    pick_node('UCP205','JTEKT:P205:UCP205:direct:25',25,25,52,34.1,'','')
    expect(front.get_by_test_id('quick-node-current')).not_to_contain_text('JTEKT')
    # A geometric formula remains available only as training arithmetic.
    service=q.get_by_test_id('mechanic-service-check')
    service.get_by_label('Обслуживаемость для обслуживания').select_option('yes')
    service.get_by_label('Путь подачи для обслуживания').select_option('ring')
    q.get_by_role('button',name='Рассчитать',exact=True).click()
    expect(q.get_by_test_id('simple-result-value')).to_have_text('Доза не назначена')
    expect(service.get_by_label('Путь подачи для обслуживания').locator('option[value=side]')).to_have_count(0)
    page.screenshot(path=str(output/'front-ucp205.png'))
    pick_node('UKP205','JTEKT:P205:UKP205:H2305X:20',20,25,52,24,'H2305X','')
    service.get_by_label('Обслуживаемость для обслуживания').select_option('yes')
    service.get_by_label('Путь подачи для обслуживания').select_option('side')
    q.get_by_role('button',name='Рассчитать',exact=True).click()
    expect(q.get_by_test_id('simple-result-value')).to_have_text('Доза не назначена')
    page.screenshot(path=str(output/'front-ukp205.png'))
    gfront.locator('summary').first.click()
    gfront.get_by_role('button',name='Снять выбор смазки',exact=True).click()
    gfront.locator('summary').first.click()
    obj.locator('summary').first.click()
    q.get_by_label('Объект смазывания',exact=True).select_option('bare')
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
    q.get_by_text('Расширенный поиск методик',exact=True).click()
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
    q.get_by_text('Расширенный поиск методик',exact=True).click()
    working=q.get_by_test_id('working-sensitivity')
    working.locator('summary').first.click()
    expect(working).to_contain_text('Размеры и полости фиксированы')
    expect(working.get_by_label('Параметр графика')).to_have_count(0)
    working.locator('summary').first.click()
    # Preserve the old numerical sweep regression, now explicitly teaching.
    source=q.get_by_test_id('simple-source')
    source.locator('summary').first.click()
    source.get_by_test_id('guide-example').locator('summary').first.click()
    graph=source.get_by_test_id('teaching-sensitivity')
    graph.locator('summary').first.click()
    expect(graph).to_contain_text('не являются каталожным рядом')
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
    source.get_by_test_id('guide-example').locator('summary').first.click()
    source.locator('summary').first.click()
    expect(q.get_by_test_id('simple-substitution')).to_have_text('0,005 × 180 × 46 = 41,4 г')
    q.get_by_test_id('simple-source').locator('summary').first.click()
    expect(q.get_by_test_id('guide-fields')).to_contain_text('Наружный диаметр')
    q.get_by_test_id('guide-example').get_by_text('Учебный пример с расчётом',exact=True).click()
    expect(q.get_by_test_id('guide-example')).to_contain_text('41,4 г')
    q.get_by_test_id('simple-source').locator('summary').first.click()
    expect(q.get_by_test_id('simple-source')).not_to_have_attribute('open','')
    q.get_by_role('button',name='Сравнить результат',exact=True).click()
    choose_calculator_method(select,'Q-SKF-RING')
    expect(q.locator('[data-simple-input="outer_mm"] input')).to_have_value('180')
    expect(q.locator('[data-simple-input="width_mm"] input')).to_have_value('46')
    calc('16,56 г')
    q.get_by_role('button',name='Сравнить результат',exact=True).click()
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
    choose_calculator_method(select,'Q-SKF-SIDE')
    q.get_by_test_id('mechanic-service-check').get_by_label('Путь подачи для обслуживания').select_option('side')
    expect(q.get_by_test_id('simple-result-value')).to_have_text('41,4 г')
    q.get_by_role('button',name='Сравнить результат',exact=True).click()
    choose_calculator_method(select,'Q-SKF-RING')
    q.get_by_test_id('mechanic-service-check').get_by_label('Путь подачи для обслуживания').select_option('ring')
    expect(q.get_by_test_id('simple-compare-row')).to_have_count(2)
    # Both selected cards should fit the same row at desktop widths.
    rects=q.get_by_test_id('simple-compare-row').evaluate_all('(rows)=>rows.map(e=>{const r=e.getBoundingClientRect();return {top:r.top,left:r.left,right:r.right}})')
    assert abs(rects[0]['top']-rects[1]['top'])<2 and rects[0]['right']<=rects[1]['left'],rects
    enter('width_mm',50)
    expect(q.locator('[data-testid=simple-compare-row][data-state=stale]')).to_have_count(2)
    expect(q.get_by_test_id('simple-result')).to_have_count(0)
    calc('18 г')
    choose_calculator_method(select,'Q-FILL')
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
    expect(q.locator('[data-simple-input="density"] input')).to_have_value('1')
    expect(grease.get_by_test_id('gadus-evidence')).to_contain_text('15 °C')
    expect(grease.get_by_test_id('quick-material-active')).to_contain_text('Shell Gadus S2 V220 2')
    calc('3 г')
    grease.get_by_label('Поиск смазки в калькуляторе').fill('Gadus S2 V220AC 1,5')
    expect(grease.get_by_test_id('quick-material-active')).to_contain_text('Shell Gadus S2 V220 2')
    expect(q.locator('[data-simple-input="density"] input')).to_have_value('1')
    grease.get_by_label('Карточка смазки в калькуляторе').select_option(label='Shell Gadus S2 V220AC 1.5 · Встроенная карточка')
    expect(q.locator('[data-simple-input="density"] input')).to_have_value('')
    expect(grease.get_by_test_id('quick-grease-selected')).to_contain_text('1.5 (по маркировке / источнику)')
    # Non-bearing-only products must not be in the built-in selection at all.
    for term in ('OGMS','S4 OG Multi-Season','Wirerope','High Speed Coupling','S2 A320 2','Fifth Wheel'):
        grease.get_by_label('Поиск смазки в калькуляторе').fill(term)
        expect(grease.get_by_label('Карточка смазки в калькуляторе').locator('option')).to_have_count(1)
    grease.get_by_label('Поиск смазки в калькуляторе').fill('S5 V42P 2,5')
    grease.get_by_label('Карточка смазки в калькуляторе').select_option(label='Shell Gadus S5 V42P 2.5 · Встроенная карточка')
    expect(grease.get_by_test_id('gadus-evidence')).to_contain_text('Подшипники')
    expect(q.locator('[data-simple-input="density"] input')).to_have_value('')
    grease.get_by_label('Поиск смазки в калькуляторе').fill('Mobilith SHC 220')
    grease.get_by_label('Карточка смазки в калькуляторе').select_option(label='Mobilith SHC 220 — web 2026-12-03 · Встроенная карточка')
    expect(grease.get_by_test_id('quick-grease-selected')).to_contain_text('30,3')
    expect(q.locator('[data-simple-input="density"] input')).to_have_value('')
    grease.get_by_label('Поиск смазки в калькуляторе').fill('LGHP 2')
    grease.get_by_label('Карточка смазки в калькуляторе').select_option(label='SKF LGHP 2 — web 2026-12-01 · Встроенная карточка')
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
    # User revisions preserve numerical geometry, not an invented CAD model.
    expect(v).to_have_attribute('data-ready','false')
    expect(v).to_have_attribute('data-geometry','NONE')
    expect(v).to_have_attribute('data-bore-mm','25')
    expect(v).to_have_attribute('data-outer-mm','52')
    expect(v).to_have_attribute('data-width','15')
    unavailable=v.get_by_test_id('quick-cad-unavailable')
    expect(unavailable).to_contain_text('3D-модель недоступна')
    expect(unavailable).to_contain_text('Расчёт доступен без 3D')
    expect(v.get_by_test_id('quick-cad-select')).to_have_count(0)
    expect(v.locator('canvas')).to_have_count(0)
    q.get_by_test_id('simple-housing-reference').locator('summary').click()
    choose_calculator_method(select,'Q-SKF-SIDE')
    expect(q.locator('[data-simple-input="outer_mm"] input')).to_have_value('52')
    expect(q.locator('[data-simple-input="width_mm"] input')).to_have_value('15')
    calc('3,9 г')
    expect(q.get_by_test_id('simple-substitution')).to_have_text('0,005 × 52 × 15 = 3,9 г')
    assert_unoccluded(page,'[data-testid=simple-result-value]')
    page.screenshot(path=str(output/'quick-user-housing-result.png'))
    unavailable.scroll_into_view_if_needed()
    page.screenshot(path=str(output/'quick-user-housing-no-cad.png'))
    choose_calculator_method(select,'Q-SKF-RING')
    calc('1,56 г')
    expect(q.get_by_test_id('simple-substitution')).to_have_text('0,002 × 52 × 15 = 1,56 г')
    # Earlier selected comparison flags remain; the current values must be
    # computed without any CAD and unrelated methods must not appear.
    cmp=q.get_by_test_id('simple-comparison')
    expect(cmp.get_by_test_id('simple-compare-row')).to_have_count(2)
    for mid,value in [('Q-SKF-SIDE','3,9 г'),('Q-SKF-RING','1,56 г')]:
        row=cmp.locator('[data-method-id="'+mid+'"]')
        expect(row).to_have_attribute('data-state','current')
        expect(row.get_by_test_id('simple-compare-value')).to_have_text(value)
    expect(v.locator('canvas')).to_have_count(0)
    expect(unavailable).to_contain_text('3D-модель недоступна')
    cmp.scroll_into_view_if_needed()
    page.screenshot(path=str(output/'quick-user-housing-comparison.png'))
    (output/'quick-user-housing.json').write_text(json.dumps({'status':'success','housing':'QA-QUICK-HOUSING','bearing':'QA-QUICK-6205','dimensions_mm':[25,52,15],'geometry':'NONE','selected_methods':{'Q-SKF-SIDE':3.9,'Q-SKF-RING':1.56}},ensure_ascii=False,indent=2),encoding='utf-8')
    q.get_by_label('Объект смазывания',exact=True).select_option('bare')
    q.get_by_test_id('simple-bearing-reference').locator('summary').click()
    refs.get_by_label('Поиск обозначения в справочнике').fill('QA-QUICK-6205')
    refs.locator('[data-reference-id^="user:"]').click()
    refs.get_by_test_id('apply-reference-bearing').click()
    expect(q.get_by_test_id('quick-bearing-name')).to_contain_text('QA-QUICK-6205')
    q.get_by_test_id('simple-bearing-reference').locator('summary').click()
    choose_calculator_method(select,'T-NKE-LIFE')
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
    choose_calculator_method(select,'Q-OEM-INITIAL')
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
    expect(grease.get_by_test_id('quick-grease-selected')).to_contain_text('Shell Gadus S2 V220 2')
    calc('80 г')
    page.screenshot(path=str(output/'quick-catalogue-material.png'))
    expect(v).to_have_attribute('data-housing-fill','')
    expect(v).to_have_attribute('data-bearing-fill','')
    grease.get_by_role('button',name='Снять выбор смазки',exact=True).click()
    grease.locator('summary').first.click()
    # Real catalogue GLB in the same calculator, not a separate demo viewer.
    q.get_by_label('Объект смазывания',exact=True).select_option('bare')
    choose_calculator_method(select,'Q-SKF-SIDE')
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
    direct_key='SKF:SNL520_617__B22220_E:none'
    direct_seal_key='SKF:SNL520_617__B22220_E:TSN220L_SNL520_617_100'
    sleeve_key='SKF:SNL520_617__B22220_EK:TSN520L_SNL520_617_90'
    sleeve_none_key='SKF:SNL520_617__B22220_EK:none'
    def exact_options(keys):
        expect(choose_cad.locator('option')).to_have_count(len(keys)+1)
        for key in keys:
            expect(choose_cad.locator('option[value="'+key+'"]')).to_have_count(1)
        assert set(choose_cad.locator('option').evaluate_all('(els)=>els.map(e=>e.value)'))=={'',*keys}
    exact_options([direct_key,direct_seal_key])
    def confirm_cad(key,shaft,adapter,seal):
        # The manual geometry editor invalidates physical identity. Confirm the
        # synthetic open/serviceable fixture BEFORE selecting an exact CAD choice.
        # Changing construction afterwards legitimately clears the manual model.
        confirm_fixture_service_route(q,'side')
        expect(q.get_by_test_id('mechanic-service-check').get_by_label('Исполнение для обслуживания')).to_have_value('open')
        choose_cad.select_option(key)
        expect(cad).to_have_attribute('data-cad-key',key)
        expect(cad).to_have_attribute('data-state','ready',timeout=30000)
        expect(cad.get_by_test_id('cad-mesh')).to_have_attribute('data-state','ready',timeout=30000)
        expect(cad).to_have_attribute('data-shaft',str(shaft))
        expect(cad).to_have_attribute('data-adapter',adapter)
        expect(cad).to_have_attribute('data-seal',seal)
        expect(cad.locator('canvas')).to_be_visible()
    confirm_cad(direct_key,100,'','')
    expect(cad).to_contain_text('22220 E · SNL 520-617 · вал Ø100 мм · без втулки')
    calc('41,4 г')
    expect(cad).to_have_attribute('data-cad-key',direct_key)
    expect(cad.get_by_test_id('cad-mesh')).to_have_attribute('data-state','ready',timeout=30000)
    cad.get_by_test_id('cad-mesh').scroll_into_view_if_needed()
    page.screenshot(path=str(output/'snl520-direct-100.png'))
    confirm_cad(direct_seal_key,100,'','TSN 220 L')
    cad.get_by_test_id('cad-mesh').scroll_into_view_if_needed()
    page.screenshot(path=str(output/'snl520-direct-100-tsn220l.png'))
    manual.get_by_label('Обозначение для 3D').fill('22220 EK')
    expect(choose_cad).to_have_value('')
    expect(v.locator('canvas')).to_have_count(0)
    exact_options([sleeve_none_key,sleeve_key])
    # Simulate one transient transport failure on the exact housing resource.
    page.evaluate("""() => {window.__qaOriginalFetch=window.fetch;window.__qaCadAttempts=0;window.fetch=function(input,init){if(String(input).endsWith('/SNL520_617.glb')&&++window.__qaCadAttempts===1)return Promise.reject(new TypeError('QA transient transport failure'));return window.__qaOriginalFetch.call(this,input,init)}}""")
    try:
        confirm_cad(sleeve_key,90,'H 320','TSN 520 L')
        assert page.evaluate('window.__qaCadAttempts')>=2
    finally:
        page.evaluate("() => {window.fetch=window.__qaOriginalFetch;delete window.__qaOriginalFetch;delete window.__qaCadAttempts}")
    expect(cad).to_contain_text('22220 EK · SNL 520-617 · вал Ø90 мм · H 320')
    expect(v).to_have_attribute('data-bore-mm','100')
    calc('41,4 г')
    expect(cad).to_have_attribute('data-cad-key',sleeve_key)
    expect(cad.get_by_test_id('cad-mesh')).to_have_attribute('data-state','ready',timeout=30000)
    cad.get_by_test_id('cad-mesh').scroll_into_view_if_needed()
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
    (output/'quick-snl520.json').write_text(json.dumps({'status':'success','direct':{'key':direct_key,'shaft_mm':100,'bore_mm':100,'adapter':None,'seal_variant':'TSN 220 L'},'sleeve':{'key':sleeve_key,'shaft_mm':90,'bore_mm':100,'adapter':'H 320','seal':'TSN 520 L'},'value_g':41.4,'negative':['missing','corrupt','unknown housing','wrong variant excluded'],'physical_offline_amd_test':False},ensure_ascii=False,indent=2),encoding='utf-8')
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
    choose_calculator_method(select,'Q-SKF-RING')
    enter('outer_mm',180);enter('width_mm',50)
    # Manual geometry invalidates the previously confirmed physical identity.
    # Only after all geometry edits, re-confirm the synthetic service route.
    confirm_fixture_service_route(q,'ring')
    expect(q.get_by_test_id('mechanic-service-check').get_by_label('Исполнение для обслуживания')).to_have_value('open')
    expect(q.get_by_role('button',name='Перенести введённые данные',exact=True)).to_be_enabled()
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

def assert_archived_grease(page):
    # Playwright's disabled matcher does not classify the fieldset itself as
    # a disabled control. Check the native flag AND every descendant control.
    expect(page.locator('fieldset.workspace:not([disabled])')).to_have_count(1)
    editor=page.locator('fieldset.draft-editor')
    expect(editor).to_have_count(1)
    expect(editor).to_have_attribute('disabled','')
    assert editor.evaluate('(el)=>el.disabled && el.matches(":disabled")')
    controls=editor.locator('input,select,textarea,button')
    count=controls.count()
    assert count>0,'Missing archived grease controls'
    expect(editor.locator('input:disabled,select:disabled,textarea:disabled,button:disabled')).to_have_count(count)
    # Check real actions/fields with Playwright, not only CSS or a screenshot.
    for label in ('Поиск смазки','Марка','NLGI','Плотность, г/см³','Обороты, об/мин','Рабочая T, °C','Та же заводская смазка','Материал применим к модели'):
        expect(editor.get_by_label(label,exact=True)).to_be_disabled()
    for name in ('Очистить карточку смазки','Редактировать материал как ревизию'):
        expect(editor.get_by_role('button',name=name,exact=True)).to_be_disabled()
    choices=editor.get_by_test_id('grease-picker-option')
    assert choices.count()>0,'Missing catalog choices in archived grease editor'
    expect(choices.first).to_be_disabled()
    copy=page.get_by_test_id('snapshot-view').get_by_role('button',name='Копировать в черновик',exact=True)
    expect(copy).to_be_visible()
    expect(copy).to_be_enabled()
    return count


def exercise_archive_grease_copy(page,output,original):
    # Run against an actual saved passport in the disposable QA database.
    # This is deliberately before the later explicit legacy-to-draft copy.
    viewport=page.viewport_size or page.evaluate('({width:innerWidth,height:innerHeight})')
    checks=[]
    for width,height in [(1366,768),(390,844)]:
        page.set_viewport_size(dict(width=width,height=height))
        tab=page.locator('[data-work-tab="grease"]')
        tab.press('Enter') if width<=520 else tab.click()
        expect(tab).to_have_attribute('aria-current','page')
        count=assert_archived_grease(page)
        editor=page.locator('fieldset.draft-editor')
        expect(editor.get_by_label('Марка',exact=True)).to_have_value(original['input']['grease']['name'])
        page.evaluate('window.scrollTo(0,0)')
        page.screenshot(path=str(output/f'pass3-archive-grease-{width}.png'))
        page.get_by_test_id('snapshot-view').get_by_role('button',name='Копировать в черновик',exact=True).click()
        expect(page.get_by_test_id('snapshot-view')).to_have_count(0)
        expect(editor).not_to_have_attribute('disabled','')
        expect(page.locator('fieldset.workspace:not([disabled])')).to_have_count(1)
        for label in ('Поиск смазки','Марка','NLGI','Плотность, г/см³','Обороты, об/мин','Рабочая T, °C','Та же заводская смазка','Материал применим к модели'):
            expect(editor.get_by_label(label,exact=True)).to_be_enabled()
        for name in ('Очистить карточку смазки','Редактировать материал как ревизию'):
            expect(editor.get_by_role('button',name=name,exact=True)).to_be_enabled()
        expect(editor.get_by_test_id('grease-picker-option').first).to_be_enabled()
        name=f'QA archive grease copy {width}'
        editor.get_by_label('Марка',exact=True).fill(name)
        editor.get_by_label('NLGI',exact=True).select_option('3')
        editor.get_by_label('Обороты, об/мин',exact=True).fill('777')
        editor.get_by_label('Рабочая T, °C',exact=True).fill('81')
        # Navigate away and back to verify these are actual draft updates,
        # not transient values typed into an uncontrolled DOM input.
        page.set_viewport_size(viewport)
        work_tab(page,'calc')
        work_tab(page,'grease')
        expect(editor.get_by_label('Марка',exact=True)).to_have_value(name)
        expect(editor.get_by_label('NLGI',exact=True)).to_have_value('3')
        expect(editor.get_by_label('Обороты, об/мин',exact=True)).to_have_value('777')
        expect(editor.get_by_label('Рабочая T, °C',exact=True)).to_have_value('81')
        page.set_viewport_size(dict(width=width,height=height))
        editor.get_by_label('Марка',exact=True).scroll_into_view_if_needed()
        page.screenshot(path=str(output/f'pass3-copy-grease-{width}.png'))
        page.set_viewport_size(viewport)
        # Reopen by the original digest from the database, not a fixture
        # import which could conceal an accidental change to the archive.
        page.get_by_role('button',name='Архив расчётов',exact=True).click()
        expect(page.get_by_role('status')).to_contain_text('Архив расчётов загружен')
        row=page.locator('.archive').filter(has_text=original['sha256'][:16])
        expect(row.first).to_be_visible()
        row.first.get_by_role('button',name='Открыть паспорт',exact=True).click()
        expect(page.get_by_test_id('snapshot-view')).to_be_visible()
        with page.expect_download() as exported:
            page.get_by_role('button',name='Экспорт JSON',exact=True).click()
        reopened=output/f'pass3-archive-grease-{width}-reopened.json'
        exported.value.save_as(str(reopened))
        assert json.loads(reopened.read_text(encoding='utf-8'))==original,('Archive changed after copy edits',width)
        checks.append(dict(width=width,disabled_native_controls=count,copy_editable=True,archive_equal=True,sha256=original['sha256']))
    (output/'pass3-archive-grease.json').write_text(json.dumps(dict(status='success',checks=checks,physical_offline_amd_test=False),ensure_ascii=False,indent=2),encoding='utf-8')


def scenario(page,output):
    assert page.evaluate('location.hash')=='#qa-legacy', 'Legacy scenario requires explicit QA entry'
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
        expect(page.get_by_test_id('method-filter-count')).to_have_count(1)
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
    # The mobile navigation deliberately repeats the current page title.
    # Assert the unique visible H1, not arbitrary matching DOM text.
    expect(page.get_by_role('heading',name='Инженерный мультикалькулятор',level=1,exact=True)).to_be_visible()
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
    exercise_archive_grease_copy(page,output,compared)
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
    # The material card is part of the approval identity. Changing its base
    # oil correctly revokes compatibility, even if a checkbox was just set.
    # Require the revocation, then make the explicit NEW confirmation.
    oil=page.get_by_label('Базовое масло',exact=True)
    compatibility=page.get_by_label('Материал применим к модели',exact=True)
    oil.fill('')
    compatibility.select_option('true')
    expect(compatibility).to_have_value('true')
    oil.fill('Минеральное')
    expect(oil).to_have_value('Минеральное')
    expect(compatibility).to_have_value('?')
    compatibility.select_option('true')
    expect(compatibility).to_have_value('true')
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
    # Read-only archive recovery: intentionally drop the exact GET that
    # failed on Windows CI262. All mutations and native stdio stay unchanged.
    source_http=not page.evaluate("'__TAURI_INTERNALS__' in window")
    archive_gets=[]
    def interrupt_archive_read(route):
        if route.request.method!='GET':
            route.continue_()
            return
        archive_gets.append(route.request.method)
        if len(archive_gets)==1:
            route.abort('connectionfailed')
        else:
            route.continue_()
    if source_http:page.route('**/api/projects',interrupt_archive_read)
    try:
        page.get_by_role('button',name='Архив расчётов',exact=True).click()
        expect(page.get_by_role('status')).to_contain_text('Архив расчётов загружен',timeout=20000 if source_http else 5000)
    finally:
        if source_http:page.unroute('**/api/projects',interrupt_archive_read)
    if source_http:
        assert archive_gets==['GET','GET'],archive_gets
        (output/'archive-read-transport.json').write_text(json.dumps({'status':'success','method':'GET','path':'/api/projects','injected_failure':'connectionfailed','attempts':len(archive_gets),'result':'archive opened'},indent=2),encoding='utf-8')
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
            if id in ('node','grease','calc'):
                expect(page.get_by_test_id('snapshot-view')).to_be_visible()
                expect(page.get_by_test_id('history-context')).to_have_count(0)
                expect(page.get_by_test_id('snapshot-view').get_by_role('button',name='Копировать в черновик',exact=True)).to_be_visible()
                if id=='calc':expect(page.get_by_role('button',name='Посмотреть узел',exact=True)).to_be_visible()
                if id=='grease':
                    layout_checks[-1]['archived_grease_disabled_controls']=assert_archived_grease(page)
            if id=='roadmap':
                expect(page.get_by_test_id('roadmap-available')).to_contain_text('физическая лаборатория')
                expect(page.get_by_test_id('roadmap-available')).to_contain_text('Полноценная CFD-симуляция не реализована')
                expect(page.get_by_test_id('future-phase')).to_have_count(4)
                assert [p.get_attribute('data-phase') for p in page.get_by_test_id('future-phase').all()]==['P3','P4','P5','P6']
                expect(page.get_by_test_id('development-roadmap')).to_contain_text('P3 не начат')
                expect(page.get_by_test_id('development-roadmap').get_by_role('button')).to_have_count(1)
            if width==390:
                mobile=page.get_by_role('button',name='Меню разделов',exact=True)
                expect(mobile).to_have_attribute('aria-expanded','false')
                if id in ('node','grease','calc','compare','stand','scenarios'):
                    expect(mobile).to_contain_text(heading)
                    expect(page.get_by_role('heading',name=heading,level=1,exact=True)).to_be_visible()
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
    choose_calculator_method(q.get_by_label('Методика калькулятора'),'Q-FILL')
    g=q.get_by_test_id('quick-material')
    if g.get_attribute('open') is None:g.locator('summary').first.click()
    g.get_by_label('Поиск смазки в калькуляторе').fill('QA quick material')
    opt=g.get_by_label('Карточка смазки в калькуляторе').locator('option').filter(has_text='QA quick material').get_attribute('value')
    g.get_by_label('Карточка смазки в калькуляторе').select_option(opt)
    q.locator('[data-simple-local="capacity"] input').fill('10')
    q.locator('[data-simple-local="fraction"] input').fill('')
    expect(q.get_by_test_id('simple-result')).to_have_count(0)
    expect(q.get_by_test_id('quick-draft-autosave')).to_have_attribute('data-state','saved',timeout=45000)
    page.screenshot(path=str(output/'quick-incomplete-saved.png'))

def assert_flat_calculator_sections(q):
    # Main workflow sections must remain flat, including those in hidden tabs.
    # Allow only text-only bibliography, source provenance and the explicitly
    # non-service arithmetic disclosure. Calculation controls and charts stay flat.
    # DEV11 additionally permits text-only provenance immediately beside a field.
    allowed=('[data-testid="quick-material"] [data-testid="quick-grease-selected"] '
             'details.material-source-details:is([data-testid="material-source-details"],[data-testid="material-source-section"]),'
             'details[data-testid="mechanic-teaching-only"],details[data-testid="reference-applied"],'
             '[data-testid="source-chart-guide"] [data-testid="source-chart-card"] > '
             'details.source-chart-provenance[data-testid="source-chart-provenance"],'
             ':is([data-simple-input],[data-simple-local]) > details.dev110-field-help[data-testid="dev110-field-help"]')
    teaching=q.get_by_test_id('mechanic-teaching-only')
    assert teaching.count()<=1
    if teaching.count():
        expect(teaching.locator('summary')).to_contain_text('не использовать')
        expect(teaching.locator('input,select,textarea,button,[contenteditable="true"]')).to_have_count(0)
    expect(q.locator('details:not('+allowed+')')).to_have_count(0)
    # Strictly text only. A matching test id cannot exempt a calculation
    # input, button, guard, graphic, data table or nested disclosure.
    for block in q.get_by_test_id('dev110-field-help').all():
        expect(block.locator(':scope > summary')).to_have_count(1)
        expect(block.locator(':scope > small.input-origin')).to_have_count(1)
        expect(block.locator(':scope > :not(summary,small.input-origin)')).to_have_count(0)
        expect(block.locator('summary > *, small.input-origin > *')).to_have_count(0)
        assert block.locator('summary').text_content().strip().endswith(' · подробнее')
        assert block.locator('small.input-origin').text_content().strip()
        expect(block.locator('input,select,textarea,button,[contenteditable="true"],img,svg,canvas,figure,table,details,[role="alert"],.notice,.field-error')).to_have_count(0)
    for block in q.get_by_test_id('source-chart-provenance').all():
        expect(block.locator('summary')).to_have_text('Реквизиты источника')
        expect(block.locator(':scope > :not(summary,p)')).to_have_count(0)
        expect(block.locator('p > *, summary > *')).to_have_count(0)
        expect(block.locator('input,select,textarea,button,[contenteditable="true"],img,svg,canvas,figure,table')).to_have_count(0)
    for tid,title in [('material-source-details','Источник и редакция'),('material-source-section','Источники и условия Shell')]:
        block=q.get_by_test_id(tid)
        assert block.count()<=1,('Duplicate material source disclosure',tid)
        if block.count():
            expect(block.locator('summary')).to_have_text(title)
            expect(block.locator('input,select,textarea,button,[contenteditable="true"]')).to_have_count(0)


def calculator_pane(page,key):
    q=page.get_by_test_id('simple-calculator')
    nav=q.get_by_test_id('quick-tabs')
    nav.locator('[data-quick-tab="'+key+'"]').click()
    expect(nav.locator('[data-quick-tab="'+key+'"]')).to_have_attribute('aria-pressed','true')
    expect(q.locator('[data-quick-pane="'+key+'"]')).to_be_visible()
    # DEV8: navigation jumps within the same document. The numerical form,
    # original source and current analysis are never switched off.
    expect(q.locator('[data-quick-pane="calc"]')).to_be_visible()
    expect(q.locator('[data-quick-pane="analysis"]')).to_be_visible()
    expect(q.get_by_test_id('dev7-inline-reference')).to_be_visible()
    expect(q.get_by_test_id('simple-source')).to_have_count(1)
    expect(q.get_by_test_id('working-sensitivity')).to_have_count(
        1 if q.get_by_test_id('simple-result').count() and
             q.get_by_test_id('simple-result').get_attribute('data-status')=='arithmetic' and
             not q.get_by_test_id('mechanic-dose-blocked').count() else 0
    )
    assert_flat_calculator_sections(q)

def method_fit_filter(picker,group):
    # Normal calculator: the visible status counters are now direct controls.
    button=picker.locator('[data-fit-filter="'+group+'"]')
    button.click()
    expect(button).to_have_attribute('aria-pressed','true')
    expect(picker.locator('[data-fit-filter][aria-pressed=true]')).to_have_count(1)


def open_method_refinement(picker):
    toggle=picker.get_by_test_id('method-advanced-toggle')
    if toggle.get_attribute('aria-expanded')!='true':toggle.click()
    expect(toggle).to_have_attribute('aria-expanded','true')
    expect(picker.get_by_test_id('method-advanced-fields')).to_be_visible()


def verify_quick_restart(page,output):
    q=page.get_by_test_id('simple-calculator')
    expect(q.get_by_test_id('quick-draft-autosave')).to_have_attribute('data-state','saved',timeout=45000)
    expect(q.get_by_label('Методика калькулятора')).to_have_value('Q-FILL',timeout=45000)
    expect(q.get_by_label('Объект смазывания')).to_have_value('split')
    expect(q.get_by_test_id('quick-bearing-name')).to_contain_text('QA-QUICK-6205')
    expect(q.get_by_test_id('quick-object')).to_contain_text('QA-QUICK-HOUSING')
    v=q.get_by_test_id('quick-scene')
    expect(v).to_have_attribute('data-geometry','NONE')
    expect(v.get_by_test_id('quick-cad-unavailable')).to_contain_text('3D-модель недоступна')
    expect(v.locator('canvas')).to_have_count(0)
    calculator_pane(page,'node')
    expect(q.get_by_test_id('quick-object')).to_be_visible()
    calculator_pane(page,'calc')
    expect(q.locator('[data-simple-input="density"] input')).to_have_value('0.92')
    expect(q.locator('[data-simple-local="capacity"] input')).to_have_value('10')
    expect(q.locator('[data-simple-local="fraction"] input')).to_have_value('')
    expect(q.get_by_test_id('simple-result')).to_have_count(0)
    expect(q.locator('[data-testid=simple-compare-row][data-state=current]')).to_have_count(0)
    calculator_pane(page,'grease')
    g=q.get_by_test_id('quick-material')
    expect(g.get_by_test_id('quick-grease-selected')).to_be_visible()
    expect(g.get_by_test_id('quick-grease-selected')).to_contain_text('QA quick material')
    calculator_pane(page,'calc')
    q.locator('[data-simple-local="fraction"] input').fill('30')
    q.get_by_role('button',name='Рассчитать',exact=True).click()
    expect(q.get_by_test_id('simple-result-value')).to_have_text('2,76 г')
    expect(v.get_by_test_id('quick-cad-unavailable')).to_contain_text('Расчёт доступен без 3D')
    expect(v.locator('canvas')).to_have_count(0)
    page.screenshot(path=str(output/'quick-restarted.png'))
    (output/'quick-restart.json').write_text(json.dumps({'status':'success','method':'Q-FILL','density':0.92,'volume':10,'fraction_after_restart':30,'value_g':2.76,'prior_result_restored':False},ensure_ascii=False),encoding='utf-8')

def assert_calculator_entry(page):
    # Default calculator remains uncluttered; explicit engineering entry is visible.
    expect(page.get_by_test_id('calculator-only')).to_be_visible(timeout=45000)
    assert page.evaluate('location.hash')==''
    q=page.get_by_test_id('simple-calculator')
    expect(q.get_by_label('Методика калькулятора',exact=True)).to_be_enabled(timeout=45000)
    expect(q.get_by_test_id('quick-draft-autosave')).to_have_attribute('data-state','saved',timeout=45000)
    expect(page.locator('aside')).to_have_count(0)
    expect(page.get_by_test_id('engineering-workspace-toggle')).to_be_enabled()
    expect(page.get_by_test_id('work-tabs')).to_have_count(0)
    expect(q.locator('.simple-advanced')).to_have_count(0)
    expect(q.get_by_test_id('quick-tabs').get_by_role('button')).to_have_count(6)
    expect(q.get_by_test_id('quick-tabs').locator('[data-quick-tab="calc"]')).to_have_attribute('aria-pressed','true')
    assert_flat_calculator_sections(q)
    expect(page.get_by_role('button',name='Перенести введённые данные',exact=True)).to_have_count(0)

def enter_legacy_qa(page):
    # Explicit, test-only entry; never a user-facing navigation action.
    page.evaluate("location.hash='#qa-legacy'")
    expect(page.locator('aside')).to_be_visible(timeout=45000)
    expect(page.get_by_test_id('calculator-only')).to_have_count(0)
    assert page.evaluate('location.hash')=='#qa-legacy'

def confirm_fixture_service_route(q, route):
    # Synthetic test fixture, after all edits that revoke confirmation.
    service=q.get_by_test_id('mechanic-service-check')
    construction=service.get_by_label('Исполнение для обслуживания',exact=True)
    if construction.input_value()=='unknown':construction.select_option('open')
    service.get_by_label('Обслуживаемость для обслуживания',exact=True).select_option('yes')
    service.get_by_label('Путь подачи для обслуживания',exact=True).select_option(route)

def calculator_only_acceptance(page,output):
    # Actual default user screen (not the retained legacy QA workspace).
    assert_calculator_entry(page)
    q=page.get_by_test_id('simple-calculator')
    # DEV7.5: no global inventory on a clean calculator launch.
    expect(q.get_by_test_id('source-library')).to_have_count(0)
    select=q.get_by_label('Методика калькулятора',exact=True)
    calculator_pane(page,'grease')
    g=q.get_by_test_id('quick-material')
    clear=g.get_by_role('button',name='Снять выбор смазки',exact=True)
    if clear.count():clear.click()
    calculator_pane(page,'node')
    expect(q.get_by_test_id('quick-manual')).to_be_visible()
    expect(q.get_by_test_id('quick-save-reference')).to_be_visible()
    calculator_pane(page,'calc')
    choose_calculator_method(select,'Q-SKF-SIDE')
    front=q.get_by_test_id('quick-node-picker')
    v=q.get_by_test_id('quick-scene')
    search=front.get_by_label('Найти узел или подшипник')
    def pick(term,key):
        search.fill(term)
        front.locator('[data-node-choice="'+key+'"]').click()
        expect(search).to_have_value('')
    def calculate(expected):
        q.get_by_role('button',name='Рассчитать',exact=True).click()
        expect(q.get_by_test_id('simple-result-value')).to_have_text(expected)
    def mouse_check(host,name):
        canvas=host.locator('canvas')
        expect(canvas).to_be_visible(timeout=30000)
        canvas.scroll_into_view_if_needed()
        before=canvas.screenshot(path=str(output/(name+'-before.png')),timeout=45000)
        yaw=float(host.get_attribute('data-camera-yaw'))
        box=canvas.bounding_box()
        assert box and box['width']>80 and box['height']>80
        x=box['x']+box['width']/2;y=box['y']+box['height']/2
        page.mouse.move(x,y);page.mouse.down()
        page.mouse.move(x+55,y+25,steps=6);page.mouse.up()
        expect(host).not_to_have_attribute('data-camera-yaw',str(yaw))
        assert abs(float(host.get_attribute('data-camera-yaw'))-yaw)>.1
        after=canvas.screenshot(path=str(output/(name+'-rotated.png')),timeout=45000)
        assert before!=after,'Mouse drag did not change actual CAD pixels'
        zoom=float(host.get_attribute('data-camera-zoom'))
        page.mouse.move(x,y);page.mouse.wheel(0,-240)
        page.wait_for_function("(old)=>Array.from(document.querySelectorAll('.interactive-cad')).some(e=>Number(e.dataset.cameraZoom)>old+.01)",arg=zoom,timeout=10000)
        assert float(host.get_attribute('data-camera-zoom'))>zoom
        close=canvas.screenshot(path=str(output/(name+'-zoom.png')),timeout=45000)
        assert close!=after,'Mouse wheel did not change actual CAD pixels'
    def quarter_check(host,name):
        canvas=host.locator('canvas')
        expect(canvas).to_be_visible(timeout=30000)
        expect(host).to_have_attribute('data-quarter-axis','z')
        expect(host).to_have_attribute('data-quarter-active','false')
        toggle=v.get_by_test_id('quarter-cut-toggle')
        expect(toggle).to_be_enabled()
        expect(toggle).to_have_attribute('aria-pressed','false')
        expect(v.get_by_role('button',name=re.compile(r'^Повернуть|^Приблизить|^Отдалить'))).to_have_count(0)
        # A clipped browser screenshot may differ after scrolling by a
        # fractional CSS pixel. Read the actual preserved WebGL drawing
        # buffer, after the renderer (not just React) has committed the frame.
        # Keep independent visible screenshots as diagnostic evidence.
        import base64,io
        from PIL import Image,ImageChops
        canvas.scroll_into_view_if_needed()
        def frame(active,suffix):
            expect(host).to_have_attribute('data-quarter-rendered',str(active).lower(),timeout=30000)
            raw=canvas.evaluate("""async el=>{
                await new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(resolve)));
                return el.toDataURL('image/png').split(',')[1];
            }""")
            im=Image.open(io.BytesIO(base64.b64decode(raw))).convert('RGB')
            assert min(im.size)>80 and any(lo!=hi for lo,hi in im.getextrema()),('Blank CAD drawing buffer',name,suffix,im.size)
            im.save(output/(name+'-'+suffix+'-buffer.png'))
            canvas.screenshot(path=str(output/(name+'-'+suffix+'.png')),timeout=45000)
            return im
        before=frame(False,'whole')
        toggle.click()
        expect(toggle).to_have_attribute('aria-pressed','true')
        expect(host).to_have_attribute('data-quarter-active','true')
        expect(v.get_by_test_id('cad-quarter-label')).to_be_visible()
        after=frame(True,'quarter')
        assert before.size==after.size,('Quarter changed viewport dimensions',before.size,after.size)
        changed=ImageChops.difference(before,after)
        assert changed.getbbox() is not None,'Quarter clipping did not change actual CAD pixels'
        toggle.click()
        expect(host).to_have_attribute('data-quarter-active','false')
        expect(toggle).to_have_attribute('aria-pressed','false')
        restored=frame(False,'restored')
        assert restored.size==before.size,('Restored viewport changed dimensions',before.size,restored.size)
        delta=ImageChops.difference(before,restored)
        print('Quarter frame '+name+': size='+str(before.size)+' changed='+str(changed.getbbox())+' restored_delta='+str(delta.getbbox()),flush=True)
        assert delta.getbbox() is None,'Quarter clipping did not restore the full CAD drawing buffer'
    def section_fill_check(host,name,bearing,housing=None):
        import base64,io
        from PIL import Image,ImageChops
        toggle=v.get_by_test_id('fill-section-toggle')
        expect(toggle).to_be_visible()
        expect(toggle).to_have_attribute('aria-pressed','false')
        v.get_by_test_id('quarter-cut-toggle').click()
        expect(host).to_have_attribute('data-quarter-rendered','true')
        canvas=host.locator('canvas')
        def read_frame():
            raw=canvas.evaluate("""async el=>{
                await new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(resolve)));
                return el.toDataURL('image/png').split(',')[1];
            }""")
            return Image.open(io.BytesIO(base64.b64decode(raw))).convert('RGB')
        before=read_frame()
        old_pose=[host.get_attribute('data-camera-'+key) for key in ('yaw','pitch','zoom')]
        toggle.click()
        expect(toggle).to_have_attribute('aria-pressed','true')
        expect(v.get_by_test_id('fill-section-legend')).to_be_visible()
        expect(host).not_to_have_attribute('data-fill-bearing-cells','0')
        n=int(host.get_attribute('data-fill-bearing-cells'));painted=int(host.get_attribute('data-fill-bearing-painted'))
        assert n>=20 and abs(painted-n*bearing/100)<=.51,(name,n,painted)
        if housing is not None:
            expect(host).not_to_have_attribute('data-fill-housing-cells','0')
            nh=int(host.get_attribute('data-fill-housing-cells'));ph=int(host.get_attribute('data-fill-housing-painted'))
            assert nh>=20 and abs(ph-nh*housing/100)<=.51,(name,nh,ph)
        else:expect(host).to_have_attribute('data-fill-housing-cells','0')
        after=read_frame()
        assert before.size==after.size and ImageChops.difference(before,after).getbbox() is not None,'No actual fill overlay pixels'
        # Previous frames had just 4–5 identifiable gold pixels. A camera
        # change alone is not sufficient: check both overlay colors.
        gold=sum(r>175 and r>g+25 and g>b+25 for r,g,b in after.getdata())
        teal=sum(g>r+35 and b>r+40 and abs(b-g)<35 for r,g,b in after.getdata())
        old_gold=sum(r>175 and r>g+25 and g>b+25 for r,g,b in before.getdata())
        assert gold>=30 and gold>old_gold+20 and teal>=30,(name,gold,teal,old_gold)
        print('Readable fill '+name+': gold='+str(gold)+' teal='+str(teal),flush=True)
        diagrams=v.get_by_test_id('fill-section-detail')
        expect(diagrams).to_have_count(2 if housing is not None else 1)
        overview=diagrams.nth(0)
        expect(overview).to_be_visible()
        assert int(overview.get_attribute('data-cells'))==n+(nh if housing is not None else 0)
        assert int(overview.get_attribute('data-painted'))==painted+(ph if housing is not None else 0)
        assert overview.locator('svg path').count()==3
        assert all(overview.locator('svg path').nth(i).get_attribute('d') for i in range(3))
        overview.screenshot(path=str(output/(name+'-section-detail.png')),timeout=45000)
        after.save(output/(name+'-fill-section-buffer.png'))
        canvas.screenshot(path=str(output/(name+'-fill-section.png')),timeout=45000)
        toggle.click()
        expect(host).to_have_attribute('data-fill-bearing-cells','0')
        expect(host).to_have_attribute('data-fill-housing-cells','0')
        for key,value in zip(('yaw','pitch','zoom'),old_pose):
            expect(host).to_have_attribute('data-camera-'+key,value)
        expect(v.get_by_test_id('fill-section-detail')).to_have_count(0)
        assert ImageChops.difference(before,read_frame()).getbbox() is None,'Fill overlay did not restore original quarter'
        v.get_by_test_id('quarter-cut-toggle').click()
        expect(host).to_have_attribute('data-quarter-rendered','false')
    # Both shaft fits must work in the default calculator, with real mouse input.
    pick('SNL 520-617','SKF:SNL520_617__B22220_E:TSN220L_SNL520_617_100')
    direct=v.get_by_test_id('quick-exact-cad')
    expect(direct).to_have_attribute('data-shaft','100')
    expect(direct).to_have_attribute('data-adapter','')
    expect(direct.get_by_test_id('cad-mesh')).to_have_attribute('data-state','ready',timeout=30000)
    calculate('Доза не назначена')
    expect(q.get_by_test_id('mechanic-dose-blocked')).to_contain_text('Не подтверждена обслуживаемость')
    expect(q.get_by_role('button',name='В полный расчёт и паспорт',exact=True)).to_have_count(0)
    confirm_fixture_service_route(q,'side')
    calculate('41,4 г')
    mouse_check(direct.get_by_test_id('cad-mesh'),'calculator-snl-direct-mouse')
    pick('SNL 520-617','SKF:SNL520_617__B22220_EK:TSN520L_SNL520_617_90')
    expect(v.get_by_test_id('quick-exact-cad')).to_have_attribute('data-shaft','90')
    expect(v.get_by_test_id('quick-exact-cad')).to_have_attribute('data-adapter','H 320')
    host=v.get_by_test_id('cad-mesh')
    expect(host).to_have_attribute('data-state','ready',timeout=30000)
    house=q.get_by_test_id('housing-capacity-card')
    expect(house).to_contain_text('1 263 см³')
    assert abs(float(house.get_attribute('data-capacity-cm3'))-1263.157894736842)<1e-8
    expect(house).to_contain_text('390 г')
    expect(house).to_contain_text('630 г')
    # The catalogue estimate is not auto-applied and does not set grease density.
    choose_calculator_method(select,'Q-ASSEMBLY-FILL')
    house_value=q.locator('[data-simple-local="housing_volume"] input')
    expect(house_value).to_have_value('')
    apply_house=house.get_by_role('button',name='Подставить оценку объёма корпуса',exact=True)
    expect(apply_house).to_be_disabled()
    house.get_by_label('Подтверждаю условия оценки SKF корпуса').check()
    expect(apply_house).to_be_enabled()
    apply_house.click()
    # LocaleNumber synchronizes its external value after the React commit.
    # Require both the source attribution AND the actual editable field.
    expect(house).to_have_attribute('data-applied','true')
    expect(house_value).to_have_value('1263')
    expect(q.get_by_test_id('reference-applied')).to_contain_text('подставлено 1263 см³')
    rho=q.locator('[data-simple-input="density"] input')
    expect(rho).to_have_value('')
    # Complete a controlled assembly fill with a deliberately manual test
    # bearing volume; not catalogue mass/volume data for 22220 EK.
    rho.fill('0,9')
    for key,value in [('bearing_volume','100'),('bearing_fraction','30'),('housing_fraction','20'),('additional_mass','0')]:
        q.locator('[data-simple-local="'+key+'"] input').fill(value)
    q.get_by_role('button',name='Рассчитать',exact=True).click()
    expect(q.get_by_test_id('simple-result')).to_have_attribute('data-status','arithmetic')
    expect(q.get_by_test_id('simple-result-value')).to_have_text('254,34 г')
    fill=v.get_by_test_id('quick-fill-zone')
    expect(fill).to_have_count(2)
    bzone=v.locator('[data-testid="quick-fill-zone"][data-zone="Подшипник"]')
    hzone=v.locator('[data-testid="quick-fill-zone"][data-zone="Корпус"]')
    expect(bzone).to_have_attribute('data-capacity-cm3','100')
    expect(bzone).to_have_attribute('data-filled-cm3','30')
    expect(bzone).to_have_attribute('data-unfilled-cm3','70')
    expect(hzone).to_have_attribute('data-capacity-cm3','1263')
    assert abs(float(hzone.get_attribute('data-filled-cm3'))-252.6)<1e-8
    assert abs(float(hzone.get_attribute('data-unfilled-cm3'))-1010.4)<1e-8
    section_fill_check(host,'calculator-snl',30,20)
    page.screenshot(path=str(output/'calculator-snl-assembly-fill.png'))
    # From a whole model, one click must enable the section and its fill.
    fill_toggle=v.get_by_test_id('fill-section-toggle')
    expect(host).to_have_attribute('data-quarter-rendered','false')
    fill_toggle.click()
    expect(host).to_have_attribute('data-quarter-rendered','true')
    expect(fill_toggle).to_have_attribute('aria-pressed','true')
    expect(v.get_by_test_id('fill-section-legend')).to_be_visible()
    fill_toggle.click()
    v.get_by_test_id('quarter-cut-toggle').click()
    expect(host).to_have_attribute('data-quarter-rendered','false')
    # Change only the housing fraction, not the bearing or free capacities.
    housing_fraction=q.locator('[data-simple-local="housing_fraction"] input')
    housing_fraction.fill('40')
    expect(q.get_by_test_id('simple-result')).to_have_count(0)
    calculate('481,68 г')
    expect(v).to_have_attribute('data-bearing-fill','30')
    expect(v).to_have_attribute('data-housing-fill','40')
    expect(bzone).to_have_attribute('data-capacity-cm3','100')
    expect(bzone).to_have_attribute('data-filled-cm3','30')
    expect(hzone).to_have_attribute('data-capacity-cm3','1263')
    assert abs(float(hzone.get_attribute('data-filled-cm3'))-505.2)<1e-8
    assert abs(float(hzone.get_attribute('data-unfilled-cm3'))-757.8)<1e-8
    expect(q.locator('[data-simple-local="bearing_fraction"] input')).to_have_value('30')
    page.screenshot(path=str(output/'calculator-snl-housing-only-change.png'))
    housing_fraction.fill('20')
    calculate('254,34 г')
    # Now verify the independently source-bound 22220 EK estimate, not the
    # earlier manual fixture volume. The SKF India mass is for CN, not /C3.
    bearing_card=q.get_by_test_id('bearing-capacity-card')
    expect(bearing_card).to_contain_text('202,09 см³',timeout=30000)
    expect(bearing_card).to_contain_text('4,736 кг')
    expect(bearing_card.get_by_role('link',name='Спецификация сепаратора ↗')).to_be_visible()
    assert abs(float(bearing_card.get_attribute('data-capacity-cm3'))-202.09478038524355)<1e-6
    apply_bearing=bearing_card.get_by_role('button',name='Подставить оценку в методику',exact=True)
    apply_bearing.click()
    bearing_value=q.locator('[data-simple-local="bearing_volume"] input')
    expect(bearing_value).to_have_value('202.09')
    expect(q.get_by_test_id('reference-applied')).to_contain_text('4.736 кг')
    calculate('281,9043 г')
    expect(bzone).to_have_attribute('data-capacity-cm3','202.09')
    assert abs(float(bzone.get_attribute('data-filled-cm3'))-60.627)<1e-8
    expect(hzone).to_have_attribute('data-capacity-cm3','1263')
    page.screenshot(path=str(output/'calculator-snl-source-bound-both-capacities.png'))
    # Confirm changing construction invalidates both source-bound estimates.
    calculator_pane(page,'method')
    q.get_by_test_id('mechanic-service-check').get_by_label('Исполнение для обслуживания').select_option('sealed')
    calculator_pane(page,'calc')
    expect(house).to_have_attribute('data-capacity-cm3','')
    expect(house).to_have_attribute('data-applied','false')
    expect(house_value).to_have_value('')
    expect(bearing_value).to_have_value('')
    expect(bearing_card).to_have_attribute('data-capacity-cm3','')
    expect(bearing_card.get_by_role('button',name='Подставить оценку в методику',exact=True)).to_have_count(0)
    expect(q.get_by_test_id('simple-result')).to_have_count(0)
    expect(v.get_by_test_id('quick-fill-zone')).to_have_count(0)
    calculator_pane(page,'method')
    q.get_by_test_id('mechanic-service-check').get_by_label('Исполнение для обслуживания').select_option('open')
    calculator_pane(page,'calc')
    expect(house).not_to_have_attribute('data-capacity-cm3','')
    house.get_by_label('Подтверждаю условия оценки SKF корпуса').check()
    apply_house.click()
    expect(house).to_have_attribute('data-applied','true')
    expect(house_value).to_have_value('1263')
    # Restore the original no-density replenishment scenario.
    rho.fill('')
    expect(rho).to_have_value('')
    choose_calculator_method(select,'Q-SKF-SIDE')
    expect(host).to_have_attribute('data-state','ready',timeout=30000)
    confirm_fixture_service_route(q,'side')
    calculate('41,4 г')
    quantity=v.get_by_test_id('quick-grease-quantity')
    expect(quantity).to_have_attribute('data-mass-g','41.4')
    expect(quantity).to_have_attribute('data-volume-cm3','')
    quantity.get_by_label('Плотность для объёма, г/см³').fill('0,9')
    assert abs(float(quantity.get_attribute('data-volume-cm3'))-46)<1e-9
    expect(quantity.get_by_test_id('quick-retained-unknown')).to_be_visible()
    expect(v.get_by_test_id('quick-fill-zone')).to_have_count(0)
    expect(v.get_by_test_id('fill-section-toggle')).to_have_count(0)
    quarter_check(host,'calculator-snl')
    mouse_check(host,'calculator-snl-mouse')
    page.screenshot(path=str(output/'calculator-only-snl.png'))
    # The legacy scenario intentionally persists its comparison selections.
    # On a real restart the marks survive, but the prior calculation results
    # do not. Reset the marks only through the visible UI in this disposable
    # QA database; never silently toggle a previously selected method off.
    calculator_pane(page,'compare')
    comparison=q.get_by_test_id('simple-comparison')
    rows=comparison.get_by_test_id('simple-compare-row')
    previous_marks=rows.count()
    for remaining in range(previous_marks,0,-1):
        rows.first.get_by_role('button',name=re.compile(r'^Убрать из сравнения ')).click()
        expect(rows).to_have_count(remaining-1)
    expect(comparison).to_have_count(0)
    calculator_pane(page,'calc')
    # Formula, source, numerical input table and marked comparison must be
    # accessible in the shipped calculator itself, not just in legacy QA.
    expect(q.get_by_test_id('simple-substitution')).to_have_text('0,005 × 180 × 46 = 41,4 г')
    calculator_pane(page,'analysis')
    actual=q.get_by_test_id('simple-actual-inputs')
    expect(actual).to_be_visible()
    expect(actual.get_by_role('table')).to_contain_text('180 мм')
    expect(actual.get_by_role('table')).to_contain_text('46 мм')
    expect(actual).to_contain_text('Численные шаги ядра')
    working=q.get_by_test_id('working-sensitivity')
    expect(working).to_contain_text('Размеры и полости фиксированы')
    expect(working.get_by_label('Параметр графика')).to_have_count(0)
    page.screenshot(path=str(output/'calculator-tabs-analysis.png'))
    calculator_pane(page,'method')
    source=q.get_by_test_id('simple-source')
    expect(source).to_be_visible()
    expect(source).to_contain_text('Формула:')
    expect(source.get_by_test_id('guide-fields')).to_contain_text('Наружный диаметр')
    expect(q.get_by_test_id('method-picker')).to_be_visible()
    expect(source.get_by_test_id('guide-example')).to_be_visible()
    page.screenshot(path=str(output/'calculator-tabs-method.png'))
    calculator_pane(page,'calc')
    expect(q.get_by_test_id('simple-result-value')).to_have_text('41,4 г')
    toggle=q.get_by_test_id('simple-compare-toggle')
    expect(toggle).to_have_attribute('aria-pressed','false')
    toggle.click()
    expect(toggle).to_have_attribute('aria-pressed','true')
    expect(rows).to_have_count(1)
    expect(rows.first).to_have_attribute('data-method-id','Q-SKF-SIDE')
    choose_calculator_method(select,'Q-SKF-RING')
    calculate('Доза не назначена')
    expect(q.get_by_test_id('mechanic-dose-blocked')).to_contain_text('не соответствует')
    confirm_fixture_service_route(q,'ring')
    calculate('16,56 г')
    expect(q.get_by_test_id('simple-substitution')).to_have_text('0,002 × 180 × 46 = 16,56 г')
    expect(toggle).to_have_attribute('aria-pressed','false')
    toggle.click()
    expect(toggle).to_have_attribute('aria-pressed','true')
    expect(rows).to_have_count(2)
    for mid,value in [('Q-SKF-SIDE','41,4 г'),('Q-SKF-RING','16,56 г')]:
        row=comparison.locator('[data-method-id="'+mid+'"]')
        expect(row).to_have_attribute('data-state','current')
        expect(row.get_by_test_id('simple-compare-value')).to_have_text(value)
    expect(comparison).to_contain_text('коэффициент 0,005')
    expect(comparison).to_contain_text('коэффициент 0,002')
    q.get_by_role('button',name='К сравнению (2)',exact=True).click()
    expect(comparison).to_be_visible()
    expect(q.get_by_test_id('quick-tabs').locator('[data-quick-tab="compare"]')).to_have_attribute('aria-pressed','true')
    page.screenshot(path=str(output/'calculator-only-comparison.png'))
    calculator_pane(page,'calc')
    choose_calculator_method(select,'Q-SNR')
    expect(q.get_by_test_id('open-method-source')).to_be_visible()
    c=q.locator('[data-simple-local="c"] input')
    expect(c).to_have_attribute('aria-label','c, из оригинального графика, г/мм²')
    c.fill('0,028')
    q.get_by_role('button',name='Рассчитать',exact=True).click()
    expect(q.get_by_test_id('simple-error')).to_contain_text('вне диапазона оригинальной диаграммы')
    expect(q.get_by_test_id('simple-result')).to_have_count(0)
    c.fill('0,0028')
    calculate('23,184 г')
    expect(q.get_by_test_id('simple-substitution')).to_have_text('0,0028 × 180 × 46 = 23,184 г')
    calculator_pane(page,'analysis')
    expect(q.get_by_test_id('working-sensitivity')).to_contain_text('график нужен из первоисточника')
    expect(q.get_by_test_id('working-sensitivity').get_by_label('Параметр графика')).to_have_count(0)
    calculator_pane(page,'calc')
    q.get_by_test_id('open-method-source').click()
    expect(q.locator('[data-quick-pane="calc"]')).to_be_visible()
    expect(q.get_by_test_id('dev7-inline-reference')).to_be_focused()
    source=q.get_by_test_id('dev7-inline-reference').get_by_test_id('simple-source')
    original=source.get_by_test_id('source-chart-guide')
    expect(original).to_be_visible()
    expect(original.locator('[data-chart-id="snr-c"]')).to_have_attribute('data-source-review','text_only')
    expect(original.get_by_test_id('source-chart-link')).to_have_attribute('href','https://diago.sk/katalogy/SNR/new/Industrial%20catalouge/Industry%20General%20Catalogue.pdf#page=97')
    expect(original).to_contain_text('c = 0,0028')
    expect(source.get_by_test_id('teaching-sensitivity')).to_have_count(0)
    expect(source.get_by_test_id('snr-source-range')).to_contain_text('0,001–0,005 г/мм²')
    expect(source.get_by_test_id('guide-fields')).not_to_contain_text('0,000001')
    expect(source.get_by_test_id('guide-fields')).not_to_contain_text('g/mm2')
    page.screenshot(path=str(output/'calculator-real-snr.png'))
    calculator_pane(page,'calc')
    choose_calculator_method(select,'T-NTN-MANUAL')
    q.get_by_test_id('open-method-source').click()
    expect(q.get_by_test_id('dev7-inline-reference')).to_be_focused()
    q.get_by_test_id('dev7-open-source-library').click()
    library=q.get_by_test_id('source-library')
    expect(library).to_be_visible()
    expect(library.get_by_test_id('source-library-count')).to_contain_text('0 / 11')
    expect(library.get_by_test_id('source-library-prepare')).to_be_enabled()
    expect(q.get_by_test_id('quick-source-inventory')).to_be_focused()
    expect(library.get_by_test_id('source-library-manual-count')).to_contain_text('0 / 5')
    inventory=library.get_by_test_id('source-library-inventory')
    inventory_toggle=library.get_by_test_id('source-library-inventory-toggle')
    expect(inventory).not_to_be_visible()
    library.scroll_into_view_if_needed()
    page.screenshot(path=str(output/'DEV75-source-library-compact.png'))
    inventory_toggle.click()
    expect(inventory_toggle).to_have_attribute('aria-expanded','true')
    expect(inventory).to_be_visible()
    expect(library.get_by_test_id('source-library-manual')).to_contain_text('0 / 5')
    expect(library.get_by_test_id('source-library-manual')).to_contain_text('SKF · GPF')
    inventory_toggle.click()
    expect(inventory).not_to_be_visible()
    ntn=q.get_by_test_id('source-chart-guide').locator('[data-chart-id="ntn-11-2"]')
    expect(ntn).to_be_visible()
    expect(ntn).to_have_attribute('data-source-review','page_reviewed')
    expect(ntn.get_by_test_id('source-chart-link')).to_have_attribute('href','https://www.ntnglobal.com/en/products/catalog/pdf/2203E_a11.pdf#page=5')
    expect(ntn).to_contain_text('5500 ч')
    expect(ntn.get_by_test_id('source-chart-import')).to_be_enabled()
    expect(ntn.get_by_label('Страница источника: Интервал пополнения')).to_have_count(1)
    expect(ntn.get_by_label('Страница источника: Интервал пополнения')).not_to_be_visible()
    provenance=ntn.get_by_test_id('source-chart-provenance')
    expect(provenance.locator('summary')).to_be_visible()
    expect(provenance.locator('p').first).not_to_be_visible()
    provenance.locator('summary').click()
    expect(provenance.locator('p').first).to_be_visible()
    expect(provenance).to_contain_text('https://www.ntnglobal.com/en/products/catalog/pdf/2203E_a11.pdf')
    expect(provenance).to_contain_text('стр. 5')
    provenance.locator('summary').click()
    expect(provenance.locator('p').first).not_to_be_visible()
    ntn.scroll_into_view_if_needed()
    page.screenshot(path=str(output/'DEV72-original-page-controls.png'))
    expect(q.get_by_test_id('source-chart-guide').locator('[data-chart-id="ntn-9-factors"]')).to_be_visible()
    expect(ntn.get_by_test_id('source-chart-download')).to_be_enabled()
    # Local QA image tests persistence and zoom, not OEM content or network.
    from PIL import Image,ImageDraw
    fixture=output/'source-page-local-qa.png'
    im=Image.new('RGB',(800,480),'white')
    ImageDraw.Draw(im).text((40,40),'LOCAL QA IMAGE - NOT OEM',fill='black')
    im.save(fixture)
    ntn.get_by_label('Страница источника: Интервал пополнения').set_input_files(str(fixture))
    expect(ntn).to_have_attribute('data-page-available','true')
    expect(ntn.get_by_test_id('local-source-chart')).to_be_visible()
    expect(library.get_by_test_id('source-library-count')).to_contain_text('1 / 11')
    ntn.get_by_role('button',name='Увеличить',exact=True).click()
    expect(ntn.get_by_role('dialog')).to_be_visible()
    ntn.get_by_role('button',name='Закрыть',exact=True).click()
    # Hold the first real UI request before it reaches the diagnostic server.
    # No OEM download or synthetic OEM data: inject one explicit HTTP failure.
    # Installed WebView2 has a separate real-process isolation test; HTTP faults
    # are only injected in the source renderer.
    if not page.evaluate("'__TAURI_INTERNALS__' in window"):
        fetches=[]
        def hold_source(route):fetches.append(route)
        page.route('**/api/source-chart-fetch',hold_source)
        try:
            library.get_by_test_id('source-library-prepare').click()
            stop=library.get_by_test_id('source-library-stop')
            progress=library.get_by_test_id('source-library-progress')
            expect(stop).to_be_enabled()
            # Keep the actual request pending across navigation to calculation.
            calculator_pane(page,'calc')
            expect(q.get_by_test_id('dev7-inline-reference').get_by_test_id('source-chart-guide')).to_be_visible()
            calculator_pane(page,'method')
            expect(progress).to_have_attribute('data-state','running')
            expect(stop).to_be_enabled()
            stop.click()
            expect(progress).to_have_attribute('data-state','stopping')
            expect(stop).to_be_disabled()
            progress.scroll_into_view_if_needed()
            page.screenshot(path=str(output/'DEV75-source-batch-stopping.png'))
            assert len(fetches)==1,len(fetches)
            assert fetches[0].request.post_data_json['id']!='ntn-11-2'
            fetches[0].fulfill(status=503,content_type='application/json',body=json.dumps({'error':'QA: источник недоступен'}))
            expect(progress).to_have_attribute('data-state','stopped')
            expect(progress).to_contain_text('1 / 10')
            expect(library.get_by_test_id('source-library-count')).to_contain_text('1 / 11')
            expect(library.get_by_test_id('source-library-prepare')).to_be_enabled()
            expect(library.get_by_role('alert')).to_contain_text('QA: источник недоступен')
            expect(ntn).to_have_attribute('data-page-available','true')
            assert len(fetches)==1,len(fetches)
            progress.scroll_into_view_if_needed()
            page.screenshot(path=str(output/'DEV75-source-batch-stopped.png'))
            (output/'DEV75-source-batch.json').write_text(json.dumps({'status':'success','source_http_only':True,'injected_error':True,'requests_started':len(fetches),'preserved_local_pages':1,'remaining':10,'stopped_after_current':True,'navigation_preserved_job':True},indent=2),encoding='utf-8')
        finally:
            page.unroute('**/api/source-chart-fetch',hold_source)
    calculator_pane(page,'calc')
    choose_calculator_method(select,'Q-SKF-SIDE')
    choose_calculator_method(select,'T-NTN-MANUAL')
    q.get_by_test_id('open-method-source').click()
    expect(ntn).to_have_attribute('data-page-available','true')
    ntn.get_by_role('button',name='Удалить локальную страницу',exact=True).click()
    expect(ntn).to_have_attribute('data-page-available','false')
    calculator_pane(page,'calc')
    choose_calculator_method(select,'Q-SKF-SIDE')
    # The source-bound automatic estimate also works after selecting the
    # matching CAD entry, without taking the mass from a different bearing.
    pick('22216 EK','SKF:B22216_EK')
    capacity=q.get_by_test_id('bearing-capacity-card')
    expect(capacity).to_contain_text('79,3 см³',timeout=30000)
    assert abs(float(capacity.get_attribute('data-capacity-cm3'))-79.2989271554)<1e-6
    expect(capacity).to_contain_text('2,05 кг')
    expect(q.get_by_test_id('housing-capacity-card')).to_have_count(0)
    choose_calculator_method(select,'Q-ASSEMBLY-FILL')
    expect(q.locator('[data-simple-local="housing_volume"] input')).to_have_value('')
    choose_calculator_method(select,'Q-SKF-SIDE')
    # Same interaction for an open DGBB, with physically distinct fill semantics.
    pick('6205','open-dgbb:DGBB-6205')
    expect(v.get_by_test_id('open-dgbb-view')).to_have_attribute('data-state','ready',timeout=30000)
    quarter_check(v.get_by_test_id('quick-dgbb-canvas'),'calculator-dgbb')
    mouse_check(v.get_by_test_id('quick-dgbb-canvas'),'calculator-dgbb-mouse')
    choose_calculator_method(select,'Q-FILL')
    q.locator('[data-simple-input="density"] input').fill('0,9')
    q.locator('[data-simple-local="capacity"] input').fill('10')
    q.locator('[data-simple-local="fraction"] input').fill('30')
    calculate('2,7 г')
    expect(quantity).to_have_attribute('data-volume-cm3','3')
    expect(quantity.get_by_role('progressbar')).to_have_count(1)
    fill_zone=quantity.get_by_test_id('quick-fill-zone')
    expect(fill_zone).to_have_attribute('data-capacity-cm3','10')
    expect(fill_zone).to_have_attribute('data-filled-cm3','3')
    expect(fill_zone).to_have_attribute('data-unfilled-cm3','7')
    expect(v).to_have_attribute('data-bearing-fill','30')
    expect(quantity.get_by_test_id('quick-retained-unknown')).to_have_count(0)
    section_fill_check(v.get_by_test_id('quick-dgbb-canvas'),'calculator-dgbb',30)
    page.screenshot(path=str(output/'calculator-only-fill.png'))
    # All panels accessible with a single click, no accordion even when filled.
    for key in ('node','grease','method','analysis','compare','calc'):
        calculator_pane(page,key)
    expect(q.get_by_test_id('simple-result-value')).to_have_text('2,7 г')
    # Actual STEP fixture, generated by the isolated kernel, never attached
    # to the real 6205. The fixture is explicitly a synthetic QA ring.
    fixture_dir=ROOT/'artifacts'/'step-cavity'
    report_path=fixture_dir/'ring-report.json'
    assert report_path.is_file(), 'Missing generated STEP cavity fixture'
    report=json.loads(report_path.read_text(encoding='utf-8'))
    calculator_pane(page,'node')
    cavity=q.get_by_test_id('cavity-report-card')
    cavity.get_by_label('Отчёт полостей STEP JSON',exact=True).set_input_files(str(report_path))
    expect(cavity.get_by_test_id('cavity-binding-status')).to_contain_text('не совпадает')
    expect(cavity.get_by_role('button',name='Подставить объёмы STEP в методику')).to_be_disabled()
    manual=q.get_by_test_id('quick-manual')
    manual.get_by_label('Обозначение для 3D',exact=True).fill('QA STEP RING')
    manual.get_by_label('Тип для 3D',exact=True).select_option('ball')
    for label,value in [('3D: d, мм','10'),('3D: D, мм','25.4'),('3D: ширина, мм','25.4')]:
        manual.get_by_label(label,exact=True).fill(value)
    manual.get_by_label('Подтверждаю открытый однорядный радиальный с цилиндрическим отверстием').check()
    cavity.get_by_label('Отчёт полостей STEP JSON',exact=True).set_input_files(str(report_path))
    expect(cavity).to_have_attribute('data-context-match','true')
    confirm=cavity.get_by_label('Подтверждаю соответствие CAD фактической комплектации')
    apply=cavity.get_by_role('button',name='Подставить объёмы STEP в методику')
    expect(confirm).to_be_disabled()
    expect(apply).to_be_disabled()
    sources=[str(fixture_dir/v['name']) for v in report['input_files'].values()]
    source_input=cavity.get_by_label('Исходные STEP отчёта',exact=True)
    source_input.set_input_files(sources[:1])
    expect(cavity.get_by_test_id('cavity-import-error')).to_contain_text('все исходные STEP-файлы')
    expect(apply).to_be_disabled()
    # Same basename, same size and valid STEP exchange framing, wrong SHA.
    original=Path(sources[0])
    tamper_dir=output/'step-sha-mismatch'
    tamper_dir.mkdir(exist_ok=True)
    raw=original.read_bytes()
    pos=raw.index(b'\n')
    changed=raw[:pos]+b' '+raw[pos+1:]
    assert len(changed)==len(raw) and changed!=raw
    tampered=tamper_dir/original.name
    tampered.write_bytes(changed)
    wrong_sources=[str(tampered),*sources[1:]]
    source_input.set_input_files(wrong_sources)
    expect(cavity.get_by_test_id('cavity-import-error')).to_contain_text('SHA-256 STEP не совпадает')
    expect(confirm).to_be_disabled()
    expect(apply).to_be_disabled()
    source_input.set_input_files(sources)
    expect(cavity).to_have_attribute('data-sources-verified','true')
    expect(apply).to_be_disabled()
    # The previous run verified identity and hashes, but the normal
    # confirmation was not visible. Check layout and real actionability;
    # neither force clicks nor DOM state manipulation are allowed.
    pane=q.locator('[data-quick-pane="node"]')
    panels=pane.locator(':scope > .panel').evaluate_all("els=>els.map(el=>{const r=el.getBoundingClientRect();return {x:r.x,w:r.width,y:r.y,h:r.height}})")
    assert len(panels)>=3 and all(p['w']>0 and p['h']>0 for p in panels),panels
    assert all(abs(p['x']-panels[0]['x'])<=1 and abs(p['w']-panels[0]['w'])<=1 for p in panels),('node pane has implicit columns',panels)
    assert all(b['y']>=a['y']+a['h']-1 for a,b in zip(panels,panels[1:])),('node pane order',panels)
    expect(confirm).to_be_visible()
    expect(confirm).to_be_enabled()
    confirm.scroll_into_view_if_needed()
    rect=confirm.bounding_box()
    assert rect and rect['width']>=16 and rect['height']>=16,('confirmation checkbox collapsed',rect)
    confirm.check()
    expect(confirm).to_be_checked()
    expect(apply).to_be_enabled()
    # Confirmed geometry still cannot be injected into a mass-only DB method.
    calculator_pane(page,'calc')
    choose_calculator_method(select,'Q-SKF-SIDE')
    calculator_pane(page,'node')
    expect(cavity).to_have_attribute('data-sources-verified','true')
    expect(apply).to_be_disabled()
    expect(cavity).to_contain_text('не имеет подходящего поля объёма')
    calculator_pane(page,'calc')
    choose_calculator_method(select,'Q-FILL')
    calculator_pane(page,'node')
    expect(confirm).to_be_checked()
    expect(apply).to_be_enabled()
    apply.click()
    calculator_pane(page,'calc')
    cap=q.locator('[data-simple-local="capacity"] input')
    expect(cap).not_to_have_value('')
    expected=report['zones']['bearing']['free_cm3']
    assert abs(float(cap.input_value().replace(',','.'))-expected)<1e-8
    expect(q.get_by_test_id('reference-applied')).to_contain_text('STEP отчёт')
    expect(v.get_by_test_id('quick-step-cavity-note')).to_be_visible()
    # Existing Q-FILL input fractions are retained, but set them explicitly.
    q.locator('[data-simple-input="density"] input').fill('0.9')
    q.locator('[data-simple-local="fraction"] input').fill('30')
    q.get_by_role('button',name='Рассчитать',exact=True).click()
    expect(q.get_by_test_id('simple-result')).to_have_attribute('data-status','arithmetic')
    zone=v.get_by_test_id('quick-fill-zone')
    expect(zone).to_have_count(1)
    assert abs(float(zone.get_attribute('data-capacity-cm3'))-expected)<1e-8
    assert abs(float(zone.get_attribute('data-filled-cm3'))-expected*.3)<1e-8
    expect(v.get_by_test_id('fill-section-toggle')).to_have_count(0)
    page.screenshot(path=str(output/'calculator-step-cavity-report.png'))
    def step_cleared():
        calculator_pane(page,'calc')
        expect(cap).to_have_value('')
        expect(q.get_by_test_id('simple-result')).to_have_count(0)
        expect(v.get_by_test_id('quick-step-cavity-note')).to_have_count(0)
    def reapply_step():
        calculator_pane(page,'node')
        expect(confirm).to_be_enabled()
        expect(apply).to_be_disabled()
        confirm.check()
        expect(confirm).to_be_checked()
        expect(apply).to_be_enabled()
        apply.click()
        calculator_pane(page,'calc')
        assert abs(float(cap.input_value().replace(',','.'))-expected)<1e-8
        q.get_by_role('button',name='Рассчитать',exact=True).click()
        expect(q.get_by_test_id('simple-result')).to_have_attribute('data-status','arithmetic')
    # Explicit removal revokes the approval and the actual result.
    calculator_pane(page,'node')
    cavity.get_by_role('button',name='Убрать объёмы STEP').click()
    expect(confirm).not_to_be_checked()
    expect(apply).to_be_disabled()
    step_cleared()
    reapply_step()
    # A bad replacement after a successful calculation must not leave the
    # previously verified volume/result active while the card shows failure.
    calculator_pane(page,'node')
    source_input.set_input_files(wrong_sources)
    expect(cavity.get_by_test_id('cavity-import-error')).to_contain_text('SHA-256 STEP не совпадает')
    expect(confirm).to_be_disabled()
    expect(apply).to_be_disabled()
    step_cleared()
    calculator_pane(page,'node')
    source_input.set_input_files(sources)
    expect(cavity).to_have_attribute('data-sources-verified','true')
    reapply_step()
    # Loading a different report (even the same bytes) starts a new approval.
    calculator_pane(page,'node')
    cavity.get_by_label('Отчёт полостей STEP JSON',exact=True).set_input_files(str(report_path))
    expect(cavity).to_have_attribute('data-context-match','true')
    expect(cavity).to_have_attribute('data-sources-verified','false')
    expect(confirm).to_be_disabled()
    step_cleared()
    calculator_pane(page,'node')
    source_input.set_input_files(sources)
    expect(cavity).to_have_attribute('data-sources-verified','true')
    reapply_step()
    # Geometry change invalidates the STEP origin, value, and result.
    calculator_pane(page,'node')
    manual.get_by_label('3D: D, мм',exact=True).fill('26')
    calculator_pane(page,'calc')
    expect(cap).to_have_value('')
    expect(q.get_by_test_id('simple-result')).to_have_count(0)
    expect(v.get_by_test_id('quick-step-cavity-note')).to_have_count(0)
    (output/'calculator-only.json').write_text(json.dumps({'status':'success','only_calculator':True,'mouse_drag_pixels_changed':True,'mouse_wheel_pixels_changed':True,'quarter_cut_and_restoration_pixels':True,'section_fill_overlay_pixels_and_restoration':True,'section_fill_readability_and_detail':True,'step_cavity_report_import_and_context_invalidation':True,'step_cavity_confirmation_visible_and_single_column':True,'step_same_size_sha_rejected_before_and_after_apply':True,'step_incompatible_method_rejected':True,'step_explicit_remove_clears_result':True,'step_new_report_revokes_approval':True,'snl_both_shaft_fits_mouse':True,'snl_one_click_section_fill':True,'snl_housing_fraction_only_cm3':505.2,'source_bound_22216_ek_capacity_cm3':79.2989271554,'source_bound_snl520_capacity_cm3':1263.157894736842,'housing_applied_cm3':1263,'assembly_fill_qa_g':254.34,'source_bound_22220_ek_capacity_cm3':202.09478038524355,'source_bound_assembly_fill_qa_g':281.9043,'housing_capacity_invalidation':True,'bearing_capacity_invalidation':True,'snl_dose_g':41.4,'dose_cm3_at_density_0_9':46,'retained_unknown':True,'initial_fill_cm3':3,'capacity_cm3':10,'fill_percent':30,'formula_substitution':True,'actual_inputs_table':True,'source_guide':True,'marked_comparison_g':[41.4,16.56],'restored_marks_cleared_via_ui':previous_marks,'flat_tabs':6,'accordion_count':0,'physical_offline_amd_test':False},indent=2),encoding='utf-8')


def p2_normal_inventory(page,output):
    # Reuse the independently reviewed 89/11 fixture inventory, through
    # actual user-visible controls, not injected application state.
    sys.path.insert(0,str(ROOT/'engine'))
    sys.path.insert(0,str(ROOT/'tests'))
    from test_quick_methods import ACTIVE,BLOCKED,contextual_payload
    from test_thermal_material_dependencies import report,scenario
    from tribolab.quick_methods import quick_spec,calculate_quick
    from tribolab.multicalc import METHODS
    units={'g':'г','h':'ч','kg':'кг','cm3':'см³','g/cm3':'г/см³','g/mm2':'г/мм²','cm3/kg':'см³/кг','cm3/h':'см³/ч','g/h':'г/ч','g/day':'г/сут','1/h':'ч⁻¹','rpm':'об/мин','mm':'мм','mm/s':'мм/с','kN':'кН','N':'Н','day':'сут','degC':'°C','1':'','%':'%'}
    q=page.get_by_test_id('simple-calculator')
    calculator_pane(page,'calc')
    select=q.get_by_label('Методика калькулятора',exact=True)
    # The DEV7 selector shows only one purpose and optional object. Verify the
    # exact union and every subgroup from the authoritative engine specifications;
    # the retained current method outside a browsing filter is not a group member.
    assert set(METHOD_GROUPS)==set(ACTIVE)|set(BLOCKED)
    task_filter=q.get_by_test_id('dev7-method-filter')
    grouping={}
    def group_options():
        return set(select.locator('optgroup:not([label^="Текущий расчёт"]) option').evaluate_all('(xs)=>xs.map(x=>x.value)'))
    for purpose in sorted(set(METHOD_GROUPS.values())):
        choose_calculator_task(q,purpose)
        expect(task_filter).to_have_attribute('data-group',purpose)
        expected_group={mid for mid in ACTIVE if METHOD_GROUPS[mid]==purpose}
        assert group_options()==expected_group,(purpose,group_options(),expected_group)
        by_scope={}
        for mid in expected_group:
            scope=quick_spec(METHODS[mid])['scope_info']['object']
            by_scope.setdefault(scope,set()).add(mid)
        scope_toggle=task_filter.get_by_test_id('dev8-scope-toggle')
        expect(scope_toggle).to_have_attribute('aria-expanded','false')
        scope_toggle.click()
        expect(scope_toggle).to_have_attribute('aria-expanded','true')
        scope_buttons=task_filter.locator('button[data-scope]:not([data-scope=""])')
        assert set(scope_buttons.evaluate_all('(xs)=>xs.map(x=>x.dataset.scope)'))==set(by_scope)
        for scope,mids in sorted(by_scope.items()):
            task_filter.locator('button[data-scope="'+scope+'"]').click()
            assert group_options()==mids,(purpose,scope,group_options(),mids)
        task_filter.locator('button[data-scope=""]').click()
        grouping[purpose]={scope:sorted(mids) for scope,mids in by_scope.items()}
    assert set(mid for scopes in grouping.values() for mids in scopes.values() for mid in mids)==set(ACTIVE)
    assert all(mid not in BLOCKED for scopes in grouping.values() for mids in scopes.values() for mid in mids)
    (output/'dev7-group-scope-coverage.json').write_text(json.dumps(grouping,ensure_ascii=False,indent=2),encoding='utf-8')
    q.locator('[data-task="fill"]').click()
    task_filter.get_by_test_id('dev8-scope-toggle').click()
    task_filter.locator('button[data-scope="assembly"]').click()
    task_filter.get_by_test_id('dev8-scope-toggle').click()
    expect(task_filter.get_by_test_id('dev8-scope-toggle')).to_contain_text('Объект:')
    assert group_options()=={mid for mid in ACTIVE if METHOD_GROUPS[mid]=='fill' and quick_spec(METHODS[mid])['scope_info']['object']=='assembly'}
    task_filter.scroll_into_view_if_needed()
    page.screenshot(path=str(output/'DEV7-assembly-method-group.png'))
    # Return to the still-preserved selected method before later test inputs.
    choose_calculator_method(select,select.input_value())
    # Every numeric fixture has its own synthetic node/material context.
    # The preceding STEP test deliberately leaves a tiny QA ring; it cannot
    # serve as the physical context of all 89 different methods.
    cases=[]
    for mid in ACTIVE:
        req=contextual_payload(mid);expected=report(scenario(mid))['results'][0]
        independent=calculate_quick(req)
        assert independent['status']=='arithmetic' and independent['value']==expected['value'],(mid,req,independent,expected)
        cases.append((mid,req,expected))
    calculator_pane(page,'grease')
    clear=q.get_by_test_id('quick-material').get_by_role('button',name='Снять выбор смазки',exact=True)
    if clear.count():clear.click()
    calculator_pane(page,'calc')
    # These are arithmetic fixtures, not confirmed service applications.
    service=q.get_by_test_id('mechanic-service-check')
    service.get_by_label('Обслуживаемость для обслуживания',exact=True).select_option('unknown')
    service.get_by_label('Путь подачи для обслуживания',exact=True).select_option('unknown')
    previous_geometry=None;previous_oil=None;rows=[]
    progress=output/'p2-inventory-progress.json'
    for mid,req,expected in cases:
        ctx=req['context'];spec=quick_spec(METHODS[mid])
        print('Contextual inventory: '+mid,flush=True)
        if previous_oil!=ctx['base_oil']:
            # Explicit visible manual material field, not a catalog identity,
            # injected state, disabled guard or fictional OEM approval.
            choose_calculator_method(select,'L-NSK-WIDE' if ctx['base_oil']=='Синтетическое' else 'L-NSK-GENERAL')
            oil=q.get_by_test_id('nsk-oil-guard').get_by_label('Базовое масло для NSK',exact=True)
            oil.select_option(ctx['base_oil'])
            expect(oil).to_have_value(ctx['base_oil'])
            previous_oil=ctx['base_oil']
        geometry={k:v for k,v in ctx.items() if k!='base_oil'}
        if geometry!=previous_geometry:
            calculator_pane(page,'node')
            q.get_by_label('Объект смазывания',exact=True).select_option(ctx['node'])
            manual=q.get_by_test_id('quick-manual')
            manual.get_by_label('Обозначение для 3D',exact=True).fill(ctx['designation'])
            # Family first: its real edit handler revokes the old width.
            manual.get_by_label('Тип для 3D',exact=True).select_option(ctx['family'])
            for key,label in [('bore_mm','3D: d, мм'),('outer_mm','3D: D, мм'),('width_mm','3D: ширина, мм')]:
                manual.get_by_label(label,exact=True).fill(str(ctx[key]))
            manual.get_by_label('Обозначение корпуса для 3D',exact=True).fill(ctx['housing_designation'])
            calculator_pane(page,'method')
            picker=q.get_by_test_id('method-picker')
            q.get_by_test_id('mechanic-service-check').get_by_label('Исполнение для обслуживания',exact=True).select_option(ctx['construction'])
            q.get_by_test_id('mechanic-service-check').get_by_label('Сепаратор для обслуживания',exact=True).select_option('yes' if ctx['metal_cage'] else 'no')
            calculator_pane(page,'calc')
            previous_geometry=geometry
        choose_calculator_method(select,mid)
        if mid in ('Q-ASSEMBLY-FILL','Q-RENEW-ASSEMBLY'):
            q.get_by_test_id('fill-mode').get_by_role('button',name='Суммарные полости',exact=True).click()
            expect(q.get_by_test_id('fill-mode')).to_have_attribute('data-mode','aggregate')
        for attr,fields,values in [('data-simple-input',spec['shared'],req['shared']),('data-simple-local',spec['local'],req['params'])]:
            for f in fields:
                key=f['key']
                if key=='fill_mode':continue  # actual mode button above
                wrap=q.locator(f'[{attr}="{key}"]')
                if key not in values:
                    # Optional fields omitted by this fixture cannot retain
                    # an older value; hidden alternate-mode inputs stay hidden.
                    if f.get('optional') and wrap.is_visible():
                        if f['type']=='choice':wrap.get_by_role('combobox').select_option('')
                        else:wrap.get_by_role('textbox').fill('')
                    continue
                if f['type']=='number' and f.get('min') is not None and f.get('min')==f.get('max'):
                    expect(wrap).to_be_visible();continue
                if f['type']=='choice':wrap.get_by_role('combobox').select_option(str(values[key]))
                else:wrap.get_by_role('textbox').fill(str(values[key]))
        # Source-only browser gate: both attempts must be the same visible
        # payload. Require a real successful response and rendered result.
        # Only one retry is allowed, and only after a transport failure.
        calculate_button=q.get_by_role('button',name='Рассчитать',exact=True)
        result=q.get_by_test_id('simple-result')
        pattern='**/api/quick-calculate'
        if mid=='Q-ABB-DAILY':
            # Exact failing case from CI 267. HTTP application errors must
            # not be retried; two failed transports must not display a result.
            for mode,wanted in [('http',1),('transport',2)]:
                failures=[]
                def fail_formula(route):
                    failures.append(route.request.post_data_json)
                    if mode=='http':route.fulfill(status=503,content_type='application/json',body=json.dumps({'error':'QA: formula unavailable'}))
                    else:route.abort('connectionfailed')
                page.route(pattern,fail_formula)
                try:
                    calculate_button.click()
                    expect(q.get_by_test_id('simple-error')).to_contain_text('QA: formula unavailable' if mode=='http' else 'Прервана связь с локальным ядром')
                    expect(calculate_button).to_be_enabled()
                    expect(result).to_have_count(0)
                    assert len(failures)==wanted,(mode,failures)
                    assert all(x==failures[0] for x in failures),(mode,failures)
                    assert failures[0]['id']==mid,(mode,failures)
                finally:page.unroute(pattern,fail_formula)
        requests=[];injected=[]
        def observe_formula(r):
            if r.method=='POST' and r.url.endswith('/api/quick-calculate'):requests.append(r)
        def drop_first_formula(route):
            injected.append(route.request.post_data_json)
            if len(injected)==1:route.abort('connectionfailed')
            else:route.continue_()
        if mid=='Q-ABB-DAILY':page.route(pattern,drop_first_formula)
        page.on('request',observe_formula)
        try:
            calculate_button.click()
            expect(result).to_have_attribute('data-status','arithmetic',timeout=30000)
            expect(calculate_button).to_be_enabled()
        finally:
            page.remove_listener('request',observe_formula)
            if mid=='Q-ABB-DAILY':page.unroute(pattern,drop_first_formula)
        assert 1<=len(requests)<=2,(mid,len(requests))
        actual=requests[-1].post_data_json
        assert actual['id']==mid,(mid,actual)
        assert all(r.post_data_json==actual for r in requests),(mid,'different retry payload')
        if len(requests)==2:assert requests[0].failure is not None,(mid,'retried without a transport failure')
        assert all(actual['context'].get(k)==v for k,v in ctx.items()),(mid,ctx,actual['context'])
        for key in ('shared','params'):
            clean=lambda d:{k:v for k,v in d.items() if v is not None and v!=''}
            assert clean(actual[key])==clean(req[key]),(mid,key,req[key],actual[key])
        response=requests[-1].response()
        assert response is not None and response.ok,(mid,actual,requests[-1].failure,response.status if response else None)
        returned=response.json()
        assert returned['status']=='arithmetic',(mid,actual,returned)
        assert returned['value']==expected['value'],(mid,actual,returned,expected)
        if mid=='Q-ABB-DAILY':
            assert len(injected)==len(requests)==2 and injected[0]==injected[1]==actual
            (output/'DEV751-formula-transport.json').write_text(json.dumps({'status':'success','method':mid,'attempts_on_disconnect':2,'attempts_on_http_error':1,'attempts_on_double_disconnect':2,'same_payload':True,'actual_returned_value':returned['value'],'unit':returned['unit']},indent=2),encoding='utf-8')
        shown=' '.join(q.get_by_test_id('simple-result-value').inner_text().split())
        u=units.get(expected['unit'],expected['unit'])
        kind=METHODS[mid]['kind']
        needs=METHODS[mid].get('needs',[])
        service_interval=kind=='relube_interval' and ('open_serviceable' in needs or mid in ('T-OEM-RELUBE','T-KOYO-INSERT','T-NSK-SELF-LUBE'))
        initial_closed=kind=='initial_mass' and ('open_serviceable' in needs or mid in ('Q-FILL','Q-RENEW')) and ctx['construction'] in ('sealed','shielded')
        route_initial=mid in ('Q-HOUSING-SIDE','Q-HOUSING-RING')
        if kind in ('relube_mass','relube_volume') or service_interval or initial_closed or route_initial:
            expect_label='Интервал не назначен' if service_interval else 'Заправка не назначена' if initial_closed or route_initial else 'Доза не назначена'
            assert shown==expect_label,(mid,shown)
            expect(q.get_by_test_id('mechanic-dose-blocked')).to_be_visible()
            teaching=q.get_by_test_id('mechanic-teaching-only')
            teaching.locator('summary').click()
            expect(teaching.locator('p')).to_be_visible()
            shown=' '.join(teaching.locator('p').inner_text().split()).split('. Число получено',1)[0]
        if u:
            assert shown.endswith(' '+u),(mid,shown,u)
            number=shown[:-len(u)].strip()
        else:number=shown
        number=number.replace(' ','').replace(',','.').replace('−','-')
        digits=len(number.partition('.')[2])
        assert abs(float(number)-expected['value'])<=.51*10**(-digits)+1e-10,(mid,number,expected['value'])
        rows.append({'method':mid,'expected':expected['value'],'unit':expected['unit'],'display':shown,'status':'PASS','request':actual,'response_status':returned['status']})
        progress.write_text(json.dumps({'completed':len(rows),'expected':len(ACTIVE),'rows':rows},ensure_ascii=False,indent=2),encoding='utf-8')
    calculator_pane(page,'method')
    method_fit_filter(q.get_by_test_id('method-picker'),'blocked')
    more=q.get_by_role('button',name=re.compile(r'^Показать ещё'))
    if more.count():more.first.click()
    blocked=q.get_by_test_id('method-picker').get_by_test_id('method-fit-row')
    assert set(blocked.evaluate_all('(xs)=>xs.map(x=>x.dataset.methodId)'))==set(BLOCKED)
    for mid in BLOCKED:
        item=blocked.and_(q.locator(f'[data-method-id="{mid}"]'))
        expect(item).to_have_attribute('data-fit','blocked')
        expect(item.get_by_role('button',name='Открыть',exact=True)).to_have_count(0)
    page.screenshot(path=str(output/'p2-11-blocked.png'))
    (output/'p2-inventory.json').write_text(json.dumps({'status':'success','arithmetic':len(rows),'blocked':len(BLOCKED),'rows':rows},ensure_ascii=False,indent=2),encoding='utf-8')
    # Reset the filter using visible controls before the next test.
    calculator_pane(page,'calc')



def method_filter_before_restart(page,output):
    """Object/search/reset affect discovery only, not the current arithmetic."""
    q=page.get_by_test_id('simple-calculator')
    select=q.get_by_label('Методика калькулятора',exact=True)
    calculator_pane(page,'calc')
    choose_calculator_method(select,'Q-SKF-SIDE')
    confirm_fixture_service_route(q,'side')
    expect(q.get_by_test_id('simple-result-value')).to_have_text('41,4 г')
    expect(q.get_by_test_id('simple-compare-toggle')).to_have_attribute('aria-pressed','false')
    q.get_by_test_id('simple-compare-toggle').click()
    expect(q.get_by_test_id('simple-compare-toggle')).to_have_attribute('aria-pressed','true')
    expect(q.get_by_test_id('quick-node-current')).to_contain_text('22220 EK')
    expect(q.get_by_test_id('quick-node-current')).to_contain_text('H 320')
    # Compare the same rendered-text representation before and after navigation.
    # The labelled housing/bearing rows contain CSS layout breaks; textContent
    # has no separating whitespace between their elements.
    node=q.get_by_test_id('quick-node-current').inner_text()
    d=q.locator('[data-simple-input="outer_mm"] input')
    b=q.locator('[data-simple-input="width_mm"] input')
    expect(d).to_have_value('180')
    expect(b).to_have_value('46')
    formula=q.get_by_test_id('simple-substitution').inner_text()
    expect(q.get_by_test_id('quick-draft-autosave')).to_have_attribute('data-state','saved',timeout=45000)
    calculator_pane(page,'method')
    picker=q.get_by_test_id('method-picker')
    reset=picker.get_by_test_id('method-filter-reset')
    reset.click()
    active=picker.get_by_test_id('method-active-context')
    expect(active).to_contain_text('Q-SKF-SIDE')
    obj=q.get_by_label('Объект методики',exact=True)
    search=q.get_by_label('Поиск в калькуляторе',exact=True)
    nav=q.get_by_test_id('quick-tabs')
    side=q.get_by_test_id('simple-compare-row').and_(q.locator('[data-method-id="Q-SKF-SIDE"]'))
    def unchanged():
        expect(nav.locator('[data-quick-tab="method"]')).to_have_attribute('aria-pressed','true')
        expect(q.locator('[data-quick-pane="method"]')).to_be_visible()
        expect(q.locator('[data-quick-pane="calc"]')).to_be_visible()
        expect(q.get_by_test_id('dev7-inline-reference')).to_be_visible()
        expect(select).to_have_value('Q-SKF-SIDE')
        expect(select.locator('option')).to_have_count(15)
        assert all(METHOD_GROUPS[mid]=='relube' for mid in select.locator('option').evaluate_all('(xs)=>xs.map(x=>x.value)'))
        expect(d).to_have_value('180')
        expect(b).to_have_value('46')
        expect(q.get_by_test_id('quick-node-current')).to_have_text(node,use_inner_text=True)
        expect(q.get_by_test_id('simple-result-value')).to_have_text('41,4 г')
        expect(q.get_by_test_id('simple-substitution')).to_have_text(formula)
        expect(q.get_by_test_id('simple-compare-toggle')).to_have_attribute('aria-pressed','true')
        expect(side).to_have_attribute('data-state','current')
        expect(side.get_by_test_id('simple-compare-value')).to_have_text('41,4 г')
        expect(q.get_by_test_id('quick-draft-autosave')).to_have_attribute('data-state','saved',timeout=45000)
    unchanged()
    open_method_refinement(picker)
    obj.select_option('housing')
    expect(active).to_have_attribute('data-outside-filter','true')
    expect(active).to_contain_text('Вне текущего фильтра')
    unchanged()
    # Displayed rows must actually be filtered, not merely the hidden calc select.
    found=picker.get_by_test_id('method-fit-row')
    for group in ('relevant','different','blocked'):
        method_fit_filter(picker,group)
        objects=found.evaluate_all('(xs)=>xs.map(x=>x.dataset.object)')
        assert all(v=='housing' for v in objects),objects
        if objects:break
    assert objects,'No housing rows in any group'
    active.scroll_into_view_if_needed()
    page.screenshot(path=str(output/'ux-filter-housing.png'))
    search.fill('NO-MATCH-TRIBOLAB-METHOD-QA-20261208')
    expect(found).to_have_count(0)
    expect(page.get_by_test_id('method-picker-filter-count')).to_have_count(1)
    expect(picker.get_by_test_id('method-picker-filter-count')).to_have_text('Карточек в выбранной группе: 0')
    expect(picker.get_by_test_id('method-filter-empty')).to_contain_text('Нет методик')
    expect(active).to_have_attribute('data-outside-filter','true')
    unchanged()
    active.scroll_into_view_if_needed()
    page.screenshot(path=str(output/'ux-filter-empty.png'))
    reset.click()
    expect(obj).to_have_value('')
    expect(search).to_have_value('')
    expect(picker.get_by_label('Операция подбора',exact=True)).to_have_value('')
    expect(picker.locator('[data-fit-filter=relevant]')).to_have_attribute('aria-pressed','true')
    unchanged()
    active.scroll_into_view_if_needed()
    page.screenshot(path=str(output/'ux-filter-reset.png'))
    (output/'ux-filter-before-restart.json').write_text(json.dumps({'status':'success','method':'Q-SKF-SIDE','result':'41,4 г','formula':formula,'node':node,'D':180,'B':46,'marked':True,'object_search_reset_list_only':True},ensure_ascii=False,indent=2),encoding='utf-8')

def method_filter_after_restart(page,output):
    """The actual new process must recover the same selected method and result."""
    q=page.get_by_test_id('simple-calculator')
    select=q.get_by_label('Методика калькулятора',exact=True)
    expect(select).to_have_value('Q-SKF-SIDE')
    expect(q.get_by_test_id('simple-result-value')).to_have_text('41,4 г')
    expect(q.get_by_test_id('simple-substitution')).to_have_text('0,005 × 180 × 46 = 41,4 г')
    expect(q.locator('[data-simple-input="outer_mm"] input')).to_have_value('180')
    expect(q.locator('[data-simple-input="width_mm"] input')).to_have_value('46')
    expect(q.get_by_test_id('simple-compare-toggle')).to_have_attribute('aria-pressed','true')
    expect(q.get_by_test_id('quick-node-current')).to_contain_text('SNL 520-617')
    expect(q.get_by_test_id('quick-node-current')).to_contain_text('22220 EK')
    expect(q.get_by_test_id('quick-node-current')).to_contain_text('H 320')
    page.screenshot(path=str(output/'ux-filter-after-restart.png'))
    calculator_pane(page,'compare')
    marks=q.get_by_test_id('simple-compare-row')
    expect(marks).to_have_count(2)
    side=marks.and_(q.locator('[data-method-id="Q-SKF-SIDE"]'))
    ring=marks.and_(q.locator('[data-method-id="Q-SKF-RING"]'))
    expect(side).to_have_attribute('data-state','current')
    expect(side.get_by_test_id('simple-compare-value')).to_have_text('41,4 г')
    expect(ring).to_have_attribute('data-state','current')
    expect(ring.get_by_test_id('simple-compare-value')).to_have_text('16,56 г')
    calculator_pane(page,'method')
    picker=q.get_by_test_id('method-picker')
    open_method_refinement(picker)
    q.get_by_label('Поиск в калькуляторе',exact=True).fill('Q-SKF-RING')
    expect(picker.get_by_test_id('method-active-context')).to_have_attribute('data-outside-filter','true')
    expect(select).to_have_value('Q-SKF-SIDE')
    target=picker.get_by_test_id('method-fit-row').and_(q.locator('[data-method-id="Q-SKF-RING"]'))
    if target.count()==0:method_fit_filter(picker,'different')
    expect(target).to_have_count(1)
    target.get_by_role('button',name='Открыть',exact=True).click()
    expect(q.get_by_test_id('quick-tabs').locator('[data-quick-tab="calc"]')).to_have_attribute('aria-pressed','true')
    expect(select).to_have_value('Q-SKF-RING')
    expect(q.get_by_test_id('simple-result-value')).to_have_text('Доза не назначена')
    confirm_fixture_service_route(q,'ring')
    expect(q.get_by_test_id('simple-result-value')).to_have_text('16,56 г')
    page.screenshot(path=str(output/'ux-filter-explicit-open.png'))
    # Return to the original ring-only comparison fixture for the remaining regression.
    calculator_pane(page,'compare')
    q.get_by_role('button',name='Убрать из сравнения Q-SKF-SIDE',exact=True).click()
    expect(marks).to_have_count(1)
    expect(ring).to_have_attribute('data-state','current')
    calculator_pane(page,'calc')
    expect(q.get_by_test_id('quick-draft-autosave')).to_have_attribute('data-state','saved',timeout=45000)
    (output/'ux-filter-after-restart.json').write_text(json.dumps({'status':'success','recovered_method':'Q-SKF-SIDE','recovered_g':41.4,'recovered_mark':True,'D':180,'B':46,'explicit_open':'Q-SKF-RING','ring_g':16.56},indent=2),encoding='utf-8')

def prepare_p2_comparison(page,output):
    q=page.get_by_test_id('simple-calculator')
    calculator_pane(page,'compare')
    marks=q.get_by_test_id('simple-compare-row')
    while marks.count():marks.first.get_by_role('button',name=re.compile(r'^Убрать из сравнения ')).click()
    calculator_pane(page,'calc')
    select=q.get_by_label('Методика калькулятора',exact=True)
    choose_calculator_method(select,'Q-SKF-SIDE')
    front=q.get_by_test_id('quick-node-picker')
    front.get_by_label('Найти узел или подшипник').fill('6205')
    front.locator('[data-node-choice="open-dgbb:DGBB-6205"]').click()
    choose_calculator_method(select,'T-NKE-LIFE')
    q.locator('[data-simple-input="rpm"] input').fill('1500')
    q.locator('[data-simple-input="temperature_c"] input').fill('70')
    row=q.locator('[data-testid="quick-nke-row"][data-row="ball:160/60/62"]')
    row.get_by_role('button',name='Выбрать строку',exact=True).click()
    expect(row).to_have_attribute('data-selected','true')
    expect(q.get_by_test_id('simple-nke-coefficients')).to_contain_text('a = 75')
    expect(q.get_by_test_id('simple-nke-coefficients')).to_contain_text('b = 18')
    q.get_by_role('button',name='Рассчитать',exact=True).click()
    expect(q.get_by_test_id('simple-result-value')).to_have_text(re.compile(r'^9[\s\u00a0\u202f]?550 ч$'))
    q.locator('[data-simple-input="rpm"] input').fill('1800')
    expect(q.get_by_test_id('quick-stale-result')).to_contain_text('1800')
    q.get_by_role('button',name='Рассчитать',exact=True).click()
    expect(q.get_by_test_id('simple-result-value')).to_have_text(re.compile(r'^7[\s\u00a0\u202f]?883,333'))
    expect(q.get_by_test_id('quick-result-change')).to_contain_text('1500')
    expect(q.get_by_test_id('quick-result-change')).to_contain_text('1800')
    expect(q.get_by_test_id('simple-actual-inputs')).to_be_visible()
    expect(q.get_by_test_id('simple-source')).to_be_visible()
    page.screenshot(path=str(output/'p2-nke-6205-recalculated.png'))
    calculator_pane(page,'grease')
    g=q.get_by_test_id('quick-material')
    search=g.get_by_label('Поиск смазки в калькуляторе')
    search.fill('Shell Gadus S2 V220 2')
    g.get_by_label('Карточка смазки в калькуляторе').select_option(label='Shell Gadus S2 V220 2 · Встроенная карточка')
    selected=g.get_by_test_id('quick-grease-selected')
    provenance=selected.get_by_test_id('material-source-details')
    shell=selected.get_by_test_id('material-source-section')
    expect(provenance).to_have_count(1)
    expect(shell).to_have_count(1)
    full=provenance.get_by_test_id('material-source-full')
    shell_note=shell.locator('p.reference-source')
    shell_links=shell.locator('small.reference-source')
    source_text=full.text_content()
    note_text=shell_note.text_content()
    links=shell_links.all_text_contents()
    assert source_text and len(source_text.strip())>160 and note_text and links
    search.fill('NO-MATCH-TRIBOLAB-QA')
    expect(g.get_by_test_id('quick-grease-no-match')).to_contain_text('Совпадений нет')
    expect(g.get_by_test_id('quick-grease-selected')).to_contain_text('Shell Gadus S2 V220 2')
    expect(g.get_by_test_id('quick-material-active')).to_contain_text('Применена: Shell Gadus S2 V220 2')
    expect(g.get_by_label('Карточка смазки в калькуляторе').locator('option[value=""]')).to_have_text('Выбрать другую карточку…')
    page.screenshot(path=str(output/'p2-grease-no-match.png'))
    # A long source is an intentional exception to the flat UI, not an
    # accordion hiding a working input. Confirm both exact texts are
    # accessible on wide/narrow screens and that opening them changes no material.
    old_viewport=page.viewport_size or page.evaluate('({width:innerWidth,height:innerHeight})')
    disclosure_checks=[]
    for width,height in [(1366,768),(390,844)]:
        page.set_viewport_size(dict(width=width,height=height))
        assert_flat_calculator_sections(q)
        for block,body,stem in [(provenance,full,'source'),(shell,shell_note,'shell')]:
            expect(block).not_to_have_attribute('open','')
            expect(body).not_to_be_visible()
            block.locator('summary').click()
            expect(block).to_have_attribute('open','')
            expect(body).to_be_visible()
            assert full.text_content()==source_text
            assert shell_note.text_content()==note_text and shell_links.all_text_contents()==links
            expect(g.get_by_test_id('quick-material-active')).to_contain_text('Применена: Shell Gadus S2 V220 2')
            if stem=='shell':expect(shell_links.first).to_be_visible()
            block.locator('summary').scroll_into_view_if_needed()
            page.wait_for_function('document.documentElement.scrollWidth <= innerWidth+2')
            page.screenshot(path=str(output/f'pass3-quick-{stem}-{width}.png'))
            block.locator('summary').click()
            expect(body).not_to_be_visible()
        disclosure_checks.append(dict(width=width,full_source_unchanged=True,shell_sources_unchanged=True,material_unchanged=True))
    page.set_viewport_size(old_viewport)
    (output/'pass3-quick-material-source.json').write_text(json.dumps(dict(status='success',checks=disclosure_checks),ensure_ascii=False,indent=2),encoding='utf-8')
    calculator_pane(page,'calc')
    choose_calculator_method(select,'Q-SKF-SIDE')
    front.get_by_label('Найти узел или подшипник').fill('SNL 520-617')
    expect(front.get_by_test_id('quick-node-compatibility')).to_be_visible()
    front.locator('[data-node-choice="SKF:SNL520_617__B22220_EK:TSN520L_SNL520_617_90"]').click()
    for mid,expected in [('Q-SKF-SIDE','41,4 г'),('Q-SKF-RING','16,56 г')]:
        choose_calculator_method(select,mid)
        confirm_fixture_service_route(q,'ring' if mid=='Q-SKF-RING' else 'side')
        q.get_by_role('button',name='Рассчитать',exact=True).click()
        expect(q.get_by_test_id('simple-result-value')).to_have_text(expected)
        q.get_by_test_id('simple-compare-toggle').click()
    q.get_by_test_id('quick-open-stand').click()
    stand=page.get_by_test_id('quick-result-stand')
    expect(stand).to_be_visible()
    expect(stand).to_contain_text('22220 EK')
    expect(stand).to_contain_text('SNL 520-617')
    expect(stand).to_contain_text('H 320')
    expect(stand).to_contain_text('Shell Gadus S2 V220 2')
    expect(stand.get_by_test_id('quick-stand-value')).to_contain_text('16,56 г')
    page.screenshot(path=str(output/'p2-result-stand.png'))
    expect(page.get_by_test_id('stand-modes').get_by_role('button',name='Учебный стенд подачи')).to_be_enabled()
    stand.get_by_role('button',name='Вернуться к текущему черновику').click()
    assert_visible_return(page,q,'16,56 г')
    page.screenshot(path=str(output/'ux-return-immediate-native-or-source.png'))
    page.get_by_test_id('engineering-workspace-toggle').click()
    expect(page.locator('aside')).to_be_visible()
    expect(page.get_by_role('button',name='Инженерный 3D-стенд',exact=True)).to_be_enabled()
    expect(page.get_by_role('button',name='Сценарии A/B',exact=True)).to_be_enabled()
    page.get_by_role('button',name='Реестр методов',exact=True).click()
    expect(page.get_by_test_id('method-library').get_by_test_id('library-total')).to_have_text('100')
    page.screenshot(path=str(output/'p2-normal-registry.png'))
    page.get_by_role('button',name='Архив расчётов',exact=True).click()
    expect(page.get_by_role('status')).to_contain_text('Архив расчётов загружен')
    page.get_by_role('button',name='Резервная копия',exact=True).click()
    expect(page.get_by_role('button',name='Экспорт резервной копии JSON',exact=True)).to_be_enabled()
    page.get_by_role('button',name='Пакет проекта',exact=True).click()
    expect(page.get_by_test_id('transfer-hub')).to_be_visible()
    page.get_by_test_id('engineering-workspace-toggle').click()
    expect(q.get_by_test_id('simple-result-value')).to_have_text('16,56 г')
    calculator_pane(page,'compare')
    expect(marks).to_have_count(2)
    q.get_by_role('button',name='Убрать из сравнения Q-SKF-SIDE',exact=True).click()
    expect(marks).to_have_count(1)
    expect(marks).to_have_attribute('data-method-id','Q-SKF-RING')
    expect(marks.get_by_test_id('simple-compare-value')).to_have_text('16,56 г')
    expect(q.get_by_test_id('quick-draft-autosave')).to_have_attribute('data-state','saved',timeout=45000)
    page.screenshot(path=str(output/'p2-compare-before-restart.png'))
    method_filter_before_restart(page,output)



def pen_keyboard_navigation(page,pen,output,linked=None,sizes=((1280,720),(390,844))):
    """Real focus and Tab sequence at desktop and narrow CSS viewport widths."""
    original=page.viewport_size or page.evaluate('({width:innerWidth,height:innerHeight})')
    fields=['Измеренные ряды A · CSV','Измеренные ряды B · CSV','Температура образца, °C']
    values={name:pen.get_by_label(name,exact=True).input_value() for name in fields}
    pa=pen.get_by_test_id('gl-pen-archive')
    archive_heading=pa.get_by_test_id('gl-pen-archive-heading')
    input_heading=pen.get_by_test_id('gl-pen-input-heading')
    to_archive=pen.get_by_role('button',name='К архиву измерений',exact=True)
    to_input=pa.get_by_role('button',name='К вводу измерений',exact=True)
    timer=pen.get_by_test_id('gl-pen-time')
    def assert_focus(heading):
        expect(heading).to_be_focused()
        assert heading.get_attribute('tabindex')=='-1'
        box=heading.bounding_box()
        assert box and box['y']>=-1 and box['y']+box['height']<=page.evaluate('innerHeight')+1,box
    results=[]
    try:
        for width,height in sizes:
            page.set_viewport_size(dict(width=width,height=height))
            assert page.evaluate('innerWidth')==width
            if linked is None:
                pen.get_by_role('button',name='В начало',exact=True).click()
                pen.get_by_role('button',name='Воспроизвести',exact=True).click()
                expect(pen.get_by_role('button',name='Пауза',exact=True)).to_be_visible()
                expect(timer).not_to_have_text('0 с',timeout=5000)
            else:
                expect(pa.get_by_test_id('gl-pen-linked')).to_contain_text(linked)
                expect(timer).to_have_text('5 с')
            to_archive.focus()
            if linked is None:expect(pen.get_by_role('button',name='Пауза',exact=True)).to_have_count(1)
            page.keyboard.press('Enter')
            assert_focus(archive_heading)
            expect(pen.get_by_role('button',name='Воспроизвести',exact=True)).to_have_count(1)
            paused=timer.text_content()
            # Verify the clock really stays paused, not merely the button label.
            page.wait_for_timeout(200)
            expect(timer).to_have_text(paused)
            suffix='linked' if linked else 'paused'
            page.screenshot(path=str(output/f'ux-pen-{width}-archive-{suffix}.png'))
            page.keyboard.press('Tab')
            expect(to_input).to_be_focused()
            assert page.evaluate("!!document.activeElement?.closest('[data-testid=gl-pen-archive]')")
            page.keyboard.press('Enter')
            assert_focus(input_heading)
            page.screenshot(path=str(output/f'ux-pen-{width}-input-{suffix}.png'))
            page.keyboard.press('Tab')
            expect(to_archive).to_be_focused()
            assert page.evaluate("!document.activeElement?.closest('[data-testid=gl-pen-archive]')")
            for name,value in values.items():expect(pen.get_by_label(name,exact=True)).to_have_value(value)
            expect(timer).to_have_text(paused)
            if linked:expect(pa.get_by_test_id('gl-pen-linked')).to_contain_text(linked)
            results.append({'width':width,'archive_focus':True,'archive_next_tab':True,'input_focus':True,'input_next_tab':True,'paused':True,'draft_unchanged':True,'link_unchanged':bool(linked),'time':paused})
    finally:
        page.set_viewport_size(original)
    (output/('ux-pen-keyboard-linked.json' if linked else 'ux-pen-keyboard-paused.json')).write_text(json.dumps({'status':'success','rows':results},ensure_ascii=False,indent=2),encoding='utf-8')


def verify_ab_help(page,lab,trigger,topic,heading,output,suffix,escape=False,expand=False,offline=False,already_offline=False):
    """The actual packaged PNGs must decode with the network disabled.
    No source mock or placeholder can satisfy this check."""
    width=page.evaluate('innerWidth')
    expected={'route':7,'node':2,'rpm':3,'temperature':3,'B':4,'tds':2,'compat':1,'rheo':4,'pen':6,'density':2,'penetration':2,'pipe':2,'heat':2,'ehl':2,'cycle':7,'L2':3,'report':2,'teaching':14}[topic]
    trigger.scroll_into_view_if_needed();trigger.focus()
    before=page.evaluate('({x:scrollX,y:scrollY})')
    if offline and not already_offline:page.context.set_offline(True)
    try:
        page.keyboard.press('Enter')
        dialog=lab.get_by_test_id('gl-help')
        expect(dialog).to_be_visible(timeout=10000)
        expect(dialog).to_have_attribute('data-topic',topic)
        expect(dialog.get_by_role('heading',name=heading,exact=True)).to_be_focused()
        expect(dialog).to_contain_text('Типичная ошибка')
        expect(dialog).to_contain_text('Если данных нет')
        expect(dialog.get_by_test_id('gl-help-image-pending')).to_have_count(0)
        expect(dialog.get_by_test_id('gl-help-figure')).to_have_count(expected)
        dims=dialog.bounding_box()
        assert dims and dims['x']>=-1 and dims['x']+dims['width']<=width+1,dims
        # Each actual crop has its own verified dimensions and source CI.
        # Assert exact natural size and the correct desktop/mobile data URI.
        asset_manifest=json.loads((ROOT/'apps/desktop/src/grease_lab/help_assets/manifest.json').read_text(encoding='utf-8'))
        variant=390 if width<=620 else 1366
        ending=f'-{variant}.png'
        expected_assets={x['path'][:-len(ending)]:x for x in asset_manifest['files'] if x['path'].endswith(ending)}
        page.wait_for_function("""expected=>{
          const imgs=Array.from(document.querySelectorAll('[data-testid=gl-help] img')).filter(i=>i.getClientRects().length);
          return imgs.length>0&&imgs.every(i=>{
            const f=i.closest('figure'),m=expected[f.dataset.image];
            return !!m&&i.complete&&i.naturalWidth===m.dimensions[0]&&i.naturalHeight===m.dimensions[1]&&Number(f.dataset.sourceCi)===m.source_ci&&i.currentSrc.startsWith('data:image/png;base64,');
          });
        }""",arg=expected_assets,timeout=15000)
        figures=dialog.get_by_test_id('gl-help-figure').evaluate_all("""fs=>fs.map(f=>({
          step:Number(f.dataset.step),name:f.dataset.image,source_ci:Number(f.dataset.sourceCi),marker:f.querySelector('.gl-help-step').textContent,
          alt:f.querySelector('img').alt,caption:f.querySelector('figcaption').textContent,
          steps:f.closest('dialog').querySelectorAll('ol>li').length,
          visible:!!f.getClientRects().length
        }))""")
        assert all(1<=f['step']<=f['steps'] and f['marker']==str(f['step']) and f['alt'].startswith('Шаг '+str(f['step'])+'.') and 'Учебный режим' in f['caption'] and f['name'] in expected_assets and f['source_ci']==expected_assets[f['name']]['source_ci'] and ('CI '+str(f['source_ci'])) in f['caption'] for f in figures),figures
        zoom_checked=False
        if expand and width>620:
            zoom=dialog.get_by_test_id('gl-help-expand')
            expect(zoom).to_have_count(1)
            expect(zoom).to_have_text('Увеличить изображения')
            expect(zoom).to_have_attribute('aria-pressed','false')
            collapsed_width=dialog.bounding_box()['width']
            zoom.click()
            expect(zoom).to_have_text('Свернуть изображения')
            expect(zoom).to_have_attribute('aria-pressed','true')
            page.wait_for_function("document.querySelector('[data-testid=gl-help]').getBoundingClientRect().width>900")
            assert dialog.bounding_box()['width']>collapsed_width
            page.screenshot(path=str(output/f'ab-help-{topic}-{suffix}-expanded.png'))
            zoom.click()
            expect(zoom).to_have_text('Увеличить изображения')
            expect(zoom).to_have_attribute('aria-pressed','false')
            page.wait_for_function("w=>Math.abs(document.querySelector('[data-testid=gl-help]').getBoundingClientRect().width-w)<=2",arg=collapsed_width)
            zoom_checked=True
        first=dialog.get_by_test_id('gl-help-figure').first
        first.scroll_into_view_if_needed()
        page.screenshot(path=str(output/f'ab-help-{topic}-{suffix}.png'))
        if escape:page.keyboard.press('Escape')
        else:dialog.get_by_test_id('gl-help-close').click()
        expect(dialog).to_have_count(0)
        expect(trigger).to_be_focused()
        page.wait_for_function("p=>Math.abs(scrollX-p.x)<=2&&Math.abs(scrollY-p.y)<=2",arg=before)
        after=page.evaluate('({x:scrollX,y:scrollY})')
        return {'topic':topic,'focus_restored':True,'scroll_before':before,'scroll_after':after,'bundled_images':len(figures),'visible_images':sum(f['visible'] for f in figures),'image_pixels':{f['name']:expected_assets[f['name']]['dimensions'] for f in figures},'inline_png':True,'zoom_both_states_checked':zoom_checked,'network_disabled':offline,'close':'Escape' if escape else 'button','figures':figures}
    finally:
        if offline and not already_offline:page.context.set_offline(False)

def jump_lab_issue(scope,test_id,label,selected=None):
    """The real rendered error must focus exactly the corresponding field."""
    error=scope.get_by_test_id(test_id)
    expect(error).to_be_visible()
    field=scope.get_by_label(label,exact=True)
    before=field.input_value()
    expect(field).to_have_attribute('aria-invalid','true')
    error.get_by_test_id(test_id+'-jump').click()
    expect(field).to_be_focused()
    expect(field).to_have_value(before)
    if selected is not None:
        assert field.evaluate('el=>el.value.slice(el.selectionStart,el.selectionEnd)')==selected
    return field


def capture_lab_frame(page,anchor,output,name):
    anchor.evaluate("el=>el.scrollIntoView({block:'center',inline:'nearest',behavior:'instant'})")
    page.screenshot(path=str(output/(name+'.png')),animations='disabled')


def verify_measurement_imports(page,lab,output,suffix):
    """Actual source/native UI: staged local imports; no archive save."""
    inputs=ROOT/'docs'/'lab_demo_inputs'
    result=[]
    tool_help=[]
    def select_csv(scope,raw_field,import_id,label,path,expected_count,bad):
        panel=scope.get_by_test_id(import_id)
        file=panel.get_by_label(label,exact=True)
        preview=panel.get_by_test_id(import_id+'-preview')
        apply=panel.get_by_test_id(import_id+'-apply')
        old=raw_field.input_value()
        file.set_input_files({'name':'invalid.csv','mimeType':'text/csv','buffer':bad.encode('utf-8')})
        expect(panel.get_by_test_id(import_id+'-error')).to_contain_text('Строка 2')
        rejected=panel.get_by_test_id(import_id+'-rejected-row')
        expect(rejected).to_contain_text('invalid.csv · строка 2')
        expect(rejected.locator('pre')).to_have_text(bad.splitlines()[1])
        expect(panel.get_by_test_id(import_id+'-retry')).to_be_visible()
        expect(raw_field).to_have_value(old)
        expect(preview).to_have_count(0)
        panel.scroll_into_view_if_needed()
        if path.name in ('HB_A_T20.csv','PEN_A.csv','PEN_B.csv'):
            capture_lab_frame(page,rejected,output,f'csv-{path.stem}-{suffix}-error')
        if path.name=='HB_A_T20.csv':
            verify_ab_help(page,lab,panel.get_by_test_id(import_id+'-error-help'),'rheo','Реометр: кривые и подбор HB',output,suffix+'-error',offline=True)
            expect(rejected.locator('pre')).to_have_text(bad.splitlines()[1])
            expect(raw_field).to_have_value(old)
        payload={'name':path.name,'mimeType':'text/csv','buffer':path.read_bytes()}
        file.set_input_files(payload)
        expect(preview).to_contain_text(f'{expected_count} строк')
        expect(rejected).to_have_count(0)
        expect(preview.locator('tbody tr')).to_have_count(min(expected_count,5))
        expect(apply).to_be_disabled()
        expect(raw_field).to_have_value(old)
        if path.name in ('HB_A_T20.csv','PEN_A.csv'):
            topic,heading=('rheo','Реометр: кривые и подбор HB') if path.name.startswith('HB') else ('pen','Пенетрометр: воспроизведение A/B')
            tool_help.append(verify_ab_help(page,lab,panel.get_by_test_id(import_id+'-help'),topic,heading,output,suffix,escape=True,expand=topic=='rheo',offline=True))
            expect(preview).to_be_visible()
            expect(raw_field).to_have_value(old)
            expect(apply).to_be_disabled()
        panel.get_by_test_id(import_id+'-confirm').check()
        expect(apply).to_be_enabled()
        panel.get_by_test_id(import_id+'-cancel').click()
        expect(preview).to_have_count(0)
        expect(raw_field).to_have_value(old)
        file.set_input_files(payload)
        expect(preview).to_be_visible()
        expect(apply).to_be_disabled()
        panel.get_by_test_id(import_id+'-confirm').check()
        preview.scroll_into_view_if_needed()
        page.screenshot(path=str(output/f'csv-{path.stem}-{suffix}-preview.png'))
        apply.click()
        expect(preview).to_have_count(0)
        expected=path.read_text(encoding='utf-8')
        expect(raw_field).to_have_value(expected)
        result.append({'file':path.name,'count':expected_count,'raw_equal':True,'error_row':2,'cancel_preserved':True,'confirm_required':True,'rejected_row_visible':True})
    lab.get_by_role('button',name='Реометр',exact=True).click()
    rheo=lab.get_by_test_id('gl-material-tools').locator('article.panel').filter(has=page.get_by_role('heading',name='Виртуальный реометр · расчётные кривые',exact=True))
    expect(rheo.get_by_test_id('gl-field-guide')).to_have_count(7)
    expect(rheo.get_by_label('Источник измерений',exact=True)).to_have_count(0)
    raw=rheo.get_by_label('Точки реометра',exact=True)
    t=rheo.get_by_label('T, °C',exact=True)
    old=(raw.input_value(),t.input_value())
    try:
        # A manual row is editable in place; a rejected file is not.
        t.fill('')
        raw.fill('0.1;261\n1;bad\n5;347\n20;458')
        rheo.get_by_role('button',name='Определить HB',exact=True).click()
        jump_lab_issue(rheo,'gl-rheo-error','T, °C')
        t.fill('20')
        rheo.get_by_role('button',name='Определить HB',exact=True).click()
        jump_lab_issue(rheo,'gl-rheo-error','Точки реометра',selected='1;bad')
        expect(rheo.get_by_test_id('gl-fit-result')).to_have_count(0)
        page.screenshot(path=str(output/f'error-rheo-row-{suffix}.png'))
        for side in ('A','B'):
            for temp in (20,80):
                t.fill(str(temp))
                select_csv(rheo,raw,'gl-hb-csv','Импорт экспериментальных данных',inputs/f'HB_{side}_T{temp}.csv',6,'0.1;261\n1;bad\n5;347\n20;458')
                expect(t).to_have_value(str(temp))
                expect(rheo.get_by_test_id('gl-hb-origin')).to_contain_text(f'HB_{side}_T{temp}.csv')
                expect(rheo.get_by_test_id('gl-hb-origin')).to_contain_text('не подтверждено')
                rheo.get_by_role('button',name='Определить HB',exact=True).click()
                expect(rheo.get_by_test_id('gl-fit-result')).to_contain_text('6 точек')
                rheo.get_by_test_id('gl-fit-result').scroll_into_view_if_needed()
                page.screenshot(path=str(output/f'csv-HB_{side}_T{temp}-{suffix}-result.png'))
    finally:
        raw.fill(old[0]);t.fill(old[1])
    lab.get_by_role('button',name='Пенетрометр',exact=True).click()
    pen=lab.get_by_test_id('gl-penetrometer')
    expect(pen.get_by_test_id('gl-field-guide')).to_have_count(12)
    for side in ('A','B'):expect(pen.get_by_label('Источник измерений '+side,exact=True)).to_have_count(0)
    protocol=[('Метод / редакция протокола','Synthetic QA'),('Конус: масштаб, тип и чертёж','QA cone'),('Масса подвижной сборки, г','150'),('Внутренний диаметр чашки, мм','70'),('Высота образца, мм','65'),('Температура образца, °C','25'),('Двойные ходы обработки','60'),('Прибор / запись калибровки','QA calibration')]
    fields=protocol+[(f'Партия / образец {side}',f'QA {side}') for side in ('A','B')]
    previous={label:pen.get_by_label(label,exact=True).input_value() for label,_ in fields}
    previous.update({f'Измеренные ряды {side} · CSV':pen.get_by_label(f'Измеренные ряды {side} · CSV',exact=True).input_value() for side in ('A','B')})
    try:
        pen.get_by_label('Метод / редакция протокола',exact=True).fill('')
        pen.get_by_test_id('gl-pen-prepare').click()
        jump_lab_issue(pen,'gl-pen-error','Метод / редакция протокола')
        pen.get_by_role('button',name='60 двойных ходов',exact=True).click()
        for label,value in fields:pen.get_by_label(label,exact=True).fill(value)
        pen.get_by_label('Измеренные ряды A · CSV',exact=True).fill((inputs/'PEN_A.csv').read_text(encoding='utf-8'))
        pen.get_by_label('Измеренные ряды B · CSV',exact=True).fill('0;0;0;0\n2;10;bad;14\n5;25;27;29')
        pen.get_by_test_id('gl-pen-prepare').click()
        expect(pen.get_by_test_id('gl-pen-error')).to_contain_text('B · Строка 2')
        jump_lab_issue(pen,'gl-pen-error','Измеренные ряды B · CSV',selected='2;10;bad;14')
        expect(pen.get_by_test_id('gl-pen-result')).to_have_count(0)
        page.screenshot(path=str(output/f'error-pen-B-row-{suffix}.png'))
        for side in ('A','B'):
            raw=pen.get_by_label(f'Измеренные ряды {side} · CSV',exact=True)
            select_csv(pen,raw,'gl-pen-csv-'+side,'Импорт измерений '+side+' CSV',inputs/f'PEN_{side}.csv',3,'0;0;0;0\n2;10;bad;14\n5;25;27;29')
            expect(pen.get_by_test_id('gl-pen-origin-'+side)).to_contain_text(f'PEN_{side}.csv')
            expect(pen.get_by_test_id('gl-pen-origin-'+side)).to_contain_text('не подтверждено')
        pen.get_by_test_id('gl-pen-prepare').click()
        expect(pen.get_by_test_id('gl-pen-result')).to_be_visible()
        pen.get_by_role('button',name='Отсчёт 5 с',exact=True).click()
        expect(pen.get_by_test_id('gl-pen-time')).to_have_text('5 с')
        with page.expect_download() as e:pen.get_by_role('button',name='Экспорт исходных рядов JSON',exact=True).click()
        target=output/f'csv-pen-{suffix}-result.json'
        e.value.save_as(str(target))
        replay=json.loads(target.read_text(encoding='utf-8'))
        assert [x['penetration_01mm'] for x in replay['readings']]==[270,200]
        assert all(x['exact'] for x in replay['readings'])
        assert all(f'PEN_{side}.csv' in sample['source'] and 'не подтверждено' in sample['source'] for side,sample in zip(('A','B'),replay['study']['samples']))
        # Re-import identical rows under a different name: only provenance
        # changes; the completed result and the exact 5 s reading survive.
        panel=pen.get_by_test_id('gl-pen-csv-A')
        panel.get_by_label('Импорт измерений A CSV',exact=True).set_input_files({'name':'same-rows.csv','mimeType':'text/csv','buffer':(inputs/'PEN_A.csv').read_bytes()})
        expect(panel.get_by_test_id('gl-pen-csv-A-preview')).to_be_visible()
        panel.get_by_test_id('gl-pen-csv-A-confirm').check()
        panel.get_by_test_id('gl-pen-csv-A-apply').click()
        expect(pen.get_by_test_id('gl-pen-origin-A')).to_contain_text('same-rows.csv')
        expect(pen.get_by_test_id('gl-pen-result')).to_be_visible()
        expect(pen.get_by_test_id('gl-pen-time')).to_have_text('5 с')
        pen.get_by_test_id('gl-pen-result').scroll_into_view_if_needed()
        page.screenshot(path=str(output/f'csv-PEN-{suffix}-result.png'))
        reads=pen.get_by_test_id('gl-pen-result').locator('article.gl-sample')
        expect(reads).to_have_count(2)
        for index,side in enumerate(('A','B')):capture_lab_frame(page,reads.nth(index),output,f'lab-pen-readout-{side}-{suffix}')
    finally:
        for label,value in previous.items():pen.get_by_label(label,exact=True).fill(value)
    lab.get_by_role('button',name='Физические расчёты',exact=True).click()
    expect(lab.get_by_test_id('dev71-lab-content')).to_have_attribute('data-active-tool','other')
    expect(lab.get_by_test_id('dev71-lab-content')).to_be_focused()
    # These synthetic values are the same teaching examples shown in the help.
    examples={
        'density':([('ρref, кг/м³','900'),('Tref, °C','20'),('β, 1/К','0.0006'),('Рабочая T, °C','60'),('Tmin измерения, °C','20'),('Tmax измерения, °C','80')],'Рабочая T, °C','81'),
        'penetration':([('До обработки, 0,1 мм','280'),('После обработки, 0,1 мм','295')],'После обработки, 0,1 мм','1001'),
        'pipe':([('Внутренний радиус, мм','1'),('Длина, м','1'),('Перепад, бар','1'),('τy, Па','250'),('K, Па·сⁿ','40'),('n','0.55')],'Внутренний радиус, мм','0'),
        'heat':([('Начальная T, °C','40'),('Окружающая T, °C','25'),('Обороты, об/мин','900'),('Момент трения, Н·м','0.3'),('Прочие теплопритоки, Вт','0'),('H, Вт/К','1'),('C, Дж/К','400'),('Время, с','600')],'C, Дж/К','0'),
        'ehl':([('U','1e-10'),('G','1000'),('W','1e-5'),('k эллиптичности','1'),('Rx, мм','10'),('Rq1, мкм','0.1'),('Rq2, мкм','0.2')],'k эллиптичности','9'),
    }
    for tool,count,heading in [('density',6,'Плотность при температуре'),('penetration',2,'Пенетрация и механическая стабильность'),('pipe',6,'Прокачиваемость: прямая труба HB'),('heat',8,'Нагрев и тепловой баланс'),('ehl',7,'EHL и λ: эталонный контакт')]:
        choose_physical(lab,tool)
        card=lab.get_by_test_id('gl-tool-'+tool)
        expect(card.get_by_test_id('gl-field-guide')).to_have_count(count)
        expect(card.get_by_label('Источник входных данных / протокол',exact=True)).to_have_count(0)
        expect(card.get_by_test_id('gl-origin-'+tool)).to_contain_text('не подтверждено')
        values=card.locator('input').evaluate_all('(xs)=>xs.map(x=>x.value)')
        tool_help.append(verify_ab_help(page,lab,card.get_by_test_id('gl-help-open-'+tool),tool,heading,output,suffix,offline=True))
        assert values==card.locator('input').evaluate_all('(xs)=>xs.map(x=>x.value)')
        card.scroll_into_view_if_needed()
        page.screenshot(path=str(output/f'guide-{tool}-{suffix}.png'))
        fields,invalid_label,invalid_value=examples[tool]
        originals={label:card.get_by_label(label,exact=True).input_value() for label,_ in fields}
        try:
            for label,value in fields:card.get_by_label(label,exact=True).fill(value)
            card.get_by_label(invalid_label,exact=True).fill('')
            card.get_by_role('button',name='Рассчитать',exact=True).click()
            jump_lab_issue(card,'gl-card-error-'+tool,invalid_label)
            card.get_by_label(invalid_label,exact=True).fill(invalid_value)
            card.get_by_role('button',name='Рассчитать',exact=True).click()
            jump_lab_issue(card,'gl-card-error-'+tool,invalid_label)
            expect(card.get_by_test_id('gl-result-'+tool)).to_have_count(0)
            card.get_by_label(invalid_label,exact=True).fill(dict(fields)[invalid_label])
            card.get_by_role('button',name='Рассчитать',exact=True).click()
            result_card=card.get_by_test_id('gl-result-'+tool)
            expect(result_card).to_be_visible()
            expect(card.get_by_test_id('gl-card-error-'+tool)).to_have_count(0)
            capture_lab_frame(page,result_card,output,f'lab-physical-{tool}-result-{suffix}')
        finally:
            for label,value in originals.items():card.get_by_label(label,exact=True).fill(value)
        expect(card.get_by_test_id('gl-result-'+tool)).to_have_count(0)
    lab.get_by_role('button',name='Рабочие циклы',exact=True).click()
    cycle=lab.get_by_test_id('gl-cycle')
    expect(cycle.get_by_test_id('gl-field-guide').first).to_be_visible()
    cycle.get_by_test_id('gl-field-guide').first.scroll_into_view_if_needed()
    page.screenshot(path=str(output/f'guide-cycle-{suffix}.png'))
    for label in ('Источник момента, теплоотдачи и режимов','Источник состава и исходных масс','Этап 1 · Протокол измерения переноса'):
        expect(cycle.get_by_label(label,exact=True)).to_have_count(0)
    # A complete manual cycle without reference fields; stage-label edit
    # must not discard the numeric result.
    cycle.get_by_role('button',name='Ввод своих данных',exact=True).click()
    for label,value in [('Начальная T, °C','20'),('Теплоёмкость, Дж/К','100'),('Этап 1 · Длительность, с','50'),('Этап 1 · Обороты со знаком, об/мин','0'),('Этап 1 · T среды, °C','20'),('Этап 1 · Момент трения, Н·м','0'),('Этап 1 · Прочие теплопритоки, Вт','10'),('Этап 1 · Теплоотдача, Вт/К','0')]:
        cycle.get_by_label(label,exact=True).fill(value)
    cycle.get_by_role('button',name='+ Добавить этап',exact=True).click()
    for label,value in [('Этап 2 · Длительность, с','50'),('Этап 2 · Обороты со знаком, об/мин','0'),('Этап 2 · T среды, °C','301'),('Этап 2 · Момент трения, Н·м','0'),('Этап 2 · Прочие теплопритоки, Вт','10'),('Этап 2 · Теплоотдача, Вт/К','0')]:
        cycle.get_by_label(label,exact=True).fill(value)
    cycle.get_by_test_id('gl-cycle-run').click()
    jump_lab_issue(cycle,'gl-cycle-error','Этап 2 · T среды, °C')
    expect(cycle.get_by_label('Этап 1 · T среды, °C',exact=True)).to_have_value('20')
    expect(cycle.get_by_test_id('gl-cycle-result')).to_have_count(0)
    page.screenshot(path=str(output/f'error-cycle-phase2-{suffix}.png'))
    cycle.get_by_test_id('gl-cycle-phase-1').get_by_role('button',name='Удалить',exact=True).click()
    cycle.get_by_test_id('gl-cycle-run').click()
    expect(cycle.get_by_test_id('gl-cycle-result')).to_be_visible()
    expect(cycle.get_by_test_id('gl-cycle-origin')).to_contain_text('не подтверждено')
    before_energy=cycle.get_by_test_id('gl-cycle-energy').inner_text()
    tool_help.append(verify_ab_help(page,lab,cycle.get_by_test_id('gl-help-open-cycle'),'cycle','Рабочий цикл: тепло и подпитка',output,suffix,escape=True,offline=True))
    expect(cycle.get_by_test_id('gl-cycle-energy')).to_have_text(before_energy)
    cycle.get_by_label('Этап 1 · Название',exact=True).fill('Переименованный этап')
    expect(cycle.get_by_test_id('gl-cycle-result')).to_be_visible()
    expect(cycle.get_by_test_id('gl-cycle-energy')).to_have_text(before_energy)
    with page.expect_download() as e:cycle.get_by_test_id('gl-cycle-export').click()
    target=output/f'cycle-manual-{suffix}.json'
    e.value.save_as(str(target))
    data=json.loads(target.read_text(encoding='utf-8'))
    assert data['result']['final']['T_C']==25
    assert data['result']['spec']['phases'][0]['name']=='Переименованный этап'
    assert data['result']['segments'][0]['name']=='Переименованный этап'
    assert data['result']['spec']['evidence']=='user_data' and 'не подтверждено' in data['result']['spec']['source']
    cycle.get_by_test_id('gl-cycle-result').scroll_into_view_if_needed()
    page.screenshot(path=str(output/f'cycle-manual-{suffix}.png'))
    cycle.get_by_test_id('gl-cycle-demo').click()
    for i in range(3):capture_lab_frame(page,cycle.get_by_test_id('gl-cycle-phase-'+str(i)),output,f'lab-cycle-stage-{i+1}-{suffix}')
    cycle.get_by_test_id('gl-cycle-run').click()
    expect(cycle.get_by_test_id('gl-cycle-result')).to_be_visible()
    capture_lab_frame(page,cycle.get_by_test_id('gl-cycle-result'),output,f'lab-cycle-demo-result-{suffix}')
    cycle.get_by_role('button',name='Ввод своих данных',exact=True).click()
    (output/f'csv-import-{suffix}.json').write_text(json.dumps({'status':'success','viewport':page.evaluate('({width:innerWidth,height:innerHeight})'),'fixtures':result,'pen_5s':[270,200],'automatic_provenance':True,'pen_same_rows_preserve_replay':True,'manual_cycle_without_source':True,'rename_preserved_cycle':True,'input_error_navigation':{'manual_HB_line':True,'manual_pen_B_line':True,'five_physical_cards':True,'cycle_phase_2':True,'rejected_file_not_applied':True},'help':tool_help},ensure_ascii=False,indent=2),encoding='utf-8')
    print(f'Laboratory CSV {suffix}: six original fixtures PASS',flush=True)


def teaching_readonly_rpc(page,method,params=None):
    """Use only the existing read/inspect operations on the actual source/native backend."""
    routes={'backup.export':'/api/backup-export','quick.draft.recovery.get':'/api/quick-draft-recovery','grease.l1.inspect':'/api/grease-l1-inspect','grease.study.list':'/api/grease-study-list','grease.study.load':'/api/grease-study-load'}
    assert method in routes
    return page.evaluate("""async ({method,params,path})=>{
      if('__TAURI_INTERNALS__' in window){
        const request={protocol:1,request_id:'qa-teaching-readonly',method,params};
        const raw=await window.__TAURI_INTERNALS__.invoke('desktop_rpc',{requestJson:JSON.stringify(request)});
        const reply=JSON.parse(raw);
        if(reply.protocol!==1||reply.request_id!==request.request_id)throw Error('wrong readonly response');
        return {ok:reply.ok,result:reply.result??null,error:reply.error?.message??''};
      }
      const token=document.querySelector('meta[name=tribolab-token]').content;
      const post=method!=='quick.draft.recovery.get'&&method!=='grease.study.list';
      const response=await fetch(path,{method:post?'POST':'GET',headers:{'X-Tribolab-Token':token,...(post?{'Content-Type':'application/json'}:{})},body:post?JSON.stringify(params):undefined,cache:'no-store'});
      const result=await response.json();
      return {ok:response.ok,result:response.ok?result:null,error:result?.error??''};
    }""",arg={'method':method,'params':params or {},'path':routes[method]})


def verify_l2_archive_save(page,exp,output,suffix,fault=None):
    """Actual UI, persisted SQLite archive and exact read-back, including a lost HTTP response."""
    import hashlib
    from urllib.parse import urljoin
    from tribolab.protocol import canonical
    native=page.evaluate("'__TAURI_INTERNALS__' in window")
    def archive(method,params=None):
        if native:
            result=teaching_readonly_rpc(page,method,params)
            assert result['ok'],result
            return result['result']
        # Independent HTTP client: not subject to the page's injected failure.
        token=page.locator('meta[name=tribolab-token]').get_attribute('content')
        headers={'X-Tribolab-Token':token}
        path='/api/grease-study-list' if method.endswith('.list') else '/api/grease-study-load'
        url=urljoin(page.url,path)
        response=page.request.get(url,headers=headers) if method.endswith('.list') else page.request.post(url,headers=headers,data=params)
        assert response.ok,(response.status,response.text())
        return response.json()
    before=archive('grease.study.list')
    old_ids={r['id'] for r in before}
    if fault:
        assert not native
        exp.get_by_label('Название наблюдения',exact=True).fill('QA '+suffix+' '+fault)
    # Obtain the actual current solver observation through its normal export.
    with page.expect_download() as e:exp.get_by_test_id('gl-export').click()
    exported=output/f'l2-observation-{suffix}.json'
    e.value.save_as(str(exported))
    observation=json.loads(exported.read_text(encoding='utf-8'))
    digest=hashlib.sha256(canonical(observation)).hexdigest()
    attempts=[];requests_failed=[];committed=[]
    def on_failed(req):
        if '/api/grease-study-' in req.url:requests_failed.append({'url':req.url,'method':req.method,'failure':req.failure})
    def intercept(route):
        request=route.request.post_data_json
        attempts.append(request['id'])
        if len(attempts)!=1:
            route.continue_();return
        if fault=='after':
            response=route.fetch()
            assert response.ok,(response.status,response.text())
            committed.append(response.json())
        route.abort('connectionreset')
    page.on('requestfailed',on_failed)
    if fault:page.route('**/api/grease-study-save',intercept)
    evidence={'fault':fault,'before':before,'expected_digest':digest}
    try:
        exp.get_by_test_id('gl-save').click()
        # Original gate retained, no extra timeout; require the full digest.
        expect(exp.get_by_test_id('gl-digest')).to_contain_text(re.compile(r'SHA-256 снимка: '+digest),timeout=20000)
    finally:
        if fault:page.unroute('**/api/grease-study-save',intercept)
        page.remove_listener('requestfailed',on_failed)
        evidence.update(attempts=attempts,requests_failed=requests_failed,committed=committed)
        # Even on UI failure, retain independent real archive list/load evidence.
        try:
            after=archive('grease.study.list')
            new=[row for row in after if row['id'] not in old_ids]
            restored=[archive('grease.study.load',{'id':row['id']}) for row in new]
            evidence.update(after=after,new=new,readback=restored)
        except Exception as exc:evidence['readback_error']=str(exc)
        (output/f'l2-save-evidence-{suffix}.json').write_text(json.dumps(evidence,ensure_ascii=False,indent=2),encoding='utf-8')
    assert 'readback_error' not in evidence,evidence
    assert len(new)==1,(before,after)
    row=new[0]
    assert row['digest']==digest and restored==[{'digest':digest,'observation':observation}]
    if fault=='before':assert len(attempts)==2 and len(set(attempts))==1 and attempts[0]==row['id'],attempts
    if fault=='after':assert attempts==[row['id']] and committed==[row],(attempts,committed,row)
    expect(exp.get_by_test_id('gl-storage-error')).to_have_count(0)
    button=exp.locator('.gl-archive .archive').filter(has_text=row['name']).get_by_test_id('gl-load').first
    expect(button).to_be_enabled(timeout=20000)
    button.click()
    expect(exp).to_have_attribute('data-state','historical',timeout=20000)
    expect(exp.get_by_test_id('gl-digest')).to_contain_text(digest)
    expect(exp.get_by_test_id('gl-step')).to_be_disabled()
    with page.expect_download() as e:exp.get_by_test_id('gl-export').click()
    reopened=output/f'l2-reopened-{suffix}.json';e.value.save_as(str(reopened))
    assert json.loads(reopened.read_text(encoding='utf-8'))==observation
    evidence['ui_reopened_equal']=True
    (output/f'l2-save-evidence-{suffix}.json').write_text(json.dumps(evidence,ensure_ascii=False,indent=2),encoding='utf-8')
    exp.get_by_test_id('gl-digest').scroll_into_view_if_needed()
    page.screenshot(path=str(output/f'l2-reopened-{suffix}.png'))


def verify_teaching_demo(page,lab,output,suffix):
    """One real complete synthetic session, including exports and exact DB isolation."""
    import time
    expect(lab.locator('[data-gl-work-busy="true"]')).to_have_count(0,timeout=30000)
    before_backup=teaching_readonly_rpc(page,'backup.export')
    before_draft=teaching_readonly_rpc(page,'quick.draft.recovery.get')
    assert before_backup['ok'] and before_draft['ok'],(before_backup.get('error'),before_draft.get('error'))
    snapshot="""el=>({inputs:Array.from(el.querySelectorAll('input,textarea,select')).map(x=>[x.tagName,x.getAttribute('aria-label'),x.value,x.checked??null]),pressed:Array.from(el.querySelectorAll('button[aria-pressed]')).map(x=>[x.textContent,x.getAttribute('aria-pressed')]),context:el.querySelector('[data-testid=gl-host-context]')?.textContent,selected:el.querySelector('[data-testid=gl-selected-B]')?.textContent??null,archive:Array.from(el.querySelectorAll('[data-testid=gl-l1-row]')).map(x=>x.textContent)})"""
    old=lab.evaluate(snapshot)
    opener=lab.get_by_test_id('gl-teach-open')
    opener.scroll_into_view_if_needed();opener.focus()
    position=page.evaluate('({x:scrollX,y:scrollY})')
    page.screenshot(path=str(output/f'teaching-entry-{suffix}.png'))
    requests=[]
    def record(req):
        if req.url.startswith(('http://','https://')):requests.append(req.url)
    page.on('request',record)
    start=time.monotonic()
    demo=lab.get_by_test_id('gl-teaching-demo')
    inputs=ROOT/'docs'/'lab_demo_inputs'
    files=['HB_A_T20.csv','HB_A_T80.csv','HB_B_T20.csv','HB_B_T80.csv','PEN_A.csv','PEN_B.csv']
    def tab(key):
        demo.get_by_test_id('gl-teach-tab-'+key).click()
        view=demo.get_by_test_id('gl-teach-view-'+key)
        expect(view).to_be_visible()
        expect(view).to_contain_text('УЧЕБНЫЕ ДАННЫЕ')
        return view
    def save(kind,tag):
        with page.expect_download() as e:demo.get_by_test_id('gl-teach-'+kind).click()
        assert e.value.suggested_filename.startswith('DEMO-')
        path=output/f'teaching-{tag}-{suffix}.{kind}'
        e.value.save_as(str(path))
        return path
    page.context.set_offline(True)
    try:
        opener.click()
        expect(demo).to_be_visible(timeout=30000)
        expect(demo.get_by_test_id('gl-teach-status')).to_contain_text('Расчёты готовы')
        expect(demo.get_by_role('heading',name='Заполненный пример · A/B')).to_be_focused()
        expect(demo.get_by_test_id('gl-teach-field-rpm')).to_have_value('900')
        expect(demo.get_by_test_id('gl-teach-field-T')).to_have_value('70')
        expect(demo.get_by_test_id('gl-teach-material-A')).to_contain_text('κ')
        expect(demo.get_by_test_id('gl-teach-material-B')).to_contain_text('κ')
        page.screenshot(path=str(output/f'teaching-ab-{suffix}.png'))
        view=tab('hb')
        for file in files[:4]:
            expect(view.get_by_test_id('gl-teach-csv-'+file.removesuffix('.csv'))).to_have_value((inputs/file).read_text(encoding='utf-8'))
            expect(view.get_by_test_id('gl-teach-hb-'+file.removesuffix('.csv'))).to_contain_text('RMSE')
        capture_lab_frame(page,view.get_by_test_id('gl-teach-hb-HB_A_T20').locator('.gl-teach-chart'),output,f'teaching-hb-{suffix}')
        view=tab('pen')
        for file in files[4:]:expect(view.get_by_test_id('gl-teach-csv-'+file.removesuffix('.csv'))).to_have_value((inputs/file).read_text(encoding='utf-8'))
        expect(view.get_by_test_id('gl-teach-pen-A')).to_contain_text('270')
        expect(view.get_by_test_id('gl-teach-pen-B')).to_contain_text('200')
        for side in ('A','B'):capture_lab_frame(page,view.get_by_test_id('gl-teach-pen-'+side).locator('.gl-kpis'),output,f'teaching-pen-{side}-{suffix}')
        view=tab('physical')
        for key in ('density','penetration','pipe','heat','ehl'):
            card=view.get_by_test_id('gl-teach-physical-'+key)
            expect(card.locator('.gl-kpis').first).to_be_visible()
            capture_lab_frame(page,card.locator('.gl-kpis').first,output,f'teaching-physical-{key}-{suffix}')
        view=tab('cycle')
        for i in range(1,4):expect(view.get_by_test_id('gl-teach-phase-'+str(i))).to_be_visible()
        expect(view.get_by_test_id('gl-teach-cycle-result')).to_contain_text('1')
        capture_lab_frame(page,view.get_by_test_id('gl-teach-cycle-result').locator('.gl-teach-chart').first,output,f'teaching-cycle-{suffix}')
        view=tab('L2')
        expect(view).to_contain_text('Учебный цилиндр, не модель выбранного подшипника')
        scene=view.get_by_test_id('gl-pair-scene')
        expect(scene.locator('canvas')).to_have_count(1,timeout=20000)
        capture_lab_frame(page,scene,output,f'teaching-L2-{suffix}')
        expect(view.get_by_test_id('gl-teach-l2-time')).to_contain_text('4 шагов')
        view=tab('report')
        expect(view.get_by_test_id('gl-teach-report-complete')).to_be_visible()
        original_path=save('json','original')
        original=json.loads(original_path.read_text(encoding='utf-8'))
        assert original['schema']=='tribolab.teaching-study' and original['evidence']=='demonstration' and original['approved'] is False
        assert 'УЧЕБНЫЕ ДАННЫЕ' in original['marker']
        assert {x['file']:x['raw'] for x in original['files']}=={file:(inputs/file).read_text(encoding='utf-8') for file in files}
        assert [x['penetration_01mm'] for x in original['pen']['readings']]==[270,200]
        assert len(original['fits'])==4 and set(original['physical'])=={'density','stability','pipe','heat','ehl'}
        assert all(x['final']['time_s']==1500 for x in original['cycles'])
        assert original['l2']['result']['spec']['materials'][0]['a']['tau']==original['fits'][0]['fit']['tau']
        assert original['l2']['result']['spec']['materials'][1]['b']['K']==original['fits'][3]['fit']['K']
        html=save('html','original').read_text(encoding='utf-8')
        assert 'УЧЕБНЫЕ ДАННЫЕ' in html and 'не рабочий L1' in html and all(file in html for file in files)
        assert demo.get_by_role('button',name=re.compile('Сохранить|Утвердить')).count()==0
        capture_lab_frame(page,view.get_by_test_id('gl-teach-report-complete'),output,f'teaching-report-{suffix}')
        # One explicit changed number propagates to all linked calculations.
        tab('ab');demo.get_by_test_id('gl-teach-field-rpm').fill('1200')
        # Nested help retains the edited draft, selected tab and the internal scroll.
        view=tab('hb')
        view.evaluate('el=>el.scrollTop=240')
        scroll_before=view.evaluate('el=>el.scrollTop')
        assert scroll_before>0
        nested_help=verify_ab_help(page,lab,demo.get_by_test_id('gl-teach-help-inside'),'teaching','Заполненный пример: от узла A/B до отчёта',output,suffix+'-inside',escape=True,offline=True,already_offline=True)
        expect(demo.get_by_test_id('gl-teach-view-hb')).to_be_visible()
        assert abs(view.evaluate('el=>el.scrollTop')-scroll_before)<=2
        tab('ab');expect(demo.get_by_test_id('gl-teach-field-rpm')).to_have_value('1200')
        tab('report');expect(demo.get_by_test_id('gl-teach-json')).to_be_disabled()
        demo.get_by_test_id('gl-teach-recalc').click()
        expect(demo.get_by_test_id('gl-teach-status')).to_contain_text('Расчёты готовы')
        changed=json.loads(save('json','edited').read_text(encoding='utf-8'))
        assert changed['operating']['rpm']==1200
        assert changed['physical']['heat']['inputs']['rpm']==1200
        assert changed['cycles'][0]['spec']['phases'][0]['rpm']==1200
        assert changed['l2']['result']['spec']['conditions']['rpm']==1200
        assert changed['viscosity'][0]['kappa']!=original['viscosity'][0]['kappa']
        # A bad number blocks export instead of replacing it by zero.
        tab('ab');demo.get_by_test_id('gl-teach-field-T').fill('')
        demo.get_by_test_id('gl-teach-recalc').click()
        expect(demo.get_by_test_id('gl-teach-error')).to_contain_text('Общая температура')
        tab('report');expect(demo.get_by_test_id('gl-teach-json')).to_be_disabled()
        demo.get_by_test_id('gl-teach-reset').click()
        expect(demo.get_by_test_id('gl-teach-status')).to_contain_text('Расчёты готовы')
        assert save('json','reset').read_bytes()==original_path.read_bytes()
        view=tab('L2');view.get_by_test_id('gl-teach-step').click()
        expect(view.get_by_test_id('gl-teach-l2-time')).to_contain_text('5 шагов')
        tab('report')
        step=json.loads(save('json','step').read_text(encoding='utf-8'))
        assert step['l2']['steps']==5 and abs(step['l2']['result']['results'][0]['time_s']-.125)<1e-10
        demo.get_by_test_id('gl-teach-close').click()
        expect(demo).to_have_count(0)
        expect(opener).to_be_focused()
        page.wait_for_function("p=>Math.abs(scrollX-p.x)<=2&&Math.abs(scrollY-p.y)<=2",arg=position)
        assert old==lab.evaluate(snapshot),'working form changed'
        page.screenshot(path=str(output/f'teaching-return-{suffix}.png'))
    finally:
        page.context.set_offline(False)
        page.remove_listener('request',record)
    assert not requests,requests
    # The demo's schema is not accepted by the existing working L1 inspector.
    rejected=teaching_readonly_rpc(page,'grease.l1.inspect',{'raw':original_path.read_text(encoding='utf-8')})
    assert not rejected['ok'],'teaching export accepted as working L1'
    after_backup=teaching_readonly_rpc(page,'backup.export')
    after_draft=teaching_readonly_rpc(page,'quick.draft.recovery.get')
    assert after_backup==before_backup,'catalog/archive backup changed'
    assert after_draft==before_draft,'persisted working draft changed'
    evidence={'status':'success','viewport':page.evaluate('({width:innerWidth,height:innerHeight})'),'offline':True,'tabs':7,'fixtures':files,'original_reset_byte_equal':True,'linked_mode_change':True,'l2_step':True,'invalid_input_blocks_export':True,'work_form_equal':True,'work_backup_equal':True,'backup_sha256':before_backup['result']['sha256'],'backup_counts':before_backup['result']['counts'],'quick_draft_equal':True,'working_l1_rejected_teaching_schema':True,'nested_help':nested_help,'nested_help_draft_and_scroll_preserved':True,'elapsed_s':round(time.monotonic()-start,3),'http_requests':requests}
    (output/f'teaching-acceptance-{suffix}.json').write_text(json.dumps(evidence,ensure_ascii=False,indent=2),encoding='utf-8')
    print(f'Laboratory teaching demo {suffix}: all seven tabs, offline export and unchanged DB PASS',flush=True)


def grease_lab_acceptance(page,output):
    q=page.get_by_test_id('simple-calculator')
    q.get_by_test_id('quick-grease-lab').click()
    lab=page.get_by_test_id('grease-lab')
    expect(lab).to_be_visible(timeout=15000)
    # Keep the actual catalogue node for the complete L1 workflow.
    expect(lab.get_by_test_id('gl-extra-tools')).to_be_visible()
    lab.get_by_test_id('gl-extra-tools').scroll_into_view_if_needed()
    page.screenshot(path=str(output/'DEV7-laboratory-navigation.png'))
    expect(lab.get_by_test_id('gl-host-context')).to_contain_text('22220 EK')
    expect(lab.get_by_test_id('gl-host-context')).to_contain_text('46')
    expect(lab.get_by_test_id('gl-host-context')).to_contain_text('Shell Gadus S2 V220 2')
    expect(lab.get_by_label('Обороты вала, об/мин',exact=True)).to_have_value('1800')
    expect(lab.get_by_label('Рабочая температура узла, °C',exact=True)).to_have_value('70')
    expect(lab.get_by_test_id('gl-rpm-origin')).to_have_text('Из калькулятора')
    expect(lab.get_by_test_id('gl-temperature-origin')).to_have_text('Из калькулятора')
    expect(lab.get_by_test_id('gl-apply-mode')).to_be_disabled()
    # Also exercise help in the installed WebView2 gate, using actual decoded
    # local PNGs at both CSS viewport sizes and network emulation offline.
    saved_viewport=page.viewport_size or page.evaluate('({width:innerWidth,height:innerHeight})')
    installed_help=[]
    try:
        for hw,hh in [(1366,768),(390,844)]:
            page.set_viewport_size({'width':hw,'height':hh})
            installed_help.append(verify_ab_help(page,lab,lab.get_by_role('button',name='Справка A/B ↗',exact=True),'route','Рабочий маршрут A/B',output,f'installed-or-source-{hw}',escape=hw==390,expand=hw==1366,offline=True))
            installed_help.append(verify_ab_help(page,lab,lab.get_by_test_id('gl-teach-help'),'teaching','Заполненный пример: от узла A/B до отчёта',output,f'installed-or-source-{hw}',escape=hw==390,expand=hw==1366,offline=True))
            expect(lab.get_by_label('Обороты вала, об/мин',exact=True)).to_have_value('1800')
            expect(lab.get_by_label('Рабочая температура узла, °C',exact=True)).to_have_value('70')
    finally:
        page.set_viewport_size(saved_viewport)
    (output/'ab-help-installed-or-source.json').write_text(json.dumps({'status':'success','viewport_tests':installed_help},ensure_ascii=False,indent=2),encoding='utf-8')
    def select_second_material():
        lab.get_by_label('Поиск смазки B',exact=True).fill('LGHP 2')
        lab.get_by_role('button',name='SKF LGHP 2 — web 2026-12-01 · Встроенная карточка',exact=True).click()
        expect(lab.get_by_role('heading',name='B · SKF LGHP 2 — web 2026-12-01',exact=True)).to_be_visible()
    select_second_material()
    page.screenshot(path=str(output/'grease-l1.png'))
    verify_readiness_installed_or_source(page,lab,output)
    verify_conduction_installed_or_source(page,lab,output)
    verify_temperature_curves_installed_or_source(page,lab,output)
    verify_aging_observations_installed_or_source(page,lab,output)
    verify_own_3itt_installed_or_source(page,lab,output)
    verify_measurement_imports(page,lab,output,'installed-or-source')
    # Complete cycle using the same actual application, with required sources.
    lab.get_by_role('button',name='Рабочие циклы',exact=True).click()
    cycle=lab.get_by_test_id('gl-cycle')
    expect(cycle).to_be_visible()
    cycle.get_by_test_id('gl-cycle-run').click()
    expect(cycle.get_by_test_id('gl-cycle-error')).to_be_visible()
    cycle.get_by_test_id('gl-cycle-demo').click()
    cycle.get_by_test_id('gl-cycle-run').click()
    expect(cycle.get_by_test_id('gl-cycle-result')).to_be_visible(timeout=10000)
    assert abs(float(cycle.get_by_test_id('gl-cycle-energy').inner_text().split()[0]))<1e-7
    assert abs(float(cycle.get_by_test_id('gl-cycle-oil').inner_text().split()[0]))<1e-10
    cycle.get_by_test_id('gl-cycle-result').scroll_into_view_if_needed()
    page.screenshot(path=str(output/'grease-cycle.png'))
    # Store the actual JS calculation through the independent Python gate.
    cycle.get_by_label('Название цикла',exact=True).fill('QA cycle 1500 s')
    cycle.get_by_test_id('gl-cycle-save').click()
    expect(cycle.get_by_test_id('gl-cycle-digest')).to_contain_text(re.compile(r'SHA-256: [0-9a-f]{64}'),timeout=20000)
    saved_digest=cycle.get_by_test_id('gl-cycle-digest').inner_text()
    with page.expect_download() as di:cycle.get_by_test_id('gl-cycle-export').click()
    di.value.save_as(str(output/'grease-cycle-report.json'))
    original=json.loads((output/'grease-cycle-report.json').read_text(encoding='utf-8'))
    assert original['result']['final']['time_s']==1500
    with page.expect_download() as ci:cycle.get_by_test_id('gl-cycle-csv').click()
    ci.value.save_as(str(output/'grease-cycle-series.csv'))
    assert len((output/'grease-cycle-series.csv').read_text(encoding='utf-8-sig').splitlines())==50
    cycle.get_by_label('Этап 2 · Длительность, с',exact=True).fill('350')
    expect(cycle.get_by_test_id('gl-cycle-result')).to_have_count(0)
    lab.get_by_role('button',name='Реометр',exact=True).click()
    # Hidden tabs stay mounted to preserve draft state. Scope all rheometer
    # controls to its own article, not to the shared material-tools container.
    rheo=lab.get_by_test_id('gl-material-tools').locator('article.panel').filter(
        has=page.get_by_role('heading',name='Виртуальный реометр · расчётные кривые',exact=True))
    expect(rheo).to_have_count(1)
    expect(rheo).to_be_visible()
    # Synthetic QA data explicitly labelled; no claim of actual TDS measurement.
    for T,slot,tau,K in [(25,'a',200,30),(80,'b',80,12)]:
        rheo.get_by_label('T, °C',exact=True).fill(str(T))
        rheo.get_by_label('Точки реометра',exact=True).fill('\n'.join(f'{g};{tau+K*g**.7:.9f}' for g in [.1,1,5,20,100,500]))
        rheo.get_by_role('button',name='Определить HB',exact=True).click()
        expect(rheo.get_by_test_id('gl-fit-result')).to_be_visible()
        rheo.get_by_test_id('gl-fit-A-'+slot).click()
        expect(rheo.get_by_test_id('gl-fit-transfer')).to_be_visible()
    lab.get_by_test_id('gl-mode-L3').click()
    expect(lab).to_contain_text('исследовательский CFD ещё недоступен')
    lab.get_by_test_id('gl-mode-L2').click()
    exp=lab.get_by_test_id('gl-experiment')
    exp.get_by_test_id('gl-apply-fits-A').click()
    expect(exp.get_by_label('A · T₁, °C',exact=True)).to_have_value('25')
    expect(exp.get_by_label('A · T₂, °C',exact=True)).to_have_value('80')
    expect(exp.get_by_label('Источник реологии A',exact=True)).to_have_count(0)
    expect(exp.get_by_test_id('gl-rheology-provenance-A')).to_have_text(re.compile('^HB CSV:'))
    exp.get_by_label('A · n₁',exact=True).fill('0.8')
    expect(exp.get_by_test_id('gl-rheology-provenance-A')).to_contain_text('Ручной ввод')
    expect(exp.get_by_test_id('gl-rheology-provenance-A')).not_to_contain_text('SHA256=')
    # An incomplete manual L2 input stays intact and leads to its actual field.
    exp.get_by_role('button',name='Ввод измеренных параметров',exact=True).click()
    exp.get_by_label('Внутренний радиус слоя R, мм',exact=True).fill('50')
    exp.get_by_label('Начальная толщина h, мм',exact=True).fill('6')
    exp.get_by_label('Длина участка B, мм',exact=True).fill('25')
    exp.get_by_test_id('gl-prepare').click()
    jump_lab_issue(exp,'gl-error','Начальная толщина h, мм')
    expect(exp.get_by_label('Внутренний радиус слоя R, мм',exact=True)).to_have_value('50')
    expect(exp.get_by_test_id('gl-observation')).to_have_count(0)
    exp.get_by_test_id('gl-demo').click()
    expect(exp.get_by_test_id('gl-advanced')).to_have_attribute('aria-pressed','false')
    verify_ab_help(page,lab,exp.get_by_test_id('gl-help-open-L2'),'L2','Интерактивная физика L2: цилиндрический слой',output,'installed-or-source',offline=True)
    expect(exp.get_by_test_id('gl-advanced')).to_have_attribute('aria-pressed','false')
    exp.get_by_role('button',name='Контроль: одинаковые A/B',exact=True).click()
    exp.get_by_test_id('gl-prepare').click()
    expect(exp).to_have_attribute('data-state','ready',timeout=20000)
    exp.get_by_test_id('gl-step').click()
    expect(exp).to_have_attribute('data-state','paused',timeout=20000)
    expect(exp).to_have_attribute('data-time','0.025')
    assert exp.get_by_test_id('gl-mass-0').inner_text()==exp.get_by_test_id('gl-mass-1').inner_text()
    scene=exp.get_by_test_id('gl-pair-scene')
    expect(scene.locator('canvas')).to_be_visible(timeout=10000)
    scene.get_by_role('button',name='Разрез',exact=True).click()
    expect(scene).to_have_attribute('data-cut','true')
    scene.get_by_role('button',name='Повернуть ↷',exact=True).click()
    scene.get_by_role('button',name='+',exact=True).click()
    expect(scene).to_have_attribute('data-zoom','1.2')
    scene.get_by_role('button',name='Сброс вида',exact=True).click()
    expect(scene).to_have_attribute('data-zoom','1')
    scene.get_by_role('button',name='Разрез',exact=True).click()
    scene.scroll_into_view_if_needed()
    page.screenshot(path=str(output/'grease-l2-pair.png'))
    verify_l2_archive_save(page,exp,output,'normal')
    lab.get_by_test_id('gl-back').click()
    expect(page.get_by_test_id('calculator-only')).to_be_visible()
    expect(q.get_by_test_id('simple-compare-row').get_by_test_id('simple-compare-value')).to_have_text('16,56 г')
    # Re-enter the actual React application after the previous instance
    # and its ephemeral fit bank were unmounted.
    q.get_by_test_id('quick-grease-lab').click()
    expect(lab).to_be_visible(timeout=15000)
    select_second_material()
    lab.get_by_role('button',name='Рабочие циклы',exact=True).click()
    cycle=lab.get_by_test_id('gl-cycle')
    expect(cycle.get_by_test_id('gl-cycle-result')).to_have_count(0)
    cycle.get_by_test_id('gl-cycle-refresh').click()
    archived=cycle.get_by_test_id('gl-cycle-row').filter(has_text='QA cycle 1500 s')
    expect(archived).to_have_count(1,timeout=20000)
    archived.get_by_test_id('gl-cycle-load').click()
    expect(cycle.get_by_test_id('gl-cycle-historical')).to_be_visible(timeout=20000)
    expect(cycle.get_by_test_id('gl-cycle-digest')).to_have_text(saved_digest)
    expect(cycle.get_by_test_id('gl-cycle-result')).to_contain_text(re.compile(r'1\s500\sс'))
    expect(cycle.get_by_label('Этап 2 · Длительность, с',exact=True)).to_have_value('300')
    expect(cycle.get_by_label('Этап 2 · Длительность, с',exact=True)).to_be_disabled()
    cycle.get_by_test_id('gl-cycle-historical').scroll_into_view_if_needed()
    page.screenshot(path=str(output/'grease-cycle-archive.png'))
    # Legacy JSON export remains accepted, while tampered figures do not.
    cycle.get_by_test_id('gl-cycle-copy').click()
    expect(cycle.get_by_test_id('gl-cycle-result')).to_have_count(0)
    expect(cycle.get_by_label('Этап 2 · Длительность, с',exact=True)).to_be_enabled()
    legacy={'context':original['context'],'result':original['result']}
    cycle.get_by_label('Импорт JSON цикла',exact=True).set_input_files({'name':'legacy-cycle.json','mimeType':'application/json','buffer':json.dumps(legacy).encode()})
    expect(cycle.get_by_test_id('gl-cycle-historical')).to_be_visible(timeout=20000)
    expect(cycle.get_by_test_id('gl-cycle-digest')).to_have_text(saved_digest)
    legacy['result']['points'][1]['T_C']+=1
    cycle.get_by_label('Импорт JSON цикла',exact=True).set_input_files({'name':'bad-cycle.json','mimeType':'application/json','buffer':json.dumps(legacy).encode()})
    expect(cycle.get_by_test_id('gl-cycle-archive-error')).to_be_visible(timeout=20000)
    expect(cycle.get_by_test_id('gl-cycle-digest')).to_have_text(saved_digest)
    lab.get_by_role('button',name='Реометр',exact=True).click()
    # Hidden tabs stay mounted to preserve draft state. Scope all rheometer
    # controls to its own article, not to the shared material-tools container.
    rheo=lab.get_by_test_id('gl-material-tools').locator('article.panel').filter(
        has=page.get_by_role('heading',name='Виртуальный реометр · расчётные кривые',exact=True))
    expect(rheo).to_have_count(1)
    expect(rheo).to_be_visible()
    expect(rheo.get_by_test_id('gl-fit-bank-A')).to_contain_text('не задано / не задано')
    archive=rheo.get_by_test_id('gl-fit-archive')
    archive.get_by_test_id('gl-fit-find-A').click()
    row25=archive.get_by_test_id('gl-fit-row-A').filter(has_text='25 °C')
    row80=archive.get_by_test_id('gl-fit-row-A').filter(has_text='80 °C')
    expect(row25).to_have_count(1,timeout=15000)
    expect(row80).to_have_count(1)
    row25.get_by_test_id('gl-fit-load-A-a').click()
    expect(rheo.get_by_test_id('gl-fit-bank-A')).to_contain_text('T 25 °C',timeout=20000)
    row80.get_by_test_id('gl-fit-load-A-b').click()
    expect(rheo.get_by_test_id('gl-fit-bank-A')).to_contain_text('T 25 °C / T 80 °C',timeout=20000)
    archive.scroll_into_view_if_needed()
    page.screenshot(path=str(output/'grease-hb-archive.png'))
    # Reproduce a sourced synthetic Bingham curve (not measured commercial grease).
    # DEV11.2: preserve unused values without presenting disabled fields.
    rheo.get_by_role('button',name='Гершель — Балкли',exact=True).click()
    exponent=rheo.get_by_label('n',exact=True)
    threshold=rheo.get_by_label('τy, Па',exact=True)
    previous_exponent=exponent.input_value()
    previous_threshold=threshold.input_value()
    rheo.get_by_role('button',name='Бингам',exact=True).click()
    expect(exponent).to_be_hidden()
    expect(exponent).to_be_disabled()
    expect(threshold).to_be_visible()
    expect(exponent).to_have_value(previous_exponent)
    rheo.get_by_role('button',name='Кассон',exact=True).click()
    expect(exponent).to_be_hidden()
    expect(threshold).to_be_visible()
    rheo.get_by_role('button',name='Степенной',exact=True).click()
    expect(threshold).to_be_hidden()
    expect(threshold).to_be_disabled()
    expect(threshold).to_have_value(previous_threshold)
    expect(exponent).to_be_visible()
    rheo.get_by_role('button',name='Гершель — Балкли',exact=True).click()
    expect(exponent).to_be_visible()
    expect(threshold).to_be_visible()
    expect(exponent).to_have_value(previous_exponent)
    expect(threshold).to_have_value(previous_threshold)
    rheo.get_by_role('button',name='Бингам',exact=True).click()
    for label,value in [('T, °C','25'),('τy, Па','100'),('μ, Па·с','10'),('γ min, с⁻¹','1'),('γ max, с⁻¹','100')]:
        rheo.get_by_label(label,exact=True).fill(value)
    rheo.get_by_role('button',name='Построить кривые',exact=True).click()
    expect(rheo.get_by_role('img',name='Напряжение τ, Па',exact=True)).to_be_visible()
    outcomes=rheo.get_by_test_id('dev110-outcome-rheo')
    expect(outcomes.get_by_role('img',name='Кажущаяся вязкость, Па·с',exact=True)).to_be_visible()
    outcomes.scroll_into_view_if_needed()
    page.screenshot(path=str(output/'DEV110-rheometer-curves.png'))
    page.screenshot(path=str(output/'DEV112-rheometer-model-fields.png'))
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth+2')
    # The report bundles the actual saved HB records and the saved cycle.
    lab.get_by_role('button',name='Рабочие циклы',exact=True).click()
    cycle.get_by_test_id('gl-cycle-refresh').click()
    cycle.get_by_test_id('gl-cycle-row').filter(has_text='QA cycle 1500 s').get_by_test_id('gl-cycle-load').click()
    expect(cycle.get_by_test_id('gl-cycle-historical')).to_be_visible(timeout=20000)
    expect(cycle.get_by_test_id('gl-cycle-digest')).to_have_text(saved_digest)
    lab.get_by_role('button',name='Физические расчёты',exact=True).click()
    choose_physical(lab,'density')
    expect(lab.get_by_test_id('gl-tool-density')).to_be_visible()
    expect(lab.get_by_test_id('gl-tool-heat')).not_to_be_visible()
    expect(lab.get_by_test_id('gl-host-context')).not_to_be_visible()
    expect(lab.locator('.dev72-context-compact')).to_be_visible()
    toggle=lab.get_by_test_id('dev7-lab-context-toggle')
    expect(toggle).to_have_count(1)
    expect(lab.get_by_role('button',name='Уточнить образцы и режим',exact=True)).to_have_count(1)
    expect(toggle).to_have_attribute('aria-expanded','false')
    expect(lab.get_by_test_id('dev112-context-facts')).to_be_visible()
    expect(lab.get_by_test_id('gl-tool-mode-status')).to_be_visible()
    assert lab.get_by_test_id('gl-ab-workspace').evaluate("(el)=>Boolean(el.querySelector('[data-testid=gl-tool-mode-status]'))")
    toggle.click()
    expect(lab.get_by_test_id('gl-host-context')).to_be_visible()
    expect(lab.get_by_label('Обороты вала, об/мин',exact=True)).to_be_focused()
    expect(lab.locator('.dev72-context-compact')).to_have_count(0)
    toggle.click()
    expect(lab.get_by_test_id('gl-host-context')).not_to_be_visible()
    expect(lab.locator('.dev72-context-compact')).to_be_visible()
    # Also run in the established native WebView2 lab regression.
    mode_status=lab.get_by_test_id('gl-tool-mode-status')
    expect(mode_status).to_have_attribute('data-pending','false')
    mode_before=mode_status.text_content()
    lab.get_by_test_id('dev7-lab-context-toggle').click()
    rpm_editor=lab.get_by_label('Обороты вала, об/мин',exact=True)
    expect(rpm_editor).to_be_focused()
    original_rpm=rpm_editor.input_value()
    rpm_editor.fill('987' if original_rpm!='987' else '988')
    lab.get_by_role('button',name='Физические расчёты',exact=True).click()
    expect(lab.get_by_test_id('gl-host-context')).not_to_be_visible()
    expect(mode_status).to_have_attribute('data-pending','true')
    expect(mode_status).to_contain_text(mode_before)
    expect(mode_status).to_contain_text('Новый ввод не применён')
    mode_status.scroll_into_view_if_needed()
    page.screenshot(path=str(output/'DEV77-lab-pending-installed-or-source.png'))
    page.screenshot(path=str(output/'DEV112-single-context-pending.png'))
    lab.get_by_test_id('dev7-lab-context-toggle').click()
    expect(rpm_editor).to_be_focused()
    expect(rpm_editor).to_have_value('987' if original_rpm!='987' else '988')
    rpm_editor.fill(original_rpm)
    expect(mode_status).to_have_attribute('data-pending','false')
    expect(mode_status).to_have_text(mode_before)
    toggle.click()
    expect(lab.get_by_test_id('gl-host-context')).not_to_be_visible()
    # Actual source/native layout evidence at wide and narrow widths, without
    # editing either the applied context or the local draft.
    original_view=page.viewport_size or page.evaluate('({width:innerWidth,height:innerHeight})')
    layout=[]
    try:
        for w,h in [(1366,768),(390,844)]:
            page.set_viewport_size(dict(width=w,height=h))
            context_box=lab.get_by_test_id('gl-ab-workspace')
            context_box.evaluate("(el)=>el.scrollIntoView({block:'start',inline:'nearest',behavior:'instant'})")
            expect(toggle).to_be_visible()
            expect(mode_status).to_be_visible()
            expect(lab.get_by_role('button',name='Уточнить образцы и режим',exact=True)).to_have_count(1)
            assert page.evaluate('document.documentElement.scrollWidth <= innerWidth+2')
            box=context_box.bounding_box()
            physical_box=lab.get_by_test_id('dev7-physical-tools').bounding_box()
            assert box and physical_box and box['y']>=-2 and box['y']+box['height']<=h+2,box
            assert physical_box['y']<h,physical_box
            expect(lab.get_by_test_id('gl-extra-tools').get_by_test_id('gl-teach-open')).to_have_count(1)
            expect(context_box.get_by_test_id('gl-teach-open')).to_have_count(0)
            layout.append({'width':w,'height':h,'context_height':box['height'],'single_editor':True,'active_tool_on_screen':True})
            page.screenshot(path=str(output/f'DEV112-lab-context-{w}x{h}.png'))
    finally:
        page.set_viewport_size(original_view)
    assert rpm_editor.input_value()==original_rpm
    expect(mode_status).to_have_text(mode_before)
    (output/'DEV112-lab-context.json').write_text(json.dumps({'status':'success','layout':layout,'draft_unchanged':True,'applied_unchanged':True},ensure_ascii=False,indent=2),encoding='utf-8')
    (output/'DEV77-lab-installed-or-source.json').write_text(json.dumps({'status':'success','pending_visible_on_tool':True,'applied_unchanged':True,'draft_retained':True,'return_to_editor':True},ensure_ascii=False,indent=2),encoding='utf-8')
    lab.get_by_test_id('dev7-physical-tools').scroll_into_view_if_needed()
    page.screenshot(path=str(output/'DEV7-physical-tool.png'))
    density=lab.get_by_test_id('gl-tool-density')
    for label,value in [('ρref, кг/м³','900'),('Tref, °C','20'),('β, 1/К','0.0006'),('Рабочая T, °C','60'),('Tmin измерения, °C','20'),('Tmax измерения, °C','80')]:
        density.get_by_label(label,exact=True).fill(value)
    density.get_by_role('button',name='Рассчитать',exact=True).click()
    expect(density.get_by_test_id('gl-result-density')).to_be_visible()
    hints=lab.get_by_test_id('dev110-lab-hints')
    expect(hints).to_have_attribute('aria-pressed','false')
    hints.click()
    expect(hints).to_have_attribute('aria-pressed','true')
    expect(density.locator('.dev110-guide-example').first).to_be_visible()
    hints.click()
    expect(hints).to_have_attribute('aria-pressed','false')
    expect(density.get_by_test_id('gl-result-density')).to_be_visible()
    density.get_by_test_id('dev110-outcome-density').scroll_into_view_if_needed()
    page.screenshot(path=str(output/'DEV110-physical-result.png'))
    # Each UI result must pass the independent Python report gate.
    cards={
        'penetration':[('До обработки, 0,1 мм','280'),('После обработки, 0,1 мм','295')],
        'pipe':[('Внутренний радиус, мм','1'),('Длина, м','1'),('Перепад, бар','1'),('τy, Па','0'),('K, Па·сⁿ','10'),('n','1')],
        'heat':[('Начальная T, °C','20'),('Окружающая T, °C','20'),('Обороты, об/мин','0'),('Момент трения, Н·м','0'),('Прочие теплопритоки, Вт','10'),('H, Вт/К','0'),('C, Дж/К','100'),('Время, с','50')],
        'ehl':[('U','1e-10'),('G','1000'),('W','1e-5'),('k эллиптичности','1'),('Rx, мм','10'),('Rq1, мкм','0.1'),('Rq2, мкм','0.2')],
    }
    for key,fields in cards.items():
        choose_physical(lab,key)
        card=lab.get_by_test_id('gl-tool-'+key)
        for label,value in fields:
            card.get_by_label(label,exact=True).fill(value)
        card.get_by_role('button',name='Рассчитать',exact=True).click()
        expect(card.get_by_test_id('gl-result-'+key)).to_be_visible()
    lab.get_by_role('button',name='Инженерный отчёт',exact=True).click()
    l1=lab.get_by_test_id('gl-l1-report')
    expect(l1.get_by_test_id('gl-l1-manual-count')).to_have_text('5')
    l1.get_by_test_id('gl-l1-prepare').click()
    expect(l1.get_by_test_id('gl-l1-snapshot')).to_be_visible(timeout=30000)
    expect(l1.get_by_test_id('gl-l1-snapshot')).to_contain_text('Плотность при температуре')
    expect(l1.get_by_test_id('gl-l1-snapshot')).to_contain_text('HB · Aa')
    expect(l1.get_by_test_id('gl-l1-snapshot')).to_contain_text('HB · Ab')
    expect(l1.get_by_test_id('gl-l1-snapshot')).to_contain_text('Рабочий цикл · QA cycle 1500 s')
    l1.get_by_label('Название отчёта L1',exact=True).fill('QA L1 aggregate')
    l1.get_by_test_id('gl-l1-save').click()
    l1row=l1.get_by_test_id('gl-l1-row').filter(has_text='QA L1 aggregate')
    expect(l1row).to_have_count(1,timeout=30000)
    l1digest=l1.get_by_test_id('gl-l1-digest').inner_text()
    with page.expect_download() as e:l1.get_by_test_id('gl-l1-json').click()
    e.value.save_as(str(output/'grease-l1-report.json'))
    report=json.loads((output/'grease-l1-report.json').read_text(encoding='utf-8'))
    assert abs(report['spec']['manual']['density']['result']['density_kg_m3']-900/1.024)<1e-8
    assert len(report['fit_records'])==2 and report['cycle_record'] is not None
    assert report['spec']['context']['node']['designation']=='22220 EK'
    assert report['spec']['context']['node']['width_mm']==46
    assert report['spec']['context']['material']['name']=='Shell Gadus S2 V220 2'
    assert report['spec']['material_b']['name']=='SKF LGHP 2 — web 2026-12-01'
    manual=report['spec']['manual']
    assert set(manual)=={'density','penetration','pipe','heat','ehl'}
    assert manual['penetration']['result']['delta_01mm']==15
    assert abs(manual['pipe']['result']['flow_ml_min']-.235619449)<1e-8
    assert manual['heat']['result']['temperature_C']==25
    assert abs(manual['heat']['result']['balance_J'])<1e-8
    assert manual['ehl']['result']['h_min_um']>0 and manual['ehl']['result']['lambda']>0
    assert report['spec']['flow']['model']=='Bingham' and len(report['spec']['flow']['points'])==41
    assert report['spec']['flow']['points'][0]['t']==110
    assert report['spec']['flow']['points'][-1]['t']==1100
    with page.expect_download() as e:l1.get_by_test_id('gl-l1-html').click()
    e.value.save_as(str(output/'grease-l1-report.html'))
    assert 'QA cycle 1500 s' in (output/'grease-l1-report.html').read_text(encoding='utf-8')
    l1.get_by_test_id('gl-l1-snapshot').scroll_into_view_if_needed()
    # Long URLs must not squeeze the first column into unreadable fragments.
    table=l1.locator('table.gl-l1-table').first
    widths=table.evaluate('(t)=>[t.getBoundingClientRect().width,t.querySelector("th").getBoundingClientRect().width]')
    assert .30 <= widths[1]/widths[0] <= .44,widths
    page.screenshot(path=str(output/'grease-l1-report.png'))
    lab.get_by_role('button',name='Физические расчёты',exact=True).click()
    choose_physical(lab,'density')
    density.get_by_label('Рабочая T, °C',exact=True).fill('70')
    lab.get_by_role('button',name='Инженерный отчёт',exact=True).click()
    expect(l1.get_by_test_id('gl-l1-manual-count')).to_have_text('4')
    expect(l1.get_by_test_id('gl-l1-stale')).to_be_visible()
    expect(l1.get_by_test_id('gl-l1-save')).to_be_disabled()
    expect(l1.get_by_test_id('gl-l1-json')).to_be_disabled()
    expect(l1.get_by_test_id('gl-l1-html')).to_be_disabled()
    l1.get_by_test_id('gl-l1-stale').scroll_into_view_if_needed()
    page.screenshot(path=str(output/'grease-l1-stale.png'))
    l1row.get_by_test_id('gl-l1-load').click()
    expect(l1.get_by_test_id('gl-l1-stale')).to_have_count(0)
    expect(l1.get_by_test_id('gl-l1-digest')).to_have_text(l1digest)
    expect(l1.get_by_test_id('gl-l1-snapshot')).to_contain_text('Архивный снимок')
    # Import the exact exported bytes through the real file input, not a mock RPC.
    source=(output/'grease-l1-report.json').read_bytes()
    l1.get_by_label('Импорт отчёта L1',exact=True).set_input_files({'name':'QA-portable-L1.json','mimeType':'application/json','buffer':source})
    expect(l1.get_by_label('Название отчёта L1',exact=True)).to_have_value('QA-portable-L1.json',timeout=20000)
    expect(l1.get_by_test_id('gl-l1-digest')).to_have_text(l1digest)
    expect(l1.get_by_test_id('gl-l1-snapshot')).to_contain_text('Архивный снимок')
    l1.get_by_test_id('gl-l1-save').click()
    expect(l1.get_by_test_id('gl-l1-row').filter(has_text='QA-portable-L1.json')).to_have_count(1,timeout=20000)
    with page.expect_download() as e:l1.get_by_test_id('gl-l1-json').click()
    e.value.save_as(str(output/'grease-l1-reexport.json'))
    assert (output/'grease-l1-reexport.json').read_bytes()==source
    page.screenshot(path=str(output/'grease-l1-import.png'))
    tampered=json.loads(source);tampered['spec']['manual']['density']['result']['density_kg_m3']+=1
    l1.get_by_label('Импорт отчёта L1',exact=True).set_input_files({'name':'bad-l1.json','mimeType':'application/json','buffer':json.dumps(tampered).encode()})
    expect(l1.get_by_test_id('gl-l1-error')).to_be_visible(timeout=20000)
    expect(l1.get_by_test_id('gl-l1-digest')).to_have_text(l1digest)
    # The penetrometer must stay blocked even for catalogue NLGI/TDS
    # materials until explicit measured series and protocol are entered.
    lab.get_by_role('button',name='Пенетрометр',exact=True).click()
    pen=lab.get_by_test_id('gl-penetrometer')
    expect(pen.get_by_test_id('gl-pen-blocked')).to_be_visible()
    pen.get_by_test_id('gl-pen-prepare').click()
    expect(pen.get_by_test_id('gl-pen-error')).to_be_visible()
    expect(pen.get_by_test_id('gl-pen-result')).to_have_count(0)
    pen.get_by_role('button',name='60 двойных ходов',exact=True).click()
    fields=[
        ('Метод / редакция протокола','Синтетический QA'),
        ('Конус: масштаб, тип и чертёж','QA cone drawing'),
        ('Масса подвижной сборки, г','150'),
        ('Внутренний диаметр чашки, мм','70'),
        ('Высота образца, мм','65'),
        ('Температура образца, °C','25'),
        ('Двойные ходы обработки','60'),
        ('Прибор / запись калибровки','QA calibration'),
        ('Партия / образец A','QA lot A'),
        ('Партия / образец B','QA lot B'),
        ('Измеренные ряды A · CSV','0;0;0;0\n2;10;12;14\n5;25;27;29'),
        ('Измеренные ряды B · CSV','0;0;0;0\n2;8;10;12\n5;18;20;22'),
    ]
    for label,value in fields:
        pen.get_by_label(label,exact=True).fill(value)
    pen.get_by_test_id('gl-pen-prepare').click()
    expect(pen.get_by_test_id('gl-pen-result')).to_be_visible(timeout=10000)
    pen_keyboard_navigation(page,pen,output)
    pen.get_by_role('button',name='Отсчёт 5 с',exact=True).click()
    expect(pen.get_by_test_id('gl-pen-time')).to_have_text('5 с')
    expect(pen.get_by_role('img',name='Три измеренные кривые глубины',exact=True)).to_have_count(2)
    with page.expect_download() as e:pen.get_by_role('button',name='Экспорт исходных рядов JSON',exact=True).click()
    e.value.save_as(str(output/'grease-penetrometer.json'))
    replay=json.loads((output/'grease-penetrometer.json').read_text(encoding='utf-8'))
    assert replay['study']['approved'] is False
    assert replay['study']['model']=='measured-linear-replay/1'
    assert replay['time_s']==5
    assert [r['penetration_01mm'] for r in replay['readings']]==[270,200]
    assert all(r['exact'] and r['sd_mm']==2 for r in replay['readings'])
    pen.get_by_test_id('gl-pen-result').scroll_into_view_if_needed()
    page.screenshot(path=str(output/'grease-penetrometer.png'))
    expect(pen.get_by_test_id('dev110-outcome-pen').get_by_test_id('gl-pen-result')).to_be_visible()
    page.screenshot(path=str(output/'DEV110-penetrometer-result.png'))
    # Archive the exact replay with complete A/B snapshots and independent engine validation.
    pa=pen.get_by_test_id('gl-pen-archive')
    pa.get_by_label('Название записи пенетрометра',exact=True).fill('QA pen AB 5s')
    pa.get_by_test_id('gl-pen-save').click()
    prow=pa.get_by_test_id('gl-pen-row').filter(has_text='QA pen AB 5s')
    expect(prow).to_have_count(1,timeout=30000)
    expect(pa.get_by_test_id('gl-pen-historical')).to_be_visible(timeout=30000)
    pdigest=pa.get_by_test_id('gl-pen-digest').inner_text()
    with page.expect_download() as e:pa.get_by_test_id('gl-pen-export-record').click()
    e.value.save_as(str(output/'grease-pen-record.json'))
    pdata=(output/'grease-pen-record.json').read_bytes()
    pobj=json.loads(pdata)
    assert pobj['version']==1 and pobj['approved'] is False
    assert pobj['study']==replay['study'] and pobj['readings']==replay['readings']
    assert [m['name'] for m in pobj['materials']]==[r['material'] for r in replay['readings']]
    prow.get_by_test_id('gl-pen-load').click()
    expect(pa.get_by_test_id('gl-pen-historical')).to_contain_text('Архивный снимок · QA pen AB 5s')
    expect(pa.get_by_test_id('gl-pen-digest')).to_have_text(pdigest)
    expect(pa.get_by_test_id('gl-pen-export-record')).to_be_enabled()
    pa.get_by_label('Импорт записи пенетрометра',exact=True).set_input_files({'name':'QA-pen-portable.json','mimeType':'application/json','buffer':pdata})
    expect(pa.get_by_test_id('gl-pen-historical')).to_contain_text('Импортированный снимок')
    expect(pa.get_by_test_id('gl-pen-digest')).to_have_text(pdigest)
    expect(pa.get_by_test_id('gl-pen-attach')).to_be_disabled()
    pa.get_by_test_id('gl-pen-save-import').click()
    expect(pa.get_by_test_id('gl-pen-row').filter(has_text='QA-pen-portable.json')).to_have_count(1,timeout=30000)
    expect(pa.get_by_test_id('gl-pen-attach')).to_be_enabled()
    tampered=json.loads(pdata);tampered['readings'][0]['mean_mm']+=1
    pa.get_by_label('Импорт записи пенетрометра',exact=True).set_input_files({'name':'bad-pen.json','mimeType':'application/json','buffer':json.dumps(tampered).encode()})
    expect(pa.get_by_test_id('gl-pen-archive-error')).to_be_visible(timeout=20000)
    expect(pa.get_by_test_id('gl-pen-digest')).to_have_text(pdigest)
    pa.get_by_test_id('gl-pen-attach').click()
    expect(pa.get_by_test_id('gl-pen-linked')).to_contain_text(pdigest.split()[-1])
    pen_keyboard_navigation(page,pen,output,linked=pdigest.split()[-1])
    pa.get_by_test_id('gl-pen-historical').scroll_into_view_if_needed()
    page.screenshot(path=str(output/'grease-pen-archive.png'))
    lab.get_by_role('button',name='Инженерный отчёт',exact=True).click()
    expect(l1.get_by_test_id('gl-l1-pen-count')).to_have_text('Есть')
    l1.get_by_test_id('gl-l1-prepare').click()
    expect(l1.get_by_test_id('gl-l1-snapshot')).to_contain_text('Пенетрометр · QA-pen-portable.json',timeout=30000)
    l1.get_by_label('Название отчёта L1',exact=True).fill('QA L1 with pen')
    l1.get_by_test_id('gl-l1-save').click()
    p_l1_row=l1.get_by_test_id('gl-l1-row').filter(has_text='QA L1 with pen')
    expect(p_l1_row).to_have_count(1,timeout=30000)
    l1_pen_digest=l1.get_by_test_id('gl-l1-digest').inner_text()
    verify_ab_help(page,lab,l1.get_by_test_id('gl-help-open-report'),'report','Инженерный отчёт L1',output,'installed-or-source',offline=True)
    verify_teaching_demo(page,lab,output,'installed-or-source')
    expect(l1.get_by_test_id('gl-l1-digest')).to_have_text(l1_pen_digest)
    with page.expect_download() as e:l1.get_by_test_id('gl-l1-json').click()
    e.value.save_as(str(output/'grease-l1-with-pen.json'))
    pen_report_bytes=(output/'grease-l1-with-pen.json').read_bytes()
    pen_report=json.loads(pen_report_bytes)
    assert pen_report['version']==2
    assert pen_report['pen_record']['payload'].encode('utf-8')==pdata
    assert pen_report['pen_record']['digest']==pdigest.split()[-1]
    with page.expect_download() as e:l1.get_by_test_id('gl-l1-html').click()
    e.value.save_as(str(output/'grease-l1-with-pen.html'))
    # Pass 2B input simplification: the replay has automatic provenance,
    # not a manually entered reference. Check both sample origins in the
    # exported evidence and report rather than the obsolete QA note.
    expected_pen_origin='Ручной ввод: ряд пенетрометра; измерение не подтверждено.'
    assert [s['source'] for s in pobj['study']['samples']]==[expected_pen_origin,expected_pen_origin]
    assert [s['lot'] for s in pobj['study']['samples']]==['QA lot A','QA lot B']
    pen_html=(output/'grease-l1-with-pen.html').read_text(encoding='utf-8')
    assert pen_html.count(expected_pen_origin)==2
    assert 'QA lot A' in pen_html and 'QA lot B' in pen_html
    assert pen_html.count('Точная строка исходного ряда')==2
    l1.get_by_role('heading',name='Пенетрометр · QA-pen-portable.json',exact=True).scroll_into_view_if_needed()
    page.screenshot(path=str(output/'grease-l1-with-pen.png'))
    lab.get_by_role('button',name='Пенетрометр',exact=True).click()
    pen.get_by_label('Температура образца, °C',exact=True).fill('26')
    expect(pen.get_by_test_id('gl-pen-result')).to_have_count(0)
    expect(pen.get_by_test_id('gl-pen-blocked')).to_contain_text('изменены')
    expect(pa.get_by_test_id('gl-pen-save')).to_be_disabled()
    expect(pa.get_by_test_id('gl-pen-linked')).to_contain_text('не включён')
    lab.get_by_role('button',name='Инженерный отчёт',exact=True).click()
    expect(l1.get_by_test_id('gl-l1-pen-count')).to_have_text('Нет')
    expect(l1.get_by_test_id('gl-l1-stale')).to_be_visible()
    expect(l1.get_by_test_id('gl-l1-save')).to_be_disabled()
    expect(l1.get_by_test_id('gl-l1-json')).to_be_disabled()
    p_l1_row.get_by_test_id('gl-l1-load').click()
    expect(l1.get_by_test_id('gl-l1-digest')).to_have_text(l1_pen_digest)
    expect(l1.get_by_test_id('gl-l1-snapshot')).to_contain_text('Архивный снимок')
    l1.get_by_label('Импорт отчёта L1',exact=True).set_input_files({'name':'QA-l1-pen.json','mimeType':'application/json','buffer':pen_report_bytes})
    expect(l1.get_by_label('Название отчёта L1',exact=True)).to_have_value('QA-l1-pen.json',timeout=20000)
    expect(l1.get_by_test_id('gl-l1-digest')).to_have_text(l1_pen_digest)
    with page.expect_download() as e:l1.get_by_test_id('gl-l1-json').click()
    e.value.save_as(str(output/'grease-l1-with-pen-reexport.json'))
    assert (output/'grease-l1-with-pen-reexport.json').read_bytes()==pen_report_bytes
    lab.get_by_test_id('gl-mode-L2').click()
    exp=lab.get_by_test_id('gl-experiment')
    exp.get_by_test_id('gl-apply-fits-A').click()
    expect(exp.get_by_test_id('gl-rheology-provenance-A')).to_have_text(re.compile(r'^HB CSV:.*SHA256=[0-9a-f]{64}.*SHA256=[0-9a-f]{64}'))
    lab.get_by_test_id('gl-back').click()
    expect(q.get_by_test_id('simple-compare-row').get_by_test_id('simple-compare-value')).to_have_text('16,56 г')
    (output/'grease-lab.json').write_text(json.dumps({'status':'success','worker':True,'paired_time_s':.025,'identical_mass':True,'archive':True,'original_comparison_preserved':True,'cycle_energy':True,'cycle_oil_balance':True,'cycle_stale_guard':True,'rheometer_transfer':True,'fit_source_invalidation':True,'fit_persistent_archive':True,'fit_record_digests':True,'cycle_archive':True,'cycle_csv':True,'cycle_legacy_import':True,'cycle_tamper_rejected':True,'cycle_copy_stale_guard':True,'l1_report':True,'l1_report_embedded_evidence':True,'l1_report_stale_guard':True,'l1_report_all_manual_cards':True,'l1_report_two_materials':True,'l1_report_catalogue_node':True,'l1_report_flow_curve':True,'l1_report_import':True,'l1_report_reexport_identical':True,'l1_report_tamper_rejected':True,'l1_report_label_width':True,'pen_replay_blocked_without_data':True,'pen_replay_A_B':True,'pen_replay_export':True,'pen_replay_stale_guard':True,'pen_archive_save_load':True,'pen_archive_import':True,'pen_archive_tamper_rejected':True,'l1_pen_embedded':True,'l1_pen_stale_guard':True,'l1_pen_portable_import':True,'pen_keyboard_focus_1280_390':True,'pen_navigation_preserves_link':True},indent=2),encoding='utf-8')


BACKUP_V6_LABELS={
    'calculations':'Паспорта','catalog':'Каталоги','projects':'Стенд',
    'grease_observations':'Наблюдения L2','grease_fits':'Реология HB',
    'grease_cycles':'Рабочие циклы L1','grease_l1_reports':'Общие отчёты L1',
    'grease_penetrations':'Пенетрометр',
}

def _backup_page(page):
    page.get_by_test_id('engineering-workspace-toggle').click()
    page.get_by_role('button',name='Резервная копия',exact=True).click()
    expect(page.get_by_role('button',name='Экспорт резервной копии JSON',exact=True)).to_be_enabled(timeout=30000)

def _backup_download(page,path):
    with page.expect_download() as e:page.get_by_role('button',name='Экспорт резервной копии JSON',exact=True).click()
    e.value.save_as(str(path))
    return json.loads(path.read_text(encoding='utf-8'))

def _backup_preview_merge(page,path,counts,restore):
    page.get_by_label('Проверить резервную копию',exact=True).set_input_files(str(path))
    expect(page.get_by_role('status')).to_contain_text('записи ещё не изменены',timeout=30000)
    preview=page.get_by_test_id('backup-preview')
    expect(preview.locator('tbody tr')).to_have_count(len(counts))
    for k,n in counts.items():
        row=preview.locator('tbody tr').filter(has=page.get_by_role('cell',name=BACKUP_V6_LABELS[k],exact=True))
        expect(row).to_have_count(1)
        for col,value in [(1,n),(2,n if restore else 0),(3,0 if restore else n)]:
            expect(row.locator('td').nth(col)).to_have_text(str(value))
    merge=page.get_by_role('button',name='Объединить резервную копию',exact=True)
    expect(merge).to_be_disabled()
    page.get_by_text('Подтверждаю объединение проверенных записей без удаления существующих.',exact=True).click()
    merge.click()
    expect(page.get_by_role('status')).to_contain_text('добавлено записей: '+str(sum(counts.values()) if restore else 0),timeout=30000)
    expect(preview).to_have_count(0)

def export_grease_backup(page,output):
    # After the complete installed-app workflow, export actual v6 through UI.
    from tribolab.backup import unpack,SCHEMA_V6
    from tribolab.protocol import canonical
    import gzip,base64
    _backup_page(page)
    path=output/'grease-backup-v6.json'
    obj=_backup_download(page,path)
    assert obj['schema']==SCHEMA_V6
    digest,rows,counts=unpack(path.read_text(encoding='utf-8'))
    assert set(counts)==set(BACKUP_V6_LABELS)
    assert counts['grease_penetrations']>=2 and counts['grease_l1_reports']>=3
    pen=next(r for r in rows['grease_penetrations'] if r['name']=='QA-pen-portable.json')
    l1=next(r for r in rows['grease_l1_reports'] if r['name']=='QA L1 with pen')
    assert pen['payload'].encode('utf-8')==(output/'grease-pen-record.json').read_bytes()
    assert l1['payload'].encode('utf-8')==(output/'grease-l1-with-pen.json').read_bytes()
    assert json.loads(l1['payload'])['pen_record']==pen
    _backup_preview_merge(page,path,counts,False)
    # Semantic tampering, even with recomputed outer and row digests.
    payload=json.loads(pen['payload']);payload['readings'][0]['mean_mm']+=1
    pen['payload']=canonical(payload).decode('utf-8');pen['digest']=hashlib.sha256(canonical(payload)).hexdigest()
    body=canonical({'schema':SCHEMA_V6,'tables':rows})
    bad={**obj,'sha256':hashlib.sha256(body).hexdigest(),'content_base64':base64.b64encode(gzip.compress(body,mtime=0)).decode('ascii')}
    bad_path=output/'grease-backup-v6-tampered.json'
    bad_path.write_text(json.dumps(bad),encoding='utf-8')
    page.get_by_label('Проверить резервную копию',exact=True).set_input_files(str(bad_path))
    expect(page.get_by_role('status')).to_contain_text('Ошибка:',timeout=30000)
    expect(page.get_by_test_id('backup-preview')).to_have_count(0)
    page.screenshot(path=str(output/'grease-backup-v6-tamper-blocked.png'))
    again=_backup_download(page,output/'grease-backup-v6-unchanged.json')
    assert again==obj
    (output/'grease-backup-v6-check.json').write_text(json.dumps({'status':'success','schema':SCHEMA_V6,'sha256':digest,'counts':counts,'idempotent_ui_merge':True,'semantic_tamper_rejected':True,'unchanged_after_rejection':True},indent=2),encoding='utf-8')
    page.get_by_test_id('engineering-workspace-toggle').click()
    expect(page.get_by_test_id('calculator-only')).to_be_visible(timeout=30000)
    expect(page.get_by_test_id('quick-draft-autosave')).to_have_attribute('data-state','saved',timeout=45000)

def verify_grease_backup_restart(page,output,evidence,restore=False):
    """Same installed app after actual process restart, or clean source DB restore."""
    from tribolab.backup import unpack
    output.mkdir(parents=True,exist_ok=True)
    assert_calculator_entry(page)
    source=evidence/'grease-backup-v6.json'
    original=json.loads(source.read_text(encoding='utf-8'))
    _,rows,counts=unpack(source.read_text(encoding='utf-8'))
    _backup_page(page)
    if restore:
        empty=_backup_download(page,output/'before-restore.json')
        assert empty['schema']=='tribolab-backup/1' and not any(empty['counts'].values())
        _backup_preview_merge(page,source,counts,True)
    after=_backup_download(page,output/'grease-backup-v6-restored.json')
    assert after==original
    # Open and export real records via the UI after the process restart or
    # clean database merge, not only via Python fixture inspection.
    page.get_by_role('button',name='Физическая лаборатория',exact=True).click()
    lab=page.get_by_test_id('grease-lab')
    expect(lab).to_be_visible(timeout=30000)
    lab.get_by_role('button',name='Пенетрометр',exact=True).click()
    pen=lab.get_by_test_id('gl-penetrometer')
    pen.get_by_role('button',name='К архиву измерений',exact=True).click()
    pa=pen.get_by_test_id('gl-pen-archive')
    pa.get_by_test_id('gl-pen-refresh').click()
    row=pa.get_by_test_id('gl-pen-row').filter(has_text='QA-pen-portable.json')
    expect(row).to_have_count(1,timeout=30000)
    row.get_by_test_id('gl-pen-load').click()
    historical=pa.get_by_test_id('gl-pen-historical')
    expect(historical).to_contain_text('Архивный снимок · QA-pen-portable.json',timeout=30000)
    # Restore the original generated record, including both exact sources.
    # A previous-version archive can retain its original text; no migration
    # or rewriting of saved provenance is permitted.
    original_pen=json.loads((evidence/'grease-pen-record.json').read_text(encoding='utf-8'))
    for sample in original_pen['study']['samples']:
        expect(historical).to_contain_text(sample['source'])
        expect(historical).to_contain_text(sample['lot'])
    # No B material is selected in this fresh lab: historical inspection is
    # allowed, but an A/B archive must not attach to an incompatible context.
    expect(pa.get_by_test_id('gl-pen-attach')).to_be_disabled()
    with page.expect_download() as e:pa.get_by_test_id('gl-pen-export-record').click()
    e.value.save_as(str(output/'grease-pen-record-restored.json'))
    assert (output/'grease-pen-record-restored.json').read_bytes()==(evidence/'grease-pen-record.json').read_bytes()
    historical.scroll_into_view_if_needed()
    page.screenshot(path=str(output/'grease-pen-after-restart.png'))
    lab.get_by_role('button',name='Инженерный отчёт',exact=True).click()
    l1=lab.get_by_test_id('gl-l1-report')
    l1.get_by_test_id('gl-l1-refresh').click()
    row=l1.get_by_test_id('gl-l1-row').filter(has_text='QA L1 with pen')
    expect(row).to_have_count(1,timeout=30000)
    row.get_by_test_id('gl-l1-load').click()
    snapshot=l1.get_by_test_id('gl-l1-snapshot')
    expect(snapshot).to_contain_text('Архивный снимок',timeout=30000)
    expect(snapshot).to_contain_text('Пенетрометр · QA-pen-portable.json')
    with page.expect_download() as e:l1.get_by_test_id('gl-l1-json').click()
    e.value.save_as(str(output/'grease-l1-with-pen-restored.json'))
    assert (output/'grease-l1-with-pen-restored.json').read_bytes()==(evidence/'grease-l1-with-pen.json').read_bytes()
    l1.get_by_role('heading',name='Пенетрометр · QA-pen-portable.json',exact=True).scroll_into_view_if_needed()
    page.screenshot(path=str(output/'grease-l1-after-restart.png'))
    (output/'grease-persistence.json').write_text(json.dumps({'status':'success','fresh_db_restore':restore,'native_restart':not restore,'backup_identity':True,'pen_identity':True,'l1_identity':True},indent=2),encoding='utf-8')

def verify_p2_comparison(page,output):
    assert_calculator_entry(page)
    method_filter_after_restart(page,output)
    q=page.get_by_test_id('simple-calculator')
    expect(q.get_by_label('Методика калькулятора',exact=True)).to_have_value('Q-SKF-RING')
    expect(q.get_by_test_id('quick-node-current')).to_contain_text('22220 EK')
    calculator_pane(page,'compare')
    row=q.get_by_test_id('simple-compare-row')
    expect(row).to_have_count(1)
    expect(row).to_have_attribute('data-method-id','Q-SKF-RING')
    expect(row).to_have_attribute('data-state','current')
    expect(row.get_by_test_id('simple-compare-value')).to_have_text('16,56 г')
    expect(row.get_by_test_id('simple-compare-substitution')).to_have_text('0,002 × 180 × 46 = 16,56 г')
    page.screenshot(path=str(output/'p2-compare-after-restart.png'))
    grease_lab_acceptance(page,output)
    calculator_pane(page,'calc')
    q.locator('[data-simple-input="width_mm"] input').fill('50')
    calculator_pane(page,'compare')
    expect(row).to_have_attribute('data-state','stale')
    expect(row).to_contain_text('46')
    expect(row).to_contain_text('50')
    expect(row).to_contain_text('16,56 г')
    page.screenshot(path=str(output/'p2-compare-stale.png'))
    row.get_by_role('button',name='Пересчитать Q-SKF-RING',exact=True).click()
    expect(row).to_have_attribute('data-state','current')
    expect(row.get_by_test_id('simple-compare-value')).to_have_text('18 г')
    (output/'p2-comparison-restart.json').write_text(json.dumps({'status':'success','marked':['Q-SKF-RING'],'restored_g':16.56,'stale_after_width_mm':50,'recalculated_g':18},indent=2),encoding='utf-8')

    # A numerical return to the original dimensions must not restore identity.
    calculator_pane(page,'calc')
    width=q.locator('[data-simple-input="width_mm"] input')
    width.fill('46')
    manual=q.get_by_test_id('quick-catalog-manual')
    restore=manual.get_by_test_id('quick-restore-catalog')
    scene=q.get_by_test_id('quick-scene')
    exact=scene.get_by_test_id('quick-exact-cad')
    expect(manual).to_contain_text('Ручной режим узла')
    expect(manual).to_contain_text('SNL 520-617')
    expect(manual).to_contain_text('22220 EK')
    expect(manual).to_contain_text('H 320')
    expect(restore).to_be_enabled()
    expect(exact).to_have_count(0)
    expect(scene.get_by_test_id('quick-cad-unavailable')).to_be_visible()
    expect(q.get_by_test_id('simple-result')).to_have_count(0)
    manual.scroll_into_view_if_needed()
    page.screenshot(path=str(output/'ux-catalog-manual-46.png'))
    calculator_pane(page,'compare')
    expect(row).to_have_attribute('data-state','stale')
    calculator_pane(page,'calc')
    # Even a correct manual arithmetic result is not proof of exact CAD identity.
    confirm_fixture_service_route(q,'ring')
    q.get_by_role('button',name='Рассчитать',exact=True).click()
    expect(q.get_by_test_id('simple-result-value')).to_have_text('16,56 г')
    expect(exact).to_have_count(0)
    q.get_by_test_id('quick-open-stand').click()
    stand=page.get_by_test_id('quick-result-stand')
    expect(stand).to_be_visible()
    expect(stand.get_by_test_id('quick-exact-cad')).to_have_count(0)
    expect(stand.get_by_test_id('quick-cad-unavailable')).to_be_visible()
    page.screenshot(path=str(output/'ux-catalog-manual-stand.png'))
    stand.get_by_role('button',name='Вернуться к текущему черновику').click()
    expect(restore).to_be_enabled()
    restore.click()
    expect(manual).to_have_count(0)
    expect(q.get_by_test_id('quick-node-current')).to_contain_text('SNL 520-617')
    expect(q.get_by_test_id('quick-node-current')).to_contain_text('22220 EK')
    expect(q.get_by_test_id('quick-node-current')).to_contain_text('H 320')
    expect(width).to_have_value('46')
    expect(exact).to_have_attribute('data-cad-key','SKF:SNL520_617__B22220_EK:TSN520L_SNL520_617_90')
    expect(exact).to_have_attribute('data-shaft','90')
    expect(exact).to_have_attribute('data-adapter','H 320')
    expect(exact).to_have_attribute('data-seal','TSN 520 L')
    expect(exact).to_have_attribute('data-state','ready',timeout=30000)
    expect(q.get_by_test_id('simple-result')).to_have_count(0)
    expect(q.get_by_test_id('quick-stale-result')).to_be_visible()
    expect(q.get_by_test_id('quick-open-stand')).to_have_count(0)
    exact.scroll_into_view_if_needed()
    page.screenshot(path=str(output/'ux-catalog-restored-stale.png'))
    calculator_pane(page,'compare')
    expect(row).to_have_attribute('data-state','stale')
    expect(row.get_by_test_id('simple-compare-value')).to_have_count(0)
    confirm_fixture_service_route(q,'ring')
    row.get_by_role('button',name='Пересчитать Q-SKF-RING',exact=True).click()
    expect(row).to_have_attribute('data-state','current')
    expect(row.get_by_test_id('simple-compare-value')).to_have_text('16,56 г')
    calculator_pane(page,'calc')
    expect(q.get_by_test_id('simple-result-value')).to_have_text('16,56 г')
    q.get_by_test_id('quick-open-stand').click()
    expect(stand).to_be_visible()
    expect(stand.get_by_test_id('quick-exact-cad')).to_have_attribute('data-cad-key','SKF:SNL520_617__B22220_EK:TSN520L_SNL520_617_90')
    expect(stand.get_by_test_id('quick-exact-cad')).to_have_attribute('data-state','ready',timeout=30000)
    expect(stand.get_by_test_id('quick-stand-value')).to_contain_text('16,56 г')
    page.screenshot(path=str(output/'ux-catalog-restored-stand.png'))
    stand.get_by_role('button',name='Вернуться к текущему черновику').click()
    expect(q.get_by_test_id('quick-draft-autosave')).to_have_attribute('data-state','saved',timeout=45000)
    (output/'ux-catalog-restore.json').write_text(json.dumps({'status':'success','width_sequence':[46,50,46],'manual_g':16.56,'cad_unavailable_before_explicit_restore':True,'explicit_key':'SKF:SNL520_617__B22220_EK:TSN520L_SNL520_617_90','shaft_mm':90,'adapter':'H 320','stale_after_restore':True,'new_g':16.56},indent=2),encoding='utf-8')

    export_grease_backup(page,output)
 

def capture_failure(page,output):
    # Preserve the actual exception before any diagnostics (a hung renderer
    # must not replace the first failure with a screenshot timeout).
    (output/'failure-traceback.txt').write_text(traceback.format_exc(),encoding='utf-8')
    print(traceback.format_exc(),flush=True)
    for name,fn in [('html',lambda:(output/'failure.html').write_text(page.content(),encoding='utf-8')),
                    ('screenshot',lambda:page.screenshot(path=str(output/'failure.png'),timeout=8000))]:
        try:fn()
        except Exception as e:print('Diagnostic '+name+' failed: '+str(e),flush=True)


def assert_visible_return(page,q,expected=None):
    """No scrolling in the test after clicking Back: the app must reveal its result."""
    if expected is None:
        stale=q.get_by_test_id('quick-stale-result')
        expect(stale).to_be_focused(timeout=10000)
        expect(stale).to_contain_text('Устаревший результат')
        expect(stale).to_contain_text('не использовать')
        expect(stale).to_be_in_viewport()
        expect(q.get_by_test_id('simple-result-value')).to_have_count(0)
        return stale.bounding_box()
    result=q.get_by_test_id('simple-result')
    value=q.get_by_test_id('simple-result-value')
    status=q.get_by_test_id('simple-result-status')
    expect(result).to_be_focused(timeout=10000)
    expect(result).to_have_attribute('data-status','arithmetic')
    expect(value).to_have_text(expected)
    expect(status).to_contain_text('актуален')
    expect(value).to_be_in_viewport(ratio=1)
    expect(status).to_be_in_viewport(ratio=1)
    return value.bounding_box()

def ux_six_scenario(page,output,width,height):
    """Repeat the six supplied UX tasks on a new database, same action-count rule.
    This is an automated assistant scenario, not human time or a physical PC test."""
    assert_calculator_entry(page)
    assert page.evaluate('innerWidth')==width and page.evaluate('innerHeight')==height
    q=page.get_by_test_id('simple-calculator')
    nav=q.get_by_test_id('quick-tabs')
    select=q.get_by_label('Методика калькулятора',exact=True)
    b=q.locator('[data-simple-input="width_mm"] input')
    d=q.locator('[data-simple-input="outer_mm"] input')
    marks=q.get_by_test_id('simple-compare-row')
    front=q.get_by_test_id('quick-node-picker')
    material=q.get_by_test_id('quick-material')
    actions=[];checks=[];measure={'viewport':[width,height],'baseline_first_actions':7,'baseline_comparison_actions':12,'baseline_result_y':761.1 if width==1366 else 1162.7,'baseline_picker_y':823.8 if width==1366 else 1110.8,'environment':'Chromium source; isolated SQLite; assistant test; no human time'}
    requests=[]
    page.on('request',lambda r:requests.append(r.url) if '/api/quick-calculate' in r.url else None)
    def action(name,fn):
        fn();actions.append({'n':len(actions)+1,'action':name})
    def tab(key):
        calculator_pane(page,key)
    def calc(value):
        q.get_by_role('button',name='Рассчитать',exact=True).click()
        expect(q.get_by_test_id('simple-result-value')).to_have_text(value,timeout=20000)
        expect(q.get_by_test_id('simple-result')).to_have_attribute('data-status','arithmetic')
    def assert_marks(states):
        expect(marks).to_have_count(2)
        for mid,state in states.items():
            row=marks.and_(q.locator('[data-method-id="'+mid+'"]'))
            expect(row).to_have_attribute('data-state',state)
    both_current={'Q-SKF-SIDE':'current','Q-SKF-RING':'current'}
    both_stale={'Q-SKF-SIDE':'stale','Q-SKF-RING':'stale'}
    def check(code):
        page.wait_for_function('document.documentElement.scrollWidth <= innerWidth+1')
        checks.append({'scenario':code,'status':'PASS'})
    page.screenshot(path=str(output/'first-screen.png'))
    # UX-01: no hidden setup, no preselection, only the visible actions below.
    expect(select).to_have_value('Q-SKF-SIDE')
    expect(marks).to_have_count(0)
    action('Поиск SNL 520-617',lambda:front.get_by_label('Найти узел или подшипник').fill('SNL 520-617'))
    action('TSN 520 L в группе 22220 EK/H320',lambda:front.locator('[data-node-choice="SKF:SNL520_617__B22220_EK:TSN520L_SNL520_617_90"]').click())
    expect(front.get_by_test_id('quick-node-current')).to_contain_text('вал Ø90')
    expect(front.get_by_test_id('quick-node-current')).to_contain_text('H 320')
    expect(d).to_have_value('180');expect(b).to_have_value('46')
    action('Вкладка Смазка',lambda:tab('grease'))
    action('Поиск Shell Gadus S2 V220 2',lambda:material.get_by_label('Поиск смазки в калькуляторе').fill('Shell Gadus S2 V220 2'))
    direct=material.get_by_test_id('quick-grease-apply-return')
    expect(direct).to_be_enabled()
    action('Выбрать точную карточку Shell и вернуться к расчёту',direct.click)
    expect(nav.locator('[data-quick-tab="calc"]')).to_have_attribute('aria-pressed','true')
    expect(q.get_by_test_id('quick-material-summary')).to_contain_text('Shell Gadus S2 V220 2')
    service=q.get_by_test_id('mechanic-service-check')
    action('Подтвердить обслуживаемость',lambda:service.get_by_label('Обслуживаемость для обслуживания',exact=True).select_option('yes'))
    action('Подтвердить боковую подачу',lambda:service.get_by_label('Путь подачи для обслуживания',exact=True).select_option('side'))
    action('Рассчитать сбоку',lambda:calc('41,4 г'))
    expect(q.get_by_test_id('simple-substitution')).to_have_text('0,005 × 180 × 46 = 41,4 г')
    measure['actions_to_first']=len(actions)
    assert len(actions)==8,actions
    page.screenshot(path=str(output/'UX01-result.png'));check('UX-01')
    # UX-02: retain explicit calculations and marks.
    action('Отметить сбоку',q.get_by_test_id('simple-compare-toggle').click)
    action('Выбрать SKF через кольцо',lambda:choose_calculator_method(select,'Q-SKF-RING'))
    action('Подтвердить подачу через кольцо',lambda:service.get_by_label('Путь подачи для обслуживания',exact=True).select_option('ring'))
    action('Рассчитать через кольцо',lambda:calc('16,56 г'))
    action('Отметить через кольцо',q.get_by_test_id('simple-compare-toggle').click)
    action('Открыть сравнение',lambda:tab('compare'))
    assert_marks(both_current)
    comp=q.get_by_test_id('simple-comparison')
    expect(comp).to_contain_text('коэффициент 0,005')
    expect(comp).to_contain_text('коэффициент 0,002')
    expect(comp).to_contain_text('не усредняются')
    for mid,value in [('Q-SKF-SIDE','41,4 г'),('Q-SKF-RING','16,56 г')]:
        expect(marks.and_(q.locator('[data-method-id="'+mid+'"]')).get_by_test_id('simple-compare-value')).to_have_text(value)
    measure['actions_to_comparison']=len(actions)
    assert len(actions)==14,actions
    page.screenshot(path=str(output/'UX02-comparison.png'));check('UX-02')
    (output/'actions.json').write_text(json.dumps(actions,ensure_ascii=False,indent=2),encoding='utf-8')
    # UX-03: both stale, B=50 fresh ring result and actual return without RPC.
    tab('calc');b.fill('50');tab('compare');assert_marks(both_stale)
    page.screenshot(path=str(output/'UX03-stale.png'))
    tab('calc');confirm_fixture_service_route(q,'ring');calc('18 г')
    expect(q.get_by_test_id('quick-catalog-manual')).to_be_visible()
    q.get_by_test_id('quick-open-stand').click()
    stand=page.get_by_test_id('quick-result-stand')
    expect(stand).to_be_visible()
    expect(stand.get_by_test_id('quick-exact-cad')).to_have_count(0)
    expect(stand.get_by_test_id('quick-cad-unavailable')).to_be_visible()
    expect(stand.get_by_test_id('quick-stand-value')).to_contain_text('18 г')
    count=len(requests)
    stand.get_by_role('button',name='Вернуться к текущему черновику',exact=True).click()
    box=assert_visible_return(page,q,'18 г')
    assert len(requests)==count,'Return issued a new calculation'
    measure['return_value_y']=box['y'];measure['return_value_bottom']=box['y']+box['height'];measure['return_calculation_requests']=len(requests)-count
    # Screenshot the first rendered returned result, without scroll_into_view.
    page.screenshot(path=str(output/'UX03-return-immediate.png'))
    expect(b).to_have_value('50');expect(select).to_have_value('Q-SKF-RING')
    expect(q.get_by_test_id('simple-compare-toggle')).to_have_attribute('aria-pressed','true')
    assert_marks({'Q-SKF-SIDE':'stale','Q-SKF-RING':'current'})
    # Revisit the old immutable stand after making the draft stale. The old
    # stand value must not be copied into the current calculator.
    b.fill('46')
    expect(q.get_by_test_id('quick-catalog-manual')).to_be_visible()
    expect(q.get_by_test_id('quick-scene').get_by_test_id('quick-exact-cad')).to_have_count(0)
    page.get_by_test_id('engineering-workspace-toggle').click()
    page.get_by_role('button',name='Инженерный 3D-стенд',exact=True).click()
    page.get_by_test_id('stand-modes').get_by_role('button',name='Расчёт калькулятора',exact=True).click()
    expect(stand.get_by_test_id('quick-stand-value')).to_contain_text('18 г')
    count=len(requests)
    stand.get_by_role('button',name='Вернуться к текущему черновику',exact=True).click()
    stale_box=assert_visible_return(page,q)
    assert len(requests)==count
    measure['stale_return_y']=stale_box['y']
    page.screenshot(path=str(output/'UX03-stale-return.png'))
    expect(b).to_have_value('46');assert_marks(both_stale)
    q.get_by_test_id('quick-restore-catalog').click()
    expect(q.get_by_test_id('quick-node-current')).to_contain_text('22220 EK')
    expect(q.get_by_test_id('quick-node-current')).to_contain_text('H 320')
    expect(q.get_by_test_id('simple-result')).to_have_count(0)
    expect(q.get_by_test_id('quick-stale-result')).to_be_visible()
    confirm_fixture_service_route(q,'ring')
    calc('16,56 г')
    q.get_by_test_id('quick-open-stand').click()
    expect(stand.get_by_test_id('quick-exact-cad')).to_have_attribute('data-state','ready',timeout=30000)
    expect(stand.get_by_test_id('quick-exact-cad')).to_have_attribute('data-shaft','90')
    expect(stand.get_by_test_id('quick-exact-cad')).to_have_attribute('data-adapter','H 320')
    count=len(requests)
    stand.get_by_role('button',name='Вернуться к текущему черновику',exact=True).click()
    assert_visible_return(page,q,'16,56 г');assert len(requests)==count
    page.screenshot(path=str(output/'UX03-restored-return.png'));check('UX-03')
    # UX-04: discovery is the first section, and does not change arithmetic.
    tab('method')
    discovery=q.get_by_test_id('quick-method-discovery')
    picker=q.get_by_test_id('method-picker')
    title=picker.get_by_role('heading',name='Подобрать методику по узлу и операции',exact=True)
    library=q.get_by_test_id('source-library')
    expect(discovery).to_be_focused(timeout=10000)
    expect(title).to_be_in_viewport(ratio=1)
    expect(picker.get_by_test_id('method-advanced-toggle')).to_be_in_viewport(ratio=1)
    expect(picker.get_by_test_id('method-advanced-fields')).to_be_hidden()
    # Document order plus actual geometric placement, not a CSS-only hiding trick.
    assert page.evaluate("document.querySelector('[data-testid=method-picker]').compareDocumentPosition(document.querySelector('[data-testid=source-library]')) & Node.DOCUMENT_POSITION_FOLLOWING")
    measure['picker_y']=title.bounding_box()['y']
    measure['library_y']=library.bounding_box()['y']
    assert measure['picker_y']<measure['library_y'],measure
    page.screenshot(path=str(output/'UX04-methods-immediate.png'))
    expect(q.get_by_test_id('simple-source')).to_contain_text('Формула:')
    expect(library).to_be_visible()
    active=picker.get_by_test_id('method-active-context')
    expect(active).to_contain_text('Q-SKF-RING')
    open_method_refinement(picker)
    q.get_by_label('Объект методики',exact=True).select_option('housing')
    expect(active).to_have_attribute('data-outside-filter','true')
    q.get_by_label('Поиск в калькуляторе',exact=True).fill('NO-MATCH-UX-QA')
    expect(picker.get_by_test_id('method-fit-row')).to_have_count(0)
    expect(picker.get_by_test_id('method-filter-empty')).to_contain_text('Нет методик')
    expect(nav.locator('[data-quick-tab="method"]')).to_have_attribute('aria-pressed','true')
    expect(select).to_have_value('Q-SKF-RING')
    expect(q.get_by_test_id('simple-result-value')).to_have_text('16,56 г')
    expect(b).to_have_value('46')
    page.screenshot(path=str(output/'UX04-no-matches.png'))
    picker.get_by_test_id('method-filter-reset').click()
    expect(q.get_by_label('Объект методики',exact=True)).to_have_value('')
    expect(q.get_by_label('Поиск в калькуляторе',exact=True)).to_have_value('')
    expect(nav.locator('[data-quick-tab="method"]')).to_have_attribute('aria-pressed','true')
    expect(q.get_by_test_id('quick-draft-autosave')).to_have_attribute('data-state','saved',timeout=45000)
    page.reload();assert_calculator_entry(page)
    expect(select).to_have_value('Q-SKF-RING')
    expect(b).to_have_value('46')
    expect(q.get_by_test_id('simple-result-value')).to_have_text('16,56 г')
    expect(q.get_by_test_id('simple-compare-toggle')).to_have_attribute('aria-pressed','true')
    assert_marks({'Q-SKF-SIDE':'stale','Q-SKF-RING':'current'})
    # Only one main entry per screen; actual analysis and original source stay.
    expect(nav.get_by_role('button',name='Смазка',exact=True)).to_have_count(1)
    expect(nav.get_by_role('button',name='Графики и таблицы',exact=True)).to_have_count(1)
    expect(q.locator('button.quick-material-shortcut')).to_have_count(0)
    expect(q.get_by_role('button',name='Графики и таблицы →',exact=True)).to_have_count(0)
    expect(q.get_by_test_id('quick-material-summary')).to_contain_text('Shell Gadus S2 V220 2')
    tab('analysis');expect(q.get_by_test_id('working-sensitivity')).to_be_visible()
    tab('calc');choose_calculator_method(select,'Q-SNR')
    q.get_by_test_id('open-method-source').click()
    expect(q.get_by_test_id('dev7-inline-reference')).to_be_focused(timeout=10000)
    expect(q.locator('[data-quick-pane="calc"]')).to_be_visible()
    expect(q.get_by_test_id('source-chart-guide').locator('[data-chart-id="snr-c"]')).to_be_visible()
    tab('calc');choose_calculator_method(select,'Q-SKF-RING')
    measure['one_grease_entry']=True;measure['one_graph_entry']=True;measure['original_chart_preserved']=True
    check('UX-04')
    # UX-06 (before laboratory, because it uses the restored exact node).
    tab('method')
    picker.get_by_test_id('method-filter-reset').click()
    method_fit_filter(picker,'blocked')
    more=picker.get_by_role('button',name=re.compile(r'^Показать ещё'))
    if more.count():more.click()
    blocked=picker.get_by_test_id('method-fit-row')
    expect(blocked).to_have_count(11)
    assert all(v=='blocked' for v in blocked.evaluate_all('(xs)=>xs.map(x=>x.dataset.fit)'))
    expect(blocked.get_by_role('button',name='Открыть',exact=True)).to_have_count(0)
    page.screenshot(path=str(output/'UX06-blocked.png'))
    tab('calc');b.fill('')
    q.get_by_role('button',name='Рассчитать',exact=True).click()
    expect(q.get_by_test_id('simple-result-status')).to_have_text('Не хватает данных')
    expect(q.get_by_test_id('simple-result-value')).to_have_text('—')
    expect(q.get_by_test_id('simple-result')).to_contain_text('Ширина B')
    page.screenshot(path=str(output/'UX06-required.png'))
    b.fill('46')
    q.get_by_test_id('quick-restore-catalog').click()
    confirm_fixture_service_route(q,'ring')
    calc('16,56 г');check('UX-06')
    # UX-05: existing pen functions remain untouched; keyboard at requested width,
    # explicit link before/after, with two synthetic traces per QA protocol.
    q.get_by_test_id('quick-grease-lab').click()
    lab=page.get_by_test_id('grease-lab')
    expect(lab).to_be_visible(timeout=20000)
    lab.get_by_label('Поиск смазки B',exact=True).fill('LGHP 2')
    lab.get_by_role('button',name='SKF LGHP 2 — web 2026-12-01 · Встроенная карточка',exact=True).click()
    lab.get_by_role('button',name='Пенетрометр',exact=True).click()
    pen=lab.get_by_test_id('gl-penetrometer')
    pen.get_by_role('button',name='60 двойных ходов',exact=True).click()
    fields=[
        ('Метод / редакция протокола','Синтетический UX QA'),
        ('Конус: масштаб, тип и чертёж','QA cone drawing'),
        ('Масса подвижной сборки, г','150'),
        ('Внутренний диаметр чашки, мм','70'),
        ('Высота образца, мм','65'),
        ('Температура образца, °C','25'),
        ('Двойные ходы обработки','60'),
        ('Прибор / запись калибровки','QA calibration'),
        ('Партия / образец A','QA lot A'),('Партия / образец B','QA lot B'),
        ('Измеренные ряды A · CSV','0;0;0;0\n2;10;12;14\n5;25;27;29'),
        ('Измеренные ряды B · CSV','0;0;0;0\n2;8;10;12\n5;18;20;22'),
    ]
    for label,value in fields:pen.get_by_label(label,exact=True).fill(value)
    pen.get_by_test_id('gl-pen-prepare').click()
    expect(pen.get_by_test_id('gl-pen-result')).to_be_visible(timeout=10000)
    pen_keyboard_navigation(page,pen,output,sizes=((width,height),))
    pen.get_by_role('button',name='Отсчёт 5 с',exact=True).click()
    pa=pen.get_by_test_id('gl-pen-archive')
    pa.get_by_label('Название записи пенетрометра',exact=True).fill('UX synthetic pen')
    pa.get_by_test_id('gl-pen-save').click()
    expect(pa.get_by_test_id('gl-pen-historical')).to_be_visible(timeout=30000)
    pdigest=pa.get_by_test_id('gl-pen-digest').inner_text().split()[-1]
    pa.get_by_test_id('gl-pen-attach').click()
    pen_keyboard_navigation(page,pen,output,linked=pdigest,sizes=((width,height),))
    page.screenshot(path=str(output/'UX05-keyboard.png'));check('UX-05')
    (output/'measurements.json').write_text(json.dumps(measure,ensure_ascii=False,indent=2),encoding='utf-8')
    (output/'results.json').write_text(json.dumps({'status':'success','checks':checks,'measurement':measure,'participant':'automated assistant, no human time'},ensure_ascii=False,indent=2),encoding='utf-8')
    print(f'UX-01..06 {width}x{height}: PASS; actions {measure["actions_to_first"]}/{measure["actions_to_comparison"]}',flush=True)


def verify_independent_planning(page,q,output,width):
    """Live partial results with blanks; a full engine calculation remains separate."""
    select=q.get_by_label('Методика калькулятора',exact=True)
    evidence={}
    def enter(key,v):q.locator('[data-simple-local="'+key+'"] input').fill(str(v))
    def ready(key,expected):
        card=q.get_by_test_id('partial-card-'+key)
        expect(card).to_have_attribute('data-state','ready')
        expect(card.get_by_test_id('partial-value-'+key)).to_have_attribute('data-value',str(expected))
    def missing(key):
        expect(q.get_by_test_id('partial-card-'+key)).to_have_attribute('data-state','unavailable')
        expect(q.get_by_test_id('partial-value-'+key)).to_have_text('—')
    choose_calculator_method(select,'PLAN-AUTO')
    enter('dose',12);enter('interval',400)
    ready('feed',0.03);missing('annual');missing('cartridge');missing('strokes')
    # One live preview in the common results column, never inside the input form.
    outcome=q.get_by_test_id('dev8-evidence')
    expect(q.get_by_test_id('partial-planning')).to_have_count(1)
    expect(outcome.get_by_test_id('partial-planning')).to_be_visible()
    expect(q.locator('.simple-method').get_by_test_id('partial-planning')).to_have_count(0)
    expect(outcome).to_contain_text('Полный расчёт')
    expect(outcome.get_by_test_id('simple-compare-toggle')).to_have_count(0)
    checklist=q.get_by_test_id('mechanic-missing')
    expect(checklist).to_have_attribute('data-primary-missing','0')
    expect(checklist).to_have_attribute('data-full-missing','3')
    expect(checklist).to_contain_text('Для полного расчёта и паспорта')
    for key in ('operating_hours','cartridge','stroke'):
        expect(checklist.locator('[data-missing-key="'+key+'"][data-missing-scope="full"]')).to_be_visible()
    checklist.scroll_into_view_if_needed()
    page.screenshot(path=str(output/f'DEV98-planning-checklist-{width}.png'))
    checklist.locator('[data-missing-key="stroke"]').get_by_test_id('dev99-field-jump').click()
    stroke=q.locator('[data-simple-local="stroke"] input')
    expect(stroke).to_be_focused()
    expect(stroke).to_have_value('')
    ready('feed',0.03)
    expect(q.get_by_test_id('simple-compare-toggle')).to_have_count(0)
    q.get_by_test_id('partial-planning').scroll_into_view_if_needed()
    page.screenshot(path=str(output/f'partial-planning-{width}.png'))
    enter('operating_hours',8000);ready('annual',240);missing('cartridge')
    enter('cartridge',120);ready('cartridge',4000)
    enter('stroke',1.2);ready('strokes',10)
    q.get_by_role('button',name='Рассчитать',exact=True).click()
    expect(q.get_by_test_id('simple-result-value')).to_have_text('0,03 г/ч')
    expect(q.get_by_test_id('simple-result')).to_have_attribute('data-status','arithmetic')
    expect(outcome.get_by_test_id('simple-result')).to_be_visible()
    expect(outcome.get_by_test_id('partial-planning')).to_be_visible()
    enter('stroke','');ready('feed',0.03);missing('strokes')
    expect(outcome).to_contain_text('Полный расчёт: нужен пересчёт.')
    expect(q.get_by_test_id('simple-compare-toggle')).to_have_count(0)
    enter('interval',0);missing('feed');missing('annual');missing('cartridge')
    enter('interval',400);ready('feed',0.03)
    evidence['PLAN-AUTO']='partial/full parity, clearing and invalidation'
    choose_calculator_method(select,'PLAN-FEED-DAILY')
    enter('dose',12);enter('interval',400);enter('hours_day',16)
    ready('feed',0.03);ready('daily',0.48);missing('cartridge_days')
    enter('cartridge',120);ready('cartridge_days',250)
    evidence['PLAN-FEED-DAILY']='independent daily and cartridge outputs'
    choose_calculator_method(select,'PLAN-WORK')
    enter('interval',600);enter('hours_day',16)
    ready('days',37.5);missing('annual');missing('ppr_cycles')
    enter('ppr_days',14);ready('ppr_cycles',2);ready('ppr_days',28)
    enter('annual_hours',5000);enter('dose',12);enter('supports',2);ready('annual',200)
    enter('supports',1.5);missing('annual');ready('days',37.5)
    evidence['PLAN-WORK']='calendar and resource independent; integer guard'
    choose_calculator_method(select,'PLAN-STROKE')
    enter('before',100);enter('after',112);enter('strokes',10)
    ready('calibration',1.2);missing('strokes')
    enter('dose',12);ready('strokes',10);missing('floor_ok')
    enter('tolerance',0.1);ready('floor_ok','true')
    enter('after',100);missing('calibration');missing('strokes')
    evidence['PLAN-STROKE']='calibration independent; relation guard'
    choose_calculator_method(select,'Q-SKF-SIDE')
    expect(q.get_by_test_id('partial-planning')).to_have_count(0)
    expect(q.get_by_test_id('simple-result-value')).to_have_text('41,4 г')
    (output/'independent-planning.json').write_text(json.dumps({'status':'success','viewport_width':width,'checks':evidence},ensure_ascii=False,indent=2),encoding='utf-8')
    print(f'Independent planning {width}: PASS; 4 methods',flush=True)



def verify_persistent_planning_handoff(page,q,output,width,phase='source'):
    """Exact catalogue sources, explicit restore, no promotion or automatic link."""
    select=q.get_by_label('Методика калькулятора',exact=True)
    before=teaching_readonly_rpc(page,'backup.export')
    assert before['ok']
    assert phase in ('source','prepare','resume','final')
    renderer='installed_stdio' if page.evaluate("'__TAURI_INTERNALS__' in window") else 'source_http'
    if phase!='source':assert renderer=='installed_stdio'
    def archive_digest(value):
        return hashlib.sha256(json.dumps(value,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False).encode('utf-8')).hexdigest()
    archive_sha=archive_digest(before)
    def layout(state):
        measurements={}
        for key in ('dose','interval'):
            card=q.get_by_test_id('handoff-recovery-'+key)
            expect(card).to_have_attribute('data-state',state,timeout=45000)
            data=card.evaluate("""el=>{
                const rect=n=>{const r=n.getBoundingClientRect();return {left:r.left,right:r.right,top:r.top,bottom:r.bottom,width:r.width}};
                const title=el.querySelector(':scope > b'),detail=el.querySelector(':scope > .planning-recovery-detail'),actions=el.querySelector(':scope > .planning-recovery-actions');
                return {width:innerWidth,box:rect(el),title:rect(title),detail:rect(detail),actions:rect(actions),
                        client:el.clientWidth,scroll:el.scrollWidth,buttons:[...actions.querySelectorAll('button')].map(rect)};
            }""")
            assert data['width']==width and data['scroll']<=data['client']+1,data
            assert data['box']['left']>=-1 and data['box']['right']<=width+1,data
            for key2 in ('title','detail','actions'):
                assert data[key2]['width']>0 and data[key2]['left']>=data['box']['left']-1 and data[key2]['right']<=data['box']['right']+1,data
            assert data['detail']['top']>=data['title']['bottom']-1 and data['actions']['top']>=data['detail']['bottom']-1,data
            assert all(b['left']>=data['box']['left']-1 and b['right']<=data['box']['right']+1 for b in data['buttons']),data
            measurements[key]={'separate_title_detail_actions':True,'no_overflow':True,'buttons':len(data['buttons'])}
        return measurements
    def put(key,value,shared=False):
        q.locator(('[data-simple-input="' if shared else '[data-simple-local="')+key+'"] input').fill(str(value))
    def run(mid,value):
        choose_calculator_method(select,mid)
        q.get_by_role('button',name='Рассчитать',exact=True).click()
        expect(q.get_by_test_id('simple-result')).to_have_attribute('data-status','arithmetic')
        if value is not None:expect(q.get_by_test_id('simple-result-value')).to_have_text(value)
    def saved():
        expect(q.get_by_test_id('quick-draft-autosave')).to_have_attribute('data-state','saved',timeout=45000)
        response=teaching_readonly_rpc(page,'quick.draft.recovery.get')
        assert response['ok'] and response['result']['entry']
        return response['result']['entry']
    def reload_plan():
        saved()
        page.reload();assert_calculator_entry(page)
        expect(select).to_have_value('PLAN-AUTO')
    def verified(key):
        expect(q.get_by_test_id('handoff-recovery-'+key)).to_have_attribute('data-state','verified',timeout=45000)
    def remember(key,mid):
        q.get_by_test_id('handoff-use-'+mid).click()
        button=q.get_by_test_id('handoff-remember-'+key)
        expect(button).to_be_enabled(timeout=20000)
        button.click()
        expect(q.get_by_test_id('handoff-recovery-'+key)).to_have_attribute('data-state','active')
    def feed(expected):
        expect(q.get_by_test_id('partial-card-feed')).to_have_attribute('data-state','ready')
        assert math.isclose(float(q.get_by_test_id('partial-value-feed').get_attribute('data-value')),expected,rel_tol=1e-12)
    if phase=='final':
        prepared=json.loads((output.parent/'prepare'/'planning-prepared.json').read_text(encoding='utf-8'))
        resumed=json.loads((output.parent/'resume'/'planning-persistence.json').read_text(encoding='utf-8'))
        assert resumed['status']=='success' and resumed['renderer_transport']=='installed_stdio' and resumed['actual_restart']
        assert archive_sha==prepared['archive_sha256']==resumed['archive_sha256']
        expect(select).to_have_value('PLAN-AUTO')
        row=saved()
        assert not row['draft'].get('planningIntents') and row['draft']['local']['PLAN-AUTO'].get('dose') is None and row['draft']['local']['PLAN-AUTO'].get('interval') is None
        for key in ('dose','interval'):
            expect(q.get_by_test_id('handoff-recovery-'+key)).to_have_count(0)
            expect(q.get_by_test_id('plan-linked-'+key)).to_have_count(0)
            expect(q.locator('[data-simple-local="'+key+'"] input')).to_have_value('')
        expect(q.get_by_test_id('partial-card-feed')).to_have_attribute('data-state','unavailable')
        expect(q.get_by_test_id('simple-compare-toggle')).to_have_count(0)
        for key in ('dose','interval'):
            slot=q.get_by_test_id('handoff-'+key)
            empty=slot.get_by_test_id('handoff-empty-'+key)
            expect(empty).to_be_visible()
            boxes=slot.evaluate("""el=>{const title=el.querySelector(':scope > b').getBoundingClientRect(), message=el.querySelector(':scope > small').getBoundingClientRect();return {titleBottom:title.bottom,messageTop:message.top,client:el.clientWidth,scroll:el.scrollWidth}}""")
            assert boxes['messageTop']>=boxes['titleBottom']-1 and boxes['scroll']<=boxes['client']+1,boxes
        assert teaching_readonly_rpc(page,'backup.export')==before
        q.get_by_test_id('planning-handoff').scroll_into_view_if_needed()
        page.screenshot(path=str(output/f'planning-persistence-final-{width}.png'))
        (output/'planning-final.json').write_text(json.dumps({
            'status':'success','renderer_transport':renderer,'viewport_width':width,
            'actual_restart':True,'forgotten_and_revoked_absent':True,'no_active_links':True,'empty_slot_title_separate':True,
            'archive_sha256':archive_sha,'archive_backup_equal':True,'production_approved':False
        },ensure_ascii=False,indent=2),encoding='utf-8')
        return
    if phase in ('source','prepare'):
        if phase=='prepare':
            # Fresh isolated QA quick draft: choose the same exact CAD+TDS
            # as the accepted source scenario, with synthetic operating inputs.
            expect(select).to_have_value('Q-SKF-SIDE')
            expect(q.get_by_test_id('quick-node-current')).to_have_count(0)
            front=q.get_by_test_id('quick-node-picker')
            front.get_by_label('Найти узел или подшипник').fill('SNL 520-617')
            front.locator('[data-node-choice="SKF:SNL520_617__B22220_EK:TSN520L_SNL520_617_90"]').click()
            calculator_pane(page,'grease')
            material=q.get_by_test_id('quick-material')
            material.get_by_label('Поиск смазки в калькуляторе').fill('Shell Gadus S2 V220 2')
            material.get_by_test_id('quick-grease-apply-return').click()
            choose_calculator_method(select,'T-SKF')
            put('rpm',900,True);put('temperature_c',70,True)
            choose_calculator_method(select,'PLAN-AUTO')
            put('operating_hours',8000);put('cartridge',120);put('stroke',1.2)
        choose_calculator_method(select,'T-SKF')
        put('base_interval',700);put('bf',2);put('environment_factor',1)
        q.locator('[data-simple-local="allow_cold_extension"] select').select_option('no')
        # Both source and installed clean-start fixtures require the visible service confirmation.
        confirm_fixture_service_route(q,'side')
        run('T-SKF','700 ч');run('Q-SKF-SIDE','41,4 г')
        choose_calculator_method(select,'PLAN-AUTO')
        remember('dose','Q-SKF-SIDE');remember('interval','T-SKF')
        run('PLAN-AUTO',None)
        entry=saved();intents=entry['draft']['planningIntents']
        assert intents['version']==1 and intents['dose']['value']==41.4 and intents['interval']['value']==700
        assert intents['dose']['catalogue']==intents['interval']['catalogue']
        assert all(re.fullmatch(r'[0-9a-f]{64}',v) for v in intents['dose']['catalogue'].values())
        assert intents['dose']['context']['selectedBearing']['id'].startswith('quick-cad-bearing:')
        assert 'objectRevision' not in intents['dose']['context']
        assert entry['draft']['local']['PLAN-AUTO'].get('dose') is None
        assert entry['draft']['local']['PLAN-AUTO'].get('interval') is None
        assert entry['draft']['savedResults']['PLAN-AUTO']['reason'].startswith('Перенос действовал')
        initial_sha=entry['sha256']
        prepared_layout=layout('active')
        if phase=='prepare':
            assert teaching_readonly_rpc(page,'backup.export')==before
            q.get_by_test_id('planning-handoff').scroll_into_view_if_needed()
            page.screenshot(path=str(output/f'planning-persistence-prepared-{width}.png'))
            (output/'planning-prepared.json').write_text(json.dumps({
                'status':'success','renderer_transport':renderer,'viewport_width':width,
                'intents':intents,'entry_sha256':initial_sha,'archive_sha256':archive_sha,
                'layout':prepared_layout,'archive_backup_equal':True,'production_approved':False
            },ensure_ascii=False,indent=2),encoding='utf-8')
            return
        reload_plan()
        reopened_sha=saved()['sha256']
    else:
        prepared=json.loads((output.parent/'prepare'/'planning-prepared.json').read_text(encoding='utf-8'))
        assert prepared['status']=='success' and prepared['renderer_transport']==renderer and prepared['viewport_width']==width
        assert archive_sha==prepared['archive_sha256']
        expect(select).to_have_value('PLAN-AUTO')
        entry=saved();intents=entry['draft']['planningIntents']
        assert intents==prepared['intents']
        assert entry['draft']['savedResults']['PLAN-AUTO']['reason'].startswith('Перенос действовал')
        initial_sha=prepared['entry_sha256'];reopened_sha=entry['sha256']
        prepared_layout=prepared['layout']
    verified('dose');verified('interval')
    expect(q.get_by_test_id('plan-linked-dose')).to_have_count(0)
    expect(q.get_by_test_id('plan-linked-interval')).to_have_count(0)
    expect(q.locator('[data-simple-local="dose"] input')).to_have_value('')
    expect(q.locator('[data-simple-local="interval"] input')).to_have_value('')
    expect(q.get_by_test_id('partial-card-feed')).to_have_attribute('data-state','unavailable')
    expect(q.get_by_test_id('quick-stale-result')).to_be_visible()
    proposal_layout=layout('verified')
    q.get_by_test_id('planning-handoff').scroll_into_view_if_needed()
    page.screenshot(path=str(output/f'planning-persistence-proposals-{width}.png'))
    put('dose',30);verified('dose');verified('interval')
    expect(q.get_by_test_id('handoff-restore-dose')).to_be_disabled()
    q.get_by_test_id('handoff-restore-interval').click()
    expect(q.get_by_test_id('plan-linked-interval')).to_contain_text('700')
    expect(q.locator('[data-simple-local="dose"] input')).to_have_value('30')
    feed(30/700)
    put('dose','');verified('dose')
    q.get_by_test_id('handoff-restore-dose').click()
    expect(q.get_by_test_id('plan-linked-dose')).to_contain_text('41,4')
    feed(41.4/700)
    expect(q.get_by_test_id('simple-result')).to_have_count(0)
    expect(q.get_by_test_id('quick-stale-result')).to_be_visible()
    restored_layout=layout('active')
    q.get_by_test_id('planning-handoff').scroll_into_view_if_needed()
    page.screenshot(path=str(output/f'planning-persistence-restored-{width}.png'))
    run('PLAN-AUTO',None)
    expect(q.get_by_role('button',name='В полный расчёт и паспорт',exact=True)).to_have_count(0)
    # Cover all other consumers directly from saved proposals, not merely
    # switching between methods with already-active links. Each starts a new
    # renderer session. The installed gate still has the real three EXE launches.
    consumer_checks={}
    def reload_consumer(mid):
        saved()
        page.reload();assert_calculator_entry(page)
        expect(select).to_have_value(mid)
    def metric(key,value):
        card=q.get_by_test_id('partial-card-'+key)
        if value is None:
            expect(card).to_have_attribute('data-state','unavailable')
            expect(card.get_by_test_id('partial-value-'+key)).to_have_text('—')
        else:
            expect(card).to_have_attribute('data-state','ready')
            actual=card.get_by_test_id('partial-value-'+key).get_attribute('data-value')
            assert math.isclose(float(actual),value,rel_tol=1e-12,abs_tol=1e-12),(key,actual,value)
    def consumer_snapshot(mid,expected,expected_unit,keys,metrics):
        # Actual full method.quick.calculate, with linked inputs still absent
        # from manual storage and an explicitly stale-on-restart snapshot.
        run(mid,None)
        expect(q.get_by_role('button',name='В полный расчёт и паспорт',exact=True)).to_have_count(0)
        row=saved()['draft'];snap=row['savedResults'][mid]
        assert math.isclose(snap['value'],expected,rel_tol=1e-12) and snap['unit']==expected_unit,snap
        assert snap['reason'].startswith('Перенос действовал'),snap
        links=json.loads(snap['context'])[-1]['sessionPlanning']
        actual={x['key']:x['mid'] for x in links}
        expected_links={key:('Q-SKF-SIDE' if key=='dose' else 'T-SKF') for key in keys}
        assert actual==expected_links,(mid,links)
        for key in keys:
            assert row['local'][mid].get(key) is None,(mid,key)
            assert math.isclose(snap['params'][key],41.4 if key=='dose' else 700,rel_tol=1e-12),snap
        assert row['planningIntents']['dose']['catalogue']==intents['dose']['catalogue']
        consumer_checks[mid]={'status':'success','explicit_after_reload':True,'manual_fields_empty':True,
                              'source_ids':actual,'value':snap['value'],'unit':snap['unit'],
                              'metrics':metrics,'passport_transfer_absent':True}
        q.get_by_test_id('partial-planning').scroll_into_view_if_needed()
        page.screenshot(path=str(output/f'planning-consumer-{mid}-{width}.png'))

    # Daily feed: independent manual value blocks the corresponding restore.
    reload_plan()
    choose_calculator_method(select,'PLAN-FEED-DAILY')
    for key,value in [('dose',30),('interval',''),('hours_day',16),('cartridge',120),('operating_hours',8000)]:put(key,value)
    reload_consumer('PLAN-FEED-DAILY')
    verified('dose');verified('interval')
    expect(q.get_by_test_id('handoff-restore-dose')).to_be_disabled()
    expect(q.get_by_test_id('plan-linked-interval')).to_have_count(0)
    metric('feed',None)
    q.get_by_test_id('handoff-restore-interval').click()
    expect(q.get_by_test_id('plan-linked-interval')).to_contain_text('700')
    expect(q.locator('[data-simple-local="dose"] input')).to_have_value('30')
    metric('daily',30/700*16)
    put('dose','');verified('dose')
    q.get_by_test_id('handoff-restore-dose').click()
    expect(q.get_by_test_id('plan-linked-dose')).to_contain_text('41,4')
    daily=41.4/700*16
    metric('daily',daily);metric('cartridge_days',120/daily);metric('annual',41.4/700*8000)
    consumer_snapshot('PLAN-FEED-DAILY',41.4/700,'g/h',('dose','interval'),
                      {'daily_g':daily,'cartridge_days':120/daily,'annual_g':41.4/700*8000})
    consumer_checks['PLAN-FEED-DAILY']['manual_priority']=True

    # Work schedule: interval yields days and PPR independently of the dose.
    reload_consumer('PLAN-FEED-DAILY')
    choose_calculator_method(select,'PLAN-WORK')
    for key,value in [('dose',''),('interval',''),('hours_day',16),('annual_hours',5600),('supports',2),('ppr_days',14)]:put(key,value)
    reload_consumer('PLAN-WORK')
    verified('interval');verified('dose')
    expect(q.get_by_test_id('plan-linked-dose')).to_have_count(0)
    metric('days',None)
    q.get_by_test_id('handoff-restore-interval').click()
    expect(q.get_by_test_id('plan-linked-interval')).to_contain_text('700')
    metric('days',43.75);metric('ppr_cycles',3);metric('ppr_days',42);metric('operations',8);metric('annual',None)
    verified('dose')
    q.get_by_test_id('handoff-restore-dose').click()
    expect(q.get_by_test_id('plan-linked-dose')).to_contain_text('41,4')
    metric('annual',662.4)
    consumer_snapshot('PLAN-WORK',700,'h',('dose','interval'),
                      {'calendar_days':43.75,'ppr_cycles':3,'ppr_days':42,'operations':8,'annual_g':662.4})
    consumer_checks['PLAN-WORK']['calendar_without_dose']=True

    # Stroke calibration: only dose is accepted. No interval field/restore
    # is rendered, and calibration itself is independent of the dose.
    reload_consumer('PLAN-WORK')
    choose_calculator_method(select,'PLAN-STROKE')
    for key,value in [('before',42),('after',54),('strokes',10),('dose',''),('tolerance',.7)]:put(key,value)
    reload_consumer('PLAN-STROKE')
    verified('dose')
    expect(q.get_by_test_id('handoff-interval')).to_have_count(0)
    expect(q.get_by_test_id('handoff-restore-interval')).to_have_count(0)
    expect(q.get_by_test_id('plan-linked-dose')).to_have_count(0)
    metric('calibration',1.2);metric('strokes',None)
    q.get_by_test_id('handoff-restore-dose').click()
    expect(q.get_by_test_id('plan-linked-dose')).to_contain_text('41,4')
    metric('strokes',34.5);metric('floor_strokes',34);metric('ceil_strokes',35)
    consumer_snapshot('PLAN-STROKE',34.5,'1',('dose',),
                      {'calibration_g':1.2,'strokes':34.5,'floor':34,'ceil':35})
    consumer_checks['PLAN-STROKE']['interval_not_accepted']=True

    # Reconnect the interval on PLAN-AUTO before the existing independent
    # revocation scenario. PLAN-WORK's interval-kind output must not become
    # a source of another planning input.
    choose_calculator_method(select,'PLAN-AUTO')
    expect(q.get_by_test_id('plan-linked-dose')).to_contain_text('41,4')
    expect(q.get_by_test_id('handoff-use-PLAN-WORK')).to_have_count(0)
    expect(q.get_by_test_id('handoff-use-PLAN-FEED-DAILY')).to_have_count(0)
    expect(q.get_by_test_id('handoff-use-PLAN-STROKE')).to_have_count(0)
    verified('interval')
    q.get_by_test_id('handoff-restore-interval').click()
    expect(q.get_by_test_id('plan-linked-interval')).to_contain_text('700')
    feed(41.4/700)
    run('PLAN-AUTO',None)
    assert teaching_readonly_rpc(page,'backup.export')==before
    (output/'planning-consumers.json').write_text(json.dumps({
        'status':'success','viewport_width':width,'renderer_transport':renderer,
        'checks':consumer_checks,'other_planning_results_not_sources':True,
        'archive_backup_equal':True,'production_approved':False
    },ensure_ascii=False,indent=2),encoding='utf-8')
    print(f'Planning consumers {width}: PASS; daily, work, stroke explicit replay',flush=True)
    # Revocation of an interval source does not retire the separate dose.
    choose_calculator_method(select,'T-SKF');put('base_interval',800)
    choose_calculator_method(select,'PLAN-AUTO')
    expect(q.get_by_test_id('handoff-recovery-interval')).to_have_count(0)
    expect(q.get_by_test_id('plan-linked-dose')).to_be_visible()
    expect(q.get_by_test_id('plan-linked-interval')).to_have_count(0)
    choose_calculator_method(select,'T-SKF');put('base_interval',700)
    choose_calculator_method(select,'PLAN-AUTO')
    remaining=saved()['draft']['planningIntents']
    assert remaining['dose']['value']==41.4 and remaining.get('interval') is None
    reload_plan();verified('dose')
    expect(q.get_by_test_id('handoff-recovery-interval')).to_have_count(0)
    expect(q.get_by_test_id('plan-linked-dose')).to_have_count(0)
    q.get_by_test_id('handoff-forget-dose').click()
    assert not saved()['draft'].get('planningIntents')
    reload_plan()
    expect(q.get_by_test_id('handoff-recovery-dose')).to_have_count(0)
    expect(q.get_by_test_id('handoff-recovery-interval')).to_have_count(0)
    # Common-context invalidation is sticky, even when the old T returns.
    run('Q-SKF-SIDE','41,4 г')
    choose_calculator_method(select,'PLAN-AUTO')
    remember('dose','Q-SKF-SIDE');saved()
    choose_calculator_method(select,'T-SKF');put('temperature_c',75,True)
    choose_calculator_method(select,'PLAN-AUTO')
    expect(q.get_by_test_id('handoff-recovery-dose')).to_have_count(0)
    choose_calculator_method(select,'T-SKF');put('temperature_c',70,True)
    choose_calculator_method(select,'PLAN-AUTO')
    assert not saved()['draft'].get('planningIntents')
    reload_plan()
    expect(q.get_by_test_id('handoff-recovery-dose')).to_have_count(0)
    expect(q.get_by_test_id('handoff-recovery-interval')).to_have_count(0)
    if phase=='source':
        # Reproduce the permanent wait path deterministically on the real
        # source renderer, with a saved manual result after sticky revocation.
        put('dose',30);put('interval',800);run('PLAN-AUTO',None)
        original=saved()
        assert not original['draft'].get('planningIntents')
        assert original['draft']['savedResults']['PLAN-AUTO'].get('reason') is None
        def manual_and_revoked():
            expect(select).to_have_value('PLAN-AUTO')
            expect(q.locator('[data-simple-local="dose"] input')).to_have_value('30')
            expect(q.locator('[data-simple-local="interval"] input')).to_have_value('800')
            for key in ('dose','interval'):
                expect(q.get_by_test_id('handoff-recovery-'+key)).to_have_count(0)
                expect(q.get_by_test_id('plan-linked-'+key)).to_have_count(0)
            row=saved()['draft']
            assert not row.get('planningIntents') and row['local']['PLAN-AUTO']['dose']==30 and row['local']['PLAN-AUTO']['interval']==800
        # First connection loss must be retried on the read-only specs call.
        attempts=[]
        def drop_first(route):
            attempts.append(route.request.method)
            if len(attempts)==1:route.abort('failed')
            else:route.continue_()
        page.route('**/api/quick-specs',drop_first)
        try:
            page.reload();assert_calculator_entry(page);manual_and_revoked()
            assert attempts==['POST','POST'],attempts
        finally:page.unroute('**/api/quick-specs',drop_first)
        # A real HTTP application error must NOT be retried automatically.
        # The old UI was stuck behind restoringResults, hiding loadError.
        failures=[]
        def fail_specs(route):
            failures.append(route.request.method)
            route.fulfill(status=503,content_type='application/json',body=json.dumps({'error':'QA: specs unavailable'}))
        page.route('**/api/quick-specs',fail_specs)
        try:
            page.reload()
            expect(q.get_by_test_id('quick-startup-specs-error')).to_be_visible(timeout=20000)
            expect(select).to_have_count(0)
            assert failures==['POST'],failures
            # Read-only verification of the committed manual values while
            # the retry screen is visible; never seed/replace an empty draft.
            observed=teaching_readonly_rpc(page,'quick.draft.recovery.get')
            assert observed['ok'] and observed['result']['entry']['sha256']==original['sha256']
            page.screenshot(path=str(output/f'quick-startup-specs-error-{width}.png'))
        finally:page.unroute('**/api/quick-specs',fail_specs)
        q.get_by_test_id('quick-startup-retry-specs').click()
        assert_calculator_entry(page);manual_and_revoked()
        # The actual saved row must also survive a failed startup draft GET.
        def fail_draft(route):
            if route.request.method=='GET':
                route.fulfill(status=503,content_type='application/json',body=json.dumps({'error':'QA: quick draft unavailable'}))
            else:route.continue_()
        page.route('**/api/quick-draft-recovery',fail_draft)
        try:
            page.reload()
            expect(q.get_by_test_id('quick-startup-recovery-error')).to_be_visible(timeout=20000)
            expect(select).to_have_count(0)
            page.screenshot(path=str(output/f'quick-startup-draft-error-{width}.png'))
        finally:page.unroute('**/api/quick-draft-recovery',fail_draft)
        q.get_by_test_id('quick-startup-retry-recovery').click()
        assert_calculator_entry(page);manual_and_revoked()
        # A failed verification of a saved formula result is stale, never
        # silently trusted, but its manual fields remain editable.
        def fail_replay(route):
            route.fulfill(status=503,content_type='application/json',body=json.dumps({'error':'QA: replay unavailable'}))
        page.route('**/api/quick-calculate',fail_replay)
        try:
            page.reload();assert_calculator_entry(page);manual_and_revoked()
            expect(q.get_by_test_id('simple-result')).to_have_count(0)
            expect(q.get_by_test_id('quick-stale-result')).to_be_visible()
        finally:page.unroute('**/api/quick-calculate',fail_replay)
        run('PLAN-AUTO',None);manual_and_revoked()
        page.screenshot(path=str(output/f'quick-startup-recovered-{width}.png'))
        (output/'quick-startup-recovery.json').write_text(json.dumps({
            'status':'success','viewport_width':width,'transient_specs_retry':True,
            'persistent_specs_visible_retry':True,'draft_read_visible_retry':True,
            'replay_failure_is_stale':True,'manual_values_preserved':True,
            'revoked_intents_absent':True,'archive_backup_equal':teaching_readonly_rpc(page,'backup.export')==before
        },ensure_ascii=False,indent=2),encoding='utf-8')
    assert teaching_readonly_rpc(page,'backup.export')==before
    (output/'planning-persistence.json').write_text(json.dumps({
        'status':'success','viewport_width':width,'scope':'conditional_explicit_recovery',
        'catalogue_fingerprints':intents['dose']['catalogue'],'initial_intents_sha256':initial_sha,'reopened_sha256':reopened_sha,
        'renderer_transport':renderer,'actual_restart':phase=='resume','archive_sha256':archive_sha,
        'layout':{'prepared':prepared_layout,'proposals':proposal_layout,'restored':restored_layout},
        'all_planning_consumers':True,
        'reloaded_without_active_links':True,'explicit_replay':True,'manual_priority':True,
        'stale_result_requires_new_calculation':True,'interval_retired_independently':True,
        'forget_persisted':True,'common_mode_revocation_no_revive':True,'archive_backup_equal':True,
        'production_approved':False,'physical_offline_amd_test':False
    },ensure_ascii=False,indent=2),encoding='utf-8')
    print(f'Planning persistence {width}: PASS; exact revisions, explicit recovery, sticky revocation',flush=True)


def verify_session_planning_handoff(page,q,output,width):
    """Reuse actual quick results; no initial fill, sealed life or stale source transfer."""
    import math
    select=q.get_by_label('Методика калькулятора',exact=True)
    def enter(key,v,shared=False):
        selector='[data-simple-input="' if shared else '[data-simple-local="'
        q.locator(selector+key+'"] input').fill(str(v))
    def run(mid,value):
        choose_calculator_method(select,mid)
        q.get_by_role('button',name='Рассчитать',exact=True).click()
        expect(q.get_by_test_id('simple-result')).to_have_attribute('data-status','arithmetic')
        expect(q.get_by_test_id('simple-result-value')).to_have_text(value)
    def feed(expected):
        expect(q.get_by_test_id('partial-card-feed')).to_have_attribute('data-state','ready')
        assert math.isclose(float(q.get_by_test_id('partial-value-feed').get_attribute('data-value')),expected,rel_tol=1e-12)
    choose_calculator_method(select,'T-SKF')
    enter('rpm',900,True);enter('temperature_c',70,True)
    enter('base_interval',600);enter('bf',2);enter('environment_factor',1)
    q.locator('[data-simple-local="allow_cold_extension"] select').select_option('no')
    run('T-SKF','600 ч')
    run('Q-SKF-SIDE','41,4 г')
    # Previous independent-planning test intentionally left a manual pair.
    choose_calculator_method(select,'PLAN-AUTO')
    expect(q.get_by_test_id('handoff-use-Q-SKF-SIDE')).to_be_visible()
    expect(q.get_by_test_id('handoff-use-T-SKF')).to_be_visible()
    q.get_by_test_id('handoff-use-Q-SKF-SIDE').click()
    q.get_by_test_id('handoff-use-T-SKF').click()
    feed(0.03)
    enter('dose','');enter('interval','')
    expect(q.get_by_test_id('plan-linked-dose')).to_contain_text('41,4')
    expect(q.get_by_test_id('plan-linked-interval')).to_contain_text('600')
    feed(41.4/600)
    q.get_by_test_id('planning-handoff').scroll_into_view_if_needed()
    page.screenshot(path=str(output/f'planning-handoff-{width}.png'))
    # Same links in other methods, but their manually entered fields remain.
    choose_calculator_method(select,'PLAN-FEED-DAILY')
    feed(0.03)
    enter('dose','');enter('interval','')
    expect(q.get_by_test_id('plan-linked-dose')).to_be_visible()
    expect(q.get_by_test_id('plan-linked-interval')).to_be_visible()
    feed(41.4/600)
    # Only interval source changes; dose stays connected. No silent revival.
    choose_calculator_method(select,'T-SKF');enter('base_interval',700)
    choose_calculator_method(select,'PLAN-AUTO')
    expect(q.get_by_test_id('plan-linked-dose')).to_be_visible()
    expect(q.get_by_test_id('plan-linked-interval')).to_have_count(0)
    expect(q.get_by_test_id('partial-card-feed')).to_have_attribute('data-state','unavailable')
    run('T-SKF','700 ч')
    choose_calculator_method(select,'PLAN-AUTO')
    expect(q.get_by_test_id('plan-linked-interval')).to_have_count(0)
    q.get_by_test_id('handoff-use-T-SKF').click()
    expect(q.get_by_test_id('plan-linked-interval')).to_contain_text('700')
    # Full quick arithmetic can be used, but not silently promoted to passport.
    enter('stroke',1.2)
    q.get_by_role('button',name='Рассчитать',exact=True).click()
    expect(q.get_by_test_id('simple-result')).to_have_attribute('data-status','arithmetic')
    expect(q.get_by_role('button',name='В полный расчёт и паспорт',exact=True)).to_have_count(0)
    expect(q.get_by_test_id('quick-draft-autosave')).to_have_attribute('data-state','saved',timeout=45000)
    saved=teaching_readonly_rpc(page,'quick.draft.recovery.get')
    assert saved['ok'],saved
    # Recovery GET returns {"entry": <stored entry or null>}, unlike PUT.
    # Require the actual persisted entry, not a successful HTTP response alone.
    entry=saved['result']['entry']
    assert isinstance(entry,dict) and entry['schema']=='tribolab-quick-draft/1',saved
    assert re.fullmatch(r'[0-9a-f]{64}',entry['sha256']),entry
    draft=entry['draft']
    assert draft['id']=='PLAN-AUTO',draft['id']
    snap=draft['savedResults']['PLAN-AUTO']
    assert snap['reason'].startswith('Перенос действовал в предыдущем сеансе'),snap
    assert math.isclose(snap['params']['dose'],41.4,rel_tol=1e-12) and snap['params']['interval']==700,snap
    assert snap['unit']=='g/h' and math.isclose(snap['value'],41.4/700,rel_tol=1e-12),snap
    links=json.loads(snap['context'])[-1]['sessionPlanning']
    assert {x['key']:x['mid'] for x in links}=={'dose':'Q-SKF-SIDE','interval':'T-SKF'},links
    assert all(x['revision'] for x in links),links
    assert draft['local']['PLAN-AUTO'].get('dose') is None and draft['local']['PLAN-AUTO'].get('interval') is None
    (output/'planning-handoff-recovery.json').write_text(json.dumps({'entry_sha256':entry['sha256'],'schema':entry['schema'],'snapshot':snap,'manual_dose':draft['local']['PLAN-AUTO'].get('dose'),'manual_interval':draft['local']['PLAN-AUTO'].get('interval')},ensure_ascii=False,indent=2),encoding='utf-8')
    choose_calculator_method(select,'T-SKF');enter('temperature_c',75,True)
    choose_calculator_method(select,'PLAN-AUTO')
    expect(q.get_by_test_id('plan-linked-dose')).to_have_count(0)
    expect(q.get_by_test_id('plan-linked-interval')).to_have_count(0)
    expect(q.get_by_test_id('partial-card-feed')).to_have_attribute('data-state','unavailable')
    expect(q.get_by_test_id('handoff-use-Q-SKF-SIDE')).to_have_count(0)
    expect(q.get_by_test_id('simple-compare-toggle')).to_have_count(0)
    choose_calculator_method(select,'T-SKF');enter('temperature_c',70,True)
    choose_calculator_method(select,'PLAN-AUTO')
    expect(q.get_by_test_id('partial-card-feed')).to_have_attribute('data-state','unavailable')
    # Reconnect explicitly, persist a new linked arithmetic snapshot, and start
    # a fresh UI session. Linked fields must not become manual values or revive.
    run('T-SKF','700 ч')
    run('Q-SKF-SIDE','41,4 г')
    choose_calculator_method(select,'PLAN-AUTO')
    q.get_by_test_id('handoff-use-Q-SKF-SIDE').click()
    q.get_by_test_id('handoff-use-T-SKF').click()
    feed(41.4/700)
    q.get_by_role('button',name='Рассчитать',exact=True).click()
    expect(q.get_by_test_id('simple-result')).to_have_attribute('data-status','arithmetic')
    expect(q.get_by_test_id('quick-draft-autosave')).to_have_attribute('data-state','saved',timeout=45000)
    page.reload();assert_calculator_entry(page)
    expect(select).to_have_value('PLAN-AUTO')
    expect(q.get_by_test_id('quick-stale-result')).to_contain_text('Перенос действовал в предыдущем сеансе')
    expect(q.get_by_test_id('plan-linked-dose')).to_have_count(0)
    expect(q.get_by_test_id('plan-linked-interval')).to_have_count(0)
    expect(q.locator('[data-simple-local="dose"] input')).to_have_value('')
    expect(q.locator('[data-simple-local="interval"] input')).to_have_value('')
    expect(q.get_by_test_id('partial-card-feed')).to_have_attribute('data-state','unavailable')
    expect(q.get_by_test_id('simple-compare-toggle')).to_have_count(0)
    page.screenshot(path=str(output/f'planning-handoff-restarted-{width}.png'))
    (output/'planning-handoff.json').write_text(json.dumps({'status':'success','viewport_width':width,'scope':'conditional_session_only','manual_preserved':True,'cross_method':True,'source_edit_invalidates':True,'no_revive':True,'mode_invalidates':True,'passport_not_promoted':True,'saved_draft_marks_stale':True,'reloaded_without_links':True},ensure_ascii=False,indent=2),encoding='utf-8')
    print(f'Planning handoff {width}: PASS; exact SKF source binding',flush=True)


def verify_nke_hint(page,q,output,width):
    """The actual selected catalogue bearing suggests the existing table row."""
    select=q.get_by_label('Методика калькулятора',exact=True)
    choose_calculator_method(select,'T-NKE-LIFE')
    hint=q.get_by_test_id('nke-hint')
    expect(hint).to_have_attribute('data-state','matched')
    expect(q.get_by_test_id('nke-hint-designation')).to_contain_text('22220 EK')
    series=q.locator('[data-simple-local="series"] select')
    expect(series).to_have_value('')
    series.select_option('spherical:223')
    expect(q.get_by_test_id('nke-hint-conflict')).to_be_visible()
    expect(series).to_have_value('spherical:223')
    q.get_by_test_id('nke-hint-apply').click()
    expect(series).to_have_value('spherical:222')
    expect(q.get_by_test_id('simple-nke-coefficients')).to_contain_text('a = 20; b = 7')
    q.locator('[data-simple-input="rpm"] input').fill('500')
    q.locator('[data-simple-input="temperature_c"] input').fill('70')
    q.get_by_role('button',name='Рассчитать',exact=True).click()
    expect(q.get_by_test_id('simple-result')).to_have_attribute('data-status','arithmetic')
    expect(q.get_by_test_id('simple-result-value')).to_have_text(re.compile(r'^3[\s\u00a0\u202f]?300 ч$'))
    hint.scroll_into_view_if_needed()
    page.screenshot(path=str(output/f'nke-hint-{width}.png'))
    choose_calculator_method(select,'T-NKE-INITIAL')
    expect(hint).to_have_attribute('data-state','matched')
    expect(series).to_have_value('')
    q.get_by_test_id('nke-hint-apply').click()
    expect(series).to_have_value('spherical:222')
    q.locator('[data-simple-local="initial_fraction"] input').fill('0.5')
    q.locator('[data-simple-local="environment_factor"] input').fill('1')
    q.get_by_role('button',name='Рассчитать',exact=True).click()
    expect(q.get_by_test_id('simple-result')).to_have_attribute('data-status','arithmetic')
    expect(q.get_by_test_id('simple-result-value')).to_have_text(re.compile(r'^1[\s\u00a0\u202f]?650 ч$'))
    calculator_pane(page,'node')
    q.get_by_test_id('quick-manual').get_by_label('Обозначение для 3D',exact=True).fill('222200')
    calculator_pane(page,'calc')
    expect(hint).to_have_attribute('data-state','unrecognized')
    expect(series).to_have_value('')
    expect(q.get_by_test_id('nke-hint-apply')).to_have_count(0)
    expect(q.get_by_test_id('simple-compare-toggle')).to_have_count(0)
    (output/'nke-hint.json').write_text(json.dumps({'status':'success','viewport_width':width,'bearing':'22220 EK','row':'spherical:222','life_h':3300,'initial_h':1650,'manual_conflict_preserved':True,'unknown_designation_rejected':True,'prior_result_invalidated':True},ensure_ascii=False,indent=2),encoding='utf-8')
    print(f'NKE designation hint {width}: PASS; 3300/1650 h conditional',flush=True)


def verify_practical_lab(page,lab,output,width):
    """Known catalogue density at reference temperature; independent plant inputs only."""
    import math
    before=teaching_readonly_rpc(page,'quick.draft.recovery.get')
    assert before['ok'],before
    tab=lab.get_by_test_id('gl-mode-practical')
    lab.get_by_test_id('gl-mode-practical').click()
    expect(tab).to_have_attribute('aria-pressed','true')
    p=lab.get_by_test_id('gl-practical-tools')
    expect(p).to_be_visible()
    def enter(k,v):p.get_by_test_id('gl-practical-input-'+k).fill(str(v))
    def number(k,v):
        el=p.get_by_test_id(k)
        assert math.isclose(float(el.get_attribute('data-value')),v,rel_tol=1e-12,abs_tol=1e-12),(k,el.get_attribute('data-value'),v)
    def missing(k):expect(p.get_by_test_id(k)).to_have_attribute('data-value','')
    expect(p.get_by_test_id('gl-practical-rho-temperature-A')).to_have_text('15 °C')
    expect(p.get_by_test_id('gl-practical-rho-A')).to_contain_text(re.compile(r'1[\s\u00a0\u202f]?000'))
    missing('gl-practical-volume-A');missing('gl-practical-wall')
    enter('mass',12);number('gl-practical-volume-A',12)
    enter('volume',20);number('gl-practical-mass-A',20)
    enter('diameter',4);enter('length',2)
    number('gl-practical-line-volume',8*math.pi);number('gl-practical-line-mass-A',8*math.pi)
    missing('gl-practical-wall')
    enter('dp',2);number('gl-practical-wall',100)
    enter('dp','2 bar');missing('gl-practical-wall');number('gl-practical-line-volume',8*math.pi)
    enter('dp',2)
    enter('ambient',20);missing('gl-practical-temperature-difference')
    open_lab_context(lab)
    lab.get_by_label('Рабочая температура узла, °C',exact=True).fill('60')
    lab.get_by_test_id('gl-apply-mode').click()
    number('gl-practical-temperature-difference',40)
    expect(p.get_by_test_id('gl-practical-rho-temperature-A')).to_have_text('15 °C')
    number('gl-practical-volume-A',12)
    p.get_by_test_id('gl-practical-volume-A').scroll_into_view_if_needed()
    page.screenshot(path=str(output/f'practical-lab-{width}.png'))
    lab.get_by_label('Поиск смазки B',exact=True).fill('Shell Gadus S2 V100 2')
    lab.get_by_role('button',name=re.compile(r'^Shell Gadus S2 V100 2 · Встроенная карточка')).click()
    tab.click()
    expect(p.get_by_test_id('gl-practical-rho-temperature-B')).to_have_text('15 °C')
    number('gl-practical-volume-B',12/.9);number('gl-practical-mass-B',18)
    open_lab_context(lab)
    lab.get_by_label('Поиск смазки B',exact=True).fill('SKF LGWA 2 — web 2026-12-03')
    lab.get_by_role('button',name=re.compile(r'^SKF LGWA 2 — web 2026-12-03 · Встроенная карточка')).click()
    tab.click()
    missing('gl-practical-volume-B');missing('gl-practical-mass-B')
    number('gl-practical-volume-A',12);number('gl-practical-line-volume',8*math.pi)
    after=teaching_readonly_rpc(page,'quick.draft.recovery.get')
    assert after==before,(before,after)
    (output/'practical-lab.json').write_text(json.dumps({'status':'success','viewport_width':width,'rho_reference_C':15,'mass_to_volume_A_cm3':12,'mass_to_volume_B_cm3':12/.9,'tube_cm3':8*math.pi,'wall_Pa':100,'temperature_difference_C':40,'missing_density_blocked':True,'quick_recovery_equal':True},ensure_ascii=False,indent=2),encoding='utf-8')
    print(f'Practical laboratory {width}: PASS; exact reference density, independent results',flush=True)


def verify_published_profiles(page,lab,output,width):
    """Published fits are offline samples, never the material in the working archive."""
    import math
    before=teaching_readonly_rpc(page,'backup.export')
    draft=teaching_readonly_rpc(page,'quick.draft.recovery.get')
    assert before['ok'] and draft['ok']
    open_lab_context(lab)
    host=lab.get_by_test_id('gl-host-context').inner_text()
    material=lab.get_by_test_id('gl-selected-B').inner_text()
    requested=[]
    def record(req):requested.append(req.url)
    page.on('request',record)
    page.context.set_offline(True)
    try:
        lab.get_by_test_id('gl-mode-published').click()
        p=lab.get_by_test_id('gl-published-library')
        expect(p).to_be_visible()
        expect(p.get_by_test_id('published-temperature')).to_have_text('25 °C')
        expect(p.get_by_test_id('published-context')).to_contain_text('60 °C')
        expect(p.get_by_test_id('published-scope')).to_contain_text('не характеристики выбранных смазок A/B')
        expect(p.get_by_test_id('published-source')).to_contain_text('10.3390/fluids4010006')
        expect(p.get_by_test_id('published-selected-count')).to_contain_text('2 из 2')
        expect(p.get_by_test_id('published-pick-ca-complex')).to_be_disabled()
        def numeric(id,expected):
            el=p.get_by_test_id(id)
            expect(el).to_be_visible()
            assert math.isclose(float(el.get_attribute('data-value')),expected,rel_tol=1e-12),(id,expected)
        numeric('published-stress-lithium',448+301*20**.35)
        numeric('published-viscosity-polyurea',(859+47*20**.2)/20)
        p.get_by_test_id('published-pick-polyurea').click()
        expect(p.get_by_test_id('published-result-polyurea')).to_have_count(0)
        p.get_by_test_id('published-pick-li-complex').click()
        p.get_by_test_id('published-gamma-50').click()
        numeric('published-stress-lithium',448+301*50**.35)
        numeric('published-viscosity-li-complex',(626+105*50**.72)/50)
        expect(p.get_by_test_id('published-gamma')).to_contain_text('50')
        expect(p.locator('svg[role="img"]')).to_have_count(2)
        p.get_by_test_id('published-result-lithium').scroll_into_view_if_needed()
        page.screenshot(path=str(output/f'published-profiles-{width}.png'))
        p.locator('.gl-published-plots').scroll_into_view_if_needed()
        page.screenshot(path=str(output/f'published-curves-{width}.png'))
        p.get_by_test_id('published-pick-lithium').click()
        p.get_by_test_id('published-pick-li-complex').click()
        expect(p.locator('svg[role="img"]')).to_have_count(0)
        expect(p.get_by_test_id('published-selected-count')).to_contain_text('0 из 2')
        p.get_by_test_id('published-pick-ca-complex').click()
        numeric('published-stress-ca-complex',543+40*50**.15)
        lab.get_by_test_id('gl-mode-practical').click()
        expect(lab.get_by_test_id('gl-practical-tools')).to_be_visible()
        expect(lab.get_by_test_id('gl-practical-input-mass')).to_have_value('12')
        open_lab_context(lab)
        assert lab.get_by_test_id('gl-host-context').inner_text()==host
        assert lab.get_by_test_id('gl-selected-B').inner_text()==material
    finally:
        page.context.set_offline(False)
        page.remove_listener('request',record)
    assert not requested,requested
    assert teaching_readonly_rpc(page,'backup.export')==before
    assert teaching_readonly_rpc(page,'quick.draft.recovery.get')==draft
    (output/'published-profiles.json').write_text(json.dumps({'status':'success','viewport_width':width,'doi':'10.3390/fluids4010006','temperature_C':25,'working_temperature_C':60,'offline':True,'requests':requested,'selection_and_curve':True,'backup_equal':True,'quick_recovery_equal':True,'work_material_equal':True},ensure_ascii=False,indent=2),encoding='utf-8')
    print(f'Published rheology profiles {width}: PASS; 25 C, offline, working DB unchanged',flush=True)


def verify_temperature_observations(page,lab,output,width):
    """Discrete reported ranges, isolated diagnostics and no write/network side effects."""
    import math
    before=teaching_readonly_rpc(page,'backup.export')
    draft=teaching_readonly_rpc(page,'quick.draft.recovery.get')
    assert before['ok'] and draft['ok']
    open_lab_context(lab)
    host=lab.get_by_test_id('gl-host-context').inner_text()
    material=lab.get_by_test_id('gl-selected-B').inner_text()
    requested=[]
    def record(req):requested.append(req.url)
    page.on('request',record);page.context.set_offline(True)
    try:
        lab.get_by_test_id('gl-mode-temperature-data').click()
        p=lab.get_by_test_id('gl-temperature-library')
        expect(p).to_be_visible()
        expect(p.get_by_test_id('temperature-work-mode')).to_have_text('60 °C')
        expect(p.get_by_test_id('temperature-selected')).to_have_text('20 °C')
        expect(p.get_by_test_id('temperature-audit')).to_have_attribute('data-status','review-only')
        expect(p.get_by_test_id('temperature-scope')).to_contain_text('Перенос в L2')
        def check(name,v):
            el=p.get_by_test_id(name);expect(el).to_be_visible()
            assert math.isclose(float(el.get_attribute('data-value')),v,rel_tol=1e-12),(name,v)
        check('temperature-lower',11.5);check('temperature-upper',14419.5)
        p.get_by_test_id('temperature-pick-2').click()
        p.get_by_test_id('temperature-pick-T-20').click()
        check('temperature-lower',13.3);check('temperature-upper',34044.1)
        fit=(563.76+943.30*100**.68)/100
        check('temperature-fit',fit);check('temperature-ratio',fit/13.3)
        expect(p.get_by_role('row')).to_have_count(5)
        expect(p.get_by_role('img')).to_have_count(1)
        p.get_by_test_id('temperature-audit').scroll_into_view_if_needed()
        page.screenshot(path=str(output/f'temperature-audit-{width}.png'))
        p.get_by_test_id('temperature-pick-3').click()
        p.get_by_test_id('temperature-pick-T100').click()
        check('temperature-lower',.73);check('temperature-upper',2862.2)
        p.get_by_role('img').scroll_into_view_if_needed()
        page.screenshot(path=str(output/f'temperature-observations-{width}.png'))
        lab.get_by_test_id('gl-mode-published').click()
        expect(lab.get_by_test_id('published-stress-ca-complex')).to_be_visible()
        lab.get_by_test_id('gl-mode-practical').click()
        expect(lab.get_by_test_id('gl-practical-input-mass')).to_have_value('12')
        open_lab_context(lab)
        assert lab.get_by_test_id('gl-host-context').inner_text()==host
        assert lab.get_by_test_id('gl-selected-B').inner_text()==material
    finally:
        page.context.set_offline(False);page.remove_listener('request',record)
    assert not requested,requested
    assert teaching_readonly_rpc(page,'backup.export')==before
    assert teaching_readonly_rpc(page,'quick.draft.recovery.get')==draft
    (output/'temperature-observations.json').write_text(json.dumps({'status':'success','viewport_width':width,'doi':'10.3390/lubricants11070299','sample2_cold_fit_Pa_s':fit,'sample2_cold_reported_lower_Pa_s':13.3,'fit_quarantined':True,'offline':True,'requests':requested,'backup_equal':True,'quick_recovery_equal':True,'working_material_equal':True},ensure_ascii=False,indent=2),encoding='utf-8')
    print(f'Temperature observations {width}: PASS; 12 source rows, diagnostic only, offline',flush=True)


def verify_thermal_profiles(page,lab,output,width):
    """Same-mass and same-volume scenarios, never an actual bearing temperature."""
    import math
    before=teaching_readonly_rpc(page,'backup.export')
    draft=teaching_readonly_rpc(page,'quick.draft.recovery.get')
    assert before['ok'] and draft['ok']
    open_lab_context(lab)
    host=lab.get_by_test_id('gl-host-context').inner_text()
    material=lab.get_by_test_id('gl-selected-B').inner_text()
    requested=[]
    def record(req):requested.append(req.url)
    page.on('request',record);page.context.set_offline(True)
    try:
        lab.get_by_test_id('gl-mode-thermal-data').click()
        p=lab.get_by_test_id('gl-thermal-library')
        expect(p).to_be_visible()
        expect(p.get_by_test_id('thermal-reference-temperature')).to_have_text('20 °C')
        expect(p.get_by_test_id('thermal-work-mode')).to_have_text('60 °C')
        expect(p.get_by_test_id('thermal-scope')).to_contain_text('не для всего подшипникового узла')
        expect(p.get_by_test_id('thermal-source')).to_contain_text('10.1007/s40544-023-0818-7')
        expect(p.get_by_test_id('thermal-count')).to_contain_text('2 из 2')
        expect(p.get_by_test_id('thermal-pick-B1')).to_be_disabled()
        def numeric(name,value):
            el=p.get_by_test_id(name);expect(el).to_be_visible()
            assert math.isclose(float(el.get_attribute('data-value')),value,rel_tol=1e-12,abs_tol=1e-12),(name,value)
        def absent(name):expect(p.get_by_test_id(name)).to_have_attribute('data-value','')
        numeric('thermal-rho-C4',863.9);numeric('thermal-cp-C4',1847)
        numeric('thermal-capacity-C4',184.7);numeric('thermal-capacity-C7',199.7)
        p.get_by_test_id('thermal-mode-volume').click()
        expect(p.get_by_test_id('thermal-amount')).to_have_value('')
        absent('thermal-capacity-C4');numeric('thermal-cp-C4',1847)
        p.get_by_test_id('thermal-amount').fill('100')
        numeric('thermal-mass-C4',86.39);numeric('thermal-capacity-C4',100*.8639*1.847)
        numeric('thermal-capacity-C7',100*.8498*1.997)
        p.get_by_test_id('thermal-pick-C7').click()
        expect(p.get_by_test_id('thermal-result-C7')).to_have_count(0)
        p.get_by_test_id('thermal-pick-B1').click()
        numeric('thermal-capacity-B1',100*1.2109*2.245)
        p.get_by_test_id('thermal-result-C4').scroll_into_view_if_needed()
        page.screenshot(path=str(output/f'thermal-profiles-{width}.png'))
        p.get_by_test_id('thermal-comparison').scroll_into_view_if_needed()
        page.screenshot(path=str(output/f'thermal-comparison-{width}.png'))
        p.get_by_test_id('thermal-amount').fill('100 ml')
        absent('thermal-capacity-C4');absent('thermal-capacity-B1')
        expect(p.get_by_test_id('thermal-amount')).to_have_attribute('aria-invalid','true')
        expect(p.get_by_test_id('thermal-comparison')).to_have_count(0)
        p.get_by_test_id('thermal-mode-mass').click()
        expect(p.get_by_test_id('thermal-amount')).to_have_value('100')
        numeric('thermal-capacity-C4',184.7);numeric('thermal-capacity-B1',224.5)
        p.get_by_test_id('thermal-amount').fill('0')
        numeric('thermal-capacity-C4',0)
        p.get_by_test_id('thermal-pick-C4').click();p.get_by_test_id('thermal-pick-B1').click()
        expect(p.get_by_test_id('thermal-count')).to_contain_text('0 из 2')
        expect(p.get_by_test_id('thermal-result-C4')).to_have_count(0)
        lab.get_by_test_id('gl-mode-temperature-data').click()
        expect(lab.get_by_test_id('temperature-selected')).to_have_text('100 °C')
        expect(lab.get_by_test_id('temperature-lower')).to_have_attribute('data-value','0.73')
        lab.get_by_test_id('gl-mode-practical').click()
        expect(lab.get_by_test_id('gl-practical-input-mass')).to_have_value('12')
        open_lab_context(lab)
        assert lab.get_by_test_id('gl-host-context').inner_text()==host
        assert lab.get_by_test_id('gl-selected-B').inner_text()==material
    finally:
        page.context.set_offline(False);page.remove_listener('request',record)
    assert not requested,requested
    assert teaching_readonly_rpc(page,'backup.export')==before
    assert teaching_readonly_rpc(page,'quick.draft.recovery.get')==draft
    (output/'thermal-profiles.json').write_text(json.dumps({'status':'success','viewport_width':width,'doi':'10.1007/s40544-023-0818-7','reference_C':20,'working_C':60,'C4_100g_J_K':184.7,'C4_100cm3_J_K':100*.8639*1.847,'B1_100cm3_J_K':100*1.2109*2.245,'offline':True,'requests':requested,'backup_equal':True,'quick_recovery_equal':True,'working_material_equal':True},ensure_ascii=False,indent=2),encoding='utf-8')
    print(f'Thermal profiles {width}: PASS; 10 reference samples, isolated portion capacity, offline',flush=True)


def verify_rest_recovery(page,lab,output,width):
    """Use only the stop time; the scenario is isolated from the working material and DB."""
    import math
    before=teaching_readonly_rpc(page,'backup.export')
    draft=teaching_readonly_rpc(page,'quick.draft.recovery.get')
    assert before['ok'] and draft['ok']
    open_lab_context(lab)
    host=lab.get_by_test_id('gl-host-context').inner_text()
    material=lab.get_by_test_id('gl-selected-B').inner_text()
    requested=[]
    def record(req):requested.append(req.url)
    page.on('request',record);page.context.set_offline(True)
    try:
        lab.get_by_test_id('gl-mode-rest-recovery').click()
        p=lab.get_by_test_id('gl-rest-recovery')
        expect(p).to_be_visible()
        expect(p.get_by_test_id('rest-work-mode')).to_have_text('60 °C')
        expect(p.get_by_test_id('rest-scope')).to_contain_text('не разрешение на пуск')
        def check(name,v):
            el=p.get_by_test_id(name);expect(el).to_be_visible()
            assert math.isclose(float(el.get_attribute('data-value')),v,rel_tol=1e-12,abs_tol=1e-12),(name,v)
        for half in (5,60,480):check('rest-result-half-'+str(half),1-2**(-60/half))
        expect(p.get_by_test_id('rest-curve')).to_be_visible()
        check('rest-observed-60',24.05);check('rest-observed-1440',34.92)
        p.get_by_test_id('rest-pick-480').click()
        check('rest-result-half-480',.5)
        check('rest-result-half-60',1-2**(-8))
        check('rest-observed-60',24.05)
        p.get_by_test_id('rest-curve').scroll_into_view_if_needed()
        page.screenshot(path=str(output/f'rest-recovery-curves-{width}.png'))
        p.get_by_text('Проверка пригодности одноэкспоненциальной модели',exact=True).click()
        expect(p.get_by_test_id('rest-audit')).to_have_attribute('data-status','review-only')
        expect(p.get_by_test_id('rest-audit')).to_contain_text('10,87')
        p.get_by_test_id('rest-audit').scroll_into_view_if_needed()
        page.screenshot(path=str(output/f'rest-recovery-source-{width}.png'))
        p.get_by_test_id('rest-duration').fill('')
        for half in (5,60,480):expect(p.get_by_test_id('rest-result-half-'+str(half))).to_have_attribute('data-value','')
        expect(p.get_by_test_id('rest-curve')).to_have_count(0)
        p.get_by_test_id('rest-duration').fill('60 min')
        expect(p.get_by_test_id('rest-duration')).to_have_attribute('aria-invalid','true')
        expect(p.get_by_test_id('rest-result-half-60')).to_have_attribute('data-value','')
        p.get_by_test_id('rest-pick-0').click()
        for half in (5,60,480):check('rest-result-half-'+str(half),0)
        expect(p.get_by_test_id('rest-curve')).to_have_count(0)
        p.get_by_test_id('rest-duration').fill('2,5')
        check('rest-result-half-5',1-2**(-.5))
        p.get_by_test_id('rest-pick-1440').click()
        check('rest-result-half-480',.875)
        lab.get_by_test_id('gl-mode-thermal-data').click()
        expect(lab.get_by_test_id('thermal-count')).to_contain_text('0 из 2')
        expect(lab.get_by_test_id('thermal-amount')).to_have_value('0')
        lab.get_by_test_id('gl-mode-practical').click()
        expect(lab.get_by_test_id('gl-practical-input-mass')).to_have_value('12')
        open_lab_context(lab)
        assert lab.get_by_test_id('gl-host-context').inner_text()==host
        assert lab.get_by_test_id('gl-selected-B').inner_text()==material
    finally:
        page.context.set_offline(False);page.remove_listener('request',record)
    assert not requested,requested
    assert teaching_readonly_rpc(page,'backup.export')==before
    assert teaching_readonly_rpc(page,'quick.draft.recovery.get')==draft
    (output/'rest-recovery.json').write_text(json.dumps({'status':'success','viewport_width':width,'scope':'assumed_zero_shear_sensitivity','half_time_min':[5,60,480],'slow_after_24h':.875,'source_doi':'10.1007/s11249-014-0390-4','observed_percent':[24.05,34.92],'source_diagnostic_only':True,'offline':True,'requests':requested,'backup_equal':True,'quick_recovery_equal':True,'working_material_equal':True},ensure_ascii=False,indent=2),encoding='utf-8')
    print(f'Rest recovery {width}: PASS; zero-shear sensitivity, distinct 3ITT observations, offline',flush=True)




def verify_readiness_layout(panel,width):
    """Measure actual CSS boxes, not just visibility or absence of a JS error."""
    data=panel.evaluate("""el => ({
        width:innerWidth, client:el.clientWidth, scroll:el.scrollWidth,
        rows:[...el.querySelectorAll('.gl-readiness-rows dl>div')].map(row=>{
            const r=row.getBoundingClientRect(),t=row.querySelector('dt').getBoundingClientRect(),
                v=row.querySelector('.gl-ready-value').getBoundingClientRect(),
                d=row.querySelector('.gl-ready-detail').getBoundingClientRect();
            return {id:row.dataset.testid,rowWidth:r.width,detailWidth:d.width,
                rowLeft:r.left,rowRight:r.right,detailLeft:d.left,detailRight:d.right,
                titleLeft:t.left,titleBottom:t.bottom,valueLeft:v.left,valueTop:v.top,
                valueBottom:v.bottom,detailTop:d.top};
        })
    })""")
    assert data['width']==width,data
    assert data['scroll']<=data['client']+1,data
    assert len(data['rows'])>=30,data
    for r in data['rows']:
        assert r['detailWidth']>=r['rowWidth']-18,r
        assert r['detailLeft']>=r['rowLeft']-1 and r['detailRight']<=r['rowRight']+1,r
        assert r['rowLeft']>=-1 and r['rowRight']<=width+1,r
        assert r['detailTop']>=max(r['titleBottom'],r['valueBottom'])-1,r
        if width<=600:
            assert abs(r['titleLeft']-r['valueLeft'])<=1 and abs(r['titleLeft']-r['detailLeft'])<=1,r
            assert r['valueTop']>=r['titleBottom']-1,r
    return {'width':width,'rows':len(data['rows']),'full_width_details':True,
            'stacked':width<=600,'no_panel_overflow':True}



def verify_conduction_installed_or_source(page,lab,output):
    """Own-property stationary layer, no automatic A/B or archive promotion."""
    before=teaching_readonly_rpc(page,'backup.export')
    draft=teaching_readonly_rpc(page,'quick.draft.recovery.get')
    assert before['ok'] and draft['ok']
    open_lab_context(lab)
    host=lab.get_by_test_id('gl-host-context').inner_text()
    material=lab.get_by_test_id('gl-selected-B').inner_text()
    manual=lab.get_by_test_id('gl-l1-manual-count').text_content()
    saved=page.viewport_size or page.evaluate('({width:innerWidth,height:innerHeight})')
    renderer='installed_stdio' if page.evaluate("'__TAURI_INTERNALS__' in window") else 'source_http'
    requested=[];layouts=[]
    def record(req):requested.append(req.url)
    page.on('request',record);page.context.set_offline(True)
    try:
        for w,h in [(1366,768),(390,844)]:
            page.set_viewport_size({'width':w,'height':h})
            lab.get_by_test_id('gl-mode-readiness').click()
            lab.get_by_test_id('gl-conduction-open').click()
            panel=lab.get_by_test_id('gl-conduction')
            expect(panel).to_be_visible()
            expect(panel).to_have_attribute('data-scope','ideal_stationary_layer_reference_arithmetic')
            def put(key,value):
                panel.get_by_test_id('conduction-input-'+key).fill(str(value))
            def metric(key,value):
                row=panel.get_by_test_id('conduction-row-'+key)
                number=row.get_by_test_id('conduction-value-'+key)
                if value is None:
                    expect(row).to_have_attribute('data-state','unavailable')
                    expect(number).to_have_text('—')
                    expect(number).to_have_attribute('data-value','')
                else:
                    expect(row).to_have_attribute('data-state','ready')
                    n=float(number.get_attribute('data-value'))
                    assert math.isclose(n,value,rel_tol=1e-12,abs_tol=1e-12),(key,n,value)
            def direction(value):
                expect(panel.get_by_test_id('conduction-sketch')).to_have_attribute('data-direction',value)
            def range_status(value):
                expect(panel.get_by_test_id('conduction-range')).to_have_attribute('data-state',value)
            def shot(anchor,name):
                el=panel.get_by_test_id(anchor)
                el.scroll_into_view_if_needed()
                box=el.bounding_box()
                assert box and box['x']>=-1 and box['x']+box['width']<=w+1,(anchor,box,w)
                page.screenshot(path=str(output/f'conduction-{name}-{w}.png'))
            panel.get_by_test_id('conduction-clear').click()
            expect(panel.get_by_test_id('conduction-input-k')).to_be_disabled()
            expect(panel.get_by_test_id('conduction-demo-notice')).to_have_count(0)
            for key in ('volume','delta','capacity-volume','diffusivity','resistance-area','resistance','conductance','flux','power'):metric(key,None)
            # Geometry is independent of every property and source.
            put('L',2);put('A',10);put('T1',50);put('T2',30)
            metric('volume',2);metric('delta',20);metric('power',None);direction('unknown')
            panel.get_by_test_id('conduction-demo').click()
            expect(panel.get_by_test_id('conduction-demo-notice')).to_be_visible()
            range_status('ready');direction('forward')
            for key,value in [('capacity-volume',1800000),('diffusivity',1/9),('resistance-area',.01),('resistance',10),('conductance',.1),('flux',2000),('power',2)]:metric(key,value)
            shot('conduction-sketch','forward')
            shot('conduction-row-diffusivity','properties')
            put('cp','')
            metric('diffusivity',None);metric('capacity-volume',None);metric('power',2)
            put('cp',2000);put('k','')
            metric('capacity-volume',1800000);metric('resistance',None);metric('power',None)
            put('k','0,2');put('A','')
            metric('volume',None);metric('resistance',None);metric('flux',2000);metric('power',None)
            put('A',10);put('Tmin','')
            range_status('missing');metric('resistance',10);metric('power',None);direction('unknown')
            put('Tmin',60);put('Tmax',20)
            range_status('invalid');metric('power',None);metric('diffusivity',1/9)
            put('Tmin',20);put('Tmax',60);put('T1',61)
            range_status('outside');metric('delta',31);metric('power',None);metric('resistance',10)
            shot('conduction-range','outside')
            put('T1',40);put('T2',40)
            range_status('ready');metric('delta',0);metric('flux',0);metric('power',0);direction('zero')
            put('T1',30);put('T2',50)
            metric('power',-2);direction('reverse')
            shot('conduction-sketch','reverse')
            panel.get_by_test_id('conduction-material').fill('QA another sample')
            for key in ('Tref','k','rho','cp','Tmin','Tmax'):
                expect(panel.get_by_test_id('conduction-input-'+key)).to_have_value('')
            metric('volume',2);metric('delta',-20);metric('power',None)
            panel.get_by_test_id('conduction-demo').click()
            panel.get_by_test_id('conduction-source').fill('QA different source')
            for key in ('Tref','k','rho','cp','Tmin','Tmax'):
                expect(panel.get_by_test_id('conduction-input-'+key)).to_have_value('')
            metric('volume',2);metric('delta',20);metric('power',None)
            panel.get_by_test_id('conduction-demo').click()
            layout=panel.evaluate("""el=>{
                const box=el.getBoundingClientRect();
                return {width:innerWidth,left:box.left,right:box.right,client:el.clientWidth,scroll:el.scrollWidth,
                    rows:[...el.querySelectorAll('[data-testid^="conduction-row-"]')].map(r=>{const b=r.getBoundingClientRect();return {left:b.left,right:b.right,client:r.clientWidth,scroll:r.scrollWidth}})};
            }""")
            assert layout['width']==w and layout['left']>=-1 and layout['right']<=w+1 and layout['scroll']<=layout['client']+1,layout
            assert len(layout['rows'])==9 and all(r['left']>=-1 and r['right']<=w+1 and r['scroll']<=r['client']+1 for r in layout['rows']),layout
            layouts.append({'viewport':[w,h],'rows':9,'no_overflow':True})
            panel.get_by_test_id('conduction-clear').click()
            metric('power',None);metric('volume',None);direction('unknown')
        lab.get_by_test_id('gl-mode-L1').click()
        open_lab_context(lab)
        assert lab.get_by_test_id('gl-host-context').inner_text()==host
        assert lab.get_by_test_id('gl-selected-B').inner_text()==material
        assert lab.get_by_test_id('gl-l1-manual-count').text_content()==manual
    finally:
        page.context.set_offline(False);page.remove_listener('request',record)
        page.set_viewport_size(saved)
    assert not requested,requested
    assert teaching_readonly_rpc(page,'backup.export')==before
    assert teaching_readonly_rpc(page,'quick.draft.recovery.get')==draft
    (output/'conduction-installed-or-source.json').write_text(json.dumps({
        'status':'success','renderer_transport':renderer,'layouts':layouts,'synthetic_demo':True,
        'volume_cm3':2,'diffusivity_mm2_s':1/9,'resistance_K_W':10,'flux_W_m2':2000,'power_W':2,
        'zero_W':0,'reverse_W':-2,'missing_inputs_independent':True,'temperature_range_guard':True,
        'identity_change_clears_properties':True,'source_change_clears_properties':True,
        'offline':True,'requests':requested,'backup_equal':True,'quick_recovery_equal':True,
        'working_material_equal':True,'manual_report_count_equal':True,
        'engine_eligible':False,'production_approved':False,'report_compatible':False,
        'physical_offline_amd_test':False
    },ensure_ascii=False,indent=2),encoding='utf-8')
    print('Conduction installed-or-source 1366/390: PASS; independent properties, signed flow, no archive or A/B transfer',flush=True)


def verify_temperature_curves_installed_or_source(page,lab,output):
    """Own-temperature points; source and installed, offline and isolated."""
    before=teaching_readonly_rpc(page,'backup.export')
    draft=teaching_readonly_rpc(page,'quick.draft.recovery.get')
    assert before['ok'] and draft['ok']
    open_lab_context(lab)
    host=lab.get_by_test_id('gl-host-context').inner_text()
    material=lab.get_by_test_id('gl-selected-B').inner_text()
    manual=lab.get_by_test_id('gl-l1-manual-count').text_content()
    saved=page.viewport_size or page.evaluate('({width:innerWidth,height:innerHeight})')
    renderer='installed_stdio' if page.evaluate("'__TAURI_INTERNALS__' in window") else 'source_http'
    requested=[];layouts=[]
    def record(req):requested.append(req.url)
    page.on('request',record);page.context.set_offline(True)
    try:
        for w,h in [(1366,768),(390,844)]:
            page.set_viewport_size({'width':w,'height':h})
            lab.get_by_test_id('gl-mode-readiness').click()
            lab.get_by_test_id('gl-conduction-open').click()
            lab.get_by_test_id('conduction-mode-constant').click()
            constant=lab.get_by_test_id('gl-conduction')
            constant.get_by_test_id('conduction-clear').click()
            constant.get_by_test_id('conduction-input-L').fill('7')
            lab.get_by_test_id('conduction-mode-curves').click()
            panel=lab.get_by_test_id('gl-temperature-curves')
            expect(panel).to_be_visible()
            expect(panel).to_have_attribute('data-scope','declared_temperature_curve_arithmetic')
            def put(key,value):panel.get_by_test_id('curve-input-'+key).fill(str(value))
            def point(i,key,value):panel.get_by_test_id(f'curve-point-{i}-{key}').fill(str(value))
            def query(key,value,kind):
                expect(panel.get_by_test_id('curve-query-'+key)).to_have_attribute('data-state',kind)
                el=panel.get_by_test_id('curve-query-value-'+key)
                if value is None:expect(el).to_have_attribute('data-value','')
                else:assert math.isclose(float(el.get_attribute('data-value')),value,rel_tol=1e-12,abs_tol=1e-12)
            def metric(key,value):
                expect(panel.get_by_test_id('curve-metric-'+key)).to_have_attribute('data-state','unavailable' if value is None else 'ready')
                el=panel.get_by_test_id('curve-value-'+key)
                if value is None:expect(el).to_have_attribute('data-value','')
                else:assert math.isclose(float(el.get_attribute('data-value')),value,rel_tol=1e-12,abs_tol=1e-12)
            def shot(key,name):
                el=panel.get_by_test_id(key)
                el.scroll_into_view_if_needed()
                b=el.bounding_box()
                assert b and b['x']>=-1 and b['x']+b['width']<=w+1,(key,b)
                page.screenshot(path=str(output/f'curves-{name}-{w}.png'))
            panel.get_by_test_id('curve-clear').click()
            expect(panel.get_by_test_id('curve-point-0-k')).to_be_disabled()
            expect(panel.get_by_test_id('curve-demo-notice')).to_have_count(0)
            for key in ('k','cp','rho'):query(key,None,'unidentified')
            for key in ('power','energy','diffusivity'):metric(key,None)
            shot('curve-material','empty')
            panel.get_by_test_id('curve-demo').click()
            expect(panel.get_by_test_id('curve-demo-notice')).to_be_visible()
            query('k',.3,'interpolated');query('cp',2200,'interpolated');query('rho',880,'interpolated')
            metric('capacity_volume',1936000);metric('diffusivity',300000/1936000)
            metric('power',2.125);metric('flux',2125);metric('effective_k',.2125);metric('energy',4050)
            shot('curve-plot-k','properties');shot('curve-metric-power','flow');shot('curve-metric-energy','energy')
            put('Tq',40);query('k',.2,'point')
            panel.get_by_test_id('curve-interpolate').uncheck()
            query('k',.2,'point');metric('power',None);metric('energy',None)
            put('Tq',50);query('k',None,'interpolation_disabled')
            panel.get_by_test_id('curve-interpolate').check()
            put('T1',61);metric('power',None);metric('energy',None);query('k',.3,'interpolated')
            shot('curve-k-range','outside')
            put('T1',30);put('T2',50);metric('power',-2.125);metric('energy',-4050)
            put('T1',40);put('T2',40);metric('power',0);metric('energy',0);metric('effective_k',None)
            put('T1',50);put('T2',30)
            for i in range(3):point(i,'cp','')
            metric('power',2.125);metric('energy',None);metric('diffusivity',None)
            panel.get_by_test_id('curve-demo').click()
            panel.get_by_test_id('curve-add').click();point(3,'T',40);point(3,'k','0,3')
            query('k',None,'duplicate');metric('power',None);metric('energy',4050)
            panel.get_by_test_id('curve-remove-3').click();metric('power',2.125)
            lab.get_by_test_id('conduction-mode-constant').click()
            expect(constant.get_by_test_id('conduction-input-L')).to_have_value('7')
            lab.get_by_test_id('conduction-mode-curves').click();metric('power',2.125)
            layout=panel.evaluate("""el=>{const box=el.getBoundingClientRect();return {width:innerWidth,left:box.left,right:box.right,client:el.clientWidth,scroll:el.scrollWidth,items:[...el.querySelectorAll('.gl-curve-point,.gl-practical-value,.gl-conduction-figure')].map(e=>{const b=e.getBoundingClientRect();return {left:b.left,right:b.right,client:e.clientWidth,scroll:e.scrollWidth}})}}""")
            assert layout['width']==w and layout['left']>=-1 and layout['right']<=w+1 and layout['scroll']<=layout['client']+1,layout
            assert len(layout['items'])>=12 and all(i['left']>=-1 and i['right']<=w+1 and i['scroll']<=i['client']+1 for i in layout['items']),layout
            layouts.append({'viewport':[w,h],'no_overflow':True})
            panel.get_by_test_id('curve-material').fill('QA another sample')
            expect(panel.get_by_test_id('curve-point-0-k')).to_have_value('')
            expect(panel.get_by_test_id('curve-interpolate')).not_to_be_checked()
            metric('power',None);metric('delta',20)
            panel.get_by_test_id('curve-demo').click()
            panel.get_by_test_id('curve-source').fill('QA other source')
            metric('power',None);metric('energy',None)
            panel.get_by_test_id('curve-clear').click()
            lab.get_by_test_id('conduction-mode-constant').click()
            constant.get_by_test_id('conduction-clear').click()
        lab.get_by_test_id('gl-mode-L1').click()
        open_lab_context(lab)
        assert lab.get_by_test_id('gl-host-context').inner_text()==host
        assert lab.get_by_test_id('gl-selected-B').inner_text()==material
        assert lab.get_by_test_id('gl-l1-manual-count').text_content()==manual
    finally:
        page.context.set_offline(False);page.remove_listener('request',record);page.set_viewport_size(saved)
    assert not requested,requested
    assert teaching_readonly_rpc(page,'backup.export')==before
    assert teaching_readonly_rpc(page,'quick.draft.recovery.get')==draft
    (output/'temperature-curves-installed-or-source.json').write_text(json.dumps({
        'status':'success','renderer_transport':renderer,'layouts':layouts,'synthetic_demo':True,
        'power_W':2.125,'energy_J':4050,'reverse_and_zero':True,'exact_vs_interpolated':True,
        'no_extrapolation':True,'independent_properties':True,'duplicate_rejected':True,
        'identity_reset':True,'constant_mode_independent':True,'offline':True,'requests':requested,
        'backup_equal':True,'quick_recovery_equal':True,'working_material_equal':True,
        'manual_report_count_equal':True,'engine_eligible':False,'production_approved':False,'report_compatible':False,
        'physical_offline_amd_test':False
    },ensure_ascii=False,indent=2),encoding='utf-8')
    print('Temperature curves installed-or-source 1366/390: PASS; piecewise integrals, independent data, no extrapolation',flush=True)


def verify_aging_observations_installed_or_source(page,lab,output):
    """Published oven-aging table, not a life prediction or working material."""
    before=teaching_readonly_rpc(page,'backup.export')
    draft=teaching_readonly_rpc(page,'quick.draft.recovery.get')
    assert before['ok'] and draft['ok']
    open_lab_context(lab)
    host=lab.get_by_test_id('gl-host-context').inner_text()
    material=lab.get_by_test_id('gl-selected-B').inner_text()
    manual=lab.get_by_test_id('gl-l1-manual-count').text_content()
    saved=page.viewport_size or page.evaluate('({width:innerWidth,height:innerHeight})')
    renderer='installed_stdio' if page.evaluate("'__TAURI_INTERNALS__' in window") else 'source_http'
    requested=[];layouts=[]
    def record(req):requested.append(req.url)
    # Independent transcription of the published numeric table, in display order.
    expected={
      'storage':[[57.48,58.38,51.61,55.43],[55.07,61.84,82.92,86.05],[46.46,151.8,46.06,53.06]],
      'yield':[[51.59,48.86,65.55,69.16],[53.07,164.8,172.2,147],[45.9,283,214.6,287.6]],
      'heat':[[1684,2222,1885,1814],[2658,2051,2290,2071],[2429,2035,1954,1658]],
      'bleed':[[30.72,30.22,30.96,30.22],[35.73,34.21,34.97,35.47],[22.98,22.98,23.48,25.48]],
      'strain':[[1.372,1.567,2.248,1.409],[.6501,.6639,.6479,.5871],[1.043,.5765,.6348,.863]]
    }
    page.on('request',record);page.context.set_offline(True)
    try:
        for w,h in [(1366,768),(390,844)]:
            page.set_viewport_size({'width':w,'height':h})
            lab.get_by_test_id('gl-mode-thermal-data').click()
            lab.get_by_test_id('thermal-library-capacity').click()
            original=lab.get_by_test_id('gl-thermal-library')
            expect(original).to_be_visible()
            old_amount=original.get_by_test_id('thermal-amount').input_value()
            old_mass=original.get_by_test_id('thermal-mode-mass').get_attribute('aria-pressed')
            lab.get_by_test_id('thermal-library-aging').click()
            panel=lab.get_by_test_id('gl-aging-observations')
            expect(panel).to_be_visible()
            expect(panel).to_have_attribute('data-scope','published_oven_aging_observations')
            expect(panel.get_by_test_id('aging-oven-temperature')).to_have_text('130 °C')
            expect(panel.get_by_test_id('aging-conditions')).to_contain_text('визуальная сверка страницы оригинала пока не выполнена')
            assert panel.get_by_test_id('aging-work-mode').inner_text()!='130 °C'
            expect(panel.get_by_test_id('aging-source')).to_contain_text('10.1115/1.4069430')
            expect(panel.get_by_test_id('aging-source')).to_contain_text('10.1115/1.4068738')
            plot=panel.get_by_test_id('aging-plot')
            def number(key):
                return float(panel.get_by_test_id('aging-'+key).get_attribute('data-value'))
            def shot(el,name):
                el.scroll_into_view_if_needed()
                box=el.bounding_box()
                assert box and box['x']>=-1 and box['x']+box['width']<=w+1,(name,box)
                page.screenshot(path=str(output/f'aging-{name}-{w}.png'))
            panel.get_by_test_id('aging-mode-absolute').click()
            checked=0
            for key,rows in expected.items():
                panel.get_by_test_id('aging-property-'+key).click()
                expect(panel.get_by_test_id('aging-property-'+key)).to_have_attribute('aria-pressed','true')
                expect(panel.locator('[data-testid^="aging-row-"]')).to_have_count(12)
                for i,series in enumerate(rows):
                    for j,day in enumerate([0,10,20,30]):
                        assert math.isclose(number('value-'+str(i)+'-'+str(day)),series[j],rel_tol=0,abs_tol=1e-10),(key,i,day)
                        assert math.isclose(number('change-'+str(i)+'-'+str(day)),100*(series[j]-series[0])/series[0],rel_tol=1e-12,abs_tol=1e-10),(key,i,day)
                        checked+=1
                expect(plot).to_have_attribute('data-mode','absolute')
                assert float(plot.get_attribute('data-y-min'))<=min(v for row in rows for v in row)
                assert float(plot.get_attribute('data-y-max'))>=max(v for row in rows for v in row)
                if key=='storage':
                    expect(panel.get_by_test_id('aging-pattern-2')).to_have_attribute('data-state','nonmonotonic')
                    expect(panel.get_by_test_id('aging-pattern-1')).to_have_attribute('data-state','no_reversal')
                    shot(plot,'storage-absolute')
                if key=='strain':
                    expect(panel.get_by_test_id('aging-property-note')).to_contain_text('Не коэффициент объёмного расширения')
                if key=='bleed':
                    expect(panel.get_by_test_id('aging-property-note')).to_contain_text('не массовый процент')
            panel.get_by_test_id('aging-property-storage').click()
            panel.get_by_test_id('aging-mode-relative').click()
            expect(plot).to_have_attribute('data-mode','relative')
            assert float(plot.get_attribute('data-y-min'))<0
            assert float(plot.get_attribute('data-y-max'))>=226.732673267
            assert number('change-2-10')>200 and number('change-2-20')<0
            shot(plot,'storage-relative')
            shot(panel.get_by_test_id('aging-sample-2'),'pu-e')
            layout=panel.evaluate("""el=>{const b=el.getBoundingClientRect();return {width:innerWidth,left:b.left,right:b.right,client:el.clientWidth,scroll:el.scrollWidth,items:[...el.querySelectorAll('.gl-aging-sample,.gl-practical-value,figure,.gl-profile-choice')].map(e=>{const r=e.getBoundingClientRect();return {left:r.left,right:r.right,client:e.clientWidth,scroll:e.scrollWidth}})}}""")
            assert layout['width']==w and layout['left']>=-1 and layout['right']<=w+1 and layout['scroll']<=layout['client']+1,layout
            assert len(layout['items'])>=21 and all(i['left']>=-1 and i['right']<=w+1 and i['scroll']<=i['client']+1 for i in layout['items']),layout
            assert checked==60
            toggle=panel.get_by_test_id('aging-specifications-toggle')
            expect(toggle).to_have_attribute('aria-expanded','false')
            toggle.click()
            specifications=panel.get_by_test_id('aging-specifications-content')
            expect(specifications).to_have_attribute('data-scope','published_research_specifications')
            expect(specifications.get_by_test_id('aging-specifications-guard')).to_contain_text('Каплепадение не является предельной рабочей температурой')
            expect(specifications.get_by_test_id('aging-specifications-guard')).to_contain_text('не равно показателю dᵦ (мм)')
            expect(specifications.get_by_test_id('aging-specification-source')).to_contain_text('Table 2')
            expected_specs=[[900,99.9,10,191,2.1],[910,41.9,7.5,180,4.9],[960,70,9.4,270,.5]]
            fields=[('oil_density','base_oil','ASTM D4052'),('oil_nu40','base_oil','ASTM D445'),('oil_nu100','base_oil','ASTM D445'),('dropping_point','grease','IP 396'),('oil_separation','grease_test','DIN 51817')]
            spec_checked=0
            for i,series in enumerate(expected_specs):
                for j,(key,basis,standard) in enumerate(fields):
                    expect(specifications.get_by_test_id(f'aging-spec-field-{i}-{key}')).to_have_attribute('data-basis',basis)
                    expect(specifications.get_by_test_id(f'aging-spec-field-{i}-{key}')).to_contain_text(standard)
                    assert math.isclose(number(f'spec-value-{i}-{key}'),series[j],rel_tol=0,abs_tol=1e-10)
                    spec_checked+=1
                shot(specifications.get_by_test_id(f'aging-spec-card-{i}'),f'spec-{i}')
            bounds=specifications.evaluate("""el=>[...el.querySelectorAll('.gl-aging-spec-card,.gl-practical-value')].map(e=>{const b=e.getBoundingClientRect();return {left:b.left,right:b.right,client:e.clientWidth,scroll:e.scrollWidth}})""")
            assert len(bounds)==18 and all(i['left']>=-1 and i['right']<=w+1 and i['scroll']<=i['client']+1 for i in bounds),bounds
            assert spec_checked==15
            expect(plot).to_have_attribute('data-mode','relative')
            assert math.isclose(number('value-2-10'),151.8,abs_tol=1e-10)
            toggle.click()
            expect(specifications).to_have_count(0)
            lab.get_by_test_id('thermal-library-capacity').click()
            expect(original).to_be_visible()
            expect(original.get_by_test_id('thermal-amount')).to_have_value(old_amount)
            expect(original.get_by_test_id('thermal-mode-mass')).to_have_attribute('aria-pressed',old_mass)
            layouts.append({'viewport':[w,h],'no_overflow':True,'exact_values_checked':checked,'signed_relative_changes':True,'prior_thermal_mode_independent':True,'specification_values_checked':spec_checked,'specifications_separate_basis':True})
        lab.get_by_test_id('gl-mode-L1').click()
        open_lab_context(lab)
        assert lab.get_by_test_id('gl-host-context').inner_text()==host
        assert lab.get_by_test_id('gl-selected-B').inner_text()==material
        assert lab.get_by_test_id('gl-l1-manual-count').text_content()==manual
    finally:
        page.context.set_offline(False);page.remove_listener('request',record);page.set_viewport_size(saved)
    assert not requested,requested
    assert teaching_readonly_rpc(page,'backup.export')==before
    assert teaching_readonly_rpc(page,'quick.draft.recovery.get')==draft
    (output/'aging-observations-installed-or-source.json').write_text(json.dumps({
        'status':'success','renderer_transport':renderer,'layouts':layouts,'doi':'10.1115/1.4069430',
        'experiment_doi':'10.1115/1.4068738','oven_temperature_C':130,'measurement_temperature_C':None,
        'transcription_status':'text_verified_visual_pending','sample_count':3,'age_days':[0,10,20,30],
        'property_count':5,'tabulated_values':60,'specification_values':15,'no_interpolation':True,'life_prediction':False,
        'pu_e_storage_kPa':[46.46,151.8,46.06,53.06],'offline':True,'requests':requested,
        'backup_equal':True,'quick_recovery_equal':True,'working_material_equal':True,'manual_report_count_equal':True,
        'engine_eligible':False,'production_approved':False,'report_compatible':False,'physical_offline_amd_test':False
    },ensure_ascii=False,indent=2),encoding='utf-8')
    print('Aging observations installed-or-source 1366/390: PASS; 60 table values, 15 specifications, signed changes, no life model',flush=True)


def verify_recovery_repeat_points(page,p,fit,output,w):
    """Reuse the fitted parameters, separate sample and source, no extrapolation."""
    for suffix in ('plot','residual'):
        fixed=fit.get_by_test_id('fit-fixed-'+suffix)
        free=fit.get_by_test_id('fit-free-'+suffix)
        for key in ('data-y-min','data-y-max','data-x-max'):
            assert fixed.get_attribute(key)==free.get_attribute(key),(suffix,key)
        if suffix=='residual':
            assert float(fixed.get_attribute('data-y-min'))==-float(fixed.get_attribute('data-y-max'))
    repeat=fit.get_by_test_id('gl-recovery-repeat')
    repeat.get_by_test_id('repeat-open').click()
    run=repeat.get_by_test_id('repeat-run')
    expect(run).to_be_disabled()
    def state(s):expect(repeat.get_by_test_id('repeat-status')).to_have_attribute('data-state',s)
    def value(key):return float(repeat.get_by_test_id('repeat-value-'+key).get_attribute('data-value'))
    state('identity_missing')
    repeat.get_by_test_id('repeat-demo').click()
    expect(repeat.get_by_test_id('repeat-demo-notice')).to_be_visible()
    state('ready')
    expect(repeat.get_by_test_id('repeat-results')).to_have_count(0)
    run.click()
    expect(repeat.get_by_test_id('repeat-results')).to_have_attribute('data-scope','declared_repeat_recovery_diagnostic')
    def frozen():
        for model in ('fixed','free'):
            for key in ('A','tau'):
                assert repeat.get_by_test_id('repeat-value-'+model+'-'+key).get_attribute('data-value')==fit.get_by_test_id('fit-value-'+model+'-'+key).get_attribute('data-value')
    def independent_errors():
        # An independent Python oracle: calculate signed residuals directly
        # from the pasted G' measurements, each repeat's own baseline and the
        # already-fitted parameters. Do not compare to an arbitrary change threshold.
        raw=repeat.get_by_test_id('repeat-data').input_value().splitlines()
        assert raw[0]=='t_min;G_storage_Pa',raw[0]
        rows=[tuple(map(float,line.split(';'))) for line in raw[1:]]
        g0=float(repeat.get_by_test_id('repeat-input-g0').input_value())
        g1=float(repeat.get_by_test_id('repeat-input-g1').input_value())
        assert len(rows)==7 and rows[0]==(0.0,g1) and g0>g1,rows
        results=repeat.get_by_test_id('repeat-results')
        expect(results).to_be_visible()
        details=results.locator('details')
        expect(details).to_have_count(1)
        if details.get_attribute('open') is None:
            details.locator('summary').click()
        metrics={}
        for model in ('fixed','free'):
            A=float(fit.get_by_test_id('fit-value-'+model+'-A').get_attribute('data-value'))
            tau=float(fit.get_by_test_id('fit-value-'+model+'-tau').get_attribute('data-value'))
            residuals=[]
            for i,(minutes,g) in enumerate(rows[1:]):
                observed=100*(g-g1)/(g0-g1)
                predicted=A*(-math.expm1(-minutes/tau))
                residual=observed-predicted
                residuals.append(residual)
                assert math.isclose(value(model+'-pred-'+str(i)),predicted,rel_tol=1e-11,abs_tol=1e-8),(model,i,'prediction')
                assert math.isclose(value(model+'-err-'+str(i)),residual,rel_tol=1e-11,abs_tol=1e-8),(model,i,'residual')
            n=len(residuals)
            expected={'rmse':math.sqrt(sum(v*v for v in residuals)/n),
                      'mae':sum(abs(v) for v in residuals)/n,
                      'bias':sum(residuals)/n}
            for key,number in expected.items():
                actual=value(model+'-'+key)
                assert math.isclose(actual,number,rel_tol=1e-11,abs_tol=1e-8),(model,key,actual,number)
            metrics[model]={**expected,'last_residual':residuals[-1]}
        details.locator('summary').click()
        frozen()
        return metrics
    frozen()
    original_errors=independent_errors()
    assert math.isclose(original_errors['free']['rmse'],5.959953721933566,abs_tol=1e-6)
    for key in ('repeat-model-free','repeat-comparison-plot','repeat-residual-plot'):
        el=repeat.get_by_test_id(key)
        el.scroll_into_view_if_needed()
        box=el.bounding_box()
        assert box and box['x']>=-1 and box['x']+box['width']<=w+1,(key,box)
        page.screenshot(path=str(output/f'recovery-{key}-{w}.png'))
    layout=repeat.evaluate("""el=>{const b=el.getBoundingClientRect();return {width:innerWidth,left:b.left,right:b.right,client:el.clientWidth,scroll:el.scrollWidth,items:[...el.querySelectorAll('.gl-fit-model,.gl-practical-value,figure')].filter(e=>e.getClientRects().length).map(e=>{const r=e.getBoundingClientRect();return {left:r.left,right:r.right,client:e.clientWidth,scroll:e.scrollWidth}})}}""")
    assert layout['width']==w and layout['left']>=-1 and layout['right']<=w+1 and layout['scroll']<=layout['client']+1,layout
    assert len(layout['items'])>=14 and all(i['left']>=-1 and i['right']<=w+1 and i['scroll']<=i['client']+1 for i in layout['items']),layout
    confirm=repeat.get_by_test_id('repeat-confirm')
    data=repeat.get_by_test_id('repeat-data')
    lines=data.input_value().splitlines()
    t,g=lines[-1].split(';')
    lines[-1]=t+';'+str(float(g)+900)
    data.fill('\n'.join(lines))
    expect(confirm).not_to_be_checked()
    expect(repeat.get_by_test_id('repeat-results')).to_have_count(0)
    confirm.check();state('ready');run.click();frozen()
    edited_errors=independent_errors()
    # +900 Pa is +10 percentage points of the repeat's 9000 Pa deficit.
    # The free model's last residual crosses zero, so RMSE changes by only
    # about 0.01659 pp. Verify the signed change, not its arbitrary magnitude.
    assert original_errors['free']['last_residual']<0<edited_errors['free']['last_residual']
    for model in ('fixed','free'):
        assert math.isclose(edited_errors[model]['last_residual']-original_errors[model]['last_residual'],10.0,abs_tol=1e-8)
        assert math.isclose(edited_errors[model]['bias']-original_errors[model]['bias'],10.0/6,abs_tol=1e-8)
    assert math.isclose(edited_errors['free']['rmse'],5.943364843010704,abs_tol=1e-6)
    assert math.isclose(edited_errors['free']['rmse']-original_errors['free']['rmse'],-0.016588878922862,abs_tol=1e-6)
    print(f'Repeat {w}: independent signed-residual oracle PASS; original={original_errors}; edited={edited_errors}',flush=True)
    repeat.get_by_test_id('repeat-input-T').fill('41')
    expect(repeat.get_by_test_id('repeat-results')).to_have_count(0)
    state('conditions_mismatch')
    expect(run).to_be_disabled()
    repeat.get_by_test_id('repeat-demo').click()
    data.fill(data.input_value()+'\n121;9000');confirm.check();state('outside')
    expect(run).to_be_disabled()
    repeat.get_by_test_id('repeat-demo').click()
    repeat.get_by_test_id('repeat-input-g0').fill(p.get_by_test_id('own3itt-input-g0').input_value())
    repeat.get_by_test_id('repeat-input-g1').fill(p.get_by_test_id('own3itt-input-g1').input_value())
    data.fill(p.get_by_test_id('own3itt-data').input_value());confirm.check();state('duplicate')
    expect(run).to_be_disabled()
    repeat.get_by_test_id('repeat-source').fill(p.get_by_test_id('own3itt-source').input_value())
    state('same_source');expect(data).to_have_value('')
    repeat.get_by_test_id('repeat-clear').click();state('identity_missing')
    repeat.get_by_test_id('repeat-open').click()
    return {'width':w,'no_overflow':True,'shared_scales':True,'frozen_parameters':True,'separate_baselines':True,'edit_invalidates':True,'conditions_guard':True,'outside_guard':True,'duplicate_guard':True,'source_guard':True,'independent_error_oracle':True,'signed_residual_flip':True,'original_errors':original_errors,'edited_errors':edited_errors}


def verify_recovery_fit_points(page,p,output,w):
    """The existing 3ITT offline test owns database isolation and viewport."""
    fit=p.get_by_test_id('gl-recovery-fit')
    run=fit.get_by_test_id('fit-run')
    expect(run).to_be_disabled()
    p.get_by_test_id('own3itt-demo').click()
    expect(fit).to_have_attribute('data-state','points')
    expect(run).to_be_disabled()
    expect(fit.get_by_test_id('fit-results')).to_have_count(0)
    p.get_by_test_id('own3itt-fit-demo').click()
    expect(p.get_by_test_id('own3itt-demo-notice')).to_be_visible()
    expect(fit).to_have_attribute('data-state','ready')
    expect(fit.get_by_test_id('fit-results')).to_have_count(0)
    run.click()
    expect(fit.get_by_test_id('fit-results')).to_have_attribute('data-scope','observed_modulus_kinetics_diagnostic')
    expect(fit.get_by_test_id('fit-split')).to_contain_text('Подбор: 6 точек')
    expect(fit.get_by_test_id('fit-split')).to_contain_text('Проверка: 2')
    def number(key):
        return float(fit.get_by_test_id('fit-value-'+key).get_attribute('data-value'))
    for mode in ('fixed','free'):
        expect(fit.get_by_test_id('fit-model-'+mode)).to_have_attribute('data-state','estimated')
    assert math.isclose(number('free-tau'),15,abs_tol=1e-6)
    assert math.isclose(number('free-A'),70,abs_tol=1e-6)
    assert number('free-check')<1e-6
    assert number('fixed-check')>20
    tau=number('free-tau')
    for key in ('fit-model-free','fit-fixed-residual','fit-free-plot'):
        el=fit.get_by_test_id(key)
        el.scroll_into_view_if_needed()
        box=el.bounding_box()
        assert box and box['x']>=-1 and box['x']+box['width']<=w+1,(key,box)
        page.screenshot(path=str(output/f'recovery-{key}-{w}.png'))
    layout=fit.evaluate("""el=>{const b=el.getBoundingClientRect();return {width:innerWidth,left:b.left,right:b.right,client:el.clientWidth,scroll:el.scrollWidth,items:[...el.querySelectorAll('.gl-fit-model,.gl-practical-value,figure')].map(e=>{const r=e.getBoundingClientRect();return {left:r.left,right:r.right,client:e.clientWidth,scroll:e.scrollWidth}})}}""")
    assert layout['width']==w and layout['left']>=-1 and layout['right']<=w+1 and layout['scroll']<=layout['client']+1,layout
    assert len(layout['items'])>=14 and all(i['left']>=-1 and i['right']<=w+1 and i['scroll']<=i['client']+1 for i in layout['items']),layout
    repeat_evidence=verify_recovery_repeat_points(page,p,fit,output,w)
    data=p.get_by_test_id('own3itt-data')
    lines=data.input_value().splitlines()
    t,g=lines[-1].split(';')
    lines[-1]=t+';'+str(float(g)+2000)
    data.fill('\n'.join(lines))
    expect(fit.get_by_test_id('fit-results')).to_have_count(0)
    expect(fit.get_by_test_id('gl-recovery-repeat')).to_have_count(0)
    expect(run).to_be_disabled()
    p.get_by_test_id('own3itt-confirm').check()
    expect(fit.get_by_test_id('fit-results')).to_have_count(0)
    run.click()
    assert number('free-tau')==tau
    assert number('free-check')>15
    data.fill('\n'.join(str(i)+';2000' for i in range(9)))
    p.get_by_test_id('own3itt-confirm').check()
    run.click()
    expect(fit.get_by_test_id('fit-model-free')).not_to_have_attribute('data-state','estimated')
    expect(fit.get_by_test_id('fit-value-free-tau')).to_have_count(0)
    p.get_by_test_id('own3itt-clear').click()
    expect(fit.get_by_test_id('fit-results')).to_have_count(0)
    return {'width':w,'no_overflow':True,'exact_demo':True,'holdout_unchanged_parameters':True,'flat_refused':True,'edit_invalidates':True,'repeat':repeat_evidence}


def verify_own_3itt_installed_or_source(page,lab,output):
    """Own experiment, explicit normalization and independent published observations."""
    before=teaching_readonly_rpc(page,'backup.export')
    draft=teaching_readonly_rpc(page,'quick.draft.recovery.get')
    assert before['ok'] and draft['ok']
    open_lab_context(lab)
    host=lab.get_by_test_id('gl-host-context').inner_text()
    material=lab.get_by_test_id('gl-selected-B').inner_text()
    manual=lab.get_by_test_id('gl-l1-manual-count').text_content()
    saved=page.viewport_size or page.evaluate('({width:innerWidth,height:innerHeight})')
    renderer='installed_stdio' if page.evaluate("'__TAURI_INTERNALS__' in window") else 'source_http'
    requested=[];layouts=[];fit_layouts=[]
    def record(req):requested.append(req.url)
    page.on('request',record);page.context.set_offline(True)
    try:
        for w,h in [(1366,768),(390,844)]:
            page.set_viewport_size({'width':w,'height':h})
            lab.get_by_test_id('gl-mode-rest-recovery').click()
            lab.get_by_test_id('rest-mode-observations').click()
            old=lab.get_by_test_id('gl-rest-recovery')
            expect(old).to_be_visible()
            old.get_by_test_id('rest-duration').fill('30')
            published=old.get_by_test_id('mining-3itt-observations')
            expect(published.get_by_test_id('mining-3itt-L1')).to_have_text('Полное к 19 мин')
            for key,val in [('L2','39.7'),('S1','13.1'),('S2','10.9')]:
                expect(published.get_by_test_id('mining-3itt-'+key)).to_have_attribute('data-value',val)
            published.scroll_into_view_if_needed()
            page.screenshot(path=str(output/f'own3itt-published-{w}.png'))
            lab.get_by_test_id('rest-mode-own').click()
            p=lab.get_by_test_id('gl-own-3itt')
            expect(p).to_be_visible()
            expect(p).to_have_attribute('data-scope','declared_3itt_observation_arithmetic')
            def put(key,value):p.get_by_test_id('own3itt-input-'+key).fill(str(value))
            def metric(key,value):
                el=p.get_by_test_id('own3itt-value-'+key)
                if value is None:expect(el).to_have_attribute('data-value','')
                else:assert math.isclose(float(el.get_attribute('data-value')),value,rel_tol=1e-12,abs_tol=1e-12)
            def state(key,value):expect(p.get_by_test_id('own3itt-'+key)).to_have_attribute('data-state',value)
            def shot(key,name):
                el=p.get_by_test_id(key)
                el.scroll_into_view_if_needed()
                box=el.bounding_box()
                assert box and box['x']>=-1 and box['x']+box['width']<=w+1,(key,box)
                page.screenshot(path=str(output/f'own3itt-{name}-{w}.png'))
            confirm=p.get_by_test_id('own3itt-confirm')
            p.get_by_test_id('own3itt-clear').click()
            expect(p.get_by_test_id('own3itt-data')).to_be_disabled()
            expect(p.get_by_test_id('own3itt-demo-notice')).to_have_count(0)
            state('parse','empty');metric('last-recovered',None)
            p.get_by_test_id('own3itt-demo').click()
            expect(p.get_by_test_id('own3itt-demo-notice')).to_be_visible()
            state('parse','ready');state('deficit','ready')
            metric('loss',80);metric('last-time',60);metric('last-recovered',112.5);metric('last-initial',110);metric('last-tan',.2)
            metric('1-recovered',25);metric('1-initial',40);metric('2-recovered',50)
            shot('own3itt-raw-plot','raw');shot('own3itt-normal-plot','normalized');shot('own3itt-metric-last-recovered','results')
            put('g1',1000)
            expect(confirm).not_to_be_checked()
            metric('last-recovered',None);metric('last-initial',None)
            confirm.check();state('deficit','zero_mismatch')
            metric('last-recovered',None);metric('last-initial',110);metric('last-tan',.2)
            shot('own3itt-deficit','mismatch')
            put('g1',10000);confirm.check();state('deficit','no_deficit')
            metric('last-recovered',None);metric('last-initial',110)
            put('g1','');confirm.check();state('deficit','baseline_missing');metric('last-recovered',None)
            p.get_by_test_id('own3itt-demo').click()
            p.get_by_test_id('own3itt-data').fill('0;2000;1000\n0;3000;1500')
            state('parse','invalid');expect(p.get_by_test_id('own3itt-series')).to_have_count(0)
            metric('last-recovered',None)
            p.get_by_test_id('own3itt-data').fill('0\t2e3\t\n2,5\t1000\t')
            state('parse','ready');confirm.check()
            metric('last-time',2.5);metric('last-recovered',-12.5);metric('last-initial',10);metric('last-tan',None)
            p.get_by_test_id('own3itt-demo').click()
            lab.get_by_test_id('rest-mode-observations').click()
            expect(old.get_by_test_id('rest-duration')).to_have_value('30')
            lab.get_by_test_id('rest-mode-own').click();metric('last-recovered',112.5)
            layout=p.evaluate("""el=>{const b=el.getBoundingClientRect();return {width:innerWidth,left:b.left,right:b.right,client:el.clientWidth,scroll:el.scrollWidth,items:[...el.querySelectorAll('.gl-practical-value,.gl-3itt-chart,.gl-curve-point,.gl-3itt-series')].map(e=>{const r=e.getBoundingClientRect();return {left:r.left,right:r.right,client:e.clientWidth,scroll:e.scrollWidth}})}}""")
            assert layout['width']==w and layout['left']>=-1 and layout['right']<=w+1 and layout['scroll']<=layout['client']+1,layout
            assert len(layout['items'])>=20 and all(i['left']>=-1 and i['right']<=w+1 and i['scroll']<=i['client']+1 for i in layout['items']),layout
            layouts.append({'viewport':[w,h],'no_overflow':True})
            p.get_by_test_id('own3itt-material').fill('QA another sample')
            expect(p.get_by_test_id('own3itt-data')).to_have_value('')
            expect(p.get_by_test_id('own3itt-input-g0')).to_have_value('')
            expect(confirm).not_to_be_checked();metric('last-recovered',None)
            p.get_by_test_id('own3itt-demo').click()
            p.get_by_test_id('own3itt-source').fill('QA another protocol')
            expect(p.get_by_test_id('own3itt-data')).to_have_value('');metric('last-initial',None)
            fit_layouts.append(verify_recovery_fit_points(page,p,output,w))
            p.get_by_test_id('own3itt-clear').click()
            lab.get_by_test_id('rest-mode-observations').click()
            old.get_by_test_id('rest-duration').fill('60')
        lab.get_by_test_id('gl-mode-L1').click()
        open_lab_context(lab)
        assert lab.get_by_test_id('gl-host-context').inner_text()==host
        assert lab.get_by_test_id('gl-selected-B').inner_text()==material
        assert lab.get_by_test_id('gl-l1-manual-count').text_content()==manual
    finally:
        page.context.set_offline(False);page.remove_listener('request',record);page.set_viewport_size(saved)
    assert not requested,requested
    assert teaching_readonly_rpc(page,'backup.export')==before
    assert teaching_readonly_rpc(page,'quick.draft.recovery.get')==draft
    (output/'own3itt-installed-or-source.json').write_text(json.dumps({
        'status':'success','renderer_transport':renderer,'layouts':layouts,'synthetic_demo':True,
        'recovered_pct':112.5,'initial_pct':110,'negative_recovered_pct':-12.5,'tan_delta':.2,
        'strict_parser':True,'baseline_guard':True,'confirmation_reset':True,'identity_reset':True,
        'no_model_fit':True,'old_mode_independent':True,'published_observations':{'L1_full_at_min':19,'L2_pct':39.7,'S1_pct':13.1,'S2_pct':10.9},
        'offline':True,'requests':requested,'backup_equal':True,'quick_recovery_equal':True,
        'working_material_equal':True,'manual_report_count_equal':True,'engine_eligible':False,
        'production_approved':False,'report_compatible':False,'physical_offline_amd_test':False
    },ensure_ascii=False,indent=2),encoding='utf-8')
    print('Own 3ITT installed-or-source 1366/390: PASS; distinct normalization, guarded data, no L2 transfer',flush=True)
    (output/'recovery-fit-installed-or-source.json').write_text(json.dumps({
        'status':'success','renderer_transport':renderer,'layouts':fit_layouts,'synthetic_demo':True,
        'amplitude_pct':70,'tau_min':15,'holdout_count':2,'training_count':6,
        'engine_eligible':False,'production_approved':False,'report_compatible':False,
        'offline':True,'requests':requested,'backup_equal':True,'quick_recovery_equal':True,
        'working_material_equal':True,'manual_report_count_equal':True,'physical_offline_amd_test':False
    },ensure_ascii=False,indent=2),encoding='utf-8')
    print('Recovery fit installed-or-source 1366/390: PASS; explicit fit, held-out points, no L2 transfer',flush=True)
    (output/'recovery-repeat-installed-or-source.json').write_text(json.dumps({
        'status':'success','renderer_transport':renderer,'layouts':[x['repeat'] for x in fit_layouts],
        'synthetic_demo':True,'repeat_points':6,'free_rmse_pp':fit_layouts[0]['repeat']['original_errors']['free']['rmse'],'fixed_rmse_pp':fit_layouts[0]['repeat']['original_errors']['fixed']['rmse'],
        'no_refit':True,'offline':True,'requests':requested,'backup_equal':True,'quick_recovery_equal':True,
        'working_material_equal':True,'manual_report_count_equal':True,'engine_eligible':False,
        'production_approved':False,'report_compatible':False,'physical_offline_amd_test':False
    },ensure_ascii=False,indent=2),encoding='utf-8')
    print('Recovery repeat installed-or-source 1366/390: PASS; frozen parameters and matched conditions',flush=True)


def verify_readiness_installed_or_source(page,lab,output):
    """The actual installed WebView2 gate uses the existing 1800 rpm / 70 C fixture."""
    before=teaching_readonly_rpc(page,'backup.export')
    draft=teaching_readonly_rpc(page,'quick.draft.recovery.get')
    assert before['ok'] and draft['ok']
    open_lab_context(lab)
    host=lab.get_by_test_id('gl-host-context').inner_text()
    material=lab.get_by_test_id('gl-selected-B').inner_text()
    saved=page.viewport_size or page.evaluate('({width:innerWidth,height:innerHeight})')
    requested=[];layouts=[]
    def record(req):requested.append(req.url)
    page.on('request',record);page.context.set_offline(True)
    try:
        for w,h in [(1366,768),(390,844)]:
            page.set_viewport_size({'width':w,'height':h})
            lab.get_by_test_id('gl-mode-readiness').click()
            p=lab.get_by_test_id('gl-property-readiness')
            expect(p).to_be_visible()
            def state(group,key,status):
                expect(p.get_by_test_id('gl-ready-'+group+'-'+key)).to_have_attribute('data-state',status)
            state('common','dm','ready')
            state('common','nu1','ready')
            state('A','density','known')
            expect(p.get_by_test_id('gl-ready-A-density')).to_contain_text('15 °C')
            state('A','mass-volume','conditional')
            state('B','density','missing')
            state('B','mass-volume','missing')
            state('A','nu','conditional')
            state('B','nu','conditional')
            expect(p.get_by_test_id('gl-ready-research-published')).to_contain_text('10.3390/fluids4010006')
            expect(p.get_by_test_id('gl-ready-research-rest-recovery')).to_contain_text('10.1007/s11249-014-0390-4')
            layouts.append(verify_readiness_layout(p,w))
            for anchor,suffix in [('gl-ready-common','overview'),('gl-ready-B-mass-volume','B'),('gl-ready-research-published','research')]:
                p.get_by_test_id(anchor).scroll_into_view_if_needed()
                page.screenshot(path=str(output/f'readiness-installed-or-source-{suffix}-{w}.png'))
        lab.get_by_test_id('gl-mode-L1').click()
        open_lab_context(lab)
        assert lab.get_by_test_id('gl-host-context').inner_text()==host
        assert lab.get_by_test_id('gl-selected-B').inner_text()==material
    finally:
        page.context.set_offline(False);page.remove_listener('request',record)
        page.set_viewport_size(saved)
    assert not requested,requested
    assert teaching_readonly_rpc(page,'backup.export')==before
    assert teaching_readonly_rpc(page,'quick.draft.recovery.get')==draft
    (output/'property-readiness-installed-or-source.json').write_text(json.dumps({
        'status':'success','layout':layouts,'A_density_reference_C':15,
        'B_density_missing':True,'independent_nu1':True,'offline':True,
        'requests':requested,'backup_equal':True,'quick_recovery_equal':True,
        'working_material_equal':True
    },ensure_ascii=False,indent=2),encoding='utf-8')
    print('Property readiness installed-or-source 1366/390: PASS; full-width details, exact A/B, unchanged DB',flush=True)


def verify_property_readiness(page,lab,output,width):
    """Read-only map for exact A/B snapshots and applied mode; no external data."""
    before=teaching_readonly_rpc(page,'backup.export')
    draft=teaching_readonly_rpc(page,'quick.draft.recovery.get')
    assert before['ok'] and draft['ok']
    open_lab_context(lab)
    host=lab.get_by_test_id('gl-host-context').inner_text()
    material=lab.get_by_test_id('gl-selected-B').inner_text()
    requested=[]
    def record(req):requested.append(req.url)
    page.on('request',record);page.context.set_offline(True)
    try:
        lab.get_by_test_id('gl-mode-readiness').click()
        p=lab.get_by_test_id('gl-property-readiness')
        expect(p).to_be_visible()
        def state(group,key,status):
            expect(p.get_by_test_id('gl-ready-'+group+'-'+key)).to_have_attribute('data-state',status)
        state('common','dm','ready')
        state('common','tube-volume','input')
        state('A','density','known')
        expect(p.get_by_test_id('gl-ready-A-density')).to_contain_text('15 °C')
        state('A','mass-volume','conditional')
        state('B','density','missing')
        state('B','mass-volume','missing')
        expect(p.get_by_test_id('gl-ready-research-published')).to_contain_text('10.3390/fluids4010006')
        expect(p.get_by_test_id('gl-ready-research-rest-recovery')).to_contain_text('10.1007/s11249-014-0390-4')
        layout=verify_readiness_layout(p,width)
        p.get_by_test_id('gl-ready-common').scroll_into_view_if_needed()
        page.screenshot(path=str(output/f'readiness-overview-{width}.png'))
        p.get_by_test_id('gl-ready-B-mass-volume').scroll_into_view_if_needed()
        page.screenshot(path=str(output/f'readiness-B-{width}.png'))
        p.get_by_test_id('gl-ready-research-published').scroll_into_view_if_needed()
        page.screenshot(path=str(output/f'readiness-research-{width}.png'))
        open_lab_context(lab)
        rpm=lab.get_by_label('Обороты вала, об/мин',exact=True)
        old=rpm.input_value()
        rpm.fill('1200')
        lab.get_by_test_id('gl-apply-mode').click()
        state('common','nu1','ready')
        state('B','mass-volume','missing')
        rpm.fill(old)
        lab.get_by_test_id('gl-apply-mode').click()
        lab.get_by_test_id('gl-mode-practical').click()
        expect(lab.get_by_test_id('gl-practical-input-mass')).to_have_value('12')
        open_lab_context(lab)
        assert lab.get_by_test_id('gl-host-context').inner_text()==host
        assert lab.get_by_test_id('gl-selected-B').inner_text()==material
    finally:
        page.context.set_offline(False);page.remove_listener('request',record)
    assert not requested,requested
    assert teaching_readonly_rpc(page,'backup.export')==before
    assert teaching_readonly_rpc(page,'quick.draft.recovery.get')==draft
    (output/'property-readiness.json').write_text(json.dumps({'status':'success','viewport_width':width,'layout':layout,'A_density_reference_C':15,'B_density_missing':True,'independent_nu1':True,'research_not_transferred':True,'offline':True,'requests':requested,'backup_equal':True,'quick_recovery_equal':True,'working_material_equal':True},ensure_ascii=False,indent=2),encoding='utf-8')
    print(f'Property readiness {width}: PASS; independent A/B tasks, separate evidence, offline',flush=True)


def lab_ab_pass1(page,output,width,height):
    """Pass 1 only: independent, disposable working route, not a plant measurement."""
    assert_calculator_entry(page)
    assert page.evaluate('innerWidth')==width and page.evaluate('innerHeight')==height
    q=page.get_by_test_id('simple-calculator')
    select=q.get_by_label('Методика калькулятора',exact=True)
    expect(select).to_have_value('Q-SKF-SIDE')
    front=q.get_by_test_id('quick-node-picker')
    actions=[]
    def act(name,fn):
        fn();actions.append(name)
    act('Поиск узла',lambda:front.get_by_label('Найти узел или подшипник').fill('SNL 520-617'))
    act('Точная комплектация',lambda:front.locator('[data-node-choice="SKF:SNL520_617__B22220_EK:TSN520L_SNL520_617_90"]').click())
    act('Смазка',lambda:calculator_pane(page,'grease'))
    material=q.get_by_test_id('quick-material')
    act('Поиск A',lambda:material.get_by_label('Поиск смазки в калькуляторе').fill('Shell Gadus S2 V220 2'))
    act('Выбрать A и вернуться',material.get_by_test_id('quick-grease-apply-return').click)
    # A/B navigation must not accidentally convert unconfirmed arithmetic into a dose.
    q.get_by_role('button',name='Рассчитать',exact=True).click()
    expect(q.get_by_test_id('simple-result-value')).to_have_text('Доза не назначена')
    act('Подтвердить обслуживаемость и боковую подачу',lambda:confirm_fixture_service_route(q,'side'))
    act('Рассчитать SKF сбоку',lambda:q.get_by_role('button',name='Рассчитать',exact=True).click())
    expect(q.get_by_test_id('simple-result-value')).to_have_text('41,4 г')
    # Mark one result; retain the exact original quick draft.
    q.get_by_test_id('simple-compare-toggle').click()
    expect(q.get_by_test_id('quick-draft-autosave')).to_have_attribute('data-state','saved',timeout=45000)
    # Compare the same rendered-text representation before and after navigation.
    # The labelled housing/bearing rows contain CSS layout breaks; textContent
    # has no separating whitespace between their elements.
    node=q.get_by_test_id('quick-node-current').inner_text()
    action_start=len(actions)
    act('Открыть лабораторию',q.get_by_test_id('quick-grease-lab').click)
    lab=page.get_by_test_id('grease-lab')
    expect(lab).to_be_visible(timeout=20000)
    expect(lab.get_by_test_id('gl-host-context')).to_contain_text('22220 EK')
    expect(lab.get_by_test_id('gl-host-context')).to_contain_text('SNL 520-617')
    expect(lab.get_by_test_id('gl-host-context')).to_contain_text('100 × 180 × 46')
    expect(lab.get_by_test_id('gl-card-A')).to_contain_text('Смазка из калькулятора')
    expect(lab.get_by_test_id('gl-card-A')).to_contain_text('Фактическая заправка пока не подтверждена')
    # Long source text remains available verbatim; disclosure cannot change A.
    provenance=lab.get_by_test_id('gl-card-A').get_by_test_id('material-source-details')
    expect(provenance).to_have_count(1)
    expect(provenance.get_by_test_id('material-source-full')).not_to_be_visible()
    source_text=provenance.get_by_test_id('material-source-full').text_content()
    assert source_text and len(source_text.strip())>160,source_text
    # The disclosure is inside gl-host-context. inner_text() necessarily
    # changes when its previously hidden source becomes visible. Compare the
    # complete DOM text and the actual live control state instead, as well as
    # the independent passport and computed kappa display.
    host_context=lab.get_by_test_id('gl-host-context')
    def disclosure_state():
        return dict(host=host_context.evaluate("""el => ({
          text:el.textContent,
          controls:[...el.querySelectorAll('input,select,textarea,button')].map(c=>({
            tag:c.tagName,type:c.type,value:c.value,checked:c.checked??null,
            disabled:c.disabled,ariaPressed:c.getAttribute('aria-pressed'),
            ariaInvalid:c.getAttribute('aria-invalid')
          }))
        })"""),passport_A=lab.get_by_test_id('gl-passport-A').text_content(),
            kappa_A=lab.get_by_test_id('gl-kappa-A').text_content())
    before=disclosure_state()
    expect(provenance).not_to_have_attribute('open','')
    provenance.locator('summary').click()
    expect(provenance).to_have_attribute('open','')
    expect(provenance.get_by_test_id('material-source-full')).to_be_visible()
    assert provenance.get_by_test_id('material-source-full').text_content()==source_text
    opened=disclosure_state()
    assert opened==before,('Material disclosure changed host data or controls',before,opened)
    provenance.scroll_into_view_if_needed()
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth+2')
    page.screenshot(path=str(output/f'final-ux-material-source-{width}.png'))
    provenance.locator('summary').click()
    expect(provenance).not_to_have_attribute('open','')
    expect(provenance.get_by_test_id('material-source-full')).not_to_be_visible()
    closed=disclosure_state()
    assert closed==before,('Closing material disclosure changed host data or controls',before,closed)
    (output/'pass3-lab-material-source.json').write_text(json.dumps(dict(status='success',width=width,
        before=before,opened=opened,closed=closed,source_text=source_text,
        passport_equal=True,control_state_equal=True),ensure_ascii=False,indent=2),encoding='utf-8')
    rpm=lab.get_by_label('Обороты вала, об/мин',exact=True)
    temp=lab.get_by_label('Рабочая температура узла, °C',exact=True)
    expect(lab.get_by_label('Источник режима / место замера',exact=True)).to_have_count(0)
    apply=lab.get_by_test_id('gl-apply-mode')
    applied=lab.get_by_test_id('gl-applied-mode')
    search=lab.get_by_label('Поиск смазки B',exact=True)
    expect(rpm).to_have_value('');expect(temp).to_have_value('')
    expect(lab.get_by_test_id('gl-rpm-origin')).to_have_text('Не задано')
    expect(lab.get_by_test_id('gl-kappa-A')).to_have_text('Не задано')
    expect(lab.get_by_test_id('gl-passport-A')).to_contain_text('ν100 базового масла')
    expect(lab.get_by_test_id('gl-assessment-B')).to_have_count(0)
    expect(search).to_have_count(1)
    # Bad text is never committed, and one populated field does not fill the other.
    rpm.fill('900 об/мин');apply.click()
    expect(lab.get_by_test_id('gl-mode-errors')).to_contain_text('без единиц')
    expect(rpm).to_be_focused()
    expect(applied).to_contain_text('Не задано об/мин')
    act('Ввести обороты 900',lambda:rpm.fill('900'))
    expect(temp).to_have_value('')
    expect(lab.get_by_test_id('gl-mode-pending')).to_be_visible()
    lab.get_by_test_id('gl-common-mode').scroll_into_view_if_needed()
    page.screenshot(path=str(output/f'ab-input-{width}.png'))
    # Contextual help opens locally and returns to the exact field/button and scroll.
    help_results=[]
    outside=[]
    page.on('request',lambda r:outside.append(r.url) if r.url.startswith(('http://','https://')) and not r.url.startswith(('http://127.0.0.1:','http://localhost:')) else None)
    for topic,label,heading in [
        ('route','Справка A/B ↗','Рабочий маршрут A/B'),
        ('node','Как сверить узел ↗','Ваш узел из калькулятора'),
        ('rpm','Как заполнить обороты ↗','Где взять обороты вала'),
        ('temperature','Как заполнить температуру ↗','Где взять рабочую температуру'),
        ('B','Как выбрать B ↗','Как выбрать смазку B'),
    ]:
        trigger=lab.get_by_role('button',name=label,exact=True)
        help_results.append(verify_ab_help(page,lab,trigger,topic,heading,output,str(width),escape=topic in ('temperature','B'),expand=topic=='route',offline=True))
        expect(rpm).to_have_value('900');expect(temp).to_have_value('')
    assert not outside,outside
    act('Ввести температуру 70',lambda:temp.fill('70'))
    act('Применить режим',apply.click)
    expect(applied).to_contain_text('900 об/мин · 70 °C')
    expect(lab.get_by_test_id('gl-rpm-origin')).to_have_text('Ручной ввод')
    expect(lab.get_by_test_id('gl-temperature-origin')).to_have_text('Ручной ввод')
    expect(lab.get_by_test_id('gl-mode-pending')).to_have_count(0)
    # DEV7.7: preserved unapplied input and explicit applied operating state
    # next to an instrument. The draft must not become the applied regime.
    rpm.fill('950')
    lab.get_by_test_id('gl-mode-practical').click()
    visible_mode=lab.get_by_test_id('gl-tool-mode-status')
    expect(visible_mode).to_have_attribute('data-pending','true')
    expect(visible_mode).to_contain_text('900 об/мин · 70 °C')
    expect(visible_mode).to_contain_text('Новый ввод не применён')
    expect(lab.get_by_test_id('gl-host-context')).not_to_be_visible()
    visible_mode.scroll_into_view_if_needed()
    page.screenshot(path=str(output/f'DEV77-lab-pending-{width}.png'))
    lab.get_by_test_id('dev7-lab-context-toggle').click()
    expect(rpm).to_be_focused()
    expect(rpm).to_have_value('950')
    expect(applied).to_contain_text('900 об/мин · 70 °C')
    rpm.fill('900')
    expect(visible_mode).to_have_attribute('data-pending','false')
    lab.get_by_test_id('gl-mode-L1').click()
    expect(applied).to_contain_text('900 об/мин · 70 °C')
    expect(apply).to_be_disabled()
    (output/'DEV77-lab-mode.json').write_text(json.dumps({'status':'success','width':width,'pending_visible_on_tool':True,'applied_unchanged':True,'draft_retained':True,'return_to_editor':True},ensure_ascii=False,indent=2),encoding='utf-8')
    # Numerically equivalent formatting must not activate apply or stale
    # a previously applied numeric regime.
    rpm.fill('900,0');temp.fill('70.0')
    expect(apply).to_be_disabled()
    expect(lab.get_by_test_id('gl-mode-pending')).to_have_count(0)
    rpm.fill('900');temp.fill('70')
    lab.get_by_role('button',name='Источники и привязка узла →',exact=True).click()
    expect(lab.get_by_test_id('gl-mode-provenance')).to_contain_text('n — ручной ввод, не подтверждён; T — ручной ввод, не подтверждён')
    expect(apply).to_be_disabled()
    lab.get_by_role('button',name='Скрыть источники узла',exact=True).click()
    act('Проверить A',lambda:lab.get_by_role('button',name='Проверить текущую смазку',exact=True).click())
    a=lab.get_by_test_id('gl-assessment-A')
    expect(a).to_be_visible()
    expect(a.get_by_test_id('gl-kappa-A')).not_to_have_text('Не задано')
    expect(lab.get_by_test_id('gl-assessment-B')).to_have_count(0)
    count_A=len(actions)-action_start
    assert count_A==5,count_A
    kappa_A=a.get_by_test_id('gl-kappa-A').inner_text()
    page.screenshot(path=str(output/f'ab-A-only-{width}.png'))
    act('Сравнить с заменой',lambda:lab.get_by_role('button',name='Сравнить с заменой',exact=True).click())
    expect(search).to_be_focused()
    act('Поиск B',lambda:search.fill('LGHP 2'))
    bcard=lab.get_by_test_id('gl-card-B')
    pick=lab.get_by_role('button',name='SKF LGHP 2 — web 2026-12-01 · Встроенная карточка',exact=True)
    expect(pick).to_be_visible()
    pick.scroll_into_view_if_needed()
    page.screenshot(path=str(output/f'ab-B-{width}.png'))
    act('Выбрать B',pick.click)
    b=lab.get_by_test_id('gl-assessment-B')
    expect(b.get_by_test_id('gl-kappa-B')).not_to_have_text('Не задано')
    expect(a.get_by_test_id('gl-kappa-A')).to_have_text(kappa_A)
    expect(applied).to_contain_text('900 об/мин · 70 °C')
    count_AB=len(actions)-action_start
    assert count_AB==8,count_AB
    kappa_B=b.get_by_test_id('gl-kappa-B').inner_text()
    lab.get_by_test_id('gl-ab-results').get_by_role('heading',name='Вязкость и пригодность базового масла',exact=True).scroll_into_view_if_needed()
    page.screenshot(path=str(output/f'ab-result-{width}.png'))
    # Same name, two explicit revisions. One incomplete, one with both viscosities.
    search.fill('QA AB same name')
    expect(lab.get_by_test_id('gl-B-empty')).to_be_visible()
    lab.get_by_role('button',name='Добавить по паспорту',exact=True).click()
    editor=lab.get_by_test_id('gl-B-editor')
    expect(editor.get_by_label('Марка',exact=True)).to_have_value('QA AB same name')
    editor.get_by_label('ν40, мм²/с',exact=True).fill('100')
    editor.get_by_label('NLGI',exact=True).select_option('2')
    editor.get_by_label('Загуститель',exact=True).fill('Synthetic QA thickener')
    editor.get_by_label('Паспорт / TDS / источник',exact=True).fill('Synthetic QA · revision missing nu100')
    editor.get_by_role('button',name='Сохранить ревизию и выбрать B',exact=True).click()
    expect(lab.get_by_test_id('gl-selected-B')).to_contain_text('revision missing nu100',timeout=30000)
    expect(b.get_by_test_id('gl-assessment-blocked-B')).to_contain_text('нет ν100')
    expect(b.get_by_test_id('gl-kappa-B')).to_have_text('Не задано')
    practical=b.get_by_test_id('gl-practical-B')
    expect(practical).to_be_visible()
    expect(practical.get_by_test_id('gl-practical-speed-B')).to_contain_text(re.compile(r'126[\s\u00a0\u202f]?000'))
    expect(practical.get_by_test_id('gl-practical-nu1-B')).to_be_visible()
    expect(practical.get_by_test_id('gl-practical-nu-B')).to_have_count(0)
    expect(practical.get_by_test_id('gl-practical-kappa-B')).to_have_count(0)
    expect(b.get_by_test_id('gl-passport-B')).to_contain_text('Synthetic QA thickener')
    expect(b.get_by_test_id('gl-passport-B')).to_contain_text('100')
    b.get_by_role('button',name='Показать поле',exact=True).click()
    expect(b.get_by_test_id('gl-passport-B')).to_be_focused()
    b.get_by_test_id('gl-assessment-blocked-B').scroll_into_view_if_needed()
    page.screenshot(path=str(output/f'ab-missing-{width}.png'))
    help_results.append(verify_ab_help(page,lab,b.get_by_role('button',name='Где искать в паспорте ↗',exact=True),'tds','Где искать вязкости в паспорте',output,str(width),offline=True))
    help_results.append(verify_ab_help(page,lab,lab.get_by_role('button',name='Как проверить совместимость ↗',exact=True),'compat','Что означает совместимость',output,str(width),escape=True,offline=True))
    assert not outside,outside
    help_results.append(verify_ab_help(page,lab,lab.get_by_test_id('gl-teach-help'),'teaching','Заполненный пример: от узла A/B до отчёта',output,str(width),escape=width==390,expand=width==1366,offline=True))
    assert {h['topic'] for h in help_results}=={'route','node','rpm','temperature','B','tds','compat','teaching'}
    lab.get_by_role('button',name='Совместимость по документу',exact=True).click()
    lab.get_by_label('Номер документа / протокол испытаний',exact=True).fill('Synthetic QA protocol only')
    expect(lab.get_by_test_id('gl-compatibility')).to_contain_text('Записано заявление')
    lab.get_by_role('button',name='Уточнить B по паспорту',exact=True).click()
    editor.get_by_label('ν100, мм²/с',exact=True).fill('11')
    editor.get_by_label('Паспорт / TDS / источник',exact=True).fill('Synthetic QA · revision with nu100')
    editor.get_by_role('button',name='Сохранить ревизию и выбрать B',exact=True).click()
    expect(lab.get_by_test_id('gl-selected-B')).to_contain_text('revision with nu100',timeout=30000)
    expect(b.get_by_test_id('gl-kappa-B')).not_to_have_text('Не задано')
    expect(lab.get_by_test_id('gl-compatibility')).to_have_text('Совместимость не подтверждена.')
    expect(lab.get_by_label('Номер документа / протокол испытаний',exact=True)).to_have_value('')
    search.fill('QA AB same name')
    matches=bcard.locator('.gl-ab-search-row')
    expect(matches).to_have_count(2)
    names=matches.get_by_role('button').all_text_contents()
    assert len(set(names))==2,names
    expect(matches.filter(has_text='revision missing nu100')).to_have_count(1)
    expect(matches.filter(has_text='revision with nu100')).to_have_count(1)
    page.screenshot(path=str(output/f'ab-two-revisions-{width}.png'))
    matches.filter(has_text='revision missing nu100').get_by_role('button').click()
    expect(b.get_by_test_id('gl-kappa-B')).to_have_text('Не задано')
    expect(lab.get_by_test_id('gl-compatibility')).to_have_text('Совместимость не подтверждена.')
    search.fill('QA AB same name')
    matches.filter(has_text='revision with nu100').get_by_role('button').click()
    expect(b.get_by_test_id('gl-kappa-B')).not_to_have_text('Не задано')
    verify_measurement_imports(page,lab,output,str(width))
    # Capture immutable L1, then change only local mode; the saved archive must not change.
    lab.get_by_role('button',name='Инженерный отчёт',exact=True).click()
    l1=lab.get_by_test_id('gl-l1-report')
    l1.get_by_test_id('gl-l1-prepare').click()
    expect(l1.get_by_test_id('gl-l1-snapshot')).to_be_visible(timeout=30000)
    l1.get_by_label('Название отчёта L1',exact=True).fill('QA AB original')
    help_results.append(verify_ab_help(page,lab,l1.get_by_test_id('gl-help-open-report'),'report','Инженерный отчёт L1',output,str(width),offline=True))
    expect(l1.get_by_label('Название отчёта L1',exact=True)).to_have_value('QA AB original')
    l1.get_by_test_id('gl-l1-save').click()
    row=l1.get_by_test_id('gl-l1-row').filter(has_text='QA AB original')
    expect(row).to_have_count(1,timeout=30000)
    with page.expect_download() as e:l1.get_by_test_id('gl-l1-json').click()
    e.value.save_as(str(output/'ab-l1-original.json'))
    original=(output/'ab-l1-original.json').read_bytes()
    obj=json.loads(original)
    assert obj['spec']['context']['operating']['rpm']==900
    assert obj['spec']['context']['operating']['temperature_C']==70
    assert 'n — ручной ввод' in obj['spec']['context']['source'] and 'T — ручной ввод' in obj['spec']['context']['source']
    assert 'не подтверждены измерением' in obj['spec']['context']['source']
    l1.get_by_label('Название отчёта L1',exact=True).fill('Другой заголовок QA')
    expect(l1.get_by_test_id('gl-l1-stale')).to_have_count(0)
    expect(l1.get_by_test_id('gl-l1-save')).to_be_enabled()
    open_lab_context(lab)
    temp.fill('75');expect(l1.get_by_test_id('gl-l1-stale')).to_have_count(0)
    apply.click()
    expect(l1.get_by_test_id('gl-l1-stale')).to_be_visible()
    expect(l1.get_by_test_id('gl-l1-save')).to_be_disabled()
    row.get_by_test_id('gl-l1-load').click()
    expect(l1.get_by_test_id('gl-l1-snapshot')).to_contain_text('Архивный снимок')
    with page.expect_download() as e:l1.get_by_test_id('gl-l1-json').click()
    e.value.save_as(str(output/'ab-l1-archive.json'))
    assert (output/'ab-l1-archive.json').read_bytes()==original
    verify_teaching_demo(page,lab,output,str(width))
    # Active L2 continues during typing. Cancel/confirm applies only the new
    # context, not a silent reset of typed geometry or scientific data.
    lab.get_by_test_id('gl-mode-L2').click()
    exp=lab.get_by_test_id('gl-experiment')
    exp.get_by_test_id('gl-demo').click()
    exp.get_by_test_id('gl-prepare').click()
    expect(exp).to_have_attribute('data-state','ready',timeout=20000)
    exp.get_by_test_id('gl-start').click()
    expect(exp).to_have_attribute('data-state','running',timeout=20000)
    lab.get_by_test_id('gl-teach-open').click()
    expect(lab.get_by_test_id('gl-teach-blocked')).to_contain_text('поставьте воспроизведение/опыт на паузу')
    expect(lab.get_by_test_id('gl-teaching-demo')).to_have_count(0)
    expect(exp).to_have_attribute('data-state','running')
    exp.get_by_label('Название наблюдения',exact=True).fill('Только заголовок QA')
    expect(exp).to_have_attribute('data-state','running')
    open_lab_context(lab)
    lab.get_by_role('button',name='Источники и привязка узла →',exact=True).click()
    expect(apply).to_be_disabled()
    expect(exp).to_have_attribute('data-state','running')
    lab.get_by_role('button',name='Скрыть источники узла',exact=True).click()
    rpm.fill('1200')
    expect(exp).to_have_attribute('data-state','running')
    expect(applied).to_contain_text('900 об/мин')
    dialogs=[]
    def reject(dialog):dialogs.append(dialog.message);dialog.dismiss()
    page.once('dialog',reject)
    apply.click()
    assert dialogs and 'Активный L2' in dialogs[-1],dialogs
    expect(applied).to_contain_text('900 об/мин')
    expect(exp).to_have_attribute('data-state','running')
    def accept(dialog):dialogs.append(dialog.message);dialog.accept()
    page.once('dialog',accept)
    apply.click()
    assert len(dialogs)==2
    expect(exp).to_have_attribute('data-state','empty',timeout=20000)
    expect(exp.get_by_test_id('gl-l2-context-change')).to_be_visible()
    expect(exp.get_by_test_id('gl-observation')).to_have_count(0)
    expect(applied).to_contain_text(re.compile(r'1[\s\u00a0\u202f]?200 об/мин'))
    exp.get_by_role('button',name='Ввод измеренных параметров',exact=True).click()
    expect(exp.get_by_label('Источник внутренней геометрии и начального слоя',exact=True)).to_have_count(0)
    expect(exp.get_by_label('Источник реологии A',exact=True)).to_have_count(0)
    expect(exp.get_by_label('Источник реологии B',exact=True)).to_have_count(0)
    expect(exp.get_by_test_id('gl-geometry-provenance')).to_contain_text('Ручной ввод')
    R=exp.get_by_label('Внутренний радиус слоя R, мм',exact=True)
    R.fill('50');exp.get_by_label('Начальная толщина h, мм',exact=True).fill('2')
    exp.get_by_test_id('gl-prepare').click()
    jump_lab_issue(exp,'gl-error','Длина участка B, мм')
    expect(R).to_have_value('50')
    expect(exp.get_by_label('Начальная толщина h, мм',exact=True)).to_have_value('2')
    page.screenshot(path=str(output/f'error-L2-{width}.png'))
    help_results.append(verify_ab_help(page,lab,exp.get_by_test_id('gl-help-open-L2'),'L2','Интерактивная физика L2: цилиндрический слой',output,str(width),escape=True,offline=True))
    expect(R).to_have_value('50')
    expect(exp.get_by_label('Начальная толщина h, мм',exact=True)).to_have_value('2')
    exp.get_by_test_id('gl-geometry-provenance').scroll_into_view_if_needed()
    page.screenshot(path=str(output/f'simplified-L2-{width}.png'))
    open_lab_context(lab)
    temp.fill('80');apply.click()
    expect(R).to_have_value('50')
    expect(exp.get_by_label('Начальная толщина h, мм',exact=True)).to_have_value('2')
    expect(exp.get_by_label('Температура T, °C',exact=True)).to_have_value('80')
    expect(exp.get_by_label('Обороты (со знаком), об/мин',exact=True)).to_have_value('1200')
    # Disposable source databases at both viewport sizes: first request lost
    # before commit, then an actual commit whose response is dropped.
    for fault in ('before','after'):
        exp.get_by_test_id('gl-demo').click()
        exp.get_by_test_id('gl-prepare').click()
        expect(exp).to_have_attribute('data-state','ready',timeout=20000)
        exp.get_by_test_id('gl-step').click()
        expect(exp).to_have_attribute('data-state','paused',timeout=20000)
        verify_l2_archive_save(page,exp,output,str(width)+'-'+fault,fault)
    # Return to the still-mounted source calculator. Neither common mode nor
    # the selected B replaces the original draft or its marked result.
    lab.get_by_test_id('gl-back').click()
    expect(page.get_by_test_id('calculator-only')).to_be_visible()
    expect(select).to_have_value('Q-SKF-SIDE')
    expect(q.get_by_test_id('simple-result-value')).to_have_text('41,4 г')
    expect(q.get_by_test_id('simple-compare-toggle')).to_have_attribute('aria-pressed','true')
    expect(q.get_by_test_id('quick-node-current')).to_have_text(node,use_inner_text=True)
    q.get_by_test_id('quick-grease-lab').click()
    expect(rpm).to_have_value('');expect(temp).to_have_value('')
    expect(lab.get_by_test_id('gl-selected-B')).to_have_count(0)
    verify_practical_lab(page,lab,output,width)
    verify_published_profiles(page,lab,output,width)
    verify_temperature_observations(page,lab,output,width)
    verify_thermal_profiles(page,lab,output,width)
    verify_rest_recovery(page,lab,output,width)
    verify_property_readiness(page,lab,output,width)
    lab.get_by_test_id('gl-back').click()
    verify_independent_planning(page,q,output,width)
    verify_session_planning_handoff(page,q,output,width)
    verify_persistent_planning_handoff(page,q,output,width)
    verify_nke_hint(page,q,output,width)
    # The full source suite retains 89/11, Pen/L1/v6, and UX 6/11 separately.
    (output/'ab-actions.json').write_text(json.dumps(actions,ensure_ascii=False,indent=2),encoding='utf-8')
    (output/'ab-pass1.json').write_text(json.dumps({'status':'success','viewport':[width,height],'working_actions_A':count_A,'working_actions_AB':count_AB,'synthetic':True,'kappa_A':kappa_A,'kappa_B':kappa_B,'help':help_results,'external_requests_during_help':outside,'mode_explicit':True,'source_field_removed':True,'numeric_equivalence_no_dirty':True,'metadata_preserved_running_L2':True,'missing_nu100':True,'revisions_distinct':True,'B_compat_cleared':True,'L1_stale':True,'L1_archive_identity':True,'L2_confirm':True,'L2_draft_preserved':True,'source_unchanged':True},ensure_ascii=False,indent=2),encoding='utf-8')
    print(f'Laboratory A/B pass1 {width}x{height}: PASS; A {count_A}; A/B {count_AB}',flush=True)



def verify_quick_evidence_tables(q,width):
    """The two exact tables retain semantic rows and readable field groups."""
    measured={}
    for testid in ('quick-input-table','guide-fields'):
        table=q.get_by_test_id(testid)
        expect(table).to_be_visible()
        data=table.evaluate("""el=>{
          const rect=n=>{const r=n.getBoundingClientRect();return {left:r.left,right:r.right,top:r.top,bottom:r.bottom,width:r.width}};
          const box=rect(el),wrap=el.parentElement;
          return {width:innerWidth,display:getComputedStyle(el).display,box,
            wrapClient:wrap.clientWidth,wrapScroll:wrap.scrollWidth,
            rows:[...el.tBodies[0].rows].map(r=>({box:rect(r),display:getComputedStyle(r).display,
              cells:[...r.cells].map(c=>({box:rect(c),client:c.clientWidth,scroll:c.scrollWidth,
                label:c.querySelector('.quick-evidence-label')?getComputedStyle(c.querySelector('.quick-evidence-label')).display:null,
                text:c.textContent.trim()}))}))};
        }""")
        assert data['width']==width and data['rows'],data
        assert data['wrapScroll']<=data['wrapClient']+1,data
        assert data['box']['left']>=-1 and data['box']['right']<=width+1,data
        assert data['display']==('block' if width<=600 else 'table'),data
        for row in data['rows']:
            assert len(row['cells'])==3,row
            cells=row['cells']
            assert all(c['text'] and c['scroll']<=c['client']+1 for c in cells),row
            if width<=600:
                assert row['display']=='grid',row
                assert all(c['box']['width']>=row['box']['width']-22 for c in cells),row
                assert abs(cells[0]['box']['left']-cells[1]['box']['left'])<=1,row
                assert abs(cells[1]['box']['left']-cells[2]['box']['left'])<=1,row
                assert cells[1]['box']['top']>=cells[0]['box']['bottom']-1 and cells[2]['box']['top']>=cells[1]['box']['bottom']-1,row
                assert all(c['label']=='block' for c in cells[1:]),row
            else:
                assert row['display']=='table-row',row
                assert all(c['label']=='none' for c in cells[1:]),row
        measured[testid]={'rows':len(data['rows']),'layout':'stacked' if width<=600 else 'table',
                          'full_width_cells':width<=600,'no_overflow':True}
    return measured


def engineer_4g_quick_scenario(page,output,width,height):
    """Actual default quick UI, on its own disposable DB. Formula-only results."""
    assert_calculator_entry(page)
    assert page.evaluate('innerWidth')==width and page.evaluate('innerHeight')==height
    q=page.get_by_test_id('simple-calculator')
    select=q.get_by_label('Методика калькулятора',exact=True)
    before=teaching_readonly_rpc(page,'backup.export')
    assert before['ok'],before
    evidence={};evidence_layout={}
    def field(key,shared=False):
        return q.locator((' [data-simple-input="' if shared else ' [data-simple-local="').strip()+key+'"] input')
    def put(key,value,shared=False):
        field(key,shared).fill(str(value))
    def choice(key,value):
        q.locator('[data-simple-local="'+key+'"] select').select_option(value)
    def calculate(status,value=None,unit=None,note=None):
        q.get_by_role('button',name='Рассчитать',exact=True).click()
        result=q.get_by_test_id('simple-result')
        expect(result).to_have_attribute('data-status',status,timeout=20000)
        actual=result.get_by_test_id('simple-result-value')
        if value is None:
            expect(actual).to_have_text('—')
            expect(q.get_by_test_id('simple-compare-toggle')).to_have_count(0)
            if note:expect(result).to_contain_text(note)
        else:
            expect(result).to_contain_text('Применимость к реальному узлу не подтверждена')
            text=actual.inner_text()
            assert unit and text.endswith(unit),(text,unit)
            numeric=text[:-len(unit)].replace(' ','').replace('\u00a0','').replace('\u202f','').replace(',','.')
            assert math.isclose(float(numeric),value,rel_tol=0,abs_tol=1e-6),(text,value)
        return {'method':select.input_value(),'status':status,'shown':actual.inner_text(),'value':value}
    def shot(name,anchor=None):
        target=anchor if anchor is not None else q.get_by_test_id('simple-result')
        target.scroll_into_view_if_needed()
        box=target.bounding_box()
        assert box and box['x']>=-1 and box['x']+box['width']<=width+1,(name,box,width)
        page.screenshot(path=str(output/(name+'.png')))
    def clear_and_check(key):
        put(key,'')
        expect(q.get_by_test_id('simple-result')).to_have_count(0)
        expect(q.get_by_test_id('simple-compare-toggle')).to_have_count(0)
    # Exact catalogue SNL selection does not authorize or insert free volumes.
    choose_calculator_method(select,'Q-SKF-SIDE')
    front=q.get_by_test_id('quick-node-picker')
    front.get_by_label('Найти узел или подшипник').fill('SNL 520-617')
    front.locator('[data-node-choice="SKF:SNL520_617__B22220_E:TSN220L_SNL520_617_100"]').click()
    expect(q.get_by_test_id('quick-node-current')).to_contain_text('SNL 520-617')
    expect(q.get_by_test_id('quick-node-current')).to_contain_text('22220 E')
    calculator_pane(page,'grease')
    g=q.get_by_test_id('quick-material')
    g.get_by_label('Поиск смазки в калькуляторе').fill('Shell Gadus S2 V100 2')
    g.get_by_test_id('quick-grease-apply-return').click()
    expect(q.get_by_test_id('quick-material-summary')).to_contain_text('Shell Gadus S2 V100 2')
    confirm_fixture_service_route(q,'side')
    evidence['snl_dose']=calculate('arithmetic',41.4,'г')
    q.get_by_test_id('simple-compare-toggle').click()
    choose_calculator_method(select,'Q-SKF-RING')
    confirm_fixture_service_route(q,'ring')
    evidence['snl_ring_dose']=calculate('arithmetic',16.56,'г')
    confirm_fixture_service_route(q,'side')
    for mid,expected in [('Q-HOUSING-SIDE',144),('Q-HOUSING-RING',117)]:
        choose_calculator_method(select,mid)
        proper='side' if mid=='Q-HOUSING-SIDE' else 'ring'
        confirm_fixture_service_route(q,proper)
        expect(field('density',True)).to_have_value('0.9')
        expect(field('bearing_volume')).to_have_value('')
        expect(field('housing_volume')).to_have_value('')
        expect(q.get_by_test_id('housing-capacity-card')).to_have_attribute('data-applied','false')
        unknown=calculate('missing_input',note='Свободный объём подшипника')
        shot(mid+'-unknown')
        put('bearing_volume',100)
        one=calculate('missing_input',note='Свободная полость корпуса')
        put('housing_volume',150)
        known=calculate('arithmetic',expected,'г')
        evidence_layout[mid]=verify_quick_evidence_tables(q,width)
        shot(mid+'-synthetic')
        # A visible valid result must be revoked immediately under an
        # incompatible/unknown future route or unknown serviceability.
        service=q.get_by_test_id('mechanic-service-check')
        route=service.get_by_label('Путь подачи для обслуживания',exact=True)
        served=service.get_by_label('Обслуживаемость для обслуживания',exact=True)
        for control,value in [(route,'ring' if proper=='side' else 'side'),(route,'unknown'),(served,'unknown')]:
            control.select_option(value)
            q.get_by_role('button',name='Рассчитать',exact=True).click()
            guarded=q.get_by_test_id('simple-result')
            expect(guarded).to_have_attribute('data-status','arithmetic')
            expect(guarded.get_by_test_id('simple-result-value')).to_have_text('Заправка не назначена')
            expect(guarded.get_by_test_id('mechanic-dose-blocked')).to_be_visible()
            expect(guarded.get_by_role('button',name='В полный расчёт и паспорт',exact=True)).to_have_count(0)
            expect(guarded.get_by_test_id('quick-open-stand')).to_have_count(0)
            expect(q.get_by_test_id('quick-input-table')).to_have_count(0)
            expect(field('bearing_volume')).to_have_value('100')
            expect(field('housing_volume')).to_have_value('150')
            shot(mid+'-blocked-'+value)
            confirm_fixture_service_route(q,proper)
        evidence[mid+'-route_guard']=True
        if mid=='Q-HOUSING-RING':
            # Real save/reload over the disposable database, not new input.
            route.select_option('unknown')
            q.get_by_role('button',name='Рассчитать',exact=True).click()
            expect(q.get_by_test_id('simple-result-value')).to_have_text('Заправка не назначена')
            expect(q.get_by_test_id('quick-draft-autosave')).to_have_attribute('data-state','saved',timeout=45000)
            page.reload()
            assert_calculator_entry(page)
            expect(select).to_have_value(mid)
            expect(route).to_have_value('unknown')
            expect(q.get_by_test_id('simple-result-value')).to_have_text('Заправка не назначена')
            expect(q.get_by_role('button',name='В полный расчёт и паспорт',exact=True)).to_have_count(0)
            expect(field('bearing_volume')).to_have_value('100')
            expect(field('housing_volume')).to_have_value('150')
            shot('DEV131-restored-fill-guard')
            confirm_fixture_service_route(q,proper)
            evidence['restored_fill_guard']=True
        clear_and_check('housing_volume')
        missing_again=calculate('missing_input',note='Свободная полость корпуса')
        evidence[mid]={'unknown':unknown,'one_volume':one,'synthetic':known,
                       'cleared':missing_again,'volumes_cm3':[100,150],'density_g_cm3':.9,
                       'scope':'manual_synthetic_not_oem_volume'}
        confirm_fixture_service_route(q,'side')
        choose_calculator_method(select,'Q-SKF-SIDE')
        expect(q.get_by_test_id('simple-result')).to_have_attribute('data-status','arithmetic')
        expect(q.get_by_test_id('simple-result-value')).to_have_text('41,4 г')
    # A new task has an explicit scope selection, not the previous formula.
    choose_calculator_task(q,'fill')
    expect(q.get_by_test_id('dev131-await-method')).to_be_visible()
    expect(q.get_by_test_id('simple-formula')).to_have_count(0)
    expect(q.get_by_test_id('simple-result-value')).to_have_count(0)
    q.get_by_role('group',name='Что заправляем',exact=True).get_by_role('button',name='Норма OEM',exact=True).click()
    expect(select.locator('option[value=Q-OEM-INITIAL]')).to_have_count(1)
    expect(select.locator('option[value=Q-FILL]')).to_have_count(0)
    choose_calculator_method(select,'Q-OEM-INITIAL')
    table=q.get_by_test_id('dev131-oem-table')
    expect(table).to_contain_text('390 г')
    expect(table).to_contain_text('630 г')
    expect(field('value')).to_have_value('')
    put('value',630)
    evidence['oem_input']=calculate('arithmetic',630,'г')
    expect(q.get_by_test_id('simple-result-status')).to_contain_text('источник OEM не подтверждён')
    expect(q.get_by_test_id('dev131-oem-provenance')).to_contain_text('Введено пользователем')
    shot('DEV131-OEM-table',table)
    # Dev6: distinguish a bearing-only fill from a declared five-zone balance.
    choose_calculator_method(select,'Q-FILL')
    expect(q.get_by_test_id('partial-node-scope')).to_be_visible()
    q.get_by_role('button',name='Рассчитать узел целиком по зонам',exact=True).click()
    expect(select).to_have_value('Q-ASSEMBLY-FILL')
    expect(q.get_by_test_id('fill-mode')).to_have_attribute('data-mode','zones')
    for key,value in dict(bearing_volume=200,bearing_fraction=100,housing_left_volume=400,
        housing_left_fraction=35,housing_right_volume=600,housing_right_fraction=40,
        seal_left_volume=12,seal_left_fraction=100,seal_right_fraction=100).items():
        put(key,value)
    q.locator('[data-simple-local="zones_reference"] input,[data-simple-local="zones_reference"] textarea').fill('QA five distinct cavities, not measured OEM geometry')
    choice('zones_confirmed','yes')
    evidence['assembly_unknown']=calculate('missing_input',note='все зоны')
    put('seal_right_volume',8)
    evidence['assembly_detailed']=calculate('arithmetic',540,'г')
    expect(q.get_by_test_id('dev13-zone-inputs').locator('tbody tr')).to_have_count(5)
    expect(q.get_by_test_id('dev13-zone-balance').locator('tbody tr')).to_have_count(5)
    expect(q.get_by_test_id('dev13-zone-balance')).to_be_visible()
    balance=q.get_by_test_id('assembly-balance')
    expect(balance).to_have_attribute('data-balance-status','complete_balance')
    expect(balance.get_by_test_id('assembly-balance-zone')).to_have_count(5)
    expect(balance.get_by_test_id('assembly-balance-totals')).to_contain_text('620')
    expect(q.get_by_test_id('quick-scene')).to_have_attribute('data-housing-fill','')
    shot('assembly-five-zones',balance)
    put('housing_left_fraction',40)
    evidence['assembly_equal_housing']=calculate('arithmetic',558,'г')
    expect(q.get_by_test_id('quick-scene')).to_have_attribute('data-housing-fill','40')
    put('seal_right_volume','')
    evidence['assembly_missing_again']=calculate('missing_input',note='все зоны')
    # STLE: a blank peak is not zero. Its missing input must not invalidate
    # the independent SKF dose on exactly the same geometry/material.
    choose_calculator_method(select,'T-STLE-CATEGORIES')
    expect(field('bore_mm',True)).to_have_value('100')
    expect(field('outer_mm',True)).to_have_value('180')
    expect(q.locator('[data-simple-input="family"] select')).to_have_value('spherical')
    put('rpm',900,True);put('housing_temp',60)
    choice('dust','heavy_nonabrasive');choice('moisture','below80');choice('orientation','horizontal')
    expect(field('peak_vibration')).to_have_value('')
    stle={'unknown':calculate('missing_input',note='не RMS'),'explicit_peaks':[]}
    shot('STLE-unknown')
    for peak,value in [(0,808.8888888888889),(5.079,808.8888888888889),
                       (5.08,485.3333333333333),(10.159,485.3333333333333),(10.16,242.66666666666666)]:
        put('peak_vibration',peak)
        stle['explicit_peaks'].append({'peak_mm_s':peak,**calculate('arithmetic',value,'ч')})
        if peak==0:shot('STLE-explicit-zero')
        if peak==5.08:
            evidence_layout['STLE']=verify_quick_evidence_tables(q,width)
            shot('STLE-boundary')
    q.get_by_test_id('simple-compare-toggle').click()
    clear_and_check('peak_vibration')
    stle['cleared']=calculate('missing_input',note='не RMS')
    calculator_pane(page,'compare')
    dose=q.locator('[data-testid="simple-compare-row"][data-method-id="Q-SKF-SIDE"]')
    stale=q.locator('[data-testid="simple-compare-row"][data-method-id="T-STLE-CATEGORIES"]')
    expect(dose).to_have_attribute('data-state','current')
    expect(dose.get_by_test_id('simple-compare-value')).to_have_text('41,4 г')
    expect(stale).to_have_attribute('data-state','stale')
    expect(stale.get_by_test_id('simple-compare-value')).to_have_count(0)
    shot('STLE-independent-dose',dose)
    stle['independent_dose_current']=True;stle['cleared_comparison_stale']=True
    evidence['stle']=stle
    # Distinct synthetic sealed-bearing context. Do not select an open 6205
    # from the catalogue or treat an arithmetic result as a sealed OEM proof.
    calculator_pane(page,'node')
    q.get_by_label('Объект смазывания',exact=True).select_option('bare')
    manual=q.get_by_test_id('quick-manual')
    manual.get_by_label('Обозначение для 3D',exact=True).fill('6205-2RS QA')
    manual.get_by_label('Тип для 3D',exact=True).select_option('ball')
    manual.get_by_label('3D: d, мм',exact=True).fill('25')
    manual.get_by_label('3D: D, мм',exact=True).fill('52')
    manual.get_by_label('3D: ширина, мм',exact=True).fill('15')
    calculator_pane(page,'method')
    picker=q.get_by_test_id('method-picker')
    q.get_by_test_id('mechanic-service-check').get_by_label('Исполнение для обслуживания',exact=True).select_option('sealed')
    q.get_by_test_id('mechanic-service-check').get_by_label('Обслуживаемость для обслуживания',exact=True).select_option('no')
    open_method_refinement(picker)
    picker.get_by_label('Поиск в калькуляторе',exact=True).fill('Q-SKF-SIDE')
    method_fit_filter(picker,'different')
    wrong=picker.locator('[data-testid="method-fit-row"][data-method-id="Q-SKF-SIDE"]')
    expect(wrong).to_have_attribute('data-fit','different')
    expect(wrong).to_contain_text('Метод требует открытого исполнения')
    shot('sealed-open-method-conflict',wrong)
    calculator_pane(page,'calc')
    closed={}
    for mid,expected in [('L-NSK-GENERAL',22387.21138568338),
                         ('L-NSK-WIDE',41209.751909733044),('L-JTEKT',17278.259805078626)]:
        choose_calculator_method(select,mid)
        put('rpm',1800,True);put('temperature_c',70,True)
        if mid.startswith('L-NSK'):put('nmax',10000)
        expect(field('load_ratio')).to_have_value('')
        note='P/C' if mid.startswith('L-NSK') else 'Pr/Cr'
        unknown=calculate('missing_input',note=note)
        shot(mid+'-unknown-load')
        put('load_ratio',0)
        if mid=='L-NSK-WIDE':
            wrong_oil=calculate('out_of_domain',note='базовое масло не соответствует')
            calculator_pane(page,'grease')
            g.get_by_label('Поиск смазки в калькуляторе').fill('SKF LGLT 2')
            g.get_by_test_id('quick-grease-apply-return').click()
            expect(q.get_by_test_id('quick-material-summary')).to_contain_text('SKF LGLT 2')
            evidence['nsk_wrong_base_oil']=wrong_oil
        zero=calculate('arithmetic',expected,'ч')
        evidence_layout[mid]=verify_quick_evidence_tables(q,width)
        shot(mid+'-explicit-zero')
        clear_and_check('load_ratio')
        cleared=calculate('missing_input',note=note)
        closed[mid]={'unknown':unknown,'explicit_zero':zero,'cleared':cleared}
    choose_calculator_method(select,'L-NACHI')
    put('nmax',10000);put('r_limit',1);put('temperature_limit',100)
    closed['L-NACHI']=calculate('arithmetic',14876.473740795,'ч')
    evidence_layout['L-NACHI']=verify_quick_evidence_tables(q,width)
    shot('NACHI-formula-only')
    closed['open_method_conflict_in_picker']=True
    evidence['closed']=closed
    # Quick edits intentionally autosave. The production archives/catalog
    # must stay byte-for-byte identical; never demand an unchanged draft
    # from an editing scenario.
    expect(q.get_by_test_id('quick-draft-autosave')).to_have_attribute('data-state','saved',timeout=45000)
    saved=teaching_readonly_rpc(page,'quick.draft.recovery.get')
    assert saved['ok'],saved
    draft=saved['result']['entry']['draft']
    assert draft['id']=='L-NACHI',draft['id']
    for mid in ('L-NSK-GENERAL','L-NSK-WIDE','L-JTEKT'):
        assert draft['local'][mid].get('load_ratio') is None,mid
    assert draft['local']['T-STLE-CATEGORIES'].get('peak_vibration') is None
    assert teaching_readonly_rpc(page,'backup.export')==before
    (output/'engineer-4g-ui.json').write_text(json.dumps({
        'status':'success','viewport':[width,height],'scope':'quick_formula_only_synthetic_ui',
        'renderer_transport':'installed_stdio' if page.evaluate("'__TAURI_INTERNALS__' in window") else 'source_http',
        'archive_backup_equal':True,'quick_draft_saved':True,'missing_not_zero':True,
        'production_approved':False,'physical_offline_amd_test':False,'checks':evidence,'evidence_layout':evidence_layout
    },ensure_ascii=False,indent=2),encoding='utf-8')
    print(f'4G.2 quick GUI {width}x{height}: PASS; SNL/closed/STLE, missing not zero, unchanged archives',flush=True)



def alternative_planning_scenario(page,output,width,height,phase='source'):
    """Exact ring/checked SKF pair; synthetic inputs, no manufacturing approval.

    Source runs use reload; installed runs use three separate EXE/worker
    launches on the same isolated quick draft. No modification of archives.
    """
    assert phase in ('source','prepare','resume','final')
    assert_calculator_entry(page)
    assert page.evaluate('innerWidth')==width and page.evaluate('innerHeight')==height
    renderer='installed_stdio' if page.evaluate("'__TAURI_INTERNALS__' in window") else 'source_http'
    if phase!='source':assert renderer=='installed_stdio'
    q=page.get_by_test_id('simple-calculator')
    select=q.get_by_label('Методика калькулятора',exact=True)
    before=teaching_readonly_rpc(page,'backup.export')
    assert before['ok']
    archive_sha=hashlib.sha256(json.dumps(before,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False).encode('utf-8')).hexdigest()
    def saved():
        expect(q.get_by_test_id('quick-draft-autosave')).to_have_attribute('data-state','saved',timeout=45000)
        response=teaching_readonly_rpc(page,'quick.draft.recovery.get')
        assert response['ok'] and response['result']['entry']
        return response['result']['entry']
    def write(name,data):
        (output/name).write_text(json.dumps({
            'status':'success','viewport':[width,height],'renderer_transport':renderer,
            'archive_sha256':archive_sha,'production_approved':False,**data
        },ensure_ascii=False,indent=2),encoding='utf-8')
    def read(stage,name):
        folder=output if phase=='source' else output.parent/stage
        data=json.loads((folder/name).read_text(encoding='utf-8'))
        assert data['status']=='success' and data['renderer_transport']==renderer
        assert data['viewport']==[width,height] and data['archive_sha256']==archive_sha
        return data
    def reload_plan():
        saved();page.reload();assert_calculator_entry(page)
        expect(select).to_have_value('PLAN-AUTO')
    def field(key,shared=False):
        return q.locator(('[data-simple-input="' if shared else '[data-simple-local="')+key+'"] input')
    def put(key,value,shared=False):
        field(key,shared).fill(str(value))
    def choice(key,value):
        q.locator('[data-simple-local="'+key+'"] select').select_option(value)
    def run(mid,status,value=None,unit=None,guarded=False):
        choose_calculator_method(select,mid)
        q.get_by_role('button',name='Рассчитать',exact=True).click()
        result=q.get_by_test_id('simple-result')
        expect(result).to_have_attribute('data-status',status,timeout=20000)
        shown=result.get_by_test_id('simple-result-value')
        if value is None:
            expect(shown).to_have_text('—')
            expect(q.get_by_test_id('simple-compare-toggle')).to_have_count(0)
        else:
            assert unit is not None
            value_text=shown.inner_text().strip()
            if guarded:
                assert value_text=='Доза не назначена',(mid,value_text)
                teaching=result.get_by_test_id('mechanic-teaching-only')
                teaching.locator('summary').click()
                value_text=teaching.locator('p').inner_text().split('. Число получено',1)[0]
            assert value_text.endswith(unit),(mid,value_text,unit)
            numeric=re.sub(r'\s','',value_text[:-len(unit)]).replace(',','.')
            assert math.isclose(float(numeric),value,rel_tol=0,abs_tol=1e-6),(mid,value_text,value)
        return result
    def route(value,prepare=False):
        calculator_pane(page,'method')
        picker=q.get_by_test_id('method-picker')
        if prepare:
            q.get_by_test_id('mechanic-service-check').get_by_label('Исполнение для обслуживания',exact=True).select_option('open')
            q.get_by_test_id('mechanic-service-check').get_by_label('Обслуживаемость для обслуживания',exact=True).select_option('yes')
        control=q.get_by_test_id('mechanic-service-check').get_by_label('Путь подачи для обслуживания',exact=True)
        control.select_option(value)
        expect(control).to_have_value(value)
        calculator_pane(page,'calc')
    def remember(key,mid):
        q.get_by_test_id('handoff-use-'+mid).click()
        button=q.get_by_test_id('handoff-remember-'+key)
        expect(button).to_be_enabled(timeout=20000);button.click()
        expect(q.get_by_test_id('handoff-recovery-'+key)).to_have_attribute('data-state','active')
    def verified(key):
        expect(q.get_by_test_id('handoff-recovery-'+key)).to_have_attribute('data-state','verified',timeout=45000)
    def restore(key,shown):
        verified(key)
        q.get_by_test_id('handoff-restore-'+key).click()
        expect(q.get_by_test_id('plan-linked-'+key)).to_contain_text(shown)
    def feed(value):
        card=q.get_by_test_id('partial-card-feed')
        if value is None:
            expect(card).to_have_attribute('data-state','unavailable')
        else:
            expect(card).to_have_attribute('data-state','ready')
            actual=q.get_by_test_id('partial-value-feed').get_attribute('data-value')
            assert math.isclose(float(actual),value,rel_tol=1e-12),(actual,value)
    def shot(name,anchor='planning-handoff'):
        el=q.get_by_test_id(anchor);el.scroll_into_view_if_needed()
        box=el.bounding_box()
        assert box and box['x']>=-1 and box['x']+box['width']<=width+1,(name,box,width)
        page.screenshot(path=str(output/(name+'.png')))
    def empty():
        for key in ('dose','interval'):
            expect(q.get_by_test_id('handoff-recovery-'+key)).to_have_count(0)
            expect(q.get_by_test_id('plan-linked-'+key)).to_have_count(0)
            expect(field(key)).to_have_value('')
        feed(None)
        assert not saved()['draft'].get('planningIntents')
    def pair():
        d=saved()['draft'];intents=d['planningIntents']
        assert intents['version']==1 and intents['dose']['mid']=='Q-SKF-RING' and intents['interval']['mid']=='T-SKF-CHECKED'
        assert intents['dose']['basis']=='open:ring' and intents['interval']['basis']=='T-SKF-CHECKED'
        assert intents['dose']['value']==16.56 and intents['interval']['value']==1000
        assert intents['dose']['catalogue']==intents['interval']['catalogue']
        assert all(re.fullmatch(r'[0-9a-f]{64}',v) for v in intents['dose']['catalogue'].values())
        for key in ('dose','interval'):
            ctx=intents[key]['context']
            assert ctx['selectedBearing']['id']=='quick-cad-bearing:SKF:SNL520_617__B22220_EK:TSN520L_SNL520_617_90'
            assert ctx['greaseProfile']['name']=='Shell Gadus S2 V220 2'
            assert ctx['fitConditions']['route']=='ring' and ctx['fitConditions']['serviceable']=='yes'
            assert ctx['shared']['rpm']==500 and ctx['shared']['temperature_c']==70
            assert 'objectRevision' not in ctx
            assert d['local']['PLAN-AUTO'].get(key) is None
        return intents
    if phase in ('source','prepare'):
        expect(select).to_have_value('Q-SKF-SIDE')
        expect(q.get_by_test_id('quick-node-current')).to_have_count(0)
        front=q.get_by_test_id('quick-node-picker')
        front.get_by_label('Найти узел или подшипник').fill('SNL 520-617')
        front.locator('[data-node-choice="SKF:SNL520_617__B22220_EK:TSN520L_SNL520_617_90"]').click()
        calculator_pane(page,'grease')
        material=q.get_by_test_id('quick-material')
        material.get_by_label('Поиск смазки в калькуляторе').fill('Shell Gadus S2 V220 2')
        material.get_by_test_id('quick-grease-apply-return').click()
        route('ring',prepare=True)
        choose_calculator_method(select,'T-SKF-CHECKED')
        put('rpm',500,True);put('temperature_c',70,True)
        for key,value in [('nmax',3000),('base_interval',1000),('environment_factor',1)]:put(key,value)
        for key,value in [('row','srb_213_222_238_239'),('ring_rotation','inner'),
                          ('orientation','horizontal'),('cold_extension','no'),('cage_reduction','no')]:choice(key,value)
        expect(field('c_p')).to_have_value('')
        run('T-SKF-CHECKED','missing_input')
        shot('alternative-missing-load','simple-result')
        put('c_p',15)
        run('T-SKF-CHECKED','arithmetic',1000,'ч')
        run('Q-SKF-RING','arithmetic',16.56,'г')
        choose_calculator_method(select,'PLAN-AUTO')
        for key,value in [('operating_hours',8000),('cartridge',120),('stroke',1.2)]:put(key,value)
        expect(field('dose')).to_have_value('');expect(field('interval')).to_have_value('')
        remember('dose','Q-SKF-RING');remember('interval','T-SKF-CHECKED')
        feed(16.56/1000)
        run('PLAN-AUTO','arithmetic',16.56/1000,'г/ч')
        expect(q.get_by_role('button',name='В полный расчёт и паспорт',exact=True)).to_have_count(0)
        intents=pair()
        entry=saved()
        shot('alternative-prepared')
        assert teaching_readonly_rpc(page,'backup.export')==before
        write('alternative-prepared.json',{'intents':intents,'entry_sha256':entry['sha256'],
              'missing_load_blocked':True,'archive_backup_equal':True})
        if phase=='prepare':return
        reload_plan()
    if phase in ('source','resume'):
        prepared=read('prepare','alternative-prepared.json')
        expect(select).to_have_value('PLAN-AUTO')
        assert pair()==prepared['intents']
        for key in ('dose','interval'):
            verified(key)
            expect(q.get_by_test_id('plan-linked-'+key)).to_have_count(0)
            expect(field(key)).to_have_value('')
        feed(None);expect(q.get_by_test_id('quick-stale-result')).to_be_visible()
        shot('alternative-proposals')
        # Manual interval must not be overwritten. Restore dose separately.
        put('interval',900);verified('interval')
        expect(q.get_by_test_id('handoff-restore-interval')).to_be_disabled()
        restore('dose','16,56')
        expect(field('interval')).to_have_value('900');feed(16.56/900)
        put('interval','');restore('interval','1 000');feed(16.56/1000)
        expect(q.get_by_test_id('simple-result')).to_have_count(0)
        shot('alternative-restored')
        run('PLAN-AUTO','arithmetic',16.56/1000,'г/ч')
        expect(q.get_by_role('button',name='В полный расчёт и паспорт',exact=True)).to_have_count(0)
        d=saved()['draft'];snap=d['savedResults']['PLAN-AUTO']
        assert snap['reason'].startswith('Перенос действовал')
        assert math.isclose(snap['value'],16.56/1000,rel_tol=1e-12)
        assert {x['key']:x['mid'] for x in json.loads(snap['context'])[-1]['sessionPlanning']}=={'dose':'Q-SKF-RING','interval':'T-SKF-CHECKED'}
        assert d['local']['PLAN-AUTO'].get('dose') is None and d['local']['PLAN-AUTO'].get('interval') is None
        # Change only a local load input. The separate ring dose remains.
        choose_calculator_method(select,'T-SKF-CHECKED');put('c_p',14)
        choose_calculator_method(select,'PLAN-AUTO')
        expect(q.get_by_test_id('handoff-recovery-interval')).to_have_count(0)
        expect(q.get_by_test_id('plan-linked-interval')).to_have_count(0)
        expect(q.get_by_test_id('plan-linked-dose')).to_contain_text('16,56')
        feed(None);shot('alternative-load-revoked')
        choose_calculator_method(select,'T-SKF-CHECKED');put('c_p',15)
        choose_calculator_method(select,'PLAN-AUTO')
        remaining=saved()['draft']['planningIntents']
        assert remaining['dose']['mid']=='Q-SKF-RING' and remaining.get('interval') is None
        reload_plan()
        verified('dose')
        expect(q.get_by_test_id('handoff-recovery-interval')).to_have_count(0)
        restore('dose','16,56')
        run('T-SKF-CHECKED','arithmetic',1000,'ч')
        choose_calculator_method(select,'PLAN-AUTO');remember('interval','T-SKF-CHECKED')
        pair();feed(16.56/1000)
        # Shared route change invalidates both. Formula-only ring arithmetic
        # can still be displayed, but must never become a linked source.
        route('side')
        empty()
        run('Q-SKF-RING','arithmetic',16.56,'г',guarded=True)
        choose_calculator_method(select,'PLAN-AUTO')
        expect(q.get_by_test_id('handoff-use-Q-SKF-RING')).to_have_count(0)
        empty();shot('alternative-incompatible-route')
        route('ring');empty()
        assert teaching_readonly_rpc(page,'backup.export')==before
        write('alternative-resumed.json',{'initial_entry_sha256':prepared['entry_sha256'],
              'actual_restart':phase=='resume','exact_intents_after_restart':True,'explicit_replay':True,
              'manual_priority':True,'load_revokes_interval_only':True,'load_restore_does_not_revive':True,
              'route_revokes_both':True,'incompatible_ring_formula_not_linkable':True,
              'return_to_ring_no_revive':True,'archive_backup_equal':True,
              'passport_transfer_absent':True})
        if phase=='resume':return
        reload_plan()
    if phase in ('source','final'):
        resumed=read('resume','alternative-resumed.json')
        assert resumed['exact_intents_after_restart'] and resumed['return_to_ring_no_revive']
        expect(select).to_have_value('PLAN-AUTO')
        empty();expect(q.get_by_test_id('simple-compare-toggle')).to_have_count(0)
        shot('alternative-final')
        assert teaching_readonly_rpc(page,'backup.export')==before
        write('alternative-final.json',{'actual_restart':phase=='final',
              'revoked_intents_absent':True,'archive_backup_equal':True})
        print(f'Alternative SKF planning {width}: PASS; ring/checked, explicit recovery, load and route revocation',flush=True)


def mechanic_clean_start(page,output,width,height):
    """Task-first acceptance on an isolated draft; all physical inputs are QA fixtures."""
    assert_calculator_entry(page)
    q=page.get_by_test_id('simple-calculator')
    select=q.get_by_label('Методика калькулятора',exact=True)
    front=q.get_by_test_id('quick-node-picker')
    tasks=q.get_by_test_id('mechanic-task')
    service=q.get_by_test_id('mechanic-service-check')
    served=service.get_by_label('Обслуживаемость для обслуживания',exact=True)
    route=service.get_by_label('Путь подачи для обслуживания',exact=True)
    construction=service.get_by_label('Исполнение для обслуживания',exact=True)
    before=teaching_readonly_rpc(page,'backup.export')
    assert before['ok']
    expect(front.get_by_test_id('quick-node-current')).to_have_count(0)
    def task(key):
        choose_calculator_task(q,key)
    def recommended(mid):
        row=q.get_by_test_id('mechanic-context').locator('[data-method-id="'+mid+'"]')
        # A non-primary recommendation requires explicit disclosure, never a method switch.
        if not row.is_visible():
            toggle=q.get_by_test_id('dev110-alternative-toggle')
            expect(toggle).to_have_attribute('aria-expanded','false')
            toggle.click()
        expect(row).to_be_visible()
        already_active=select.input_value()==mid and row.get_attribute('data-current')=='true'
        if already_active:
            expect(row).to_have_attribute('aria-current','true')
            row.get_by_role('button',name='К расчёту',exact=True).click()
        else:
            row.get_by_role('button',name='Выбрать',exact=True).click()
        expect(select).to_have_value(mid)
        expect(row).to_have_attribute('data-current','true')
        expect(row.get_by_role('button',name='К расчёту',exact=True)).to_be_visible()
    def pick(term,key):
        front.get_by_label('Найти узел или подшипник').fill(term)
        front.locator('[data-node-choice="'+key+'"]').click()
        expect(served).to_have_value('unknown')
        expect(route).to_have_value('unknown')
    def calc(value,status='arithmetic'):
        q.get_by_role('button',name='Рассчитать',exact=True).click()
        expect(q.get_by_test_id('simple-result')).to_have_attribute('data-status',status)
        expect(q.get_by_test_id('simple-result-value')).to_have_text(value)
    def blocked(text):
        calc('Доза не назначена')
        expect(q.get_by_test_id('mechanic-dose-blocked')).to_contain_text(text)
        expect(q.get_by_role('button',name='В полный расчёт и паспорт',exact=True)).to_have_count(0)
        expect(q.get_by_test_id('quick-open-stand')).to_have_count(0)
    def shot(name,anchor='simple-result'):
        q.get_by_test_id(anchor).scroll_into_view_if_needed()
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth+2')
        page.screenshot(path=str(output/(name+'.png')))
    def field(key,shared=False):
        return q.locator(('[data-simple-input="' if shared else '[data-simple-local="')+key+'"] input')
    def saved():
        expect(q.get_by_test_id('quick-draft-autosave')).to_have_attribute('data-state','saved',timeout=45000)
        return teaching_readonly_rpc(page,'quick.draft.recovery.get')['result']['entry']['draft']
    def no_source():
        expect(q.get_by_test_id('plan-linked-dose')).to_have_count(0)
        expect(q.get_by_test_id('handoff-use-Q-SKF-SIDE')).to_have_count(0)
        expect(q.get_by_test_id('handoff-use-Q-SKF-RING')).to_have_count(0)
        expect(q.get_by_test_id('handoff-recovery-dose')).to_have_count(0)
    task('relube');shot('01-task-first','mechanic-task')
    expect(tasks).to_have_count(1)
    expect(q.get_by_test_id('mechanic-context')).to_have_count(1)
    expect(q.get_by_test_id('mechanic-task-methods')).to_have_count(1)
    expect(tasks.locator('[data-task="relube"]')).to_have_count(1)
    assert len(METHOD_GROUPS)==100
    assert set(METHOD_GROUPS.values())=={'relube','fill','renew','interval','life','feed','mechanics','research'}
    expect(q.get_by_test_id('dev7-method-filter')).to_have_attribute('data-group','relube')
    expect(select.locator('option[value=Q-ASSEMBLY-FILL]')).to_have_count(0)
    expect(q.get_by_test_id('dev7-inline-reference')).to_be_visible()
    expect(q.get_by_test_id('method-scope')).to_have_attribute('data-object','bearing')
    expect(q.get_by_test_id('dev9-companion')).to_have_attribute('data-state','blocked')
    expect(q.get_by_test_id('dev9-companion-value')).to_have_count(0)
    pick('6205','open-dgbb:DGBB-6205')
    expect(construction).to_have_value('open')
    recommended('Q-SKF-SIDE')
    blocked('Не подтверждена обслуживаемость');shot('02-open-6205-unconfirmed')
    confirm_fixture_service_route(q,'side')
    calc('3,9 г');shot('03-open-6205-confirmed')
    # DEV11: optional explanations must not change the calculation or draft.
    before_details=saved()
    help_box=q.locator('[data-simple-input="outer_mm"]').get_by_test_id('dev110-field-help')
    expect(help_box).not_to_have_attribute('open','')
    help_box.locator('summary').click()
    expect(help_box).to_have_attribute('open','')
    expect(help_box.locator('.input-origin')).to_be_visible()
    expect(field('outer_mm',True)).to_have_value('52')
    expect(q.locator('[data-simple-input="outer_mm"] .dev110-unit-field small')).to_have_text('мм')
    expect(q.get_by_test_id('simple-result-value')).to_have_text('3,9 г')
    help_box.scroll_into_view_if_needed()
    page.screenshot(path=str(output/'DEV110-field-source.png'))
    help_box.locator('summary').click()
    expect(help_box).not_to_have_attribute('open','')
    assert saved()==before_details
    alternatives=q.get_by_test_id('dev110-alternative-toggle')
    if alternatives.count():
        # Expanding alternatives is presentation only, and the active method remains visible.
        if alternatives.get_attribute('aria-expanded')=='true':
            alternatives.click()
        expect(alternatives).to_have_attribute('aria-expanded','false')
        visible_rows=q.get_by_test_id('mechanic-context').locator('[data-testid="mechanic-method-row"]:visible')
        folded_count=visible_rows.count()
        assert 1 <= folded_count <= 2
        shot('DEV110-calculator-compact','mechanic-context')
        alternatives.click()
        expect(alternatives).to_have_attribute('aria-expanded','true')
        assert visible_rows.count() > folded_count
        expect(q.get_by_test_id('mechanic-context').locator('[data-current="true"]')).to_be_visible()
        expect(select).to_have_value('Q-SKF-SIDE')
        expect(q.get_by_test_id('simple-result-value')).to_have_text('3,9 г')
        shot('DEV110-alternative-methods','mechanic-context')
        alternatives.click()
        assert saved()==before_details
    else:
        shot('DEV110-calculator-compact','mechanic-context')

    # DEV9.7: everyday tasks stay visible; specialist shortcuts are folded
    # without removing any method or changing the existing numerical result.
    special=tasks.get_by_test_id('dev97-special-toggle')
    primary_keys=('relube','interval','fill','renew','replacement')
    special_keys=('life','feed','mechanics','research')
    expect(special).to_have_attribute('aria-expanded','false')
    for key in primary_keys:
        expect(tasks.locator('[data-task="'+key+'"]')).to_be_visible()
    for key in special_keys:
        expect(tasks.locator('[data-task="'+key+'"]')).to_be_hidden()
    specialist_draft=saved()
    shot('DEV97-primary-tasks','mechanic-task')
    special.click()
    expect(special).to_have_attribute('aria-expanded','true')
    for key in special_keys:
        expect(tasks.locator('[data-task="'+key+'"]')).to_be_visible()
    shot('DEV97-specialist-tasks','mechanic-task')
    assert saved()==specialist_draft
    task('life')
    expect(select).to_have_value('Q-SKF-SIDE')
    expect(q.get_by_test_id('dev7-method-filter')).to_have_attribute('data-group','life')
    special.click()
    expect(special).to_have_attribute('aria-expanded','false')
    expect(tasks.locator('[data-task="life"]')).to_be_visible()
    expect(tasks.locator('[data-task="life"]')).to_have_attribute('aria-pressed','true')
    for key in ('feed','mechanics','research'):
        expect(tasks.locator('[data-task="'+key+'"]')).to_be_hidden()
    task('relube')
    expect(tasks.locator('[data-task="life"]')).to_be_hidden()
    expect(q.get_by_test_id('simple-result-value')).to_have_text('3,9 г')
    assert saved()==specialist_draft
    # DEV7.6: check real task entry and explicit global inventory on both
    # widths, including all purpose counts and the unchanged saved draft.
    draft_before_picker=saved()
    tasks.get_by_test_id('mechanic-task-methods').click()
    picker=q.get_by_test_id('method-picker')
    summary=picker.get_by_test_id('method-purpose-summary')
    purpose=picker.get_by_label('Назначение методик',exact=True)
    rows=picker.get_by_test_id('method-fit-row')
    expect(q.get_by_test_id('quick-method-discovery')).to_be_focused()
    expect(purpose).to_have_value('relube')
    expect(summary).to_have_attribute('data-purpose','relube')
    expect(summary).to_have_attribute('data-total',str(sum(g=='relube' for g in METHOD_GROUPS.values())))
    assert rows.count()>0
    assert all(v=='relube' for v in rows.evaluate_all('(xs)=>xs.map(x=>x.dataset.purpose)'))
    assert all(v in ('candidate','clarify') for v in rows.evaluate_all('(xs)=>xs.map(x=>x.dataset.fit)'))
    expect(rows.first.locator('.picker-scope')).to_be_visible()
    expect(rows.first).to_have_attribute('data-method-id','Q-SKF-SIDE')
    expect(rows.first).to_have_attribute('data-fit','candidate')
    passport=picker.get_by_test_id('dev13-method-passport')
    expect(passport).to_be_visible()
    expect(passport).to_contain_text('Q-SKF-SIDE')
    rows.first.get_by_role('button',name=re.compile('^Паспорт ')).click()
    expect(passport).to_contain_text('Q-SKF-SIDE')
    expect(select).to_have_value('Q-SKF-SIDE')
    shared_conditions=picker.get_by_test_id('method-shared-conditions')
    expect(shared_conditions).to_have_attribute('data-route','side')
    expect(shared_conditions).to_have_attribute('data-serviceable','yes')
    expect(shared_conditions).to_have_attribute('data-construction','open')
    expect(picker.locator('select[aria-label="Путь подачи для подбора"]')).to_have_count(0)
    expect(service.get_by_label('Сепаратор для обслуживания',exact=True)).to_have_count(1)
    expect(service.get_by_label('Сепаратор для обслуживания',exact=True)).to_be_visible()
    expect(service.get_by_test_id('dev96-cage-toggle')).to_have_count(0)
    picker.get_by_test_id('method-edit-conditions').click()
    expect(service).to_be_focused()
    expect(route).to_have_value('side')
    service.get_by_test_id('method-return-to-picker').click()
    expect(q.get_by_test_id('quick-method-discovery')).to_be_focused()
    expect(purpose).to_have_value('relube')
    expect(rows.first).to_have_attribute('data-method-id','Q-SKF-SIDE')
    # DEV7.8: only optional refinements are collapsed; every fit group
    # remains a visible control with its count, and the known conditions
    # and first recommended method are immediately in the main flow.
    advanced=picker.get_by_test_id('method-advanced-toggle')
    fields=picker.get_by_test_id('method-advanced-fields')
    expect(advanced).to_have_attribute('aria-expanded','false')
    expect(fields).to_be_hidden()
    expect(picker.locator('[data-fit-filter]')).to_have_count(5)
    assert all(v.is_visible() for v in picker.locator('[data-fit-filter]').all())
    expect(picker.locator('[data-fit-filter=relevant]')).to_have_attribute('aria-pressed','true')
    expect(shared_conditions).to_be_visible()
    # Measure distance from the reference panel start, independent of scroll
    # position. On 390x844 first card must start within one viewport.
    first_y=rows.first.bounding_box()['y']-picker.bounding_box()['y']
    assert first_y<height-100,(width,height,first_y)
    shot('DEV78-compact-picker','method-picker')
    # Refinements retain a visible summary even when their controls are
    # collapsed, and never write any change to the saved working draft.
    open_method_refinement(picker)
    picker.get_by_label('Операция подбора',exact=True).select_option('relube')
    picker.get_by_label('Поиск в калькуляторе',exact=True).fill('Q-SKF-SIDE')
    picker.get_by_label('Объект методики',exact=True).select_option('bearing')
    expect(rows).to_have_count(1)
    expect(rows.first).to_have_attribute('data-method-id','Q-SKF-SIDE')
    advanced.click()
    expect(fields).to_be_hidden()
    expect(advanced).to_contain_text('(3)')
    expect(picker.get_by_test_id('method-active-filters')).to_contain_text('Q-SKF-SIDE')
    expect(rows).to_have_count(1)
    shot('DEV78-active-refinements','method-picker')
    open_method_refinement(picker)
    expect(picker.get_by_label('Поиск в калькуляторе',exact=True)).to_have_value('Q-SKF-SIDE')
    expect(picker.get_by_label('Объект методики',exact=True)).to_have_value('bearing')
    expect(picker.get_by_label('Операция подбора',exact=True)).to_have_value('relube')
    picker.get_by_label('Поиск в калькуляторе',exact=True).fill('')
    picker.get_by_label('Объект методики',exact=True).select_option('')
    picker.get_by_label('Операция подбора',exact=True).select_option('')
    advanced.click()
    expect(fields).to_be_hidden()
    expect(picker.get_by_test_id('method-active-filters')).to_have_count(0)
    expect(rows.first).to_have_attribute('data-method-id','Q-SKF-SIDE')
    expect(q.get_by_test_id('simple-result-value')).to_have_text('3,9 г')
    assert saved()==draft_before_picker
    shot('DEV77-shared-conditions','method-picker')
    expect(picker.locator('[data-fit-count=blocked]')).to_be_visible()
    assert page.evaluate("document.querySelector('[data-testid=quick-method-discovery]').getBoundingClientRect().width >= document.querySelector('[data-testid=quick-method-reference]').getBoundingClientRect().width-2")
    assert page.evaluate("getComputedStyle(document.querySelector('.picker-compact .picker-results')).overflowY==='visible'")
    # A full-width flow avoids the old empty column beside the long source.
    assert page.evaluate("document.querySelector('[data-testid=quick-method-reference]').getBoundingClientRect().top >= document.querySelector('[data-testid=quick-method-discovery]').getBoundingClientRect().bottom-1")
    shot('DEV76-task-purpose','method-picker')
    for key in sorted(set(METHOD_GROUPS.values())):
        purpose.select_option(key)
        count=sum(g==key for g in METHOD_GROUPS.values())
        expect(summary).to_have_attribute('data-total',str(count))
        for group in ('relevant','candidate','clarify','different','blocked'):
            method_fit_filter(picker,group)
            assert all(v==key for v in rows.evaluate_all('(xs)=>xs.map(x=>x.dataset.purpose)'))
            states=('candidate','clarify') if group=='relevant' else (group,)
            assert all(v in states for v in rows.evaluate_all('(xs)=>xs.map(x=>x.dataset.fit)'))
            shown_count=sum(int(picker.locator('[data-fit-count='+state+']').inner_text().split(':')[-1].strip()) for state in states)
            expect(rows).to_have_count(min(shown_count,8))
        counted=sum(int(el.inner_text().split(':')[-1].strip()) for el in picker.locator('[data-fit-count]').all())
        assert counted==count,(key,counted,count)
    expect(select).to_have_value('Q-SKF-SIDE')
    expect(q.get_by_test_id('simple-result-value')).to_have_text('3,9 г')
    expect(q.get_by_test_id('method-active-context')).to_contain_text('Q-SKF-SIDE')
    picker.get_by_test_id('method-filter-reset').click()
    expect(summary).to_have_attribute('data-purpose','all')
    expect(summary).to_have_attribute('data-total','100')
    method_fit_filter(picker,'blocked')
    more=picker.get_by_role('button',name=re.compile(r'^Показать ещё'))
    if more.count():more.click()
    expect(rows).to_have_count(11)
    assert all(v=='blocked' for v in rows.evaluate_all('(xs)=>xs.map(x=>x.dataset.fit)'))
    expect(rows.get_by_role('button',name='Открыть',exact=True)).to_have_count(0)
    shot('DEV76-all-blocked','method-picker')
    tasks.get_by_test_id('mechanic-task-methods').click()
    expect(purpose).to_have_value('relube')
    expect(picker.locator('[data-fit-filter=relevant]')).to_have_attribute('aria-pressed','true')
    q.get_by_test_id('quick-tabs').locator('[data-quick-tab=method]').click()
    expect(purpose).to_have_value('')
    expect(summary).to_have_attribute('data-total','100')
    calculator_pane(page,'calc')
    expect(q.get_by_test_id('simple-result-value')).to_have_text('3,9 г')
    expect(q.get_by_test_id('dev7-inline-reference')).to_be_visible()
    expect(route).to_have_value('side')
    expect(served).to_have_value('yes')
    assert saved()==draft_before_picker
    # A missing or special suffix cannot inherit catalogue serviceability.
    front.get_by_label('Найти узел или подшипник').fill('6205-2RS-QA-NOT-IN-CATALOGUE')
    expect(front.get_by_test_id('quick-node-no-match-exact')).to_be_visible()
    front.get_by_test_id('quick-manual-direct').click()
    manual=q.get_by_test_id('mechanic-manual-entry')
    expect(manual).to_be_visible()
    manual.get_by_label('Ручной тип подшипника',exact=True).select_option('ball')
    manual.get_by_label('Внутренний диаметр d, мм',exact=True).fill('25')
    manual.get_by_label('Наружный диаметр D, мм',exact=True).fill('52')
    manual.get_by_label('Ширина B по обозначению методики, мм',exact=True).fill('15')
    construction.select_option('sealed');served.select_option('no')
    choose_calculator_method(select,'Q-SKF-SIDE')
    blocked('Пополнение этого исполнения запрещено');shot('04-sealed-6205-blocked')
    manual.get_by_role('button',name='Свернуть',exact=True).click()
    # SKF's original B.4 source defines the formula symbol B as total width:
    # T for tapered bearings. T and the actual ring width B stay separate.
    front.get_by_label('Найти узел или подшипник').fill('30205')
    group=front.locator('[data-node-group="30205"]')
    expect(group).to_have_count(1)
    choice=front.locator('[data-node-group="30205"][data-node-choice], [data-node-group="30205"] [data-node-choice]').first
    choice.click()
    expect(q.get_by_test_id('quick-node-current')).to_contain_text('30205')
    expect(front.get_by_test_id('dev92-bearing-identity')).to_contain_text('30205')
    expect(front.get_by_test_id('dev92-bearing-dimensions')).to_contain_text('T 16.25 мм')
    expect(front.get_by_test_id('dev92-housing-identity')).to_have_count(0)
    expect(field('width_mm',True)).to_have_value('16.25')
    expect(q.get_by_test_id('skf-axial-width')).to_contain_text('полная осевая ширина T')
    expect(q.get_by_test_id('quick-scene')).to_have_attribute('data-width','16.25')
    blocked('Не подтверждена обслуживаемость');shot('05-tapered-unconfirmed')
    confirm_fixture_service_route(q,'side');calc('4,225 г')
    # Enter real ring width B independently; it must never change SKF dose.
    front.get_by_label('Найти узел или подшипник').fill('30205 QA')
    front.get_by_test_id('quick-manual-direct').click()
    expect(manual.get_by_label('Наружный диаметр D, мм',exact=True)).to_have_value('')
    manual.get_by_label('Ручной тип подшипника',exact=True).select_option('tapered')
    manual.get_by_label('Внутренний диаметр d, мм',exact=True).fill('25')
    manual.get_by_label('Наружный диаметр D, мм',exact=True).fill('52')
    bfield=manual.get_by_label('Ширина B по обозначению методики, мм',exact=True)
    tfield=manual.get_by_label('Полная ширина T, мм (не B)',exact=True)
    bfield.fill('15')
    expect(tfield).to_have_value('')
    tfield.fill('16.25')
    assert float(tfield.input_value().replace(',','.'))==16.25
    expect(field('width_mm',True)).to_have_value('16.25')
    confirm_fixture_service_route(q,'side');calc('4,225 г')
    # A missing T must not be silently replaced by the still available B.
    tfield.fill('')
    expect(bfield).to_have_value('15')
    expect(field('width_mm',True)).to_have_value('')
    confirm_fixture_service_route(q,'side');calc('—','missing_input')
    tfield.fill('16.25')
    expect(bfield).to_have_value('15')
    confirm_fixture_service_route(q,'side');calc('4,225 г')
    choose_calculator_method(select,'Q-SKF-RING')
    expect(field('width_mm',True)).to_have_value('16.25')
    confirm_fixture_service_route(q,'ring');calc('1,69 г')
    choose_calculator_method(select,'Q-NKE-M')
    expect(field('width_mm',True)).to_have_value('15')
    choose_calculator_method(select,'Q-SKF-SIDE')
    expect(field('width_mm',True)).to_have_value('16.25')
    confirm_fixture_service_route(q,'side');calc('4,225 г')
    shot('06-tapered-separate-B-T','mechanic-manual-entry')
    manual.get_by_role('button',name='Свернуть',exact=True).click()
    pick('UCP205','JTEKT:P205:UCP205:direct:25')
    expect(select).to_have_value('Q-OEM-RELUBE')
    expect(route.locator('option[value=side]')).to_have_count(0)
    expect(route.locator('option[value=ring]')).to_have_count(1)
    expect(select.locator('option[value=Q-SKF-SIDE],option[value=Q-SKF-RING]')).to_have_count(0)
    expect(q.get_by_test_id('dev12-koyo-dose')).to_be_visible()
    field('value').fill('0.8')
    blocked('Не подтверждена обслуживаемость');shot('07-UCP205-unconfirmed')
    construction.select_option('sealed')
    served.select_option('yes');route.select_option('ring')
    calc('0,8 г');shot('07-UCP205-OEM-confirmed')
    # Unknown housing + bearing are manual dimensions, never fabricated CAD/free volume.
    front.get_by_label('Найти узел или подшипник').fill('QA-HOUSING-UNKNOWN-712')
    expect(front.get_by_test_id('quick-node-no-match-exact')).to_be_visible()
    front.get_by_test_id('quick-manual-direct').click()
    manual.get_by_label('Ручной объект узла',exact=True).select_option('custom')
    manual.get_by_label('Ручное обозначение корпуса',exact=True).fill('QA-HOUSING-UNKNOWN-712')
    manual.get_by_label('Ручное обозначение подшипника',exact=True).fill('QA-BEARING-UNKNOWN-315')
    manual.get_by_label('Ручной тип подшипника',exact=True).select_option('ball')
    manual.get_by_label('Внутренний диаметр d, мм',exact=True).fill('30')
    manual.get_by_label('Наружный диаметр D, мм',exact=True).fill('62')
    manual.get_by_label('Ширина B по обозначению методики, мм',exact=True).fill('16')
    expect(q.get_by_test_id('quick-exact-cad')).to_have_count(0)
    task('fill');choose_calculator_method(select,'Q-ASSEMBLY-FILL')
    expect(q.get_by_test_id('method-scope')).to_have_attribute('data-object','assembly')
    expect(select.locator('option[value=Q-SKF-SIDE]')).to_have_count(0)
    expect(field('housing_volume')).to_have_value('')
    expect(field('bearing_volume')).to_have_value('')
    expect(q.get_by_test_id('housing-capacity-card')).to_have_attribute('data-capacity-cm3','')
    expect(q.get_by_test_id('housing-capacity-card')).to_have_attribute('data-applied','false')
    expect(q.get_by_test_id('housing-capacity-card').get_by_role('button',name='Подставить оценку объёма корпуса',exact=True)).to_have_count(0)
    # DEV9.8: list only the active fill mode, including conditionally required
    # fields marked optional by the common method schema. Both generic methods.
    missing_fields=q.get_by_test_id('mechanic-missing')
    aggregate_keys=('housing_volume','housing_fraction','additional_mass')
    zone_keys=tuple(z+'_'+k for z in ('housing_left','housing_right','seal_left','seal_right') for k in ('volume','fraction'))+('zones_reference','zones_confirmed')
    def require_missing(keys,absent):
        for key in keys:
            expect(missing_fields.locator('[data-missing-key="'+key+'"]')).to_be_visible()
        for key in absent:
            expect(missing_fields.locator('[data-missing-key="'+key+'"]')).to_have_count(0)
    # DEV9.9: the inline reference must agree with the form and checklist.
    guide=q.get_by_test_id('dev7-inline-reference').get_by_test_id('guide-fields')
    def require_guide(mode,keys,absent):
        expect(guide).to_have_attribute('data-fill-mode',mode)
        for key in keys:
            row=guide.locator('[data-field="'+key+'"]')
            expect(row).to_be_visible()
            expect(row).to_have_attribute('data-required','true')
            expect(row).not_to_contain_text('(необязательно)')
        for key in absent:
            expect(guide.locator('[data-field="'+key+'"]')).to_have_count(0)
    def jump(key,control):
        before=control.input_value()
        missing_fields.locator('[data-missing-key="'+key+'"]').get_by_test_id('dev99-field-jump').click()
        expect(control).to_be_focused()
        expect(control).to_be_in_viewport(ratio=1)
        expect(control).to_have_value(before)
    for mid in ('Q-ASSEMBLY-FILL','Q-RENEW-ASSEMBLY'):
        choose_calculator_method(select,mid)
        mode=q.get_by_test_id('fill-mode')
        mode.get_by_role('button',name='Суммарные полости',exact=True).click()
        require_missing(('bearing_volume',)+aggregate_keys,zone_keys+('fill_mode',))
        require_guide('aggregate',('bearing_volume',)+aggregate_keys,zone_keys+('fill_mode',))
        if mid=='Q-ASSEMBLY-FILL':
            shot('DEV99-aggregate-guide','guide-fields')
            before_jump=saved()
            jump('housing_volume',field('housing_volume'))
            page.screenshot(path=str(output/'DEV99-focus-housing.png'))
            jump('density',field('density',True))
            assert saved()==before_jump
            shot('DEV98-aggregate-missing','mechanic-missing')
        mode.get_by_role('button',name='Раздельные зоны',exact=True).click()
        expect(mode).to_have_attribute('data-mode','zones')
        require_missing(('bearing_volume',)+zone_keys,aggregate_keys+('fill_mode',))
        require_guide('zones',('bearing_volume',)+zone_keys,aggregate_keys+('fill_mode',))
        if mid=='Q-ASSEMBLY-FILL':
            shot('DEV99-zone-guide','guide-fields')
            before_jump=saved()
            jump('seal_right_volume',field('seal_right_volume'))
            jump('zones_confirmed',q.locator('[data-simple-local="zones_confirmed"] select'))
            assert saved()==before_jump
            shot('DEV98-zone-missing','mechanic-missing')
        # Explicit zero in this synthetic QA fixture is not treated as missing.
        field('seal_left_volume').fill('0')
        field('seal_left_fraction').fill('0')
        require_missing(('seal_right_volume','zones_confirmed'),aggregate_keys+('seal_left_volume','seal_left_fraction'))
        mode.get_by_role('button',name='Суммарные полости',exact=True).click()
        require_missing(aggregate_keys,zone_keys+('fill_mode',))
        expect(field('housing_volume')).to_have_value('')
    choose_calculator_method(select,'Q-ASSEMBLY-FILL')
    shot('08-unknown-bearing-housing','mechanic-manual-entry')
    manual.get_by_role('button',name='Свернуть',exact=True).click()
    expect(front.get_by_test_id('dev131-manual-housing')).to_contain_text('QA-HOUSING-UNKNOWN-712')
    expect(front.get_by_test_id('dev131-manual-bearing')).to_contain_text('QA-BEARING-UNKNOWN-315')
    expect(front.get_by_test_id('quick-node-no-match-exact')).to_have_count(0)
    shot('08-manual-summary','quick-node-picker')
    task('relube');pick('SNL 520-617','SKF:SNL520_617__B22220_E:TSN220L_SNL520_617_100')
    recommended('Q-SKF-SIDE')
    # DEV9.6: the optional cage editor is disclosed in place. Expanding it
    # never confirms the OEM conditions or changes the persisted calculation.
    cage=service.get_by_label('Сепаратор для обслуживания',exact=True)
    cage_toggle=service.get_by_test_id('dev96-cage-toggle')
    expect(cage).to_have_count(1)
    expect(cage).to_be_hidden()
    expect(cage_toggle).to_have_attribute('aria-expanded','false')
    expect(cage_toggle).to_contain_text('Неизвестно')
    cage_draft=saved()
    cage_toggle.click()
    expect(cage).to_be_visible()
    expect(cage).to_have_value('unknown')
    expect(cage_toggle).to_have_attribute('aria-expanded','true')
    shot('DEV96-cage-optional-editor','mechanic-service-check')
    cage_toggle.click()
    expect(cage).to_be_hidden()
    expect(cage_toggle).to_have_attribute('aria-expanded','false')
    assert saved()==cage_draft
    # The required confirmation must be visible BEFORE assigning the dose,
    # not just on a screenshot after scrolling to the result.
    page.evaluate('window.scrollTo(0,0)')
    if width>=1180:
        for control in (front.get_by_label('Найти узел или подшипник'), construction, served, route,
                        cage_toggle,
                        select, q.get_by_role('button',name='Рассчитать',exact=True)):
            expect(control).to_be_in_viewport(ratio=1)
        page.screenshot(path=str(output/'DEV82-before-confirmation.png'))
    blocked('Не подтверждена обслуживаемость');shot('09-SNL-before-confirmation')
    served.select_option('yes')
    blocked('Не указан подтверждённый путь');shot('10-SNL-path-unknown')
    calculator_pane(page,'analysis')
    expect(q.get_by_test_id('dev71-analysis-blocked')).to_contain_text('Доза не назначена')
    expect(q.get_by_test_id('dev71-analysis-blocked')).to_contain_text('Не указан подтверждённый путь')
    expect(q.get_by_test_id('working-sensitivity')).to_have_count(0)
    expect(q.locator('[data-quick-pane="analysis"]').get_by_test_id('simple-actual-inputs')).to_have_count(0)
    shot('DEV71-analysis-path-blocked','dev71-analysis-blocked')
    calculator_pane(page,'calc')
    route.select_option('side');calc('41,4 г');shot('11-SNL-side')
    expect(front.get_by_test_id('dev92-bearing-identity')).to_contain_text('22220 E')
    expect(front.get_by_test_id('dev92-bearing-dimensions')).to_have_text('d 100 · D 180 · B 46 мм')
    expect(front.get_by_test_id('dev92-housing-identity')).to_contain_text('SNL 520-617')
    expect(front.get_by_test_id('dev92-housing-identity')).to_contain_text('вал Ø100')
    expect(q.get_by_test_id('dev92-result-scope')).to_contain_text('Подшипник')
    expect(select.locator('option[value=Q-SKF-SIDE]')).to_have_attribute('data-fit','candidate')
    expect(select.locator('option[value=Q-SKF-RING]')).to_have_attribute('data-fit','different')
    expect(q.get_by_test_id('dev9-companion')).to_have_attribute('data-purpose','interval')
    expect(q.get_by_test_id('dev9-companion')).to_have_attribute('data-state','missing')
    expect(q.get_by_test_id('dev8-evidence')).to_be_visible()
    expect(q.get_by_test_id('quick-input-table')).to_be_visible()
    expect(q.get_by_test_id('quick-input-table')).to_have_count(1)
    expect(q.get_by_test_id('working-sensitivity')).to_be_visible()
    expect(q.get_by_test_id('working-sensitivity')).to_have_count(1)
    # Keep the actual input table and analysis ahead of the long numerical trace.
    assert page.evaluate('''() => {
        const ids=['quick-input-table','working-sensitivity','dev92-core-trace'];
        const nodes=ids.map(id=>document.querySelector('[data-testid="'+id+'"]'));
        return nodes.every(Boolean)&&nodes.slice(0,-1).every((n,i)=>!!(n.compareDocumentPosition(nodes[i+1])&Node.DOCUMENT_POSITION_FOLLOWING));
    }''')
    expect(q.get_by_test_id('dev7-inline-reference')).to_be_visible()
    expect(q.get_by_test_id('simple-source')).to_have_count(1)
    assert page.evaluate('''() => {
        const task=document.querySelector('[data-testid=mechanic-task-help]');
        const node=document.querySelector('[data-testid=quick-node-picker]');
        const choices=document.querySelector('.mechanic-method-options');
        return !!(task.compareDocumentPosition(node)&Node.DOCUMENT_POSITION_FOLLOWING)
            && !!(node.compareDocumentPosition(choices)&Node.DOCUMENT_POSITION_FOLLOWING);
    }''')
    page.evaluate('window.scrollTo(0,0)')
    if width>=1180:
        expect(q.get_by_test_id('dev8-scope-toggle')).to_have_attribute('aria-expanded','false')
        for control in (front.get_by_label('Найти узел или подшипник'), construction, served, route,
                        cage_toggle, select,
                        field('outer_mm',True), field('width_mm',True),
                        q.get_by_role('button',name='Рассчитать',exact=True),
                        q.get_by_test_id('simple-result-value')):
            expect(control).to_be_in_viewport(ratio=1)
        rects=page.evaluate('''() => {
            const context=document.querySelector('.dev8-task-context').getBoundingClientRect();
            const form=document.querySelector('.simple-method').getBoundingClientRect();
            const visual=document.querySelector('[data-testid=dev8-evidence]').getBoundingClientRect();
            return {context:context.left,form:form.left,visual:visual.left,
                    top:[context.top,form.top,visual.top]};
        }''')
        assert rects['context']<rects['form']<rects['visual'] and max(rects['top'])-min(rects['top'])<2,rects
    page.screenshot(path=str(output/'DEV8-main-workspace.png'))
    page.screenshot(path=str(output/'DEV92-object-and-result.png'))
    # Real complete document, not a mockup or a collage.
    page.screenshot(path=str(output/'DEV8-main-workspace-full.png'),full_page=True)
    calculator_pane(page,'analysis')
    expect(q.get_by_test_id('simple-result-value')).to_have_text('41,4 г')
    expect(q.get_by_test_id('quick-input-table')).to_be_visible()
    expect(q.get_by_test_id('working-sensitivity')).to_be_visible()
    expect(q.get_by_test_id('dev7-inline-reference')).to_be_visible()
    calculator_pane(page,'calc')
    if width>=1180:
        layout=page.evaluate("""() => {
            const form=document.querySelector('[data-quick-pane="calc"] .simple-method').getBoundingClientRect();
            const result=document.querySelector('[data-testid="simple-result"]').getBoundingClientRect();
            return {beside:result.left>=form.right-1,aligned:Math.abs(document.querySelector('[data-testid=dev8-evidence]').getBoundingClientRect().top-form.top)<2}
        }""")
        assert layout['beside'] and layout['aligned'],layout
        geometry=page.evaluate("""() => {
            const form=document.querySelector('[data-quick-pane="calc"] .simple-method').getBoundingClientRect();
            const geo=document.querySelector('[data-testid="dev77-geometry-column"]').getBoundingClientRect();
            const visual=document.querySelector('[data-quick-pane="calc"] .quick-visual').getBoundingClientRect();
            return {left:Math.abs(geo.left-document.querySelector('.dev8-task-context').getBoundingClientRect().left)<2,below:geo.top>=Math.max(form.bottom,visual.bottom)-1, fullWidth:Math.abs(geo.right-visual.right)<2}
        }""")
        assert all(geometry.values()),geometry
        shot('DEV77-geometry-column','dev77-geometry-column')
        q.get_by_test_id('simple-result').scroll_into_view_if_needed()
        page.screenshot(path=str(output/'DEV71-result-beside-input.png'))
    expect(q.get_by_test_id('working-sensitivity')).to_be_visible()
    shot('DEV7-inline-analysis','working-sensitivity')
    task('interval');recommended('T-SKF')
    expect(q.get_by_test_id('dev7-inline-reference').get_by_test_id('source-chart-guide')).to_be_visible()
    source=q.get_by_test_id('dev7-inline-reference')
    expect(source.locator('[data-chart-id="skf-b4-table1"]').get_by_test_id('source-chart-link')).to_have_attribute('href',re.compile(r'#page=115$'))
    expect(source.locator('[data-chart-id="skf-b4-table2"]').get_by_test_id('source-chart-link')).to_have_attribute('href',re.compile(r'#page=117$'))
    shot('DEV7-inline-original','dev7-inline-reference')
    expect(field('base_interval')).to_have_value('')
    expect(q.get_by_test_id('skf-t0-guide')).to_be_visible()
    calc('—','missing_input')
    expect(q.get_by_test_id('mechanic-existing-dose')).to_contain_text('41,4 г')
    shot('12-missing-t0-dose-retained','mechanic-existing-dose')
    # DEV9: an actual second independent arithmetic result, not a fabricated
    # interval from the dose. All values below are synthetic QA fixtures.
    field('rpm',True).fill('500');field('temperature_c',True).fill('70')
    field('base_interval').fill('1000');field('bf').fill('2');field('environment_factor').fill('1')
    q.locator('[data-simple-local="allow_cold_extension"] select').select_option('no')
    calc(re.compile(r'^1[\s\u00a0\u202f]?000 ч$'))
    expect(q.get_by_test_id('dev7-inline-reference')).to_have_count(1)
    expect(q.get_by_test_id('working-sensitivity')).to_have_count(1)
    assert page.evaluate('''() => {
        const source=document.querySelector('[data-testid=dev7-inline-reference]');
        const trace=document.querySelector('[data-testid=dev92-core-trace]');
        return !!source&&!!trace&&!!(source.compareDocumentPosition(trace)&Node.DOCUMENT_POSITION_FOLLOWING);
    }''')
    shot('DEV92-source-before-trace','dev7-inline-reference')
    expect(q.get_by_test_id('dev9-companion')).to_have_attribute('data-state','calculated')
    expect(q.get_by_test_id('dev9-companion-value')).to_have_text('41,4 г')
    choose_calculator_method(select,'Q-SKF-SIDE')
    expect(q.get_by_test_id('simple-result-value')).to_have_text('41,4 г')
    expect(q.get_by_test_id('dev9-companion-value')).to_have_text(re.compile(r'^1[\s\u00a0\u202f]?000 ч$'))
    page.evaluate('window.scrollTo(0,0)')
    if width>=1180:
        expect(q.get_by_test_id('simple-result-value')).to_be_in_viewport(ratio=1)
        expect(q.get_by_test_id('dev9-companion-value')).to_be_in_viewport(ratio=1)
        page.screenshot(path=str(output/'DEV9-independent-outcomes.png'))
    else:shot('DEV9-independent-outcomes','simple-result')
    route.select_option('unknown')
    expect(q.get_by_test_id('dev9-companion')).to_have_attribute('data-state','blocked')
    expect(q.get_by_test_id('dev9-companion-value')).to_have_count(0)
    expect(q.get_by_test_id('simple-result-value').filter(has_text='41,4 г')).to_have_count(0)
    if q.get_by_test_id('simple-result-value').count():
        expect(q.get_by_test_id('simple-result-value')).to_have_text('Доза не назначена')
    choose_calculator_method(select,'T-SKF')
    calc('Интервал не назначен')
    expect(q.get_by_test_id('mechanic-dose-blocked')).to_contain_text('Не указан подтверждённый путь подачи')
    shot('DEV12-interval-unknown-route')
    # The analysis pane must explain the same reason for an interval as for a
    # dose, without revealing working graphs for unconfirmed service.
    calculator_pane(page,'analysis')
    expect(q.get_by_test_id('dev71-analysis-blocked')).to_contain_text('Интервал не назначен')
    expect(q.get_by_test_id('dev71-analysis-blocked')).to_contain_text('Не указан подтверждённый путь подачи')
    expect(q.get_by_test_id('working-sensitivity')).to_have_count(0)
    calculator_pane(page,'calc')
    route.select_option('side')
    choose_calculator_method(select,'Q-SKF-SIDE');calc('41,4 г')
    # Use A/B passports without laboratory or promotion into working material.
    task('replacement')
    ab=q.get_by_test_id('mechanic-grease-ab')
    expect(ab).to_be_visible()
    grease_pane=q.locator('[data-quick-pane="grease"]')
    editor=q.get_by_test_id('dev93-material-editor')
    expect(grease_pane).to_be_focused()
    expect(editor).to_be_hidden()
    assert ab.evaluate("el=>Boolean(el.compareDocumentPosition(document.querySelector('[data-testid=dev93-material-editor]')) & Node.DOCUMENT_POSITION_FOLLOWING)"), 'A/B must precede the material editor'
    expect(ab.get_by_test_id('dev93-choose-a')).to_be_visible()
    expect(ab).to_contain_text('Не выбрана')
    assert ab.get_by_test_id('mechanic-grease-B').count() <= 4
    special_pattern=re.compile(r'Учебный NLGI 2|WES 2026')
    expect(ab.get_by_test_id('mechanic-grease-B').filter(has_text=special_pattern)).to_have_count(0)
    if ab.get_by_test_id('dev93-more-b').count():
        ab.get_by_test_id('dev93-more-b').click()
        assert 4 < ab.get_by_test_id('mechanic-grease-B').count() <= 12
        expect(ab.get_by_test_id('mechanic-grease-B').filter(has_text=special_pattern)).to_have_count(0)
        ab.get_by_test_id('dev93-more-b').click()
        assert ab.get_by_test_id('mechanic-grease-B').count() <= 4
    grease_pane.evaluate("el=>el.scrollIntoView({block:'start'})")
    page.screenshot(path=str(output/'DEV93-AB-entry.png'))
    b_query=ab.get_by_label('Поиск кандидата B',exact=True)
    for term in ('Учебный NLGI 2','WES 2026'):
        b_query.fill(term)
        expect(ab.get_by_test_id('mechanic-grease-B')).to_have_count(0)
        expect(ab.get_by_test_id('dev94-ab-no-match')).to_contain_text('не являются товарными марками')
    b_query.fill('Марка B вне справочника DEV94')
    expect(ab.get_by_test_id('mechanic-grease-B')).to_have_count(0)
    expect(ab.get_by_test_id('dev94-ab-no-match')).to_contain_text('Не заменяйте отсутствующую карточку')
    b_query.fill('Shell Gadus S2 V100 2')
    ab.get_by_test_id('mechanic-grease-B').first.click()
    expect(ab.get_by_test_id('mechanic-ab-decision')).to_contain_text('Сначала выберите A')
    shot('13-unknown-grease','mechanic-grease-ab')
    expect(q.get_by_test_id('quick-material-summary')).not_to_contain_text('Shell Gadus S2 V100 2')
    ab.get_by_test_id('dev93-choose-a').click()
    expect(editor).to_be_focused()
    expect(q.get_by_test_id('dev93-return-ab')).to_be_visible()
    material=q.get_by_test_id('quick-material')
    expect(material).to_have_count(1)
    a_query=material.get_by_label('Поиск смазки в калькуляторе')
    for term in ('Учебный NLGI 2','WES 2026'):
        a_query.fill(term)
        expect(material.get_by_test_id('quick-grease-apply-return')).to_have_count(0)
        expect(material.get_by_test_id('quick-grease-no-match')).to_contain_text('не товарная марка')
    a_query.fill('Shell Gadus S2 V220 2')
    expect(material.get_by_test_id('quick-grease-apply-return')).to_have_text('Выбрать A и вернуться к сравнению')
    material.get_by_test_id('quick-grease-apply-return').click()
    expect(grease_pane).to_be_focused()
    expect(editor).to_be_hidden()
    expect(ab.get_by_test_id('mechanic-grease-B').first).to_have_attribute('aria-pressed','true')
    calculator_pane(page,'grease')
    expect(ab.get_by_test_id('mechanic-ab-table')).to_contain_text('Shell Gadus S2 V220 2')
    expect(ab.get_by_test_id('mechanic-ab-table')).to_contain_text('Shell Gadus S2 V100 2')
    expect(ab.get_by_test_id('mechanic-ab-decision')).to_contain_text('Нет подтверждения совместимости')
    table=ab.get_by_test_id('mechanic-ab-table')
    expect(table.locator('thead th')).to_have_count(3)
    expect(table.locator('tbody tr')).to_have_count(7)
    expect(table).not_to_contain_text('Источник / паспорт')
    for side,name in [('a','Shell Gadus S2 V220 2'),('b','Shell Gadus S2 V100 2')]:
        source=ab.get_by_test_id('dev93-ab-source-'+side)
        expect(source).to_be_visible()
        expect(source).to_contain_text(name)
        expect(source.locator('p')).to_contain_text('https://')
    assert ab.get_by_test_id('mechanic-ab-decision').evaluate("el=>Boolean(el.compareDocumentPosition(document.querySelector('[data-testid=mechanic-ab-table]')) & Node.DOCUMENT_POSITION_FOLLOWING)")
    for heading in table.locator('thead th').all():expect(heading).to_be_visible()
    assert table.evaluate("el=>el.querySelector('thead th').getBoundingClientRect().width>=el.getBoundingClientRect().width*0.25"), 'A/B characteristics column is compressed'
    expect(q.get_by_test_id('quick-material-summary')).to_contain_text('Shell Gadus S2 V220 2')
    expect(page.get_by_test_id('grease-lab')).to_have_count(0)
    shot('14-AB-passports','mechanic-grease-ab')
    shot('DEV93-AB-properties','mechanic-ab-table')
    shot('DEV93-AB-sources','dev93-ab-sources')
    # The illustrative records remain available in the ordinary calculator.
    # An already selected example is not silently discarded on entry to A/B.
    task('relube')
    calculator_pane(page,'grease')
    expect(editor).to_be_visible()
    a_query.fill('Учебный NLGI 2')
    expect(material.get_by_test_id('quick-grease-apply-return')).to_have_text('Выбрать и вернуться к расчёту')
    material.get_by_test_id('quick-grease-apply-return').click()
    expect(q.get_by_test_id('quick-material-summary')).to_contain_text('Учебный NLGI 2')
    task('replacement')
    expect(editor).to_be_hidden()
    expect(ab.get_by_test_id('dev94-special-a')).to_contain_text('учебный образец')
    expect(ab.get_by_test_id('mechanic-ab-decision')).to_contain_text('паспортное сравнение с ней невозможно')
    expect(table.locator('tbody tr').first.locator('td').first).to_have_text('Неизвестно')
    expect(ab.get_by_test_id('mechanic-grease-B').first).to_have_attribute('aria-pressed','true')
    shot('DEV94-special-A','mechanic-ab-decision')
    ab.get_by_test_id('dev93-choose-a').click()
    expect(editor).to_be_focused()
    expect(material.get_by_test_id('dev94-special-a-editor')).to_be_visible()
    a_query.fill('Shell Gadus S2 V220 2')
    material.get_by_test_id('quick-grease-apply-return').click()
    expect(editor).to_be_hidden()
    expect(ab.get_by_test_id('dev94-special-a')).to_have_count(0)
    expect(ab.get_by_test_id('mechanic-grease-B').first).to_have_attribute('aria-pressed','true')
    expect(q.get_by_test_id('quick-material-summary')).to_contain_text('Shell Gadus S2 V220 2')
    shot('DEV94-restored-A','mechanic-ab-table')
    # A real candidate outside the catalogue can be transcribed from its TDS.
    # This fixture is deliberately not a real product; no catalogue or A write.
    manual_b_before=saved()
    manual_b_backup=teaching_readonly_rpc(page,'backup.export')
    b_query.fill('Марка B вне справочника DEV95')
    expect(ab.get_by_test_id('dev94-ab-no-match')).to_contain_text('Не заменяйте отсутствующую карточку')
    expect(ab.get_by_test_id('dev95-manual-b')).to_have_count(0)
    ab.get_by_test_id('dev95-open-b').click()
    form=ab.get_by_test_id('dev95-manual-b')
    expect(form).to_be_visible()
    expect(table).to_have_count(0)
    apply_b=form.get_by_test_id('dev95-apply-b')
    expect(apply_b).to_be_disabled()
    form.get_by_label('Точная марка B',exact=True).fill('QA-профиль B вне каталога')
    expect(apply_b).to_be_disabled()
    form.get_by_label('Источник B',exact=True).fill('QA fixture: условный паспорт для проверки интерфейса, не реальный TDS')
    form.get_by_label('NLGI B',exact=True).select_option('2')
    form.get_by_label('Тип загустителя B',exact=True).fill('Литиевый')
    form.get_by_label('Базовое масло B',exact=True).fill('Минеральное')
    nu40=form.get_by_label('B: вязкость при 40 °C, мм²/с',exact=True)
    nu40.fill('не число')
    expect(nu40).to_have_attribute('aria-invalid','true')
    expect(apply_b).to_be_disabled()
    nu40.fill('0')
    expect(apply_b).to_be_disabled()
    nu40.fill('150,5')
    expect(nu40).to_have_attribute('aria-invalid','false')
    tmin=form.get_by_label('B: нижняя рабочая температура, °C',exact=True)
    tmax=form.get_by_label('B: верхняя рабочая температура, °C',exact=True)
    tmin.fill('-20');tmax.fill('-30')
    expect(apply_b).to_be_disabled()
    expect(form.get_by_test_id('dev95-manual-b-issue')).to_contain_text('Проверьте диапазон температур')
    tmax.fill('60')
    expect(apply_b).to_be_enabled()
    shot('DEV95-manual-B-entry','dev95-manual-b')
    apply_b.click()
    expect(form).to_have_count(0)
    expect(ab.get_by_test_id('dev95-manual-b-selected')).to_contain_text('источник не проверен')
    expect(table).to_contain_text('Shell Gadus S2 V220 2')
    expect(table).to_contain_text('QA-профиль B вне каталога')
    expect(table.locator('tbody tr').filter(has_text='Вязкость при 40 °C').locator('td').last).to_have_text('150,5 мм²/с')
    expect(table.locator('tbody tr').filter(has_text='Вязкость при 100 °C').locator('td').last).to_have_text('Неизвестно')
    expect(ab.get_by_test_id('mechanic-ab-decision')).to_contain_text('вне указанного паспортного диапазона')
    expect(ab.get_by_test_id('mechanic-ab-decision')).to_contain_text('Нет подтверждения совместимости')
    expect(ab.get_by_test_id('dev93-ab-source-b')).to_contain_text('QA fixture:')
    expect(ab.get_by_test_id('dev93-ab-source-b')).to_contain_text('Ручной ввод пользователя')
    expect(ab).to_contain_text('перенос в план обслуживания недоступен')
    expect(q.get_by_test_id('quick-material-summary')).to_contain_text('Shell Gadus S2 V220 2')
    assert saved()==manual_b_before
    assert teaching_readonly_rpc(page,'backup.export')==manual_b_backup
    shot('DEV95-manual-B-comparison','mechanic-ab-table')
    # Cancel an edit, keep the old candidate and return to catalogue on request.
    ab.get_by_test_id('dev95-open-b').click()
    expect(form.get_by_label('Точная марка B',exact=True)).to_have_value('QA-профиль B вне каталога')
    form.get_by_label('Точная марка B',exact=True).fill('Учебный NLGI 2')
    expect(apply_b).to_be_disabled()
    form.get_by_test_id('dev95-cancel-b').click()
    expect(table).to_contain_text('QA-профиль B вне каталога')
    task('relube');task('replacement')
    expect(ab.get_by_test_id('dev95-manual-b-selected')).to_be_visible()
    expect(table).to_contain_text('QA-профиль B вне каталога')
    ab.get_by_test_id('dev95-catalog-b').click()
    b_query.fill('QA-профиль B вне каталога')
    expect(ab.get_by_test_id('mechanic-grease-B')).to_have_count(0)
    b_query.fill('Shell Gadus S2 V100 2')
    ab.get_by_test_id('mechanic-grease-B').first.click()
    expect(ab.get_by_test_id('dev95-manual-b-selected')).to_have_count(0)
    expect(table).to_contain_text('Shell Gadus S2 V100 2')
    assert saved()==manual_b_before
    assert teaching_readonly_rpc(page,'backup.export')==manual_b_backup
    task('relube');recommended('Q-SKF-SIDE')
    confirm_fixture_service_route(q,'side');calc('41,4 г')
    # Link only a confirmed calculated dose. A separate manual entry must survive revocation.
    choose_calculator_method(select,'PLAN-FEED-DAILY')
    field('dose').fill('12')
    expect(field('dose')).to_have_value('12')
    choose_calculator_method(select,'PLAN-AUTO')
    field('interval').fill('600')
    q.get_by_test_id('handoff-use-Q-SKF-SIDE').click()
    expect(q.get_by_test_id('plan-linked-dose')).to_contain_text('41,4')
    outcome=q.get_by_test_id('dev8-evidence')
    partial=outcome.get_by_test_id('partial-planning')
    expect(partial).to_be_visible()
    expect(q.get_by_test_id('partial-planning')).to_have_count(1)
    expect(q.locator('.simple-method').get_by_test_id('partial-planning')).to_have_count(0)
    expect(partial.get_by_test_id('partial-card-feed')).to_have_attribute('data-state','ready')
    assert math.isclose(float(partial.get_by_test_id('partial-value-feed').get_attribute('data-value')),41.4/600,rel_tol=1e-12)
    expect(partial.get_by_test_id('partial-card-annual')).to_have_attribute('data-state','unavailable')
    expect(outcome.get_by_test_id('simple-compare-toggle')).to_have_count(0)
    expect(outcome).to_contain_text('Полный расчёт')
    shot('DEV100-planning-results','partial-planning')
    q.get_by_test_id('handoff-remember-dose').click()
    expect(q.get_by_test_id('handoff-recovery-dose')).to_have_attribute('data-state','active')
    choose_calculator_method(select,'PLAN-FEED-DAILY')
    expect(field('dose')).to_have_value('12')
    route.select_option('unknown')
    choose_calculator_method(select,'PLAN-AUTO');no_source()
    expect(field('dose')).to_have_value('')
    expect(partial.get_by_test_id('partial-card-feed')).to_have_attribute('data-state','unavailable')
    expect(partial.get_by_test_id('partial-value-feed')).to_have_text('—')
    shot('DEV100-planning-revoked','partial-planning')
    choose_calculator_method(select,'PLAN-FEED-DAILY');expect(field('dose')).to_have_value('12')
    choose_calculator_method(select,'Q-SKF-SIDE');blocked('Не указан подтверждённый путь')
    choose_calculator_method(select,'PLAN-AUTO');no_source()
    assert not saved().get('planningIntents')
    shot('15-route-revoked','planning-handoff')
    page.reload();assert_calculator_entry(page)
    expect(select).to_have_value('PLAN-AUTO');no_source()
    expect(field('dose')).to_have_value('')
    choose_calculator_method(select,'PLAN-FEED-DAILY');expect(field('dose')).to_have_value('12')
    # Second path: the separate exact sleeve assembly and confirmed ring route.
    task('relube');pick('SNL 520-617','SKF:SNL520_617__B22220_EK:TSN520L_SNL520_617_90')
    recommended('Q-SKF-RING')
    confirm_fixture_service_route(q,'ring');calc('16,56 г');shot('16-SNL-ring')
    ring_draft=saved()
    tasks.get_by_test_id('mechanic-task-methods').click()
    expect(rows.first).to_have_attribute('data-method-id','Q-SKF-RING')
    expect(rows.first).to_have_attribute('data-fit','candidate')
    expect(shared_conditions).to_have_attribute('data-route','ring')
    expect(select).to_have_value('Q-SKF-RING')
    expect(q.get_by_test_id('simple-result-value')).to_have_text('16,56 г')
    shot('DEV77-ring-first','method-picker')
    calculator_pane(page,'calc')
    assert saved()==ring_draft
    choose_calculator_method(select,'PLAN-AUTO')
    q.get_by_test_id('handoff-use-Q-SKF-RING').click()
    expect(q.get_by_test_id('plan-linked-dose')).to_contain_text('16,56')
    q.get_by_test_id('handoff-remember-dose').click()
    expect(q.get_by_test_id('handoff-recovery-dose')).to_have_attribute('data-state','active')
    served.select_option('unknown')
    no_source();expect(field('dose')).to_have_value('')
    choose_calculator_method(select,'Q-SKF-RING');blocked('Не подтверждена обслуживаемость')
    choose_calculator_method(select,'PLAN-AUTO');no_source()
    assert not saved().get('planningIntents')
    page.reload();assert_calculator_entry(page)
    no_source();expect(field('dose')).to_have_value('')
    choose_calculator_method(select,'PLAN-FEED-DAILY');expect(field('dose')).to_have_value('12')
    shot('17-manual-dose-after-restart','planning-handoff')
    choose_calculator_method(select,'Q-SKF-VOL')
    expect(cage_toggle).to_have_count(0)
    expect(cage).to_be_visible()
    expect(cage).to_have_value('unknown')
    shot('DEV96-cage-required-for-fill','mechanic-service-check')
    assert teaching_readonly_rpc(page,'backup.export')==before
    (output/'mechanic-clean-start.json').write_text(json.dumps({
        'status':'success','viewport':[width,height],
        'renderer_transport':'installed_stdio' if page.evaluate("'__TAURI_INTERNALS__' in window") else 'source_http',
        'dev78_optional_filter_collapsed':True,'dev78_direct_status_filters':True,'dev78_active_refinement_retained':True,'dev78_picker_draft_unchanged':True,
        'dev77_side_first':True,'dev77_ring_first':True,'dev77_single_service_editor':True,'dev77_filter_draft_unchanged':True,
        'dev76_contextual_picker':True,'dev76_all_100_grouped':True,'dev76_all_11_blocked':True,'dev76_draft_unchanged':True,'dev76_full_width_discovery':True,
        'open_6205_g':3.9,'sealed_6205_blocked':True,'tapered_B_mm':15,'tapered_T_mm':16.25,'tapered_SKF_side_g':4.225,'tapered_SKF_ring_g':1.69,'tapered_missing_T_blocked':True,
        'ucp205_unconfirmed_blocked':True,'unknown_bearing_housing_manual':True,
        'snl_side_g':41.4,'snl_ring_g':16.56,'missing_t0_dose_retained':True,
        'AB_passports_only':True,'unknown_route_revoked':True,'unknown_service_revoked':True,
        'no_recovery_link_for_unknown_conditions':True,'manual_dose_preserved':True,'archive_backup_equal':True,
        'analysis_blocked_without_route':True,'skf_original_table_links':True,
        'dev9_contextual_selector':True,'dev9_independent_dose_interval':True,'dev9_companion_blocks_unknown_route':True,
        'dev92_exact_object_identity':True,'dev92_active_recommendation':True,'dev92_analysis_before_trace':True,
        'dev94_A_editor_on_request':True,'dev94_special_profiles_not_trade_candidates':True,'dev94_special_A_retained_not_passport':True,'dev94_B_retained':True,
        'dev95_manual_B_isolated':True,'dev95_manual_B_bad_number_blocked':True,'dev95_manual_B_unknown_preserved':True,'dev95_manual_B_no_archive_write':True,'dev95_manual_B_cancel_and_return':True,
        'dev96_optional_cage_visible_on_request':True,'dev96_cage_disclosure_keeps_draft':True,'dev96_fill_cage_visible':True,
        'dev97_primary_tasks_visible':True,'dev97_specialist_tasks_disclosed':True,'dev97_active_specialist_retained':True,'dev97_task_browse_keeps_draft_and_result':True,
        'dev98_fill_checklist_current_mode':True,'dev98_fill_checklist_conditional_required':True,'dev98_explicit_zero_not_missing':True,
        'dev99_inline_guide_current_fill_mode':True,'dev99_focus_shared_local_choice':True,'dev99_focus_keeps_draft':True,
        'dev100_partial_results_in_outcome':True,'dev100_linked_feed_current':True,'dev100_revoked_feed_unavailable':True,
        'production_approved':False},ensure_ascii=False,indent=2),encoding='utf-8')
    print(f'Mechanic clean start {width}x{height}: PASS; tasks, exact nodes, dose guard and draft, A/B',flush=True)


def ux_six_fresh_databases(output,temp,env,scenario=ux_six_scenario,folder='ux-six'):
    for width,height in ((1366,768),(390,844)):
        target=output/folder/f'{width}x{height}'
        target.mkdir(parents=True,exist_ok=True)
        port=free_port()
        args=[sys.executable,'-m','tribolab.local_app','--no-browser','--db',str(Path(temp)/f'{folder}-{width}'/'projects.sqlite3'),'--port',str(port)]
        with (target/'process.log').open('wb') as log:
            child=subprocess.Popen(args,cwd=ROOT,env=env,stdout=log,stderr=subprocess.STDOUT)
            try:
                deadline=time.monotonic()+30
                while time.monotonic()<deadline:
                    if child.poll() is not None:raise RuntimeError('UX source service exited')
                    try:
                        with socket.create_connection(('127.0.0.1',port),timeout=.5):break
                    except OSError:time.sleep(.2)
                with sync_playwright() as pw:
                    browser=pw.chromium.launch(headless=True,args=['--use-angle=swiftshader','--enable-unsafe-swiftshader','--no-sandbox'])
                    page=browser.new_page(viewport={'width':width,'height':height},accept_downloads=True)
                    # Keep only path/method/status and timing; no payloads,
                    # token, headers or query strings. Track pending requests.
                    from collections import deque
                    from urllib.parse import urlsplit
                    events=deque(maxlen=200)
                    pending={}
                    def begin(req):
                        path=urlsplit(req.url).path
                        if path.startswith('/api/'):pending[req]={'method':req.method,'path':path,'start':time.monotonic()}
                    def finish(req,kind,status=None):
                        row=pending.pop(req,None)
                        if row is not None:
                            row['elapsed_ms']=round((time.monotonic()-row.pop('start'))*1000)
                            row['event']=kind;row['status']=status
                            events.append(row)
                    page.on('request',begin)
                    page.on('response',lambda res:finish(res.request,'response',res.status))
                    page.on('requestfailed',lambda req:finish(req,'failed',req.failure))
                    page.goto(f'http://127.0.0.1:{port}/workspace/')
                    try:scenario(page,target,width,height)
                    except Exception:
                        (target/'startup-request-trace.json').write_text(json.dumps({
                            'recent':list(events),'pending':[{**{k:v for k,v in row.items() if k!='start'},'elapsed_ms':round((time.monotonic()-row['start'])*1000)} for row in pending.values()]
                        },ensure_ascii=False,indent=2),encoding='utf-8')
                        capture_failure(page,target);raise
                    finally:browser.close()
            finally:
                if child.poll() is None:child.terminate()
                try:child.wait(timeout=10)
                except subprocess.TimeoutExpired:child.kill();child.wait()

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
                        # Verify shipped default before entering the preserved
                        # legacy regression harness. No legacy navigation is
                        # visible in the calculator-only user entry point.
                        assert_calculator_entry(page)
                        enter_legacy_qa(page)
                        scenario(page,output)
                        prepare_quick_restart(page,output)
                        page.evaluate("location.hash=''")
                        expect(page.get_by_test_id('calculator-only')).to_be_visible(timeout=45000)
                        if not exe:page.reload()
                        verify_quick_restart(page,output)
                        calculator_only_acceptance(page,output)
                        p2_normal_inventory(page,output)
                        prepare_p2_comparison(page,output)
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

        # Separate Python process and fresh Chromium profile over the same
        # disposable SQLite database, after the first process exited.
        if not exe:
            with (output/'comparison-restart-process.log').open('wb') as log:
                restarted=subprocess.Popen(args,cwd=ROOT,env=env,stdout=log,stderr=subprocess.STDOUT)
                try:
                    deadline=time.monotonic()+20
                    while time.monotonic()<deadline:
                        if restarted.poll() is not None:raise RuntimeError('Restarted service exited')
                        try:
                            with socket.create_connection(('127.0.0.1',port),timeout=.5):break
                        except OSError:time.sleep(.2)
                    with sync_playwright() as pw:
                        browser=pw.chromium.launch(headless=True,args=['--use-angle=swiftshader','--enable-unsafe-swiftshader','--no-sandbox'])
                        page=browser.new_page(viewport={'width':1440,'height':1000})
                        page.goto(f'http://127.0.0.1:{port}/workspace/')
                        try:verify_p2_comparison(page,output)
                        except Exception:
                            capture_failure(page,output);raise
                        finally:browser.close()
                finally:
                    if restarted.poll() is None:restarted.terminate()
                    try:restarted.wait(timeout=10)
                    except subprocess.TimeoutExpired:restarted.kill();restarted.wait()


        # Restore the exported v6 in a separate empty SQLite pair via the
        # actual frontend. No copied database files or mocked RPC.
        if not exe:
            restored_out=output/'grease-clean-restore'
            restored_out.mkdir(parents=True,exist_ok=True)
            restore_port=free_port()
            restore_args=[sys.executable,'-m','tribolab.local_app','--no-browser','--db',str(Path(temp)/'grease-restored'/'projects.sqlite3'),'--port',str(restore_port)]
            with (restored_out/'process.log').open('wb') as log:
                clean=subprocess.Popen(restore_args,cwd=ROOT,env=env,stdout=log,stderr=subprocess.STDOUT)
                try:
                    deadline=time.monotonic()+20
                    while time.monotonic()<deadline:
                        if clean.poll() is not None:raise RuntimeError('Clean restore service exited')
                        try:
                            with socket.create_connection(('127.0.0.1',restore_port),timeout=.5):break
                        except OSError:time.sleep(.2)
                    with sync_playwright() as pw:
                        browser=pw.chromium.launch(headless=True,args=['--use-angle=swiftshader','--enable-unsafe-swiftshader','--no-sandbox'])
                        page=browser.new_page(viewport={'width':1440,'height':1000},accept_downloads=True)
                        page.goto(f'http://127.0.0.1:{restore_port}/workspace/')
                        try:verify_grease_backup_restart(page,restored_out,output,restore=True)
                        except Exception:
                            capture_failure(page,restored_out);raise
                        finally:browser.close()
                finally:
                    if clean.poll() is None:clean.terminate()
                    try:clean.wait(timeout=10)
                    except subprocess.TimeoutExpired:clean.kill();clean.wait()

        if not exe:
            ux_six_fresh_databases(output,temp,env,mechanic_clean_start,'mechanic-clean-start')
            ux_six_fresh_databases(output,temp,env)
            ux_six_fresh_databases(output,temp,env,lab_ab_pass1,'lab-ab-pass1')
            ux_six_fresh_databases(output,temp,env,engineer_4g_quick_scenario,'engineer-4g-ui')
            ux_six_fresh_databases(output,temp,env,alternative_planning_scenario,'planning-alternative')

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--exe',type=Path);p.add_argument('--output',type=Path,required=True);a=p.parse_args();run(a.exe,a.output)
