# Test-Repository

Репозиторий для модов, которые мы делаем вместе с Arena.

## Что внутри

```
games/
  mindustry/                    # Mindustry (GPLv3, встроенный мод-лоадер)
    geltin-industry/            # мод: руда → печь → кристалл → пресс
    README.md
tools/
  mindustry_lint.py             # проверка HJSON-мода до запуска игры
  hjson_lite.py                 # парсер HJSON в диалекте Mindustry
  gen_mindustry_sprites.py      # генерация спрайтов мода
```

## Быстрый старт

```bash
python3 tools/mindustry_lint.py games/mindustry/geltin-industry
```

Ожидаемый вывод: `OK: мод 'geltin-industry', объектов 4, предупреждений 0`

## Зависимости для инструментов

```bash
pip install --break-system-packages pillow
```

`hjson_lite.py` зависимостей не требует.
