# GraphGuard — проверка бизнес-графов перед генерацией LangGraph

Прототип проверяет граф бизнес-процесса до создания Python-каркаса агента. На примере оплаты счёта он находит пути в обход обязательного согласования и блокирует генерацию.

## Как работает

1. Аналитик описывает узлы и переходы в JSON.
2. Валидатор проверяет структуру, инструменты и пути согласования по политике приложения.
3. При нарушении выдаёт ошибку и путь к ней. При успешной проверке генератор создаёт каркас LangGraph.

## Быстрый запуск

Нужен Python 3.13. Из корня проекта на macOS или Linux

```sh
python3.13 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python demo.py
```

На Windows используйте .venv/Scripts/python.exe вместо .venv/bin/python и py -3.13 для создания окружения.

Демо покажет безопасный граф, обход согласования и выполнение каркаса с ответами approve и reject. Платежи имитируются, LLM не вызывается.

## Проверка своего графа

```sh
python3 -m graphguard examples/safe.json
python3 -m graphguard examples/bypass.json
mkdir -p generated
python3 -m graphguard examples/safe.json --output generated/agent.py
```

Для статической проверки зависимости не нужны. Граф с обходом вернёт `APPROVAL_BYPASS` и код выхода 1. Генератор записывает файл только после успешной проверки.

## Ручная лаборатория

В [lab/README.md](lab/README.md) описаны 20 сценариев с изменениями JSON, диаграммами Mermaid и ожидаемыми результатами.

```sh
python3 -m graphguard lab/cases/03_reject.json
python3 lab/visualize.py lab/cases/03_reject.json
```

## Структура

- `examples/` — исходные графы.
- `graphguard/` — валидатор, CLI и генератор.
- `lab/` — сценарии, диаграммы и инструкция для ручного показа.
- `tests/` — модульные тесты.
- [RESEARCH_RU.md](RESEARCH_RU.md) — научный контекст и план исследования.

## Тесты

```sh
.venv/bin/python -m unittest discover -s tests -v
```

Прототип проверяет статические графы с фиксированными аргументами. Проверка личности согласующего, динамических данных и реальных прав инструментов требует дополнительных механизмов.
