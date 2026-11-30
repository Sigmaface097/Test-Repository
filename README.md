# Test-Repository

Репозиторий для модов, которые мы делаем вместе с Arena.

## Что внутри

```
games/
  mindustry/                    # Mindustry (GPLv3, встроенный мод-лоадер)
    geltin-industry/            # мод: цепочка + турель + стена + дрон
    README.md
tools/
  mindustry_lint.py             # проверка HJSON-мода до запуска игры
  hjson_lite.py                 # парсер HJSON в диалекте Mindustry
  mindustry_names.json          # валидные имена Fx.* и Sounds.* из исходников
  gen_mindustry_sprites.py      # процедурные спрайты мода
  gen_mindustry_sounds.py       # синтез звуков (OGG через ffmpeg)
```

## Быстрый старт

```bash
python3 tools/mindustry_lint.py games/mindustry/geltin-industry
```

Ожидаемый вывод: `OK: мод 'geltin-industry', объектов 8, предупреждений 0`

## Зависимости для инструментов

```bash
pip install --break-system-packages pillow imageio-ffmpeg
```

`hjson_lite.py` зависимостей не требует.
