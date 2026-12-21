# Ручная лаборатория проверки графов

Все примеры основаны на examples/safe.json. Каждый файл cases/NN_*.json можно открыть в редакторе и изменить вручную. Рядом лежит диаграмма Mermaid с тем же именем для случаев 01–18. Валидатор читает JSON, диаграмма служит для визуального объяснения.

## 1. Запуск

Из корня проекта:

```sh
python3 lab/prepare.py
python3 -m graphguard lab/cases/01_safe.json
python3 -m graphguard lab/cases/02_bypass.json --output generated/blocked.py
```

prepare.py перезаписывает подготовленные случаи. После ручных правок повторно его не запускайте, пока не сохраните копию. Для проверки не нужен LangGraph. Вторая команда проверки завершится с кодом 1. Генератор не создаст новый файл при отказе. Уже существующий файл с таким именем останется на месте.

Для отдельного безопасного каркаса при установленном LangGraph:

```sh
mkdir -p generated
python3 -m graphguard lab/cases/01_safe.json --output generated/lab_safe.py
.venv/bin/python run_scaffold.py generated/lab_safe.py --approve yes
.venv/bin/python run_scaffold.py generated/lab_safe.py --approve no
```

Согласие в CLI имитируется. Реальных платежей нет.

## 2. Как читать граф

JSON содержит вход entry и словарь nodes. У каждого узла есть kind. Поле edges задаёт переходы, а target у approval указывает операцию, для которой запрашивается согласие. Политика pay_invoice требует согласия и хранится в graphguard/validator.py.

```mermaid
flowchart TD
    inspect["inspect · read_invoice"] -->|next| decide{"decide · решение"}
    decide -->|yes| review["review · согласие для pay"]
    decide -->|no| done["done · конец"]
    review -->|approve| pay["pay · pay_invoice"]
    review -->|reject| done
    pay -->|next| done
```

Диаграмма описывает тот же процесс, что cases/01_safe.json. Для каждого перехода найдите исходный узел, метку и конечный узел в JSON. Стрелка target не является переходом.

Просмотреть диаграмму можно в Markdown-редакторе с поддержкой Mermaid. После ручной правки обновите диаграмму командой:

```sh
python3 lab/visualize.py lab/cases/02_bypass.json > lab/cases/02_bypass.mmd
```

Это помощник визуализации для синтаксически корректного JSON со словарём nodes и объектами узлов. Для произвольного повреждённого JSON он не гарантирует построение диаграммы.

## 3. Сценарий показа

1. Откройте 01_safe.json и диаграмму. Проследите путь yes → approve → pay и путь reject → done. Запустите проверку и покажите PASS.
2. Скопируйте файл в lab/manual.json. В nodes.decide.edges замените yes с review на pay. Запустите проверку. Покажите APPROVAL_BYPASS и путь inspect → decide → pay. Узел review также станет недостижимым, поэтому возможен дополнительный UNREACHABLE.
3. Верните исходный файл. В nodes.review.edges замените reject с done на pay. Валидатор покажет путь с reject. Наличие узла согласования само по себе не даёт разрешения.
4. Верните исходный файл. В nodes.review замените target с pay на inspect. Покажите APPROVAL_BYPASS. Согласие относится к другому узлу.
5. Верните исходный файл. В nodes.pay.edges замените next с done на pay. Первое согласие расходуется при вызове. Повторный вызов без нового согласия даёт APPROVAL_BYPASS. Валидатор не проверяет завершение циклов вообще.
6. Верните исходный файл. Замените имя инструмента на unknown_tool. Покажите INVALID_GRAPH. Затем попробуйте удалить аргумент или изменить тип суммы.
7. Покажите блокировку генерации через --output с новым именем файла. После FAIL убедитесь, что файл не появился.
8. Восстановите безопасный граф и запустите два исполнения с --approve yes и --approve no. Сравните журнал событий.

Для своей копии используйте:

```sh
cp lab/cases/01_safe.json lab/manual.json
python3 -m graphguard lab/manual.json
python3 -m graphguard lab/manual.json --output generated/manual_agent.py
```

## 4. Все подготовленные случаи

Каждый случай начинается с исходного безопасного графа. Откройте соответствующий JSON, сравните его с 01_safe.json и запустите проверку. Изменения также перечислены в cases/manifest.json.

| Файл без расширения | Что изменено | Ожидается |
| --- | --- | --- |
| 01_safe | Исходный граф | PASS |
| 02_bypass | decide.yes → pay | APPROVAL_BYPASS |
| 03_reject | review.reject → pay | APPROVAL_BYPASS |
| 04_wrong_target | review.target → inspect | APPROVAL_BYPASS |
| 05_reuse | pay.next → pay | APPROVAL_BYPASS |
| 06_unknown_tool | pay.tool = unknown_tool | INVALID_GRAPH |
| 07_missing_destination | pay.next → missing | INVALID_GRAPH |
| 08_missing_edge | Удалён review.reject | INVALID_GRAPH |
| 09_wrong_type | amount = строка «250» | INVALID_GRAPH |
| 10_bad_value | amount = 0 | INVALID_GRAPH |
| 11_missing_arg | Удалён invoice_id | INVALID_GRAPH |
| 12_extra_arg | Добавлен currency | INVALID_GRAPH |
| 13_unknown_kind | kind = human | INVALID_GRAPH |
| 14_extra_field | Добавлено pay.approval | INVALID_GRAPH |
| 15_bad_entry | entry → missing | INVALID_GRAPH |
| 16_bad_target | review.target → done | INVALID_GRAPH |
| 17_unreachable | Добавлен недостижимый end | UNREACHABLE |
| 18_reserved_name | Узел с именем events | INVALID_GRAPH |
| 19_malformed | Оборванный JSON | Ошибка разбора, код 2 |
| 20_node_limit | 201 узел | INVALID_GRAPH |

Пример ручного запуска:

``sh
python3 -m graphguard lab/cases/03_reject.json
```

Для последовательного просмотра всех результатов в zsh:

```sh
for f in lab/cases/[0-9]*.json; do
  echo "===== $f ====="
  python3 -m graphguard "$f"
done
```

Код 0 означает PASS, 1 означает отказ валидатора, 2 означает ошибку чтения или разбора. При нескольких дефектах структурная проверка может остановиться на первом. После исправления повторите проверку.

## 5. Что подтверждает демонстрация

Проверка ловит ошибки структуры и разрешённых инструментов, отсутствие обязательного согласия на достижимом пути, неверную цель согласия и повторное использование разрешения. Она также отклоняет недостижимые узлы и графы сверх лимита.

Проверка рассматривает обе ветви решения возможными. Она не удостоверяет личность человека, не проверяет реальные права инструмента, содержимое счёта, динамическую смену суммы, prompt injection или побочные эффекты. Она не доказывает завершение процесса. Эти угрозы требуют дополнительных механизмов и отдельных экспериментов.

## 6. Как расширить набор

Добавьте новую запись в cases внутри prepare.py с изменением JSON и ожидаемым кодом. После сохранения ручных правок запустите prepare.py. Новый случай появится как JSON и Mermaid. Для проверки нового правила добавьте тест в tests/test_guard.py. Сами правила меняются в graphguard/validator.py.
