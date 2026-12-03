"""Independent result-object classification; never an applicability approval."""
OBJECTS = {
  "bearing": [
    "Q-SKF-SIDE",
    "Q-SKF-RING",
    "Q-NSK-SAF",
    "Q-RENEW",
    "Q-SKF-PRECISION-MANUAL",
    "T-SKF-PRECISION-MANUAL",
    "Q-T-PRECISION",
    "T-STLE",
    "T-STLE-CATEGORIES",
    "T-SKF",
    "T-SKF-CHECKED",
    "T-SCHAEFFLER",
    "T-SCHAEFFLER-LIFE",
    "Q-FILL",
    "Q-NSK-INIT",
    "Q-SNR-FILL",
    "Q-NACHI-FILL",
    "Q-JTEKT-FILL",
    "Q-JTEKT-FILL-LOW",
    "Q-NACHI-INIT",
    "Q-NACHI-INIT-CONVERT",
    "Q-SNR-INIT",
    "Q-SNR-INIT-VOLUME",
    "Q-NTN-INIT",
    "Q-GL1",
    "Q-SKF-VOL",
    "Q-NTN-VOL",
    "Q-NACHI-RELUB",
    "Q-FAG",
    "Q-NKE-W",
    "Q-NKE-M",
    "Q-NKE-Y",
    "Q-KLUBER",
    "Q-STLE-W",
    "Q-STLE-M",
    "Q-STLE-Y",
    "T-NKE-LIFE",
    "T-NKE-INITIAL",
    "T-SNR",
    "Q-SNR",
    "PLAN-SNR-PAIR",
    "T-NTN",
    "T-NTN-MANUAL",
    "T-NSK",
    "T-JTEKT",
    "T-JTEKT-MANUAL",
    "T-NACHI",
    "T-FAG-LEGACY",
    "T-GFT-KLUBER",
    "T-GFT-INTERVAL",
    "T-KLUBER-F10Q",
    "T-KLUBER-F10Q-INTERVAL"
  ],
  "sealed": [
    "Q-SKF-SEALED-SRB",
    "L-SKF-GPF",
    "L-SKF-GPF-L1",
    "L-NSK-GENERAL",
    "L-NSK-WIDE",
    "L-NACHI",
    "L-JTEKT"
  ],
  "assembly": [
    "Q-HOUSING-SIDE",
    "Q-HOUSING-RING",
    "Q-SNL-LOW",
    "Q-SNV-FILL",
    "Q-SNCD-FILL",
    "Q-ASSEMBLY-FILL",
    "Q-RENEW-ASSEMBLY"
  ],
  "housing": [
    "Q-SNR-HOUSING-FILL"
  ],
  "seal": [
    "Q-SEAL-FILL",
    "Q-OEM-SEAL"
  ],
  "insert": [
    "Q-KOYO-INSERT-FACTORY",
    "T-KOYO-INSERT",
    "T-NSK-SELF-LUBE"
  ],
  "planning": [
    "PLAN-SKF-RENEW",
    "PLAN-AUTO",
    "PLAN-FEED-DAILY",
    "PLAN-VOLUME-RATE",
    "PLAN-WORK",
    "PLAN-STROKE",
    "T-DUTY",
    "T-DUTY-4"
  ],
  "purge": [
    "Q-PURGE",
    "Q-KLUBER-PURGE-VOLUME",
    "Q-FAG-STANDSTILL",
    "Q-KLUBER-STANDSTILL"
  ],
  "limited": ["Q-FAG-LIMITED"],
  "feed": [
    "Q-SKF-CONTINUOUS",
    "Q-KLUBER-CONTINUOUS",
    "Q-SCHAEFFLER-HOT-FEED",
    "Q-FAG-CONTINUOUS",
    "Q-AUTO-OEM"
  ],
  "machine": [
    "Q-OEM-RELUBE",
    "T-OEM-RELUBE",
    "Q-OEM-INITIAL",
    "Q-TIMKEN-RESULT",
    "Q-ABB-DAILY",
    "OEM"
  ],
  "mechanics": [
    "PLAN-EQUIVALENT-LOAD",
    "L-FATIGUE-BASE"
  ],
  "research": [
    "CONTACT",
    "OIL-GEAR-JOURNAL-SEAL"
  ]
}
LABELS = {
 'bearing':'Подшипник', 'sealed':'Закрытый / уплотнённый подшипник',
 'assembly':'Узел целиком', 'housing':'Полость корпуса', 'insert':'Вставной / корпусной подшипник',
 'seal':'Уплотнение', 'limited':'Ограниченная подача без отвода', 'purge':'Обновление с вытеснением', 'feed':'Специальная непрерывная подача',
 'planning':'Планирование / пересчёт', 'machine':'Точное исполнение оборудования / OEM',
 'mechanics':'Нагрузка и долговечность', 'research':'Исследования',
}
DESCRIPTIONS = {
 'bearing':'Результат относится к одному подшипнику, отдельно или в составе узла, а не к заполнению корпуса.',
 'sealed':'Только конкретное закрытое или обслуживаемое уплотнённое исполнение по условиям источника.',
 'assembly':'Сумма предусмотренных методикой полостей подшипника, корпуса и отдельных дополнительных зон.',
 'housing':'Только выделенная полость вне подшипника; не общий объём узла.',
 'insert':'Вставка либо конкретный корпусной узел. Различать диаметр отверстия вставки и вала, B/C/B1 и массу корпуса.',
 'seal':'Отдельная полость или порция уплотнения, не повторно учтённая в общей заправке.',
 'limited':'Ограниченная порция, когда свободный отвод не предусмотрен. Не является вытеснением старой смазки.',
 'purge':'Специальная операция обновления; необходимы подтверждённые отвод, процедура и условия.',
 'feed':'Подача за единицу времени, не разовая порция. Требуются разрешённые источник и схема отвода.',
 'planning':'Вспомогательный расчёт из уже обоснованных исходных значений, не норма OEM.',
 'machine':'Готовая величина для точной модели, редакции, позиции и операции; различать одну точку и весь узел.',
 'mechanics':'Расчёт нагрузки или усталостного ресурса; не количество пластичной смазки.',
 'research':'Отдельный исследовательский контур, не утверждённая методика смазывания.',
}
BY_ID = {mid:k for k,ids in OBJECTS.items() for mid in ids}
BEARING_VOLUME = {'Q-FILL':'capacity','Q-RENEW':'capacity','Q-NSK-INIT':'volume','Q-SNR-FILL':'volume','Q-NACHI-FILL':'volume','Q-JTEKT-FILL':'volume','Q-JTEKT-FILL-LOW':'volume','Q-KLUBER-CONTINUOUS':'volume','Q-SCHAEFFLER-HOT-FEED':'volume'}

def method_scope(card):
    mid=card['id']; obj=BY_ID[mid]; desc=DESCRIPTIONS[obj]
    mount='not_required'
    if obj in ('bearing','sealed'):mount='bare_or_mounted'
    if obj in ('assembly','housing','seal'):mount='housing_required'
    if obj=='insert':mount='insert_specific'
    if obj=='machine':mount='exact_equipment'
    if obj in ('purge','feed','limited'):mount='procedure_specific'
    if mid=='Q-NSK-SAF':
        mount='housing_required'
        desc='Доза одного подшипника в конкретном корпусе SAF, не полная заправка узла.'
    if mid in ('Q-HOUSING-SIDE','Q-HOUSING-RING','Q-SNL-LOW','Q-SNV-FILL','Q-SNCD-FILL'):mount='split_specific'
    if mid=='Q-KOYO-INSERT-FACTORY':desc='Оценка заводской заправки вставки, не корпуса и не инструкция по вскрытию.'
    fields={}
    if mid in BEARING_VOLUME:fields[BEARING_VOLUME[mid]]='bearing'
    if obj in ('assembly','housing'):fields.update({'housing_volume':'housing',**({'bearing_volume':'bearing'} if obj=='assembly' else {})})
    if mid=='Q-SEAL-FILL':fields['volume']='seal'
    if mid=='Q-KOYO-INSERT-FACTORY':fields['volume']='insert'
    return dict(object=obj,label=LABELS[obj],mounting=mount,description=desc,volume_inputs=fields)
