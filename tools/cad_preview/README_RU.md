## 02.12.2026 — автоматизированная приёмка пилота

Код `15f5b1a395b9ca48871a79efb14ae8285cc58247`, [Actions 46838664675](https://github.com/shonentez-afk/TriboLab-3D/actions/runs/46838664675) — 2/2 SUCCESS, три сценария unittest на каждой ОС. Первоначальный 46838433657 не запустился из-за YAML bare scalar с --only-binary=:all:, исправлен блоком run. Запуск 46838493573: реальный многотельный B-rep и отказы прошли, дюймовый fixture ошибочно записал координаты в мм с INCH header. В OCCT V7_8_1 StepData_StepModel кеширует WriteLengthUnit при создании; STEPControl_Writer::Transfer отдельно обновляет InternalParameters; STEPConstruct_UnitContext создаёт header по WriteUnit. Источники: [StepData_StepModel.cxx](https://github.com/Open-Cascade-SAS/OCCT/blob/V7_8_1/src/StepData/StepData_StepModel.cxx), [STEPControl_Writer.cxx](https://github.com/Open-Cascade-SAS/OCCT/blob/V7_8_1/src/STEPControl/STEPControl_Writer.cxx), [STEPConstruct_UnitContext.cxx](https://github.com/Open-Cascade-SAS/OCCT/blob/V7_8_1/src/STEPConstruct/STEPConstruct_UnitContext.cxx). R1 исправляет writer только в тесте, добавляет независимое чтение VERTEX_POINT/CARTESIAN_POINT исходника: 1/2/3 inch подтверждены обоими логами, GLB 25.4/50.8/76.2 мм. Конвертер не изменён и не использует угадываемые коэффициенты. [Windows fixture artifact 15583338291](https://github.com/shonentez-afk/TriboLab-3D/actions/runs/46838664675/artifacts/15583338291), [Ubuntu 15583139284](https://github.com/shonentez-afk/TriboLab-3D/actions/runs/46838664675/artifacts/15583139284). API SHA-256 ZIP b50720ba6393b97157954eb8a4125b44754536b2c5050bf3b904c27fbca355d9 / 4e2d764257400d2aa43b2a75deece9df1dad0f6ecdb802d9a83b0c9c4bc2bded. Независимое чтение байтов и визуальная проверка этих артефактов недоступны (container/Python ClientError). В приложение ничего не добавлено; внешний инструмент остаётся в candidate до интеграционного H4c1 gate 46838219944. Следующий шаг — проверяемый импорт конвертерного manifest в viewer и сквозной E2E именно конвертированных файлов; не считать подлинность/единицы/геометрию реальных OEM подтверждёнными. Повторно проверить оригинальный архив 23 файлов и реальные лицензии. STAND-01 partial, P2 OPEN / P3 NOT STARTED / no main merge.

---

# Локальная подготовка STEP для справочного 3D-стенда (H4c2a)

Это отдельный кандидат инструмента, не установленный компонент TriboLab 3D. Не скачивает файлы моделей, не редактирует расчётный узел. Первоначальный архив handoff из 23 оригинальных файлов сейчас не доступен для повторного чтения; не включён в тесты.

## Установка отдельно от приложения
Windows x64, CPython 3.12 (Linux x64 также в отдельном CI). Создать собственное окружение, не в runtime TriboLab:
```powershell
py -3.12 -m venv .venv-cad
.venv-cad\Scripts\python.exe -m pip install --only-binary=:all: --require-hashes -r tools/cad_preview/requirements-cp312-x64.txt
.venv-cad\Scripts\python.exe -m pip check
```
Для offline подготовить wheelhouse на доверенном подключённом ПК (тот же ABI/OS), проверить хеши, затем pip install --no-index --find-links на изолированном ПК. Используемая фиксированная версия OCP 7.8.1.1.post1, две конкретные wheel SHA взяты из [PyPI](https://pypi.org/project/cadquery-ocp-novtk/7.8.1.1.post1/#files). Это пилот, не заявление о безопасности/праве распространения wheel. Юридическая проверка OCCT/OCP и native components перед включением в поставку обязательна.

## Преобразование
```powershell
.venv-cad\Scripts\python.exe tools/cad_preview/step_to_glb.py "C:\CAD\source.step" "C:\CAD\preview.glb" --source "Точный источник / обозначение / редакция" --author "Правообладатель" --license local-only --accuracy reference --axes z-up --deflection-mm 0.1 --confirm-local-rights
```
Не ставить подтверждение, если нет права локального преобразования. Для CC0/CC BY выбрать соответствующее значение только по реальному источнику. --axes задаёт известную исходную систему координат, не угадывает ось вала. --expected-sha256 принимает SHA из исходного манифеста. Доступны z-up → Y-up с поворотом (x,z,-y) и y-up с сохранением осей; в GLB метры. Входные байты остаются неизменными. Никаких перезаписей. Результат: preview.glb и preview.cad.json. 

Конвертер реально передаёт STEP в OCCT, проверяет B-rep, обрабатывает замкнутые solids и mesh каждой грани, world transformations и winding, сверяет границы B-rep и треугольников, указывает фактический SHA, параметры и предел погрешности габаритов. Не переносит имена/цвета/PMI, не подтверждает реальное OEM-исполнение, не вычисляет полости и не обрабатывает CFD. Не гарантирует совпадение всех внутренних поверхностей, юридическое право или полную CAD-топологию. Отдельный процесс с 120 с timeout не является sandbox; только доверенные локальные файлы. Ограничения 16 МиБ, 128 solids, 20 000 faces, 500 000 vertices/triangles; при ошибке не подменять G1 или менять единицы наугад.

## В приложении
Открыть 3D-стенд → Справочный CAD → A или B. Внести источник, автора, лицензию, класс, подтвердить локальный просмотр. Выбрать исходный STEP как источник и полученный GLB для визуализации. Скопировать glb.sha256 из preview.cad.json в поле ожидаемого SHA. Метаданные сохранять рядом; они не являются подписанным доказательством и не расчётный паспорт. Никакие габариты не переносятся в исходные данные автоматически.

## Проверки
Отдельная workflow P2 isolated STEP reference converter на Ubuntu/Windows. Реальные синтетические B-rep: кольцо с отверстием и сдвинутый параллелепипед, отдельная запись в дюймах, проверка размерности/осей, идентичности исходника, индексов, полигонов, хешей, отказа неверного SHA/отсутствия права/пустого STEP. Исходные STEP/GLB/метаданные из теста сохраняются как CI-артефакты. Эти файлы не являются OEM-моделями. До зелёного CI и визуальной проверки конвертер не принят. Оригинальный архив, манифестный импорт, связь модели с точным узлом и физическая приёмка остаются открыты. P2 OPEN / P3 NOT STARTED / main untouched.
