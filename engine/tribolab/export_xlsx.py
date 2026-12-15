"""Read-only, offline OOXML export of a verified immutable passport.
Text is explicitly inlineStr; no executable cell formulas or external links.
No additional packaged runtime dependencies.
"""
from io import BytesIO
from zipfile import ZipFile, ZIP_DEFLATED
from base64 import b64encode
from hashlib import sha256
from xml.sax.saxutils import escape
import json
import re
from .multicalc import verify_report
from .protocol import MAX_LINE

MIME='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
NS='http://schemas.openxmlformats.org/spreadsheetml/2006/main'
REL='http://schemas.openxmlformats.org/officeDocument/2006/relationships'
PKG='http://schemas.openxmlformats.org/package/2006/relationships'
CT='http://schemas.openxmlformats.org/package/2006/content-types'
XML='<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
def txt(v):
    if isinstance(v,(dict,list)):v=json.dumps(v,ensure_ascii=False,sort_keys=True,allow_nan=False)
    if type(v) is bool:v='Да' if v else 'Нет'
    # XML 1.0 forbids control chars; use visible replacement, not silent removal.
    return escape(re.sub(r'[\x00-\x08\x0b\x0c\x0e-\x1f\ud800-\udfff\ufffe\uffff]','\ufffd',str(v)))

def col(n):
    r=''
    while n:
        n,m=divmod(n-1,26);r=chr(65+m)+r
    return r
def sheet(rows,widths):
    out=[]
    for i,row in enumerate(rows,1):
        cs=[]
        for j,v in enumerate(row,1):
            if v is None:continue
            ref=col(j)+str(i);style=' s="1"' if i==1 else ''
            if type(v) in (float,int):cs.append(f'<c r="{ref}"{style}><v>{v}</v></c>')
            else:cs.append(f'<c r="{ref}" t="inlineStr"{style}><is><t xml:space="preserve">{txt(v)}</t></is></c>')
        out.append(f'<row r="{i}">{"".join(cs)}</row>')
    cols=''.join(f'<col min="{i}" max="{i}" width="{w}" customWidth="1"/>' for i,w in enumerate(widths,1))
    return XML+f'<worksheet xmlns="{NS}"><sheetViews><sheetView workbookViewId="0"><pane ySplit="1" topLeftCell="A2" activePane="bottomLeft" state="frozen"/></sheetView></sheetViews><cols>{cols}</cols><sheetData>{"".join(out)}</sheetData><autoFilter ref="A1:{col(len(widths))}{len(rows)}"/></worksheet>'

def flat(v,path=''):
    if isinstance(v,dict):
        for k,x in v.items():yield from flat(x,path+'.'+k if path else k)
    elif isinstance(v,list):
        if not v:yield path,'[]'
        for i,x in enumerate(v):yield from flat(x,f'{path}[{i}]')
    else:yield path,v

def report_xlsx(obj):
    r=verify_report(obj)
    meta=[['Параметр','Значение'],['SHA-256 паспорта',r['sha256']],['Ревизия',r['revision']],
          ['Утверждено',False],['Ограничения',r['source_note']],['Назначение','Представление проверенного JSON; не производственная норма.']]
    inputs=[['Путь исходного параметра','Значение'],*[[k,v] for k,v in flat(r['input'])]]
    results=[['Метод','Статус','Значение','Единица','Вид','Основание','Формула','Источник','Место в источнике','Проверка источника','Примечания']]
    trace=[['Метод','Путь расчётной величины','Значение']]
    for x in r['results']:
        mid=x['method_id']
        results.append([mid,x['status'],x['value'],x['unit'],x['kind'],x['basis'],x['formula'],x['source_url'],x['source_location'],x['review'],' | '.join(x['notes'])])
        details={k:x[k] for k in ('trace','planning','mass_equivalent_g','scene','fill_balance') if k in x}
        trace.extend([mid,k,v] for k,v in flat(details))
    comp=[['Вид','Основание','Единица','Совместимые методы','Минимум','Максимум']]
    comp.extend([c['kind'],c['basis'],c['unit'],', '.join(c['methods']),c['minimum'],c['maximum']] for c in r['comparisons'])
    sheets=[('Паспорт',meta,[35,110]),('Исходные',inputs,[48,95]),('Результаты',results,[23,20,20,15,28,30,45,65,48,25,90]),('Сравнения',comp,[25,32,14,55,18,18]),('Ход расчёта',trace,[25,55,75])]
    bio=BytesIO()
    with ZipFile(bio,'w',ZIP_DEFLATED) as z:
        def put(name,data):z.writestr(name,data.encode('utf-8'))
        overrides=''.join(f'<Override PartName="/xl/worksheets/sheet{i}.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>' for i in range(1,len(sheets)+1))
        put('[Content_Types].xml',XML+f'<Types xmlns="{CT}"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/><Override PartName="/xl/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.styles+xml"/>{overrides}</Types>')
        put('_rels/.rels',XML+f'<Relationships xmlns="{PKG}"><Relationship Id="rId1" Type="{REL}/officeDocument" Target="xl/workbook.xml"/></Relationships>')
        entries=''.join(f'<sheet name="{name}" sheetId="{i}" r:id="rId{i}"/>' for i,(name,_,_) in enumerate(sheets,1))
        put('xl/workbook.xml',XML+f'<workbook xmlns="{NS}" xmlns:r="{REL}"><sheets>{entries}</sheets></workbook>')
        links=''.join(f'<Relationship Id="rId{i}" Type="{REL}/worksheet" Target="worksheets/sheet{i}.xml"/>' for i in range(1,len(sheets)+1))
        put('xl/_rels/workbook.xml.rels',XML+f'<Relationships xmlns="{PKG}">{links}<Relationship Id="rId{len(sheets)+1}" Type="{REL}/styles" Target="styles.xml"/></Relationships>')
        put('xl/styles.xml',XML+f'<styleSheet xmlns="{NS}"><fonts count="2"><font><sz val="11"/><name val="Calibri"/></font><font><b/><color rgb="FFFFFFFF"/><sz val="11"/><name val="Calibri"/></font></fonts><fills count="3"><fill><patternFill patternType="none"/></fill><fill><patternFill patternType="gray125"/></fill><fill><patternFill patternType="solid"><fgColor rgb="FF164A5A"/><bgColor indexed="64"/></patternFill></fill></fills><borders count="1"><border><left/><right/><top/><bottom/><diagonal/></border></borders><cellStyleXfs count="1"><xf numFmtId="0" fontId="0" fillId="0" borderId="0"/></cellStyleXfs><cellXfs count="2"><xf numFmtId="0" fontId="0" fillId="0" borderId="0" xfId="0"/><xf numFmtId="0" fontId="1" fillId="2" borderId="0" xfId="0" applyFont="1" applyFill="1"/></cellXfs><cellStyles count="1"><cellStyle name="Normal" xfId="0" builtinId="0"/></cellStyles></styleSheet>')
        for i,(_,rows,widths) in enumerate(sheets,1):put(f'xl/worksheets/sheet{i}.xml',sheet(rows,widths))
    data=bio.getvalue();payload=b64encode(data).decode('ascii')
    if len(payload)>MAX_LINE-4096:raise ValueError('Книга превышает лимит транспорта; разделите расчёт')
    return dict(filename='passport-'+r['sha256'][:12]+'.xlsx',mime=MIME,content_base64=payload,sha256=sha256(data).hexdigest(),report_sha256=r['sha256'])
