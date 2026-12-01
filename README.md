# Test-Repository

Репозиторий для проектов, которые мы делаем вместе с Arena.

## Что внутри

```
games/
  bad-piggies/          # Bad Piggies: моддинг с нуля, без Unity Editor
    START-HERE.md       # пошаговый порядок действий — начинать отсюда
    capabilities.md     # что можно сделать программно, а где нужен редактор
    install-profile.md  # профиль установки: Unity 4.2, Mono, без бандлов
mods/
  level04-zoom/        # первый мод: приближение камеры на уровне 04
tools/
  bp_assets.py          # отчёт по установке, чтение/правка/пересборка ассетов Unity
  setup.bat             # установка зависимостей в один клик (Windows)
tests/
  make_fixture.py       # синтетические Unity-файлы для проверок
  test_bp_assets.py     # самопроверка тулчейна
requirements.txt        # UnityPy, lz4
```

Правило: файлы игр в репозиторий не попадают — только наши скрипты и патчи.

Быстрый старт:

```
python -m pip install -r requirements.txt   # один раз
python tools/bp_assets.py doctor            # проверка окружения
python tests/test_bp_assets.py              # самопроверка на синтетических файлах
python tools/bp_assets.py report "C:\Program Files\Bad Piggies"
```

Windows: можно просто запустить `tools\setup.bat` — он сделает первые три шага сам.
