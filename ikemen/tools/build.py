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
from tools.audio.synth import build_sfx, music_loop  # noqa: E402
from tools.mugen.air import AirAction, AirFrame, air_text  # noqa: E402
from tools.mugen.sff import SffPalette, SffSprite, write_sff  # noqa: E402
from tools.mugen.snd import SndSound, write_snd  # noqa: E402

SRC = ROOT / "src"
CHAR_DIR = ROOT / "chars" / "vanta"
STAGE_DIR = ROOT / "stages"
DOCS = ROOT / "docs"

ATTACK_ANIMS = {200, 210, 220, 230, 1100}
LOOP_ANIMS = {0, 20, 41, 42, 120, 150, 152, 5030}
EFFECT_TIME = {7000: 3, 7001: 3, 7100: 6, 7101: 3, 7200: 5}
EFFECT_LOOP = {7100}


def _portraits(idle_img: Image.Image) -> list[tuple[int, int, Image.Image]]:
    """9000,0 — большой портрет, 9000,1 — иконка головы."""
    big = Image.new("RGBA", (96, 120), (0, 0, 0, 0))
    bg = Image.new("RGB", (96, 120), (10, 14, 22))
    d = ImageDraw.Draw(bg)
    for y in range(120):
        t = y / 119
        d.line([(0, y), (96, y)], fill=(int(10 + 18 * t), int(14 + 26 * t), int(22 + 34 * t)))
    glow = Image.new("RGB", (96, 120), (0, 0, 0))
    gd = ImageDraw.Draw(glow)
    gd.ellipse([24, 34, 72, 96], fill=(12, 80, 84))
    glow = glow.filter(ImageFilter.GaussianBlur(18))
    import numpy as np

    base = np.asarray(bg).astype("int16") + np.asarray(glow).astype("int16")
    bg = Image.fromarray(np.clip(base, 0, 255).astype("uint8"), "RGB").convert("RGBA")
    big = Image.alpha_composite(big, bg)
    big.alpha_composite(idle_img)

    small_box = (AXIS[0] - 18, 6, AXIS[0] + 18, 42)
    icon = idle_img.crop(small_box).resize((32, 32), Image.NEAREST)
    icon_bg = Image.new("RGBA", (32, 32), (12, 16, 24, 255))
    icon_bg.alpha_composite(icon)
    return [(9000, 0, big), (9000, 1, icon_bg)]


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
    for group, number, image in _portraits(idle):
        sprites.append(SffSprite(group, number, image, (image.width // 2, image.height // 2)))

    write_sff(str(CHAR_DIR / "vanta.sff"), sprites, [SffPalette(1, 1, PALETTE_LIST)])
    (CHAR_DIR / "vanta.air").write_text(
        air_text(actions, "VANTA — анимации, сгенерированные tools/art/anims.py"), encoding="utf-8"
    )

    sfx = build_sfx()
    write_snd(
        str(CHAR_DIR / "vanta.snd"),
        [SndSound(g, n, wav) for (g, n), wav in sorted(sfx.items())],
    )

    for name in ("vanta.def", "vanta.cns", "vanta.cmd"):
        shutil.copyfile(SRC / name, CHAR_DIR / name)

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
    stage_sky, stage_far, stage_grid, stage_floor, _vig = [
        image for _g, _n, image, _axis in build_stage_sprites()
    ]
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


def main() -> int:
    build_character()
    build_stage()
    build_previews()
    build_screenshot()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
