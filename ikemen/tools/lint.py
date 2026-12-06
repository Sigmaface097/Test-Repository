"""Проверка собранного персонажа и арены до запуска в Ikemen GO.

Линтер читает готовые файлы (SFF/SND/AIR/CNS/CMD/DEF) и сверяет ссылки:
анимации -> спрайты, состояния -> анимации, звуки, пути в DEF, спрайты арены.
Плюс проверяет геометрию: хёртбоксы на месте, хитбоксы не выходят за кадр,
времена кадров корректны.

Запуск: python3 tools/lint.py  (код возврата 1, если есть ошибки)
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from tools.mugen.air import parse_air  # noqa: E402
from tools.mugen.sff import read_sff  # noqa: E402
from tools.mugen.snd import read_snd  # noqa: E402

CHAR_DIR = ROOT / "chars" / "vanta"
STAGE_DIR = ROOT / "stages"

# Состояния, которыми управляет сам движок: их не обязано быть в CNS.
# Номера, которые обязаны приходить из data/common1.cns. Если персонаж
# переопределит их своими, движок и персонаж начнут спорить за один номер —
# именно из-за этого VANTA застревал после удара.
COMMON_ONLY_STATES = (
    set(range(120, 121)) | set(range(130, 133)) | set(range(140, 141))
    | set(range(150, 156)) | set(range(5000, 5300)) | {5500, 5900}
)

# Анимации, которые common1.cns просит у персонажа. Своих спрайтов под них
# может не быть, но записи в AIR обязаны существовать, иначе движок оставит
# на экране предыдущий кадр и удар/нокдаун выглядят как зависание.
COMMON_ANIMS = (
    {10, 12, 50, 51, 52}
    | set(range(120, 121)) | set(range(130, 133)) | {140}
    | set(range(150, 156))
    | {5000, 5001, 5010, 5011, 5020, 5030, 5035, 5040, 5050,
       5070, 5071, 5080, 5081, 5100, 5101, 5110, 5120, 5150,
       5200, 5201, 5210, 5500}
)

ENGINE_STATES = {
    0, 5, 10, 11, 12, 20, 21, 40, 41, 42, 43, 44, 45, 50, 51, 52, 53, 55, 56,
    105, 106, 120, 130, 131, 132, 140, 150, 151, 152, 153, 155, 170, 175, 180,
    190, 191, 192, 193, 194, 195, 5000, 5001, 5002, 5010, 5011, 5012, 5020,
    5030, 5035, 5040, 5050, 5070, 5071, 5072, 5080, 5081, 5090, 5100, 5101,
    5110, 5111, 5112, 5120, 5121, 5122, 5130, 5140, 5150, 5160, 5170, 5200,
    5210, 5300, 5301, 5500, 5900, 5901,
}


class Report:
    def __init__(self) -> None:
        self.errors: list[str] = []
        self.warnings: list[str] = []

    def error(self, msg: str) -> None:
        self.errors.append(msg)

    def warn(self, msg: str) -> None:
        self.warnings.append(msg)

    def print(self) -> None:
        for msg in self.warnings:
            print(f"WARN  {msg}")
        for msg in self.errors:
            print(f"ERROR {msg}")
        print(
            f"\nитог: {len(self.errors)} ошибок, {len(self.warnings)} предупреждений"
        )


# --- Разбор DEF/INI -------------------------------------------------------

def parse_def(path: Path) -> dict[str, dict[str, str]]:
    sections: dict[str, dict[str, str]] = {}
    current: str | None = None
    for raw in path.read_text(encoding="utf-8", errors="replace").splitlines():
        line = raw.split(";", 1)[0].strip()
        if not line:
            continue
        if line.startswith("[") and line.endswith("]"):
            current = line[1:-1].strip().lower()
            sections.setdefault(current, {})
            continue
        if current is not None and "=" in line:
            key, value = line.split("=", 1)
            sections[current][key.strip().lower()] = value.strip()
    return sections


# --- Разбор CNS/CMD -------------------------------------------------------

def parse_states(text: str) -> dict[int, list[dict[str, str]]]:
    """Statedef -> список контроллеров (каждый начинается с type = ...)."""
    states: dict[int, list[dict[str, str]]] = {}
    current: int | None = None
    controller: dict[str, str] | None = None

    for raw in text.splitlines():
        line = raw.split(";", 1)[0].strip()
        if not line:
            continue
        if line.startswith("[") and line.endswith("]"):
            header = line[1:-1].strip()
            low = header.lower()
            if low.startswith("statedef"):
                try:
                    current = int(header.split()[1])
                except (IndexError, ValueError):
                    current = None
            elif low.startswith("state"):
                # [State 200, Whoosh] — контроллер внутри состояния 200
                parts = header.replace(",", " ").split()
                if len(parts) > 1 and parts[1].lstrip("-").isdigit():
                    current = int(parts[1])
                else:
                    current = None
            else:
                current = None
            controller = None
            if current is not None:
                states.setdefault(current, [])
            continue
        if current is None or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key, value = key.strip().lower(), value.strip()
        if key == "type":
            controller = {"type": value}
            states[current].append(controller)
        elif controller is not None:
            controller[key] = value
    return states


SOUND_RE = re.compile(r"\bS(\d+)\s*,\s*(\d+)", re.I)


def collect_sound_refs(controllers: list[dict[str, str]]) -> set[tuple[int, int]]:
    refs: set[tuple[int, int]] = set()
    for ctrl in controllers:
        for key in ("value", "hitsound", "guardsound", "sound"):
            raw = ctrl.get(key)
            if not raw:
                continue
            for match in SOUND_RE.finditer(raw):
                refs.add((int(match.group(1)), int(match.group(2))))
    return refs


# --- Проверки -------------------------------------------------------------

def check_character(report: Report) -> None:
    def_path = CHAR_DIR / "vanta.def"
    if not def_path.exists():
        report.error("нет chars/vanta/vanta.def — сначала запусти tools/build.py")
        return

    sections = parse_def(def_path)
    files = sections.get("files", {})
    for key in ("cmd", "cns", "st", "sprite", "anim", "sound", "movelist"):
        if key not in files:
            report.error(f"vanta.def: в [Files] нет обязательного ключа {key}")
            continue
        target = CHAR_DIR / files[key]
        if not target.exists():
            report.error(f"vanta.def: файл {files[key]} не найден")

    if files.get("stcommon", "").lower() != "common1.cns":
        report.error("vanta.def: нет stcommon = common1.cns — удары, блок и нокдаун не загрузятся")

    info = sections.get("info", {})
    for key in ("name", "mugenversion", "author"):
        if key not in info:
            report.warn(f"vanta.def: в [Info] нет ключа {key}")

    sff = read_sff(str(CHAR_DIR / "vanta.sff"))
    snd = read_snd(str(CHAR_DIR / "vanta.snd"))
    air = parse_air((CHAR_DIR / "vanta.air").read_text(encoding="utf-8"))
    cns = parse_states((CHAR_DIR / "vanta.cns").read_text(encoding="utf-8"))
    cmd = parse_states((CHAR_DIR / "vanta.cmd").read_text(encoding="utf-8"))

    # Состояния обязаны лежать в st-файле: cns движок читает только как
    # константы, из-за этого персонаж раньше вообще не реагировал на ввод.
    st_path = CHAR_DIR / files.get("st", "")
    st_text = st_path.read_text(encoding="utf-8") if st_path.exists() else ""
    st = parse_states(st_text)
    if not st:
        report.error("vanta.def: [Files] st не указывает на файл с состояниями — персонаж будет неподвижен")

    own_states = set(st) | set(cns) | set(cmd)
    for number in sorted(own_states & COMMON_ONLY_STATES):
        report.error(f"Statedef {number}: этот номер принадлежит common1.cns, "
                     f"перекрывать его нельзя (персонаж застревает после удара)")
    for number in (10, 12, 50, 51, 52):
        if number not in st:
            report.error(f"vanta.st: нет Statedef {number} — движок подставит "
                         f"состояние из common1.cns без нашей анимации")
    if re.search(r"(?m)^velset\s*=\s*-?[1-9]\d*\s*$", st_text):
        report.error("vanta.st: одиночное velset = N задаёт скорость по X — персонаж будет дрейфовать")

    for number in sorted(COMMON_ANIMS - set(air)):
        report.error(f"AIR: нет анимации {number}, которую запрашивает common1.cns "
                     f"(будет зависший кадр)")

    print(
        f"собрано: спрайтов {len(sff.sprites)}, анимаций {len(air)}, "
        f"состояний {len(st) + len(cns) + len(cmd)}, звуков {len(snd.sounds)}"
    )
    controllers_total = sum(len(v) for v in list(st.values()) + list(cns.values()) + list(cmd.values()))
    if controllers_total == 0:
        report.error("в CNS/CMD не найдено ни одного контроллера — парсер или файл сломан")

    # 1. AIR -> SFF
    for number, action in air.items():
        if not action.frames:
            report.error(f"AIR: анимация {number} без кадров")
        for index, (group, num, _x, _y, time) in enumerate(action.frames):
            if (group, num) not in sff.sprites:
                report.error(f"AIR: анимация {number} кадр {index} ссылается на спрайт {group},{num}, которого нет в SFF")
            if time == 0 or time < -1:
                report.error(f"AIR: анимация {number} кадр {index}: недопустимое время {time}")

    # 2. CNS/CMD -> AIR
    all_controllers: list[dict[str, str]] = []
    anims_used: set[int] = set()
    for states in (st, cns, cmd):
        for controllers in states.values():
            for ctrl in controllers:
                all_controllers.append(ctrl)
                if "anim" in ctrl:
                    try:
                        anims_used.add(int(ctrl["anim"]))
                    except ValueError:
                        pass
    for number in sorted(anims_used):
        if number < 0:
            continue
        if number not in air:
            report.error(f"CNS/CMD: используется анимация {number}, которой нет в AIR")

    # 3. Переходы ChangeState -> существующие состояния
    known = set(st) | set(cns) | set(cmd) | ENGINE_STATES
    for state_no, controllers in {**st, **cns, **cmd}.items():
        for ctrl in controllers:
            if ctrl.get("type", "").lower() != "changestate":
                continue
            try:
                target = int(ctrl.get("value", ""))
            except ValueError:
                report.error(f"Statedef {state_no}: ChangeState без числового value")
                continue
            if target not in known:
                report.error(f"Statedef {state_no}: переход в несуществующее состояние {target}")

    # 4. Звуки
    refs = collect_sound_refs(all_controllers)
    for group, number in sorted(refs):
        if (group, number) not in snd.sounds:
            report.error(f"звук S{group},{number} используется, но отсутствует в SND")
    unused = set(snd.sounds) - refs
    if unused:
        report.warn(f"звуки без ссылок: {sorted(unused)}")

    # 4b. Портреты: размеры взяты у официального KFM из screenpack Ikemen GO.
    for key, expect in (((9000, 0), (25, 25)), ((9000, 1), (120, 140))):
        if key not in sff.sprites:
            report.error(f"SFF: нет портрета {key[0]},{key[1]}")
            continue
        image, _axis = sff.sprites[key]
        if image.size != expect:
            report.error(
                f"SFF: портрет {key[0]},{key[1]} {image.size[0]}x{image.size[1]}, "
                f"а мотив ждёт {expect[0]}x{expect[1]} — вылезет за рамку или будет мылом"
            )

    # 4c. Панель movelist: спрайт, анимация и текст для движка.
    if (9000, 5) not in sff.sprites:
        report.error("SFF: нет панели movelist 9000,5")
    if 9100 not in air:
        report.error("AIR: нет анимации панели movelist 9100")
    readme_path = CHAR_DIR / "readme.txt"
    if not readme_path.exists():
        report.error("chars/vanta: нет readme.txt (у базового kfm он есть)")
    elif len(readme_path.read_text(encoding="utf-8").strip()) < 200:
        report.warn("chars/vanta/readme.txt слишком короткий")

    # Страховки от вылета за арену и провала под пол.
    for marker, msg in (
        ("type = ScreenBound", "vanta.st: нет ScreenBound — персонаж сможет выйти за экран"),
        ("pos y > 0", "vanta.st: нет возврата на пол — персонаж может провалиться"),
        ("y = -150", "vanta.st: нет потолка прыжка — персонаж может улететь вверх"),
    ):
        if marker not in st_text:
            report.error(msg)

    movelist_txt = CHAR_DIR / files.get("movelist", "")
    if not movelist_txt.exists():
        report.error("vanta.def: файл movelist из [Files] не найден")
    elif not movelist_txt.read_text(encoding="utf-8").strip():
        report.error("movelist пустой")

    # 4d. ИИ обязан существовать, иначе в watch-режиме персонаж стоит.
    cmd_text = (CHAR_DIR / "vanta.cmd").read_text(encoding="utf-8")
    if "AILevel" not in cmd_text:
        report.error("vanta.cmd: нет ни одного блока с AILevel — в режиме наблюдения не будет ИИ")
    if "movelist" not in cmd_text:
        report.error("vanta.cmd: нет команды показа movelist")
    if "[Statedef -3]" not in st_text:
        report.error("vanta.st: нет [Statedef -3] с панелью movelist")

    # 4e. Команды: любая ссылка на command = "..." должна быть объявлена в [Command],
    # иначе движок ругается при загрузке персонажа.
    defined_cmds = set(
        re.findall(r'\[Command\][^\[]*?name\s*=\s*"([^"]+)"', cmd_text, re.IGNORECASE | re.DOTALL)
    )
    used_cmds = set(re.findall(r'command\s*!?=\s*"([^"]+)"', cmd_text + st_text))
    for name in sorted(used_cmds - defined_cmds):
        report.error(f'состояния ссылаются на команду "{name}", которой нет в [Command]')

    # 5. Хёртбоксы и времена кадров
    for number in (0, 11, 20):
        action = air.get(number)
        if not action:
            report.error(f"AIR: нет обязательной анимации {number}")
            continue
        count = action.clsn2_frames.get(0, 0)
        if count == 0:
            report.error(f"AIR: анимация {number} без Clsn2 (персонажа нельзя ударить)")

    for number in (200, 210, 220, 230, 1100):
        action = air.get(number)
        if not action:
            report.error(f"AIR: нет анимации атаки {number}")
            continue
        if not any(v > 0 for v in action.clsn1_frames.values()):
            report.error(f"AIR: у атаки {number} нет ни одного кадра с Clsn1")

    # 6. Геометрия хитбоксов: разумные размеры и попадание в кадр
    for number in (200, 210, 220, 230, 1100):
        action = air.get(number)
        if not action:
            continue
        for index, boxes in action.clsn1_boxes.items():
            group, num, *_ = action.frames[index]
            image, axis = sff.sprites[(group, num)]
            for x1, y1, x2, y2 in boxes:
                width, height = abs(x2 - x1), abs(y2 - y1)
                if width < 6 or height < 6:
                    report.error(f"AIR {number} кадр {index}: хитбокс слишком мал {width}x{height}")
                if width > 70 or height > 60:
                    report.error(f"AIR {number} кадр {index}: хитбокс слишком велик {width}x{height}")
                # Переводим в пиксели спрайта и проверяем, что бокс рядом с фигурой.
                px1, px2 = x1 + axis[0], x2 + axis[0]
                py1, py2 = y1 + axis[1], y2 + axis[1]
                if px2 < -8 or px1 > image.width + 24:
                    report.warn(f"AIR {number} кадр {index}: хитбокс далеко от тела (x {px1:.0f}..{px2:.0f})")
                if py1 < -8 or py2 > image.height + 8:
                    report.warn(f"AIR {number} кадр {index}: хитбокс вне кадра по Y ({py1:.0f}..{py2:.0f})")

    # 7. Хёртбокс стойки должен покрывать корпус
    action0 = air.get(0)
    if action0 and action0.frames:
        boxes = action0.clsn2_boxes.get(0, [])
        if boxes:
            _x1, y1, _x2, y2 = boxes[0]
            body_height = abs(y2 - y1)
            if body_height < 60:
                report.error(f"AIR 0: хёртбокс стойки слишком низкий ({body_height:.0f} px) — персонаж прозрачный для ударов")


def check_stage(report: Report) -> None:
    def_path = STAGE_DIR / "null_zone.def"
    if not def_path.exists():
        report.error("нет stages/null_zone.def — сначала запусти tools/build.py")
        return

    sections = parse_def(def_path)
    bgdef = sections.get("bgdef", {})
    spr = bgdef.get("spr")
    if not spr:
        report.error("null_zone.def: в [BGdef] нет spr")
        return
    sff_path = STAGE_DIR / Path(spr).name
    if not sff_path.exists():
        report.error(f"null_zone.def: файл спрайтов {spr} не найден")
        return
    sff = read_sff(str(sff_path))

    for name, section in sections.items():
        if not name.startswith("bg ") and not name.startswith("bg"):
            continue
        if "spriteno" not in section:
            continue
        try:
            group, number = [int(p) for p in section["spriteno"].split(",")]
        except ValueError:
            report.error(f"[{name}]: неверный spriteno {section['spriteno']}")
            continue
        if (group, number) not in sff.sprites:
            report.error(f"[{name}]: спрайт {group},{number} отсутствует в {sff_path.name}")

    if (9000, 1) not in sff.sprites:
        report.error(f"{sff_path.name}: нет превью 9000,1 — меню выбора стадии покажет заглушку")
    else:
        image, _axis = sff.sprites[(9000, 1)]
        if image.size != (240, 100):
            report.error(f"{sff_path.name}: превью 9000,1 {image.size[0]}x{image.size[1]}, ожидается 240x100")

    music = sections.get("music", {}).get("bgmusic")
    if music:
        music_path = ROOT / music
        if not music_path.exists():
            report.error(f"музыка {music} не найдена (путь считается от корня игры)")
    else:
        report.warn("null_zone.def: не задана музыка")

    stage_info = sections.get("stageinfo", {})
    if "zoffset" not in stage_info:
        report.error("null_zone.def: нет zoffset в [StageInfo]")

    # Арена должна быть замкнутой: стены рядом с экраном, камера закреплена.
    player_info = sections.get("playerinfo", {})
    camera = sections.get("camera", {})
    bound = sections.get("bound", {})
    try:
        left = float(player_info.get("leftbound", "0"))
        right = float(player_info.get("rightbound", "0"))
        cam_left = float(camera.get("boundleft", "0"))
        cam_right = float(camera.get("boundright", "0"))
        scr_left = float(bound.get("screenleft", "0"))
        scr_right = float(bound.get("screenright", "0"))
    except ValueError:
        report.error("null_zone.def: в [PlayerInfo]/[Camera]/[Bound] не числа")
    else:
        if not (left < 0 < right):
            report.error(f"null_zone.def: стены не по обе стороны от центра ({left}, {right})")
        if max(abs(left), abs(right)) > 160:
            report.error("null_zone.def: leftbound/rightbound шире экрана — можно выйти за карту")
        if max(abs(cam_left), abs(cam_right)) > 8:
            report.error("null_zone.def: камера уезжает за нарисованный фон")
        if scr_left <= 0 or scr_right <= 0:
            report.error("null_zone.def: screenleft/screenright должны быть положительными")


def main() -> int:
    report = Report()
    check_character(report)
    check_stage(report)
    report.print()
    return 1 if report.errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
