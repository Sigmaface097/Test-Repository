"""Генератор AIR (описание анимаций MUGEN / Ikemen GO).

Синтаксис сверен с Ikemen GO v1.0.0 (src/anim.go: ReadAnimation, ReadAnimFrame).

    [Begin Action 200]
    Clsn1: 1                 ; явный хитбокс на этом кадре
      Clsn1[0] = 0,-80, 40,-60
    Clsn2Default: 1          ; хёртбокс по умолчанию для всех кадров
      Clsn2[0] = -12,-100, 12,0
    0,1, 0,0, 3              ; спрайт 0,1, смещение 0,0, длительность 3

Clsn1 не задаётся «по умолчанию», потому что хитбокс должен быть только
в активных кадрах атаки; на остальных кадрах пишем `Clsn1: 0`, что очищает
список (в Ikemen явный ноль создаёт пустой массив и блок прерывается).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Iterable

Clsn = tuple[float, float, float, float]


@dataclass
class AirFrame:
    group: int
    number: int
    time: int = 4
    x: int = 0
    y: int = 0
    flip: str = ""            # "", "H", "V", "HV"
    blend: str = ""           # "", "A", "AS128D256"
    clsn1: list[Clsn] | None = None   # None => строки Clsn1 не пишем вовсе
    clsn2: list[Clsn] | None = None


@dataclass
class AirAction:
    number: int
    frames: list[AirFrame] = field(default_factory=list)
    loopstart: int | None = None      # индекс кадра, с которого идёт цикл
    clsn2_default: list[Clsn] | None = None
    clsn1_default: list[Clsn] | None = None


def _fmt_box(box: Clsn) -> str:
    x1, y1, x2, y2 = box
    return f"{_num(x1)},{_num(y1)}, {_num(x2)},{_num(y2)}"


def _num(value: float) -> str:
    if float(value).is_integer():
        return str(int(value))
    return f"{value:.3f}".rstrip("0").rstrip(".")


def air_text(actions: Iterable[AirAction], header_comment: str = "") -> str:
    lines: list[str] = []
    if header_comment:
        lines.append(f"; {header_comment}")
    for action in actions:
        lines.append("")
        lines.append(f"; --- Action {action.number} ---")
        lines.append(f"[Begin Action {action.number}]")
        if action.loopstart is not None:
            lines.append(f"LoopStart")
        if action.clsn1_default:
            lines.append(f"Clsn1Default: {len(action.clsn1_default)}")
            for box in action.clsn1_default:
                lines.append(f"  Clsn1[0] = {_fmt_box(box)}")
        if action.clsn2_default:
            lines.append(f"Clsn2Default: {len(action.clsn2_default)}")
            for i, box in enumerate(action.clsn2_default):
                lines.append(f"  Clsn2[{i}] = {_fmt_box(box)}")
        for frame in action.frames:
            if frame.clsn1 is not None:
                lines.append(f"Clsn1: {len(frame.clsn1)}")
                for i, box in enumerate(frame.clsn1):
                    lines.append(f"  Clsn1[{i}] = {_fmt_box(box)}")
            if frame.clsn2 is not None:
                lines.append(f"Clsn2: {len(frame.clsn2)}")
                for i, box in enumerate(frame.clsn2):
                    lines.append(f"  Clsn2[{i}] = {_fmt_box(box)}")
            parts = [str(frame.group), str(frame.number), str(frame.x), str(frame.y), str(frame.time)]
            tail = ""
            if frame.flip:
                tail += f", {frame.flip}"
            if frame.blend:
                if not tail:
                    tail += ","  # пустое поле flip
                tail += f", {frame.blend}"
            lines.append(", ".join(parts) + tail)
    lines.append("")
    return "\n".join(lines)


# --------------------------------------------------------------------------
# Читатель AIR — чтобы линтер мог сверить, что движок увидит ровно то же.


@dataclass
class ParsedAction:
    number: int
    frames: list[tuple[int, int, int, int, int]]
    clsn1_frames: dict[int, int]     # индекс кадра -> количество боксов
    clsn2_frames: dict[int, int]
    clsn1_boxes: dict[int, list[tuple[float, float, float, float]]]
    clsn2_boxes: dict[int, list[tuple[float, float, float, float]]]


def _box(line: str) -> tuple[float, float, float, float] | None:
    try:
        x1, y1, x2, y2 = [float(p) for p in line.split("=", 1)[1].split(",")]
    except (IndexError, ValueError):
        return None
    return (x1, y1, x2, y2)


def parse_air(text: str) -> dict[int, ParsedAction]:
    actions: dict[int, ParsedAction] = {}
    current: ParsedAction | None = None
    for raw in text.splitlines():
        line = raw.split(";", 1)[0].strip()
        if not line:
            continue
        low = line.lower()
        if low.startswith("[begin action"):
            number = int(low[low.index("action") + 6 :].strip().rstrip("]").strip())
            current = ParsedAction(number=number, frames=[], clsn1_frames={},
                                   clsn2_frames={}, clsn1_boxes={}, clsn2_boxes={})
            actions[number] = current
            continue
        if current is None:
            continue
        if low.startswith("clsn1"):
            if ":" in line:
                current.clsn1_frames[len(current.frames)] = int(line.split(":", 1)[1].strip())
                current.clsn1_boxes[len(current.frames)] = []
            elif "=" in line:
                box = _box(line)
                if box:
                    current.clsn1_boxes.setdefault(len(current.frames), []).append(box)
            continue
        if low.startswith("clsn2"):
            if ":" in line:
                current.clsn2_frames[len(current.frames)] = int(line.split(":", 1)[1].strip())
                current.clsn2_boxes[len(current.frames)] = []
            elif "=" in line:
                box = _box(line)
                if box:
                    current.clsn2_boxes.setdefault(len(current.frames), []).append(box)
            continue
        if low.startswith("loopstart") or low.startswith("interpolate") or low.startswith("copy action"):
            continue
        parts = [p.strip() for p in line.split(",")]
        if len(parts) < 5:
            continue
        try:
            group, number = int(parts[0]), int(parts[1])
            x, y, time = int(parts[2]), int(parts[3]), int(parts[4])
        except ValueError:
            continue
        current.frames.append((group, number, x, y, time))
    return actions
