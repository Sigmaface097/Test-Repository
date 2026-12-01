# PartType — все номера деталей в игре

Из `Assembly-CSharp.dll`, перечисление `PartType`. Это те самые числа, что стоят в XML уровней
(`partType="2"` = `Balloons2`).

| № | Имя | № | Имя |
|---:|---|---:|---|
| 0 | Unknown | 22 | Rotor |
| 1 | Balloon | 23 | MotorWheel |
| 2 | Balloons2 | 24 | TNT |
| 3 | Balloons3 | 25 | EngineSmall |
| 4 | Fan | 26 | EngineBig |
| 5 | WoodenFrame | 27 | NormalWheel |
| 6 | Bellows | 28 | Spring |
| 7 | CartWheel | 29 | Umbrella |
| 8 | Basket | 30 | Rope |
| 9 | Sandbag | 31 | CokeBottle |
| 10 | Pig | 32 | KingPig |
| 11 | Sandbag2 | 33 | RedRocket |
| 12 | Sandbag3 | 34 | SodaBottle |
| 13 | Propeller | 35 | PoweredUmbrella |
| 14 | Wings | 36 | Egg |
| 15 | Tailplane | 37 | **JetEngine** |
| 16 | Engine | 38 | **ObsoleteWheel** |
| 17 | Rocket | 39 | SpringBoxingGlove |
| 18 | MetalFrame | 40 | StickyWheel |
| 19 | SmallWheel | 41 | GrapplingHook |
| 20 | MetalWing | 42 | Pumpkin |
| 21 | MetalTail | 43 | Kicker |
| | | 44 | **MAX** |

## Двигатели, которые уже есть

| № | Имя | Комментарий |
|---:|---|---|
| 16 | `Engine` | обычный мотор |
| 25 | `EngineSmall` | малый |
| 26 | `EngineBig` | большой |
| 37 | `JetEngine` | реактивный — скорее всего самый быстрый |

Наш турбо-двигатель должен быть быстрее `JetEngine` (№37).

## Где живёт поведение

- `BasePart` — база всех деталей: `m_partType`, `m_enginePower`, `m_powerConsumption`, `m_mass`,
  `m_jointConnectionStrength`, `IsEngine()`, `InitializeEngine()`, `EffectDirection()`.
- `PartDesc { part, tex, coordX, coordY, useCount, maxCount, sortKey }` — запись в палитре
  редактора: префаб детали, спрайт, координаты, лимит количества.
- `PartSelector.m_partDescs` — массив этих записей; `CreatePartList()` строит по нему кнопки.
  Значит новая кнопка в редакторе = новая запись в этом массиве.
- `GameData.GetPart(type)`, `GameData.PartNameToType(name)` — доступ к префабам по номеру.

## Свободные слоты

`ObsoleteWheel` (38), `Pumpkin` (42), `Kicker` (43) — кандидаты в «доноры»: если деталь не
используется в уровнях и палитре, её слот можно занять своим турбо-двигателем, не расширяя
перечисление и не ломая массивы, размер которых привязан к `MAX = 44`.
