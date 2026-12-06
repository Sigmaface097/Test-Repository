"""Кадры персонажа VANTA: позы, тайминги, хитбоксы.

Стойки и приседы задаются через IK: мы указываем, где стоят ступни, а углы
бёдер и коленей считаются аналитически — поэтому ноги всегда стоят на полу.
Воздушные позы задаются углами напрямую.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

from .render import (
    AXIS,
    BOOT_LIFT,
    HIP_W,
    PELVIS_Y,
    SHIN,
    STAND_Y,
    THIGH,
    Pose,
    joints,
    render,
    to_px,
)


@dataclass
class Frame:
    pose: Pose
    time: int
    hitbox: tuple[float, float, float, float] | None = None


def _dir(deg: float) -> tuple[float, float]:
    rad = math.radians(deg)
    return (math.cos(rad), math.sin(rad))


FOOT_LIFT = BOOT_LIFT   # полутолщина ботинка: ось ступни выше линии пола


def plant(root: tuple[float, float], foot: tuple[float, float],
          side: int = 1, bend: float = 1.0) -> tuple[float, float]:
    """Углы (бедро, колено) так, чтобы ботинок стоял на линии пола (y = 0)."""
    foot = (foot[0], foot[1] + FOOT_LIFT)
    hip = (root[0] + side * HIP_W, root[1])
    dx, dy = foot[0] - hip[0], foot[1] - hip[1]
    dist = math.hypot(dx, dy)
    dist = max(6.0, min(dist, THIGH + SHIN - 0.5))
    base = math.degrees(math.atan2(dy, dx))
    cos_a = (THIGH ** 2 + dist ** 2 - SHIN ** 2) / (2 * THIGH * dist)
    a = math.degrees(math.acos(max(-1.0, min(1.0, cos_a))))
    thigh = base + bend * a
    knee = (hip[0] + THIGH * math.cos(math.radians(thigh)),
            hip[1] + THIGH * math.sin(math.radians(thigh)))
    shin = math.degrees(math.atan2(foot[1] - knee[1], foot[0] - knee[0]))
    rel = (shin - thigh + 180.0) % 360.0 - 180.0
    return (thigh, rel)


def grounded(root: tuple[float, float], foot_r=(9.0, 0.0), foot_l=(-8.0, 0.0), **kw) -> Pose:
    """Поза с прижатыми к полу ступнями."""
    leg_r = plant(root, foot_r, 1)
    leg_l = plant(root, foot_l, -1)
    return Pose(root=root, leg_r=leg_r, leg_l=leg_l, **kw)


def _hand_box(pose: Pose, reach: float = 16.0, height: float = 14.0, forward: float = 4.0):
    j = joints(pose)
    hx, hy = j["hand_r"]
    return (
        round(hx - 5 + forward),
        round(-(hy + height / 2)),
        round(hx + reach + forward),
        round(-(hy - height / 2)),
    )


def _foot_box(pose: Pose, reach: float = 18.0, height: float = 16.0):
    j = joints(pose)
    fx, fy = j["toe_r"]
    return (round(fx - 8), round(-(fy + height / 2)), round(fx + reach), round(-(fy - height / 2)))


# --------------------------------------------------------------------------

def build_animations() -> dict[int, list[Frame]]:
    anims: dict[int, list[Frame]] = {}

    def stand(t: float = 0.0, amp: float = 1.0) -> Pose:
        bob = math.sin(t * math.tau) * 0.8 * amp
        return grounded(
            (0.0, STAND_Y + bob),
            foot_r=(9.0, 0.0), foot_l=(-8.0, 0.0),
            lean=1.4 * math.sin(t * math.tau) * amp,
            arm_r=(-72 + 2.5 * math.sin(t * math.tau + 0.6), -18 - 2 * math.sin(t * math.tau)),
            arm_l=(-108 - 2.5 * math.sin(t * math.tau + 0.6), 18 + 2 * math.sin(t * math.tau)),
            halo=t * 22.0,
        )

    # 0 — стойка
    anims[0] = [Frame(stand(i / 8), 5) for i in range(8)]

    # 11 — присед
    def crouch(k: float = 1.0) -> Pose:
        return grounded(
            (1.5 * k, STAND_Y - 18 * k),
            foot_r=(12.0, 0.0), foot_l=(-11.0, 0.0),
            lean=13 * k,
            arm_r=(-52 - 10 * k, -46),
            arm_l=(-128 + 10 * k, 46),
            halo=30 * k,
        )

    anims[11] = [Frame(crouch(0.6), 3), Frame(crouch(1.0), -1)]

    # 20 — ходьба
    # Корпус идёт на постоянной высоте: любая вертикальная «отдача» на 2 кадра
    # читается как дрожь, а не как шаг. Ноги двигаются навстречу друг другу
    # с амплитудой меньше половины стойки, иначе задняя нога перешагивает
    # переднюю и силуэт «запутывается». Поднимается только та нога, которая
    # идёт вперёд (свинг), опорная всё время стоит на полу.
    def walk(t: float) -> Pose:
        s = math.sin(t * math.tau)
        c = math.cos(t * math.tau)
        return grounded(
            (0.0, STAND_Y),
            foot_r=(9.0 + 6.0 * s, 5.0 * max(0.0, c)),
            foot_l=(-8.0 - 6.0 * s, 5.0 * max(0.0, -c)),
            lean=3.0,
            arm_r=(-72 - 12 * s, -18 - 4 * max(0.0, c)),
            arm_l=(-108 + 12 * s, 18 + 4 * max(0.0, -c)),
            halo=t * 180.0,
        )

    anims[20] = [Frame(walk(i / 8), 5) for i in range(8)]

    # 40 — начало прыжка
    anims[40] = [
        Frame(grounded((0, STAND_Y)), 1),
        Frame(crouch(0.85), 2),
        Frame(Pose(root=(0, STAND_Y + 8), lean=-4, arm_r=(-40, -30), arm_l=(-140, 30),
                   leg_r=(-92, -6), leg_l=(-88, -8), halo=60), 2),
    ]

    # 41 — подъём
    anims[41] = [
        Frame(Pose(root=(0, STAND_Y + 10), lean=-6, arm_r=(-28, -42), arm_l=(-152, 42),
                   leg_r=(-66, 64), leg_l=(-114, -64), halo=90), 6),
        Frame(Pose(root=(0, STAND_Y + 11), lean=-7, arm_r=(-22, -48), arm_l=(-158, 48),
                   leg_r=(-60, 74), leg_l=(-120, -74), halo=150), 6),
    ]

    # 42 — падение
    anims[42] = [
        Frame(Pose(root=(0, STAND_Y + 8), lean=7, arm_r=(-96, -32), arm_l=(-84, 32),
                   leg_r=(-96, 24), leg_l=(-84, -24), halo=210), 6),
        Frame(Pose(root=(0, STAND_Y + 7), lean=9, arm_r=(-104, -26), arm_l=(-76, 26),
                   leg_r=(-100, 30), leg_l=(-80, -30), halo=270), 6),
    ]

    # 43 — приземление
    anims[43] = [
        Frame(grounded((0, STAND_Y - 8), foot_r=(14, 0), foot_l=(-13, 0), lean=14,
                       arm_r=(-44, -54), arm_l=(-136, 54)), 2),
        Frame(crouch(0.7), 2),
        Frame(stand(0.0), -1),
    ]

    # 150 / 152 — блок
    guard = grounded((-1.5, STAND_Y - 2), lean=-7, arm_r=(-18, -84), arm_l=(-162, 84),
                     halo=30, glow=1.15)
    guard2 = grounded((-1.5, STAND_Y - 1.5), lean=-4, arm_r=(-12, -78), arm_l=(-168, 78),
                      halo=52, glow=1.05)
    anims[150] = [Frame(guard, 5), Frame(guard2, 5)]

    cguard = grounded((0, STAND_Y - 12), foot_r=(12, 0), foot_l=(-12, 0), lean=-2,
                      arm_r=(-24, -78), arm_l=(-156, 78), halo=40, glow=1.1)
    anims[152] = [Frame(cguard, 6), Frame(cguard.mix(guard, 0.15), 6)]

    # 200 — лёгкий удар рукой
    wind = grounded((-2.5, STAND_Y), lean=-5, arm_r=(-36, -74), arm_l=(-100, 30), halo=20)
    hit = grounded((3.5, STAND_Y), lean=13, arm_r=(-3, 0), arm_l=(-118, 42), halo=62, glow=1.3)
    anims[200] = [
        Frame(stand(0.0), 2),
        Frame(wind, 2),
        Frame(hit, 3, hitbox=_hand_box(hit, 16, 16)),
        Frame(hit.mix(stand(0.0), 0.4), 3),
    ]

    # 210 — тяжёлый удар рукой
    wind2 = grounded((-4.5, STAND_Y), lean=-11, arm_r=(-26, -86), arm_l=(-96, 26), halo=10)
    hit2 = grounded((6.0, STAND_Y - 1), lean=21, arm_r=(2, -5), arm_l=(-126, 48), halo=95, glow=1.5)
    anims[210] = [
        Frame(stand(0.0), 2),
        Frame(wind2, 3),
        Frame(hit2, 2, hitbox=_hand_box(hit2, 24, 20, 4)),
        Frame(hit2.mix(wind2, 0.15), 2, hitbox=_hand_box(hit2, 20, 18, 4)),
        Frame(hit2.mix(stand(0.0), 0.5), 4),
    ]

    # 220 — лёгкий удар ногой
    kick_wind = grounded((-2.5, STAND_Y), lean=-7, arm_r=(-52, -42), arm_l=(-128, 42),
                         foot_r=(16, 9), halo=30)
    kick_hit = Pose(root=(2.0, STAND_Y + 2), lean=-16, arm_r=(-62, -30), arm_l=(-118, 30),
                    leg_r=(-6, 6), leg_l=plant((-2, STAND_Y), (-9, 0), -1), halo=70, glow=1.25)
    anims[220] = [
        Frame(stand(0.0), 2),
        Frame(kick_wind, 2),
        Frame(kick_hit, 3, hitbox=_foot_box(kick_hit, 16, 16)),
        Frame(kick_hit.mix(stand(0.0), 0.4), 4),
    ]

    # 230 — тяжёлый удар ногой (вертушка)
    spin_wind = Pose(root=(-3.0, STAND_Y - 2), lean=-10, arm_r=(-30, -62), arm_l=(-150, 62),
                     leg_r=(-64, 74), leg_l=plant((-3, STAND_Y - 2), (-9, 0), -1), halo=0)
    spin_hit = Pose(root=(4.0, STAND_Y + 3), lean=-26, arm_r=(-72, -20), arm_l=(-108, 20),
                    leg_r=(22, 8), leg_l=plant((4, STAND_Y + 3), (-10, 0), -1),
                    halo=120, glow=1.55)
    anims[230] = [
        Frame(stand(0.0), 2),
        Frame(spin_wind, 3),
        Frame(spin_hit, 2, hitbox=_foot_box(spin_hit, 24, 18)),
        Frame(spin_hit.mix(stand(0.0), 0.12), 2, hitbox=_foot_box(spin_hit, 22, 16)),
        Frame(spin_hit.mix(stand(0.0), 0.55), 4),
    ]

    # 1000 — спецприём «Копьё Пустоты»
    charge = grounded((-2.5, STAND_Y - 2), foot_r=(11, 0), foot_l=(-11, 0), lean=-9,
                      arm_r=(-44, -42), arm_l=(-136, 42), halo=20, glow=1.6)
    thrust = grounded((5.5, STAND_Y - 1), foot_r=(15, 0), foot_l=(-13, 0), lean=17,
                      arm_r=(-1, -6), arm_l=(-130, 60), halo=145, glow=1.8)
    anims[1000] = [
        Frame(stand(0.0), 2),
        Frame(charge, 4),
        Frame(charge.mix(thrust, 0.45), 2),
        Frame(thrust, 5),
        Frame(thrust.mix(stand(0.0), 0.4), 4),
        Frame(stand(0.0), 4),
    ]

    # 1100 — супер «Обнуление поля»
    sup_wind = grounded((-4.5, STAND_Y - 4), foot_r=(13, 0), foot_l=(-13, 0), lean=-17,
                        arm_r=(-58, -100), arm_l=(-122, 100), halo=0, glow=2.0)
    sup_rise = Pose(root=(0, STAND_Y + 8), lean=-5, arm_r=(-84, -22), arm_l=(-96, 22),
                    leg_r=(-92, -8), leg_l=(-88, -8), halo=95, glow=2.2)
    sup_burst = grounded((6.5, STAND_Y - 2), foot_r=(16, 0), foot_l=(-14, 0), lean=23,
                         arm_r=(5, -10), arm_l=(-126, 70), halo=205, glow=2.4)
    anims[1100] = [
        Frame(stand(0.0), 2),
        Frame(sup_wind, 5),
        Frame(sup_rise, 4),
        Frame(sup_rise.mix(sup_burst, 0.55), 3),
        Frame(sup_burst, 4, hitbox=_hand_box(sup_burst, 30, 28, 6)),
        Frame(sup_burst.mix(stand(0.0), 0.3), 3, hitbox=_hand_box(sup_burst, 26, 24, 6)),
        Frame(sup_burst.mix(stand(0.0), 0.7), 5),
        Frame(stand(0.0), 6),
    ]

    # 5000 — получение удара стоя
    hurt = grounded((-4.5, STAND_Y), foot_r=(6, 0), foot_l=(-11, 0), lean=-19, head_tilt=-11,
                    arm_r=(-104, -40), arm_l=(-76, 40), halo=180, glow=0.6)
    hurt2 = grounded((-6.5, STAND_Y - 1), foot_r=(5, 0), foot_l=(-12, 0), lean=-25, head_tilt=-17,
                     arm_r=(-112, -30), arm_l=(-68, 30), halo=200, glow=0.5)
    anims[5000] = [Frame(stand(0.0), 1), Frame(hurt, 3), Frame(hurt2, 4),
                   Frame(hurt.mix(stand(0.0), 0.6), 4)]

    # 5010 — получение удара в приседе
    hurt_c = crouch(0.9).mix(hurt, 0.5)
    anims[5010] = [Frame(hurt_c, 1), Frame(hurt_c.mix(hurt2, 0.6), 4), Frame(hurt_c, 4)]

    # 5020 / 5030 — удар в воздухе и падение
    hurt_air = Pose(root=(-3, STAND_Y + 5), lean=-30, head_tilt=-15, arm_r=(-130, -30),
                    arm_l=(-50, 30), leg_r=(-58, 42), leg_l=(-124, -42), halo=220, glow=0.5)
    anims[5020] = [Frame(hurt_air, 4), Frame(hurt_air.mix(hurt2, 0.2), 4)]

    fall = Pose(root=(-2, STAND_Y + 4), lean=-42, head_tilt=-22, arm_r=(-150, -20),
                arm_l=(-30, 20), leg_r=(-40, 52), leg_l=(-142, -52), halo=240, glow=0.45)
    anims[5030] = [Frame(fall, 6), Frame(fall.mix(hurt_air, 0.25), 6)]

    # 5035 — приземление после удара
    land_hurt = grounded((0, STAND_Y - 12), foot_r=(14, 0), foot_l=(-14, 0), lean=17,
                         arm_r=(-40, -62), arm_l=(-140, 62), halo=260, glow=0.5)
    anims[5035] = [Frame(land_hurt, 3), Frame(land_hurt.mix(stand(0.0), 0.4), 3),
                   Frame(stand(0.0), 3)]

    # 1500 / 1510 — блок сорвал удар
    anims[1500] = [Frame(guard.mix(hurt, 0.35), 3), Frame(guard, 3)]
    anims[1510] = [Frame(cguard.mix(hurt, 0.3), 3), Frame(cguard, 3)]

    # 5900 — KO
    ko1 = grounded((-6, STAND_Y - 10), foot_r=(10, 0), foot_l=(-12, 0), lean=-32, head_tilt=-20,
                   arm_r=(-140, -20), arm_l=(-40, 20), halo=280, glow=0.3)
    ko2 = Pose(root=(-24, STAND_Y - 34), lean=-78, head_tilt=-10, arm_r=(-170, -10),
               arm_l=(-10, 10), leg_r=(-40, 24), leg_l=(-150, -24), halo=300, glow=0.2)
    ko3 = Pose(root=(-32, STAND_Y - 40), lean=-88, head_tilt=0, arm_r=(-178, 0),
               arm_l=(-2, 0), leg_r=(-30, 12), leg_l=(-162, -12), halo=320, glow=0.15)
    anims[5900] = [Frame(stand(0.0), 2), Frame(ko1, 3), Frame(ko2, 4), Frame(ko3, -1)]

    # 120 — победа
    win1 = grounded((0, STAND_Y), lean=5, arm_r=(-88, -42), arm_l=(-92, 42), halo=0, glow=1.4)
    win2 = grounded((0, STAND_Y + 2), lean=-3, arm_r=(-38, -104), arm_l=(-142, 104),
                    halo=180, glow=1.8)
    win3 = Pose(root=(0, STAND_Y + 4), lean=-5, arm_r=(-22, -112), arm_l=(-158, 112),
                leg_r=(-92, -4), leg_l=(-88, -4), halo=360, glow=2.0)
    anims[120] = [Frame(win1, 6), Frame(win2, 6), Frame(win3, 6), Frame(win2.mix(win1, 0.3), 6)]

    # 190 — появление (сборка из осколков)
    anims[190] = [
        Frame(Pose(root=(0, STAND_Y), shards=0.35, glow=2.6, leg_r=(-88, 2), leg_l=(-92, 4)), 4),
        Frame(Pose(root=(0, STAND_Y), shards=0.7, glow=2.2, leg_r=(-88, 2), leg_l=(-92, 4)), 4),
        Frame(Pose(root=(0, STAND_Y), shards=1.0, glow=1.8, leg_r=(-88, 2), leg_l=(-92, 4)), 4),
        Frame(stand(0.0), 4),
    ]

    return anims


__all__ = ["Frame", "build_animations", "AXIS", "PELVIS_Y", "render", "to_px"]
