# Test-Repository

Репозиторий для проектов, которые мы делаем вместе с Arena.

## Что внутри

```
games/
  bad-piggies/          # Bad Piggies: моддинг с нуля, без Unity Editor
    capabilities.md     # что можно сделать программно, а где нужен редактор
tools/
  bp_assets.py          # чтение/правка/пересборка ассетов Unity на Python
  bp_inspect.py         # отчёт по установке игры (только чтение)
tests/
  make_fixture.py       # синтетические Unity-файлы для проверок
  test_bp_assets.py     # самопроверка тулчейна
requirements.txt        # UnityPy, lz4
```

Правило: файлы игр в репозиторий не попадают — только наши скрипты и патчи.

Быстрый старт:

```bash
pip install -r requirements.txt
python tests/test_bp_assets.py
```
