"""Сборка персонажа VANTA и арены Null Zone из кода.

Запуск:  python3 tools/build.py
Результат: chars/vanta/* (def, cns, cmd, air, sff, snd) и stages/*.

Ничего не берётся извне: спрайты рисуются, звуки и музыка синтезируются,
бинарные архивы пишутся своими писателями.
"""

from __future__ import annotations

import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from PIL import Image, ImageDraw, ImageFilter  # noqa: E402

from tools.art import anims as anim_data  # noqa: E402
from tools.art.effects import build_effects  # noqa: E402
from tools.art.render import AXIS, PALETTE_LIST, Pose, clsn_of_mask, render  # noqa: E402
from tools.art.stage import build_stage_sprites  # noqa: E402
from tools.art.ui import movelist_panel, movelist_text  # noqa: E402
from tools.audio.synth import build_sfx, music_loop  # noqa: E402
from tools.mugen.air import AirAction, AirFrame, air_text  # noqa: E402
from tools.mugen.sff import SffPalette, SffSprite, write_sff  # noqa: E402
from tools.mugen.snd import SndSound, write_snd  # noqa: E402

SRC = ROOT / "src"
CHAR_DIR = ROOT / "chars" / "vanta"
STAGE_DIR = ROOT / "stages"
DOCS = ROOT / "docs"

ATTACK_ANIMS = {200, 210, 220, 230, 1100}

# Анимации, которые рисовали под самодельные состояния удара/блока.
# Теперь эти состояния берутся из data/common1.cns, поэтому кадры не нужны.
DROP_ANIMS = {1500, 1510, 5030, 5035, 5100, 5110, 5120}

# Номера анимаций, которые движок берёт из common1.cns. Своих спрайтов под них
# не рисуем — подставляем кадры подходящей анимации персонажа. Без этого
# движок оставляет на экране предыдущий кадр, и удар/нокдаун выглядят как
# «зависание».
ALIAS_ANIMS = {
    10: 11,     # переход в присед
    12: 0,      # вставание
    50: 41,     # прыжок вверх
    51: 42,     # прыжок вниз
    52: 43,     # приземление
    130: 120,   # стойка в блоке
    131: 120,   # блок в приседе
    132: 120,   # блок в воздухе
    140: 120,   # конец блока
    151: 150,   # блок сорван (отброс)
    153: 152,   # блок сорван в приседе
    154: 150,   # блок сорван в воздухе
    155: 152,   # блок сорван, отброс в воздухе
    5001: 5000,  # удар по стоящему, отброс
    5011: 5010,  # удар по присевшему, отброс
    5030: 5900,  # удар по лежачему
    5035: 5900,  # удар по лежачему, продолжение
    5040: 5900,  # удар в воздухе, падение
    5050: 5900,  # падение после KO
    5070: 5900,  # удар в пол
    5071: 5900,  # удар в пол, отскок
    5080: 5900,  # подсечка
    5081: 5900,  # подсечка, отскок
    5100: 5900,  # лежит на земле
    5101: 5900,
    5110: 5900,  # лежит, добивание
    5120: 43,    # подъём
    5150: 5900,  # смерть
    5200: 43,    # восстановление в воздухе
    5201: 43,    # восстановление на земле
    5210: 43,
    5500: 0,     # экран Continue
}
LOOP_ANIMS = {0, 20, 41, 42, 120, 150, 152, 5030}
EFFECT_TIME = {7000: 3, 7001: 3, 7100: 6, 7101: 3, 7200: 5}
EFFECT_LOOP = {7100}
MOVELIST_ANIM = 9100      # панель MOVELIST (спрайт 9000,5)


def _framed(w: int, h: int, top: tuple[int, int, int], bottom: tuple[int, int, int],
            border: tuple[int, int, int, int] | None = None) -> Image.Image:
    """Подложка портрета: вертикальный градиент + опциональная рамка."""
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    for y in range(h):
        k = y / max(1, h - 1)
        d.line([(0, y), (w, y)],
               fill=(int(top[0] + (bottom[0] - top[0]) * k),
                     int(top[1] + (bottom[1] - top[1]) * k),
                     int(top[2] + (bottom[2] - top[2]) * k), 255))
    if border is not None:
        d.rectangle([0, 0, w - 1, h - 1], outline=border)
    return img


def _portraits(idle_img: Image.Image) -> list[tuple[int, int, Image.Image]]:
    """Портреты в тех же размерах, что у официального KFM из screenpack.

    9000,0 (25x25) — иконка в сетке выбора персонажа. Слот сетки равен
    24x24, поэтому иконка обязана быть ~25x25: всё крупнее вылезает за рамку.
    9000,1 (120x140) — большой портрет (VS-экран, победа, HUD).
    Ось у обоих 0,0 — так их и ждёт мотив.
    """
    # --- Иконка 25x25: голова крупным планом ---
    icon = _framed(25, 25, (18, 26, 40), (8, 10, 18), (58, 244, 228, 140))
    # Голова в кадре живёт на y 14..40 при оси (56,128): берём её целиком.
    head = idle_img.crop((AXIS[0] - 14, 12, AXIS[0] + 14, 40)).resize((23, 23), Image.LANCZOS)
    icon.alpha_composite(head, (1, 1))

    # --- Портрет 120x140: фигура целиком на градиенте со свечением ---
    big = _framed(120, 140, (14, 20, 32), (6, 8, 14))
    glow = Image.new("RGB", (120, 140), (0, 0, 0))
    gd = ImageDraw.Draw(glow)
    gd.ellipse([22, 30, 98, 118], fill=(10, 62, 66))
    glow = glow.filter(ImageFilter.GaussianBlur(20))
    import numpy as np

    base = np.asarray(big.convert("RGB")).astype("int16") + np.asarray(glow).astype("int16")
    big = Image.fromarray(np.clip(base, 0, 255).astype("uint8"), "RGB").convert("RGBA")
    big.alpha_composite(idle_img, (4, 0))
    ImageDraw.Draw(big).rectangle([0, 0, 119, 139], outline=(58, 244, 228, 70))
    return [(9000, 0, icon), (9000, 1, big)]


def build_character() -> None:
    CHAR_DIR.mkdir(parents=True, exist_ok=True)

    sprites: list[SffSprite] = []
    actions: list[AirAction] = []

    frames_by_anim = anim_data.build_animations()
    for number in sorted(frames_by_anim):
        frames = frames_by_anim[number]
        air_frames: list[AirFrame] = []
        for index, frame in enumerate(frames):
            image, mask = render(frame.pose)
            sprites.append(SffSprite(number, index, image, AXIS))
            clsn2 = clsn_of_mask(mask)
            if number in ATTACK_ANIMS:
                # Важно: в AIR хитбокс наследуется следующим кадром, поэтому
                # на неактивных кадрах атаки обязательно пишем Clsn1: 0.
                clsn1 = [frame.hitbox] if frame.hitbox else []
            else:
                clsn1 = None
            air_frames.append(
                AirFrame(number, index, time=frame.time, clsn1=clsn1, clsn2=clsn2)
            )
        actions.append(
            AirAction(
                number=number,
                frames=air_frames,
                loopstart=0 if number in LOOP_ANIMS else None,
            )
        )

    # Эффекты: у каждого кадра своя длительность, ось — центр картинки.
    for number, frames in sorted(build_effects().items()):
        air_frames = []
        for index, image in enumerate(frames):
            axis = (image.width // 2, image.height // 2)
            sprites.append(SffSprite(number, index, image, axis))
            air_frames.append(AirFrame(number, index, time=EFFECT_TIME.get(number, 4)))
        actions.append(
            AirAction(number=number, frames=air_frames,
                      loopstart=0 if number in EFFECT_LOOP else None)
        )

    idle, _mask = render(Pose())
    # Портреты: ось 0,0 — так их ждут и мотив выбора персонажа, и HUD.
    for group, number, image in _portraits(idle):
        sprites.append(SffSprite(group, number, image, (0, 0)))

    # MOVELIST: панель 9000,5 и одноимённая анимация 9100, которую
    # персонаж показывает поверх боя по команде a+b+c.
    panel = movelist_panel()
    sprites.append(SffSprite(9000, 5, panel, (0, 0)))
    actions.append(
        AirAction(number=MOVELIST_ANIM, frames=[AirFrame(9000, 5, time=300)])
    )

    # Выкидываем кадры состояний, которые теперь обслуживает common1.cns,
    # и добавляем алиасы под номера анимаций из common1.cns.
    actions = [a for a in actions if a.number not in DROP_ANIMS]
    sprites = [s for s in sprites if s.group not in DROP_ANIMS]
    by_number = {a.number: a for a in actions}
    for alias, source in sorted(ALIAS_ANIMS.items()):
        if alias in by_number:
            continue
        origin = by_number.get(source)
        if origin is None:
            raise SystemExit(f"алиас {alias} -> {source}: нет анимации {source}")
        actions.append(
            AirAction(number=alias, frames=list(origin.frames),
                      loopstart=origin.loopstart)
        )

    write_sff(str(CHAR_DIR / "vanta.sff"), sprites, [SffPalette(1, 1, PALETTE_LIST)])
    (CHAR_DIR / "vanta.air").write_text(
        air_text(actions, "VANTA — анимации, сгенерированные tools/art/anims.py"), encoding="utf-8"
    )

    sfx = build_sfx()
    write_snd(
        str(CHAR_DIR / "vanta.snd"),
        [SndSound(g, n, wav) for (g, n), wav in sorted(sfx.items())],
    )

    for name in ("vanta.def", "vanta.cns", "vanta.st", "vanta.cmd"):
        shutil.copyfile(SRC / name, CHAR_DIR / name)

    # Текст movelist: движок читает его по имени из [Files] movelist.
    # Имя файла — movelist.dat, как у базового kfm и остальных персонажей игры.
    # Содержимое берётся из того же модуля, что и панель на экране.
    (CHAR_DIR / "movelist.dat").write_text(movelist_text(), encoding="utf-8")

    # readme.txt — как в папке базового kfm: описание, управление, установка.
    shutil.copyfile(SRC / "readme.txt", CHAR_DIR / "readme.txt")

    # Старое имя файла (vanta.movelist) больше не пишем: если оно осталось
    # от прошлых сборок — удаляем, чтобы движок не путался.
    legacy = CHAR_DIR / "vanta.movelist"
    if legacy.exists():
        legacy.unlink()

    print(f"персонаж: {len(sprites)} спрайтов, {len(actions)} анимаций, {len(sfx)} звуков")


def build_stage() -> None:
    STAGE_DIR.mkdir(parents=True, exist_ok=True)
    sprites = [
        SffSprite(group, number, image, axis)
        for group, number, image, axis in build_stage_sprites()
    ]
    write_sff(str(STAGE_DIR / "null_zone.sff"), sprites, [])
    shutil.copyfile(SRC / "null_zone.def", STAGE_DIR / "null_zone.def")
    music = music_loop()
    (STAGE_DIR / "null_zone.wav").write_bytes(music)
    print(f"арена: {len(sprites)} спрайтов, музыка {len(music) / 1e6:.2f} МБ")


def build_previews() -> None:
    DOCS.mkdir(parents=True, exist_ok=True)
    frames_by_anim = anim_data.build_animations()

    # Контактный лист всех кадров.
    cell = (96, 120)
    cols = 8
    total = sum(len(v) for v in frames_by_anim.values())
    rows = (total + cols - 1) // cols
    sheet = Image.new("RGB", (cols * cell[0], rows * cell[1]), (16, 18, 24))
    pos = 0
    for number in sorted(frames_by_anim):
        for frame in frames_by_anim[number]:
            image, _mask = render(frame.pose)
            x = (pos % cols) * cell[0]
            y = (pos // cols) * cell[1]
            sheet.paste(image, (x, y), image)
            pos += 1
    sheet.save(DOCS / "vanta_frames.png")

    # Крупное превью ключевых поз.
    heroes = [(0, 0), (20, 2), (210, 2), (230, 2), (1100, 4), (120, 1)]
    scale = 2
    hero = Image.new("RGB", (len(heroes) * cell[0] * scale, cell[1] * scale), (12, 14, 20))
    for i, (number, index) in enumerate(heroes):
        frames = frames_by_anim.get(number) or []
        if not frames:
            continue
        image, _ = render(frames[min(index, len(frames) - 1)].pose)
        image = image.resize((cell[0] * scale, cell[1] * scale), Image.NEAREST)
        hero.paste(image, (i * cell[0] * scale, 0), image)
    hero.save(DOCS / "vanta_heroes.png")
    print(f"превью: {DOCS / 'vanta_frames.png'}")


def build_screenshot() -> None:
    """Собирает «скриншот» боя: фон арены + два VANTA на линии пола."""
    frames = anim_data.build_animations()
    # Только боевые слои (группы 0..4); 9000,x — превью для меню.
    bg = [image for group, _n, image, _axis in build_stage_sprites() if group < 9000]
    stage_sky, stage_far, stage_grid, stage_floor, _vig = bg
    scene = Image.new("RGBA", (640, 240), (0, 0, 0, 255))
    scene.alpha_composite(stage_sky, (0, 0))
    scene.alpha_composite(stage_far, (0, 26))
    scene.alpha_composite(stage_grid, (0, 86))
    scene.alpha_composite(stage_floor, (0, 176))

    p1, _ = render(frames[0][0].pose)
    p2, _ = render(frames[210][2].pose)
    scene.alpha_composite(p1, (110, 176 - AXIS[1]))
    scene.alpha_composite(p2.transpose(Image.FLIP_LEFT_RIGHT), (330, 176 - AXIS[1]))

    shot = scene.crop((160, 0, 480, 240)).resize((640, 480), Image.NEAREST)
    shot.convert("RGB").save(DOCS / "screen_preview.png")
    print(f"скриншот: {DOCS / 'screen_preview.png'}")


def build_menu_previews() -> None:
    """Превью того, что видит игрок в меню: ячейка ростера, портрет, превью стадии."""
    DOCS.mkdir(parents=True, exist_ok=True)
    idle, _mask = render(Pose())
    portraits = {(g, n): image for g, n, image in _portraits(idle)}

    # Ячейка выбора персонажа: слот 24x24, спрайт 25x25 рисуется 1:1.
    cell = Image.new("RGB", (26, 26), (44, 48, 58))
    cell.paste(portraits[(9000, 0)], (0, 0), portraits[(9000, 0)])
    cell.resize((208, 208), Image.NEAREST).save(DOCS / "portrait_cell.png")

    # Большой портрет и панель movelist — как их видно в игре.
    big = Image.new("RGB", portraits[(9000, 1)].size, (16, 18, 24))
    big.paste(portraits[(9000, 1)], (0, 0), portraits[(9000, 1)])
    big.save(DOCS / "portrait_big.png")

    panel = movelist_panel()
    shot = Image.new("RGB", panel.size, (32, 36, 44))
    shot.paste(panel, (0, 0), panel)
    shot.resize((panel.width * 2, panel.height * 2), Image.NEAREST).save(DOCS / "movelist_panel.png")

    # Превью арены из её же SFF — ровно то, что покажет меню стадий.
    stage_sprites = {(g, n): image for g, n, image, _a in build_stage_sprites()}
    preview = stage_sprites[(9000, 1)]
    shot2 = Image.new("RGB", preview.size, (20, 22, 28))
    shot2.paste(preview, (0, 0), preview)
    shot2.resize((preview.width * 2, preview.height * 2), Image.NEAREST).save(DOCS / "stage_portrait.png")
    print(f"превью меню: {DOCS}")


def main() -> int:
    build_character()
    build_stage()
    build_previews()
    build_screenshot()
    build_menu_previews()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
