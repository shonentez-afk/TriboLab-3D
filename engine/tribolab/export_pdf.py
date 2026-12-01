"""Offline, searchable PDF representation of an immutable verified report.

Uses installed OS TrueType fonts (no network, no font paths from renderer).
Full canonical JSON remains the authoritative source; this is a readable copy.
"""
from base64 import b64encode
from hashlib import sha256
from io import BytesIO
from pathlib import Path
from threading import Lock
from xml.sax.saxutils import escape
import json
import os
from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT,TA_RIGHT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import SimpleDocTemplate,Paragraph,Spacer,LongTable,TableStyle
from .multicalc import verify_report
from .protocol import MAX_LINE
from .font_embedding import load_font

REG='TriboPassport'
BOLD='TriboPassportBold'
_lock=Lock()
_font_evidence=None
TEAL=colors.HexColor('#164A5A')
TEXT=colors.HexColor('#243640')
LIGHT=colors.HexColor('#EDF3F5')
LINE=colors.HexColor('#D6E0E4')
MUTED=colors.HexColor('#536A73')

def font_candidates():
    win=Path(os.environ.get('WINDIR',r'C:\Windows'))/'Fonts'
    return [
        (Path('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'),Path('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf')),
        (win/'arial.ttf',win/'arialbd.ttf'),
        (win/'segoeui.ttf',win/'segoeuib.ttf'),
    ]

def checked_font_pair(candidates):
    for regular,bold in candidates:
        try:
            # Parse both rights records BEFORE registration. Feed the exact
            # checked bytes to TTFont; do not reopen paths or patch flags.
            regular_data,regular_info=load_font(regular)
            bold_data,bold_info=load_font(bold)
            a,b=TTFont(REG,BytesIO(regular_data)),TTFont(BOLD,BytesIO(bold_data))
            required=''.join(chr(c) for c in range(0x410,0x450))+'Ёё1234567890'
            if not all(a.face.charToGlyph.get(ord(ch),0)>0 and b.face.charToGlyph.get(ord(ch),0)>0 for ch in required):
                continue
            if a.face.name==b.face.name:continue
            return a,b,dict(policy='tribolab-document-subset/1',regular=regular_info,bold=bold_info,
                            legal_approval=False)
        except Exception:
            # Missing/unsupported/restricted pair: try next known system pair.
            continue
    raise ValueError('Не найдена пара системных шрифтов с кириллицей и разрешённым fsType для встраивания подмножеств в PDF. Используйте HTML/XLSX. PDF не создан.')

def fonts():
    global _font_evidence
    with _lock:
        if _font_evidence is not None and REG in pdfmetrics.getRegisteredFontNames() and BOLD in pdfmetrics.getRegisteredFontNames():
            return _font_evidence
        a,b,info=checked_font_pair(font_candidates())
        pdfmetrics.registerFont(a);pdfmetrics.registerFont(b)
        _font_evidence=info
        return _font_evidence

def display(v):
    if v is None:return 'Не задано / не рассчитано'
    if type(v) is bool:return 'Да' if v else 'Нет'
    if isinstance(v,(dict,list)):return json.dumps(v,ensure_ascii=False,sort_keys=True,allow_nan=False)
    return str(v)

def safe_text(v,font):
    # Escape XML markup from all values, including user-entered provenance.
    # Preserve unsupported characters as visible Unicode code points.
    cmap=pdfmetrics.getFont(font).face.charToGlyph
    raw=display(v).replace('\r\n','\n').replace('\r','\n').replace('\t','    ')
    raw=''.join(c if c=='\n' or ord(c) in cmap and ord(c)>=32 else f'[U+{ord(c):04X}]' for c in raw)
    return escape(raw).replace('\n','<br/>')

def flatten(v,path=''):
    if isinstance(v,dict) and v:
        for k,x in v.items():yield from flatten(x,path+'.'+k if path else k)
    elif isinstance(v,list) and v:
        for i,x in enumerate(v):yield from flatten(x,f'{path}[{i}]')
    else:yield path,v

def report_pdf(obj):
    r=verify_report(obj);embedding=fonts()
    bio=BytesIO()
    doc=SimpleDocTemplate(bio,pagesize=A4,leftMargin=42,rightMargin=42,topMargin=60,bottomMargin=50,
                         title='TriboLab 3D — инженерный паспорт',author='TriboLab 3D',
                         subject='Verified passport '+r['sha256'])
    # Frames inside SimpleDocTemplate include 6 pt padding on each side.
    width=doc.width-12
    styles={
        'title':ParagraphStyle('Title',fontName=BOLD,fontSize=22,leading=27,textColor=TEAL,spaceAfter=12),
        'heading':ParagraphStyle('Heading',fontName=BOLD,fontSize=13,leading=17,textColor=TEAL,spaceBefore=13,spaceAfter=6,keepWithNext=True),
        'sub':ParagraphStyle('Sub',fontName=BOLD,fontSize=11,leading=15,textColor=TEAL,spaceBefore=10,spaceAfter=5,keepWithNext=True),
        'body':ParagraphStyle('Body',fontName=REG,fontSize=9.6,leading=13,textColor=TEXT,spaceAfter=6,splitLongWords=True),
        'small':ParagraphStyle('Small',fontName=REG,fontSize=8.5,leading=11,textColor=MUTED,spaceAfter=5,splitLongWords=True),
        'cell':ParagraphStyle('Cell',fontName=REG,fontSize=8.7,leading=12,textColor=TEXT,splitLongWords=True),
        'number':ParagraphStyle('Number',fontName=REG,fontSize=8.7,leading=12,textColor=TEXT,alignment=TA_RIGHT,splitLongWords=True),
        'th':ParagraphStyle('TH',fontName=BOLD,fontSize=8.7,leading=12,textColor=colors.white,splitLongWords=True),
    }
    def para(v,style='body'):
        st=styles[style];return Paragraph(safe_text(v,st.fontName),st)
    story=[]
    def add(v,style='body'):story.append(para(v,style))
    def table(headers,rows,weights,numeric=()):
        if not rows:return
        data=[[para(v,'th') for v in headers]]
        data += [[para(v,'number' if j in numeric else 'cell') for j,v in enumerate(row)] for row in rows]
        t=LongTable(data,colWidths=[width*w/sum(weights) for w in weights],repeatRows=1,splitByRow=1,splitInRow=1,hAlign='LEFT')
        t.setStyle(TableStyle([
            ('BACKGROUND',(0,0),(-1,0),TEAL),('ROWBACKGROUNDS',(0,1),(-1,-1),[colors.white,LIGHT]),
            ('LINEBELOW',(0,0),(-1,0),.5,TEAL),('LINEBELOW',(0,-1),(-1,-1),.5,LINE),
            ('VALIGN',(0,0),(-1,-1),'TOP'),('LEFTPADDING',(0,0),(-1,-1),7),
            ('RIGHTPADDING',(0,0),(-1,-1),7),('TOPPADDING',(0,0),(-1,-1),5),('BOTTOMPADDING',(0,0),(-1,-1),5),
        ]))
        story.extend([t,Spacer(1,7)])
    inp=r['input'];b=inp['bearing'];g=inp['grease']
    add('Инженерный паспорт расчёта','title')
    add(f'{b["designation"]}  /  {g["name"]}','heading')
    add('УСЛОВНЫЙ ИНЖЕНЕРНЫЙ РАСЧЁТ · НЕ УТВЕРЖДЁННАЯ НОРМА','body')
    table(['Параметр','Значение'],[
        ['Ревизия паспорта',r['revision']],['SHA-256',r['sha256']],
        ['Обороты, об/мин',inp.get('rpm')],['Температура, °C',inp.get('temperature_c')],
        ['Утверждено',r['approved']],['Уровень модели','G1 / L1 — схема, не CAD и не CFD'],
    ],[1,2.1])
    add(r['source_note'],'small')
    add('Шрифты: '+embedding['regular']['filename']+' / '+embedding['bold']['filename']+'; fsType='+str(embedding['regular']['fs_type'])+'/'+str(embedding['bold']['fs_type'])+'. Техническая проверка разрешения подмножеств; не юридическое заключение.','small')
    add('1. Итоги расчётов','heading')
    add('Разные виды операций и статистические основания не объединяются в норму. Десятичная точка сохраняет представление чисел в JSON.','small')
    table(['Метод','Статус','Значение','Ед.'],[
        [x['method_id'],x['status'],x['value'],x['unit'] or '—'] for x in r['results']
    ],[1.4,1.35,1.25,.65],numeric=(2,))
    add('2. Сравнение совместимых результатов','heading')
    if not r['comparisons']:add('Нет групп с совпадающими видом, основанием и единицей.')
    for c in r['comparisons']:
        table(['Параметр','Значение'],list(flatten(c)),[1,2.1])
    add('3. Методы, источники и ход расчёта','heading')
    for x in r['results']:
        add(x['method_id']+' · '+x['status'],'sub')
        table(['Поле результата','Значение'],list(flatten({k:v for k,v in x.items() if k!='method_id'})),[1.15,2.35])
    add('4. Все исходные данные','heading')
    add('Имена полей совпадают с проверяемым JSON. Не заданные значения не заменены нулями. Точная машинная версия — исходный JSON с указанным SHA-256.','small')
    table(['Путь исходного поля','Значение'],list(flatten(inp)),[1.2,2])
    def decorate(canvas,doc):
        canvas.saveState()
        W,H=A4
        canvas.setStrokeColor(LINE);canvas.line(48,H-43,W-48,H-43)
        canvas.setFont(BOLD,10);canvas.setFillColor(TEAL);canvas.drawString(48,H-32,'TriboLab 3D  /  Engineering Lab')
        canvas.setFont(REG,8);canvas.setFillColor(MUTED);canvas.drawRightString(W-48,H-32,'Паспорт · '+r['revision'])
        canvas.line(48,38,W-48,38)
        canvas.setFont(REG,7.3);canvas.drawString(48,25,'SHA-256 '+r['sha256'])
        canvas.drawRightString(W-48,25,'Стр. '+str(doc.page))
        canvas.restoreState()
    doc.build(story,onFirstPage=decorate,onLaterPages=decorate)
    data=bio.getvalue();payload=b64encode(data).decode('ascii')
    if len(payload)>MAX_LINE-4096:raise ValueError('PDF превышает лимит транспорта; разделите расчёт. Исходный паспорт не изменён.')
    return dict(filename='passport-'+r['sha256'][:12]+'.pdf',mime='application/pdf',content_base64=payload,
                sha256=sha256(data).hexdigest(),report_sha256=r['sha256'],font_embedding=embedding)
