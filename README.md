# Test-Repository

Моды для игр, которые собираются кодом: ассеты (спрайты, звуки, эффекты)
генерируются скриптами, а не берутся из чужих архивов.

## Что здесь есть

| Папка | Что это |
|---|---|
| `mods/rw-storm/` | **ГРОЗА-7** — мод для Rusted Warfare: четырёхногая осадная платформа с выдвижными лазерами. Спрайты, звуки, эффекты и `.ini` пишет `build.py`. |
| `tools/rw_lint.py` | Проверка мода Rusted Warfare до запуска игры: пути к ассетам, кадры анимации, ссылки на эффекты. |
| `requirements.txt` | Pillow и numpy — всё, что нужно для генерации. |

## Быстрый старт

```bash
pip install -r requirements.txt
python mods/rw-storm/build.py       # собрать мод
python tools/rw_lint.py mods/rw-storm
```

Подробности по моду — в [`mods/rw-storm/README.md`](mods/rw-storm/README.md).
