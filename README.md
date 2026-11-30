# Test-Repository

Песочница для модов, которые мы делаем вместе с Arena.

## Что внутри

```
games/
  dwarf-fortress/          # Dwarf Fortress: raws-моды (+ слой DFHack)
    autonomy-dwarves/      # дворфы, которым не нужны еда, сон и страх
    README.md              # честная карта: что реально, что нет
tools/
  lint_raws.py             # проверка raws-мода до запуска игры
```

## Быстрый старт

```bash
python3 tools/lint_raws.py games/dwarf-fortress   # проверить raws
```

## Кандидаты на будущее

- **TABS** (BepInEx + Harmony, C#) — код-моды; сборка через GitHub Actions,
  потому что в песочнице нет .NET.
- **Songs of Syx** (V71+, текстовые конфиги) — data-моды пишутся целиком здесь,
  без компиляции; Java-часть требует jar игры.
