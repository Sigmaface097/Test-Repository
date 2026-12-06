"""Тесты пайплайна VANTA: форматы, геометрия, звук, сборка.

Запуск:  python3 tests/test_pipeline.py
Тесты не требуют Ikemen GO — проверяют, что движок получит корректные файлы.
"""

from __future__ import annotations

import sys
import tempfile
import wave
from io import BytesIO
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from PIL import Image  # noqa: E402

from tools.art import anims as anim_data  # noqa: E402
from tools.art.render import AXIS, Pose, clsn_of_mask, render  # noqa: E402
from tools.audio.synth import SR, build_sfx, music_loop  # noqa: E402
from tools.mugen.air import AirAction, AirFrame, air_text, parse_air  # noqa: E402
from tools.mugen.sff import SffPalette, SffSprite, read_sff, write_sff  # noqa: E402
from tools.mugen.snd import SndSound, encode_wav, read_snd, write_snd  # noqa: E402

FAILS: list[str] = []


def check(condition: bool, message: str) -> None:
    if not condition:
        FAILS.append(message)
        print(f"  FAIL {message}")
    else:
        print(f"  ok   {message}")


# --------------------------------------------------------------------------

def test_sff_roundtrip() -> None:
    print("SFF: запись и чтение")
    image = Image.new("RGBA", (9, 7), (200, 40, 90, 255))
    image.putpixel((0, 0), (0, 0, 0, 0))
    image.putpixel((8, 6), (1, 2, 3, 128))
    with tempfile.TemporaryDirectory() as tmp:
        path = str(Path(tmp) / "t.sff")
        write_sff(path, [SffSprite(3, 4, image, (5, 6))], [SffPalette(1, 1, [(10, 20, 30)])])
        data = read_sff(path)
        check((3, 4) in data.sprites, "спрайт 3,4 читается обратно")
        restored, axis = data.sprites[(3, 4)]
        check(axis == (5, 6), "ось спрайта сохраняется")
        check(restored.size == image.size, "размер спрайта сохраняется")
        check(restored.tobytes() == image.tobytes(), "пиксели совпадают бит в бит")
        palette = data.palettes.get((1, 1), b"")
        check(len(palette) == 1024, "палитра 256 цветов по 4 байта")
        check(palette[:4] == bytes((0, 0, 0, 0)), "цвет 0 палитры прозрачный")
        check(palette[4:8] == bytes((10, 20, 30, 255)), "цвет 1 палитры на месте")


def test_sff_duplicates() -> None:
    print("SFF: защита от дубликатов")
    image = Image.new("RGBA", (2, 2), (1, 2, 3, 255))
    with tempfile.TemporaryDirectory() as tmp:
        path = str(Path(tmp) / "t.sff")
        try:
            write_sff(path, [SffSprite(1, 1, image), SffSprite(1, 1, image)], [])
            check(False, "дубликат должен вызывать ошибку")
        except ValueError:
            check(True, "дубликат спрайта отклоняется")


def test_snd_roundtrip() -> None:
    print("SND: запись и чтение")
    wav = encode_wav([0.0, 0.4, -0.4, 0.2] * 200)
    with tempfile.TemporaryDirectory() as tmp:
        path = str(Path(tmp) / "t.snd")
        write_snd(path, [SndSound(0, 0, wav), SndSound(3, 7, wav)])
        data = read_snd(path)
        check(set(data.sounds) == {(0, 0), (3, 7)}, "оба звука читаются")
        check(all(len(v) == len(wav) for v in data.sounds.values()), "длины WAV совпадают")
        with wave.open(BytesIO(data.sounds[(0, 0)]), "rb") as w:
            check(w.getsampwidth() == 2 and w.getframerate() == SR, "WAV: 16 бит, нужная частота")


def test_air_roundtrip() -> None:
    print("AIR: генерация и разбор")
    action = AirAction(
        number=200,
        frames=[
            AirFrame(200, 0, time=3, clsn1=[], clsn2=[(-10, -60, 12, 0)]),
            AirFrame(200, 1, time=2, clsn1=[(4, -70, 30, -50)], clsn2=[(-10, -60, 20, 0)]),
        ],
    )
    text = air_text([action])
    parsed = parse_air(text)[200]
    check(len(parsed.frames) == 2, "два кадра разобраны")
    check(parsed.frames[0][:5] == (200, 0, 0, 0, 3), "поля кадра не искажены")
    check(parsed.clsn1_frames[0] == 0, "Clsn1: 0 трактуется как пустой хитбокс")
    check(parsed.clsn1_boxes[1] == [(4.0, -70.0, 30.0, -50.0)], "координаты хитбокса читаются")
    check(parsed.clsn2_boxes[0] == [(-10.0, -60.0, 12.0, 0.0)], "координаты хёртбокса читаются")


def test_animations() -> None:
    print("Анимации: кадры, тайминги, хёртбоксы, ступни на полу")
    animations = anim_data.build_animations()
    check(len(animations) >= 25, f"анимаций не меньше 25 (есть {len(animations)})")

    bad_time = [
        (number, index, frame.time)
        for number, frames in animations.items()
        for index, frame in enumerate(frames)
        if frame.time < -1 or frame.time == 0
    ]
    check(not bad_time, f"времена кадров корректны ({bad_time[:3]})")

    empty = []
    feet_off = []
    for number, frames in animations.items():
        for index, frame in enumerate(frames):
            image, mask = render(frame.pose)
            if mask.getbbox() is None:
                empty.append((number, index))
            if number in (0, 11):
                _x1, _y1, _x2, y2 = mask.getbbox()
                if y2 < AXIS[1] - 3 or y2 > AXIS[1] + 1:
                    feet_off.append((number, index, y2))
    check(not empty, f"каждый кадр что-то рисует (пустых: {empty[:3]})")
    check(not feet_off, f"в стойке и приседе ступни на полу (отклонения: {feet_off[:3]})")

    frames0 = animations[0]
    _image, mask = render(frames0[0].pose)
    boxes = clsn_of_mask(mask)
    check(len(boxes) == 1, "у стойки ровно один хёртбокс")
    x1, y1, x2, y2 = boxes[0]
    check(x2 > x1 and y2 > y1, "хёртбокс не вырожден")
    check(abs(y2) <= 4, f"низ хёртбокса на уровне ступней (y2={y2})")
    check(abs(y1) > 70, f"верх хёртбокса покрывает голову (y1={y1})")

    attacks = {200, 210, 220, 230, 1100}
    for number in attacks:
        boxes = [f.hitbox for f in animations[number] if f.hitbox]
        check(bool(boxes), f"у атаки {number} есть активный хитбокс")
        for box in boxes:
            x1, y1, x2, y2 = box
            check(x2 > x1 + 5 and y2 > y1 + 5, f"хитбокс атаки {number} не вырожден")


def test_audio() -> None:
    print("Звук: эффекты и музыка")
    sfx = build_sfx()
    check(len(sfx) >= 8, f"эффектов не меньше 8 (есть {len(sfx)})")
    for key, wav in sfx.items():
        check(len(wav) > 128, f"звук {key}: длина больше 128 байт")
        with wave.open(BytesIO(wav), "rb") as w:
            frames = w.readframes(w.getnframes())
        check(any(b not in (0, 255) for b in frames), f"звук {key}: не тишина")

    music = music_loop(bars=1)
    check(len(music) > 100_000, "музыкальный такт не пустой")
    with wave.open(BytesIO(music), "rb") as w:
        check(w.getnchannels() == 1 and w.getsampwidth() == 2, "музыка: моно 16 бит")


def test_build_outputs() -> None:
    print("Сборка: файлы на месте, линтер молчит")
    required = [
        "chars/vanta/vanta.def",
        "chars/vanta/vanta.cns",
        "chars/vanta/vanta.st",
        "chars/vanta/vanta.cmd",
        "chars/vanta/movelist.dat",
        "chars/vanta/readme.txt",
        "chars/vanta/vanta.air",
        "chars/vanta/vanta.sff",
        "chars/vanta/vanta.snd",
        "stages/null_zone.def",
        "stages/null_zone.sff",
        "stages/null_zone.wav",
    ]
    for rel in required:
        check((ROOT / rel).exists(), f"есть {rel}")

    # Хитбоксы не должны «наследоваться» неактивными кадрами атак.
    sff = read_sff(str(ROOT / "chars/vanta/vanta.sff"))
    air = parse_air((ROOT / "chars/vanta/vanta.air").read_text(encoding="utf-8"))
    for number in (200, 210, 220, 230, 1100):
        action = air[number]
        missing = [i for i in range(len(action.frames)) if i not in action.clsn1_frames]
        check(not missing, f"анимация {number}: у всех кадров явный Clsn1 (нет: {missing})")
    body = air[0]
    missing2 = [i for i in range(len(body.frames)) if i not in body.clsn2_frames]
    check(not missing2, "у стойки у всех кадров явный Clsn2")

    # Регрессия «персонаж вообще не играется»: состояния обязаны быть в st,
    # потому что cns движок читает только как константы.
    char_def = (ROOT / "chars/vanta/vanta.def").read_text(encoding="utf-8").lower()
    check("st = vanta.st" in char_def, "в [Files] есть st = vanta.st (состояния загружены)")
    check("movelist = movelist.dat" in char_def, "в [Files] есть movelist = movelist.dat")
    check("vanta.movelist" not in char_def, "старого имени vanta.movelist в def нет")
    st_text = (ROOT / "chars/vanta/vanta.st").read_text(encoding="utf-8")
    check("[Statedef 0]" in st_text and "[Statedef 200]" in st_text, "в st лежат базовые состояния")
    cns_text = (ROOT / "chars/vanta/vanta.cns").read_text(encoding="utf-8")
    check("[Statedef" not in cns_text, "в cns остались только константы")

    # ИИ для watch-режима.
    cmd_text = (ROOT / "chars/vanta/vanta.cmd").read_text(encoding="utf-8")
    check("AILevel > 0" in cmd_text, "в cmd есть блоки ИИ (AILevel > 0)")
    check("AILevel = 0" in cmd_text, "управление игрока отделено от ИИ (AILevel = 0)")

    # Панель movelist.
    check(9100 in air and (9000, 5) in sff.sprites, "есть анимация 9100 и спрайт 9000,5")
    panel_frames = air[9100].frames if 9100 in air else []
    check(bool(panel_frames) and panel_frames[0][:2] == (9000, 5),
          "анимация 9100 ссылается на панель 9000,5")

    # Портреты: размеры как у официального KFM.
    for key, expect in (((9000, 0), (25, 25)), ((9000, 1), (120, 140))):
        image, axis = sff.sprites[key]
        check(image.size == expect, f"портрет {key} = {image.size[0]}x{image.size[1]} (ждём {expect})")
        check(axis == (0, 0), f"портрет {key}: ось 0,0")

    # Превью арены для меню выбора стадии.
    stage_sff = read_sff(str(ROOT / "stages/null_zone.sff"))
    check((9000, 1) in stage_sff.sprites, "у арены есть превью 9000,1")
    stage_preview, _ = stage_sff.sprites[(9000, 1)]
    check(stage_preview.size == (240, 100), f"превью арены {stage_preview.size[0]}x{stage_preview.size[1]} = 240x100")

    import tools.lint as lint

    check(lint.main() == 0, "линтер не находит ошибок")


def test_stage_bounds() -> None:
    """Арена замкнута: стены, камера и страховки персонажа на месте."""
    print("Границы арены: ни улететь, ни провалиться")

    stage_def = (ROOT / "stages/null_zone.def").read_text(encoding="utf-8")
    sections: dict[str, dict[str, str]] = {}
    current: dict[str, str] | None = None
    for raw in stage_def.splitlines():
        line = raw.split(";", 1)[0].strip()
        if not line:
            continue
        if line.startswith("[") and line.endswith("]"):
            current = sections.setdefault(line[1:-1].strip().lower(), {})
        elif "=" in line and current is not None:
            key, value = line.split("=", 1)
            current[key.strip().lower()] = value.strip()

    def num(section: str, key: str) -> float:
        return float(sections[section][key])

    # Стены: дальше нарисованного фона игрока не пускает.
    check(abs(num("playerinfo", "leftbound")) <= 160, "leftbound не выходит за экран")
    check(abs(num("playerinfo", "rightbound")) <= 160, "rightbound не выходит за экран")
    check(num("playerinfo", "leftbound") < 0 < num("playerinfo", "rightbound"),
          "стены стоят слева и справа от центра")

    # Камера почти закреплена: фон не уползает за край.
    check(abs(num("camera", "boundleft")) <= 8, "камера почти не скроллит влево")
    check(abs(num("camera", "boundright")) <= 8, "камера почти не скроллит вправо")
    check(num("camera", "boundhigh") <= 0, "камера не уезжает вверх выше нуля")

    # Отступ от края экрана — положительный, иначе персонаж липнет к рамке.
    check(num("bound", "screenleft") > 0 and num("bound", "screenright") > 0,
          "screenleft/screenright положительные")

    # Страховки на самом персонаже: работают в любой стадии.
    st_text = (ROOT / "chars/vanta/vanta.st").read_text(encoding="utf-8")
    check("type = ScreenBound" in st_text, "у VANTA есть ScreenBound")
    check("movecamera = 0" in st_text, "ScreenBound не двигает камеру (стена, а не панорама)")
    check("type = PosSet" in st_text and "pos y > 0" in st_text, "есть возврат на пол (антипровал)")
    check("y = -150" in st_text, "есть потолок прыжка (антивылет)")
    check("[Statedef -2]" in st_text, "страховки лежат в -2, то есть тикают всегда")

    # movelist и readme — как в папке базового kfm.
    movelist = ROOT / "chars/vanta/movelist.dat"
    check(movelist.exists() and movelist.read_text(encoding="utf-8").strip() != "",
          "movelist.dat на месте и не пустой")
    readme = ROOT / "chars/vanta/readme.txt"
    check(readme.exists() and "VANTA" in readme.read_text(encoding="utf-8"),
          "readme.txt на месте и про VANTA")
    check(not (ROOT / "chars/vanta/vanta.movelist").exists(),
          "старого файла vanta.movelist нет")


def test_common_states() -> None:
    """Удары, блок и нокдаун — из common1.cns, без спора за номера."""
    print("Common-состояния: движок владеет 120-155 и 5000-5299")

    char_def = (ROOT / "chars/vanta/vanta.def").read_text(encoding="utf-8").lower()
    check("stcommon = common1.cns" in char_def, "в [Files] есть stcommon = common1.cns")

    import re

    st_text = (ROOT / "chars/vanta/vanta.st").read_text(encoding="utf-8")
    own = {int(n) for n in re.findall(r"(?m)^\[Statedef (-?\d+)\]", st_text)}

    forbidden = (set(range(120, 121)) | set(range(130, 133)) | {140}
                 | set(range(150, 156)) | set(range(5000, 5300)) | {5500, 5900})
    clash = sorted(own & forbidden)
    check(not clash, f"персонаж не перекрывает состояния движка (найдено: {clash})")

    for number in (10, 12, 50, 51, 52):
        check(number in own, f"своё состояние {number} на месте")

    air = parse_air((ROOT / "chars/vanta/vanta.air").read_text(encoding="utf-8"))
    need = ({10, 12, 50, 51, 52} | {120, 130, 131, 140} | set(range(150, 156))
            | {5000, 5001, 5010, 5011, 5020, 5030, 5035, 5040, 5050,
               5070, 5071, 5080, 5081, 5100, 5101, 5110, 5120, 5150,
               5200, 5201, 5210, 5500})
    missing = sorted(need - set(air))
    check(not missing, f"в AIR есть все анимации common1.cns (нет: {missing})")

    check(not re.search(r"(?m)^velset\s*=\s*-?[1-9]\d*\s*$", st_text),
          "нет одиночных velset = N (дрейф по X)")


def test_walk_cycle() -> None:
    """Ходьба: корпус не прыгает, ноги не перекрещиваются."""
    print("Анимация ходьбы: ровный корпус, шагающие ноги")

    from tools.art.render import joints

    frames = anim_data.build_animations()[20]
    check(len(frames) >= 6, f"кадров в цикле: {len(frames)} (нужно ≥ 6)")
    times = {f.time for f in frames}
    check(len(times) == 1, f"у всех кадров одинаковое время: {sorted(times)}")

    roots = [f.pose.root[1] for f in frames]
    check(max(roots) - min(roots) <= 0.5,
          f"корпус не качается по вертикали (разброс {max(roots) - min(roots):.2f} px)")

    # Базовая высота ступни — из стойки: ни в одном кадре нога не должна
    # оказаться ниже пола (иначе персонаж «проваливается» в шаге).
    stand = anim_data.build_animations()[0][0]
    baseline = max(joints(stand.pose)["toe_r"][1], joints(stand.pose)["toe_l"][1])

    crossed = []
    sunk = []
    stepped = 0
    for i, frame in enumerate(frames):
        j = joints(frame.pose)
        if j["toe_r"][0] <= j["toe_l"][0]:
            crossed.append(i)
        for foot in ("toe_r", "toe_l"):
            if j[foot][1] < baseline - 1.0:
                sunk.append((i, foot))
        if abs(j["toe_r"][1] - j["toe_l"][1]) >= 2.0:
            stepped += 1
    check(not crossed, f"ноги не перекрещиваются (кадры: {crossed})")
    check(not sunk, f"ни одна нога не уходит ниже пола (кадры: {sunk})")
    check(stepped >= len(frames) // 2,
          f"в большинстве кадров одна нога поднята как в шаге (кадров с шагом: {stepped})")


def main() -> int:
    for test in (
        test_sff_roundtrip,
        test_sff_duplicates,
        test_snd_roundtrip,
        test_air_roundtrip,
        test_animations,
        test_audio,
        test_build_outputs,
        test_stage_bounds,
        test_common_states,
        test_walk_cycle,
    ):
        test()
        print()
    if FAILS:
        print(f"ПРОВАЛЕНО: {len(FAILS)}")
        return 1
    print("Все проверки пройдены.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
