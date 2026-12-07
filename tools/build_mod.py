"""Сборка INI-файлов мода «Чёрный Скелет» из раскладки частей.

Все форматы взяты из настоящего CCCP (Data/*.rte): DataModule, AddActor,
AddDevice, AddAmmo, AddEffect, AddSoundContainer, AddLoadout.
Числа суставов берутся из tools/parts_layout.json — их считает art_parts.py,
поэтому спрайты и физика не могут разъехаться.

Запуск: python3 tools/build_mod.py
"""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MOD = ROOT / "mods" / "VantaSkeleton"
RTE = MOD / "VantaSkeleton.rte"
LAYOUT = json.loads((ROOT / "tools" / "parts_layout.json").read_text(encoding="utf-8"))
CONFIG = json.loads((ROOT / "tools" / "mod_config.json").read_text(encoding="utf-8"))

MODULE = "VantaSkeleton.rte"


def v(x, y, ind):
    t = "\t" * ind
    return f"{t}Vector\n{t}\tX = {x}\n{t}\tY = {y}\n"


def cf(path, ind):
    t = "\t" * ind
    return f"{t}ContentFile\n{t}\tFilePath = {path}\n"


def num(x):
    if isinstance(x, float) and x.is_integer():
        return str(int(x))
    return f"{x:g}" if isinstance(x, float) else str(x)


# --------------------------------------------------------------------------
def index_ini() -> str:
    ver = CONFIG["supported_game_version"]
    return f"""///////////////////////////////////////////////////////////////////////
// Vanta Skeleton — модуль для Cortex Command Community Project
// Сгенерировано tools/build_mod.py


DataModule
\tModuleName = Vanta Skeleton
\tAuthor = {CONFIG['author']}
\tVersion = {CONFIG['version']}
\tSupportedGameVersion = {ver}
\tIgnoreMissingItems = 0
\tDescription = Чёрный Скелет с косой: тяжёлый юнит-жнец с рогатым черепом, светящейся глазницей и голосом из преисподней.
\tIconFile = ContentFile
\t\tFilePath = {MODULE}/ModuleIcon.png
\tIncludeFile = {MODULE}/Sounds.ini
\tIncludeFile = {MODULE}/Effects.ini
\tIncludeFile = {MODULE}/Devices.ini
\tIncludeFile = {MODULE}/Actors.ini
\tIncludeFile = {MODULE}/Loadouts.ini
"""


def sounds_ini() -> str:
    def sc(name, files, atten=260, loop=None):
        body = [f"AddSoundContainer = SoundContainer", f"\tPresetName = {name}",
                f"\tAttenuationStartDistance = {atten}"]
        for f in files:
            body.append("\tAddSound = ContentFile")
            body.append(f"\t\tFilePath = {MODULE}/Sounds/{f}")
        if loop is not None:
            body.append(f"\tLoopSetting = {loop}")
        return "\n".join(body) + "\n"

    parts = [
        ("Reaper Swing", ["scythe_swing_1.wav", "scythe_swing_2.wav", "scythe_swing_3.wav"], 300, None),
        ("Reaper Hit Flesh", ["scythe_hit_flesh.wav"], 260, None),
        ("Reaper Hit Bone", ["scythe_hit_bone.wav"], 260, None),
        ("Reaper Hit Metal", ["scythe_hit_metal.wav"], 260, None),
        ("Reaper Footstep", ["scythe_footstep.wav"], 220, None),
        ("Reaper Soul Hum", ["soul_wisp.wav"], 240, None),
        ("Reaper Death Bell", ["death_bell.wav"], 320, None),
        ("Reaper Voice Smert", ["voice_smert.wav"], 420, None),
        ("Reaper Voice Dusha", ["voice_dusha.wav"], 420, None),
        ("Reaper Voice Idu", ["voice_idu.wav"], 420, None),
    ]
    out = ["///////////////////////////////////////////////////////////////////////",
           "// Звуки: синтезированы кодом (tools/audio_skeleton.py)", ""]
    for name, files, atten, loop in parts:
        out.append(sc(name, files, atten, loop))
    return "\n".join(out)


def effects_ini() -> str:
    return f"""///////////////////////////////////////////////////////////////////////
// Эффекты: осколки клинка, искры, души, раны из костей


// Осколок лезвия — им и режет коса
AddEffect = MOPixel
\tPresetName = Reaper Blade Shard
\tMass = 0.6
\tLifeTime = 0.08
\tSharpness = 34
\tHitsMOs = 1
\tGetsHitByMOs = 0
\tCollideWithTerrain = 0
\tColor = Color
\t\tR = 180
\t\tG = 255
\t\tB = 212
\tAtom = Atom
\t\tMaterial = Material
\t\t\tCopyOf = Bone
\t\tTrailColor = Color
\t\t\tR = 116
\t\t\tG = 240
\t\t\tB = 172
\t\tTrailLength = 7


AddEffect = MOPixel
\tPresetName = Reaper Blade Shard Hot
\tCopyOf = Reaper Blade Shard
\tMass = 0.9
\tSharpness = 48
\tDamageOnCollision = 1
\tColor = Color
\t\tR = 236
\t\tG = 255
\t\tB = 244


// Зелёная искра при ударе о металл
AddEffect = MOPixel
\tPresetName = Reaper Spark
\tMass = 0.4
\tLifeTime = 0.5
\tSharpness = 2
\tHitsMOs = 0
\tGetsHitByMOs = 0
\tColor = Color
\t\tR = 150
\t\tG = 255
\t\tB = 190
\tAtom = Atom
\t\tMaterial = Material
\t\t\tCopyOf = Bone
\t\tTrailColor = Color
\t\t\tR = 60
\t\t\tG = 160
\t\t\tB = 110
\t\tTrailLength = 4


// Душа: медленно поднимается и светится
AddEffect = MOSParticle
\tPresetName = Reaper Soul Wisp
\tMass = 0.05
\tLifeTime = 140
\tHitsMOs = 0
\tGetsHitByMOs = 0
\tSpriteFile = ContentFile
\t\tFilePath = {MODULE}/Effects/SoulWisp.png
\tFrameCount = 4
\tSpriteAnimMode = 0
\tSpriteAnimDuration = 120
\tSpriteOffset = Vector
\t\tX = -4
\t\tY = -4
\tAtomGroup = AtomGroup
\t\tCopyOf = Null AtomGroup
// Рана из костей (вход)
AddEffect = AEmitter
\tPresetName = Reaper Wound Entry
\tMass = 0.0001
\tHitsMOs = 0
\tGetsHitByMOs = 0
\tSpriteFile = ContentFile
\t\tFilePath = {MODULE}/Effects/Wound.png
\tFrameCount = 1
\tSpriteOffset = Vector
\t\tX = -4
\t\tY = -4
\tAtomGroup = AtomGroup
\t\tCopyOf = Null AtomGroup
\tJointStrength = 10000000
\tJointStiffness = 1
\tDrawAfterParent = 1
\tAddEmission = Emission
\t\tEmittedParticle = MOPixel
\t\t\tCopyOf = Reaper Spark
\t\tSpread = 0.5
\t\tMaxVelocity = 6
\t\tMinVelocity = 1
\t\tBurstSound = SoundContainer
\t\t\tCopyOf = Reaper Hit Bone
\tEmissionEnabled = 1
\tEmissionCountLimit = 12
\tEmissionsIgnoreThis = 1
\tParticlesPerMinute = 0
\tBurstSize = 4
\tBurstScale = 5
\tBurstDamage = 2
\tBurstTriggered = 1
\tEmissionDamage = 0.1


AddEffect = AEmitter
\tPresetName = Reaper Wound Exit
\tCopyOf = Reaper Wound Entry
\tBurstSize = 6
\tBurstScale = 6
\tEmissionDamage = 0.03
"""


def devices_ini() -> str:
    return f"""///////////////////////////////////////////////////////////////////////
// Коса Жнеца — контактное оружие, режет короткими осколками клинка


AddAmmo = Round
\tPresetName = Round Reaper Shard
\tParticleCount = 2
\tParticle = MOPixel
\t\tCopyOf = Reaper Blade Shard
\t\tSpread = 0.05
\tParticle = MOPixel
\t\tCopyOf = Reaper Blade Shard Hot
\t\tSpread = 0.03
\tFireVelocity = 62
\tShell = MOSParticle
\t\tCopyOf = Reaper Soul Wisp
\t\tSpread = 0.4
\tShellVelocity = 6
\tSeparation = 6
\tShellScale = 2


AddAmmo = Magazine
\tPresetName = Magazine Reaper Scythe
\tMass = 0.0
\tHitsMOs = 0
\tGetsHitByMOs = 0
\tSpriteFile = ContentFile
\t\tFilePath = Base.rte/Null.png
\tFrameCount = 1
\tAtomGroup = AtomGroup
\t\tCopyOf = Null AtomGroup
\tJointStrength = 200
\tJointStiffness = 1
\tDrawAfterParent = 0
\tRoundCount = 24
\tCapacity = 24
\tRTTRatio = 30
\tRegularRound = Round
\t\tCopyOf = Round Reaper Shard
\tDiscardable = 0


AddDevice = HDFirearm
\tPresetName = Scythe of the Reaper
\tDescription = Двуручная коса Чёрного Скелета. Каждый взмах выпускает веер костяных осколков вдоль лезвия и вырывает конечности.
\tAddToGroup = Weapons
\tAddToGroup = Weapons - Melee
\tMass = 16
\tHitsMOs = 0
\tGetsHitByMOs = 1
\tCollidesWithTerrainWhileAttached = 0
\tGoldValue = 75
\tScriptPath = {MODULE}/Devices/Weapons/Scythe/Scythe.lua
\tSpriteFile = ContentFile
\t\tFilePath = {MODULE}/Devices/Weapons/Scythe/Scythe.png
\tIconFile = ContentFile
\t\tFilePath = {MODULE}/Devices/Weapons/Scythe/ScytheIcon.png
\tFrameCount = 1
\tSpriteOffset = Vector
\t\tX = 0
\t\tY = 0
\tEntryWound = AEmitter
\t\tCopyOf = Reaper Wound Entry
\tExitWound = AEmitter
\t\tCopyOf = Reaper Wound Exit
\tAtomGroup = AtomGroup
\t\tAutoGenerate = 1
\t\tMaterial = Material
\t\t\tCopyOf = Military Stuff
\t\tResolution = 4
\t\tDepth = 0
\tDeepGroup = AtomGroup
\t\tAutoGenerate = 1
\t\tMaterial = Material
\t\t\tCopyOf = Military Stuff
\t\tResolution = 6
\t\tDepth = 10
\tDeepCheck = 0
\tJointStrength = 900
\tJointStiffness = 0.3
\tJointOffset = Vector
\t\tX = 0
\t\tY = 0
\tDrawAfterParent = 0
\tStanceOffset = Vector
\t\tX = 6
\t\tY = 2
\tSharpStanceOffset = Vector
\t\tX = 10
\t\tY = 0
\tSupportOffset = Vector
\t\tX = 0
\t\tY = 2
\tSharpLength = 46
\tMagazine = Magazine
\t\tCopyOf = Magazine Reaper Scythe
\tEmptySound = SoundContainer
\t\tAddSound = ContentFile
\t\t\tFilePath = Base.rte/Sounds/Devices/EmptyClick1.flac
\tReloadStartSound = SoundContainer
\t\tCopyOf = Reaper Swing
\tReloadEndSound = SoundContainer
\t\tCopyOf = Reaper Swing
\tFireSound = SoundContainer
\t\tCopyOf = Reaper Swing
\tLoudness = 0.7
\tRecoilTransmission = 0.0
\tRateOfFire = 340
\tReloadTime = 1400
\tFullAuto = 1
\tFireIgnoresThis = 1
\tShakeRange = 8
\tSharpShakeRange = 8
\tNoSupportFactor = 1
\tParticleSpreadRange = 6
\tShellSpreadRange = 360
\tShellAngVelRange = 12
\tMuzzleOffset = Vector
\t\tX = 44
\t\tY = -34
\tEjectionOffset = Vector
\t\tX = -4
\t\tY = 0
\tAddGib = Gib
\t\tGibParticle = MOPixel
\t\t\tCopyOf = Reaper Spark
\t\tCount = 5
\t\tSpread = 2.2
\t\tMaxVelocity = 14
\t\tMinVelocity = 4
\tAddGib = Gib
\t\tGibParticle = MOSParticle
\t\t\tCopyOf = Reaper Soul Wisp
\t\tCount = 1
\t\tSpread = 1.2
\t\tMaxVelocity = 6
\t\tMinVelocity = 1
\tGibWoundLimit = 9


////////////////////////////////////////////////////////////////
// Череп-фонарь — второй слот: медленный снаряд душ


AddAmmo = Round
\tPresetName = Round Soul Bolt
\tParticleCount = 3
\tParticle = MOPixel
\t\tCopyOf = Reaper Blade Shard
\t\tLifeTime = 1.6
\t\tMass = 2.0
\t\tSharpness = 26
\t\tTrailLength = 16
\t\tSpread = 0.12
\tFireVelocity = 26
\tShell = MOSParticle
\t\tCopyOf = Reaper Soul Wisp
\t\tSpread = 0.3
\tShellVelocity = 4
\tSeparation = 8
\tShellScale = 3


AddAmmo = Magazine
\tPresetName = Magazine Skull Lantern
\tMass = 0.0
\tHitsMOs = 0
\tGetsHitByMOs = 0
\tSpriteFile = ContentFile
\t\tFilePath = Base.rte/Null.png
\tFrameCount = 1
\tAtomGroup = AtomGroup
\t\tCopyOf = Null AtomGroup
\tJointStrength = 200
\tJointStiffness = 1
\tDrawAfterParent = 0
\tRoundCount = 4
\tCapacity = 4
\tRTTRatio = 30
\tRegularRound = Round
\t\tCopyOf = Round Soul Bolt
\tDiscardable = 0


AddDevice = HDFirearm
\tPresetName = Skull Lantern
\tDescription = Череп-фонарь: выпускает медленный сгусток душ, который пробивает броню и оставляет за собой светящийся след.
\tAddToGroup = Weapons
\tAddToGroup = Weapons - Heavy
\tMass = 12
\tHitsMOs = 0
\tGetsHitByMOs = 1
\tCollidesWithTerrainWhileAttached = 0
\tGoldValue = 60
\tSpriteFile = ContentFile
\t\tFilePath = {MODULE}/Devices/Weapons/Scythe/Lantern.png
\tIconFile = ContentFile
\t\tFilePath = {MODULE}/Devices/Weapons/Scythe/LanternIcon.png
\tFrameCount = 1
\tSpriteOffset = Vector
\t\tX = 0
\t\tY = 0
\tAtomGroup = AtomGroup
\t\tAutoGenerate = 1
\t\tMaterial = Material
\t\t\tCopyOf = Military Stuff
\t\tResolution = 4
\t\tDepth = 0
\tJointStrength = 700
\tJointStiffness = 0.3
\tJointOffset = Vector
\t\tX = 0
\t\tY = 0
\tDrawAfterParent = 0
\tStanceOffset = Vector
\t\tX = 6
\t\tY = 0
\tSharpStanceOffset = Vector
\t\tX = 8
\t\tY = 0
\tSupportOffset = Vector
\t\tX = 0
\t\tY = 0
\tSharpLength = 0
\tMagazine = Magazine
\t\tCopyOf = Magazine Skull Lantern
\tEmptySound = SoundContainer
\t\tAddSound = ContentFile
\t\t\tFilePath = Base.rte/Sounds/Devices/EmptyClick1.flac
\tFireSound = SoundContainer
\t\tCopyOf = Reaper Soul Hum
\tLoudness = 0.6
\tRecoilTransmission = 0.1
\tRateOfFire = 900
\tReloadTime = 2200
\tFullAuto = 0
\tFireIgnoresThis = 1
\tShakeRange = 3
\tSharpShakeRange = 3
\tNoSupportFactor = 1
\tMuzzleOffset = Vector
\t\tX = 10
\t\tY = 0
\tEjectionOffset = Vector
\t\tX = -2
\t\tY = 0
\tAddGib = Gib
\t\tGibParticle = MOPixel
\t\t\tCopyOf = Reaper Spark
\t\tCount = 4
\t\tSpread = 2.0
\t\tMaxVelocity = 10
\t\tMinVelocity = 3
\tGibWoundLimit = 5
"""


def actors_ini() -> str:
    L = LAYOUT
    head_po = L["head"]["parent_offset"]
    head_jo = L["head"]["joint_offset"]
    arm = L["arm"]
    leg = L["leg"]
    foot = L["foot"]
    hand = L["hand"]

    return f"""///////////////////////////////////////////////////////////////////////
// Чёрный Скелет — части и корпус
// Смещения посчитаны из спрайтов (tools/parts_layout.json)


// ------------------------------------------------ голова
AddEffect = Attachable
\tPresetName = Black Skeleton Head
\tMass = 34
\tHitsMOs = 1
\tGetsHitByMOs = 1
\tSpriteFile = ContentFile
\t\tFilePath = {MODULE}/Actors/Reaper/Head.png
\tFrameCount = 1
\tSpriteOffset = Vector
\t\tX = 0
\t\tY = 0
\tEntryWound = AEmitter
\t\tCopyOf = Reaper Wound Entry
\tExitWound = AEmitter
\t\tCopyOf = Reaper Wound Exit
\tAtomGroup = AtomGroup
\t\tAutoGenerate = 1
\t\tMaterial = Material
\t\t\tCopyOf = Bone
\t\tResolution = 7
\t\tDepth = 0
\tDeepGroup = AtomGroup
\t\tAutoGenerate = 1
\t\tMaterial = Material
\t\t\tCopyOf = Bone
\t\tResolution = 10
\t\tDepth = 2
\tDeepCheck = 0
\tJointStrength = 420
\tJointStiffness = 0.4
\tBreakWound = AEmitter
\t\tCopyOf = Reaper Wound Exit
\tParentBreakWound = AEmitter
\t\tCopyOf = Reaper Wound Entry
\tJointOffset = Vector
\t\tX = {num(head_jo[0])}
\t\tY = {num(head_jo[1])}
\tDrawAfterParent = 1
\tAddGib = Gib
\t\tGibParticle = MOSParticle
\t\t\tCopyOf = Reaper Soul Wisp
\t\tCount = 2
\t\tSpread = 1.0
\t\tMaxVelocity = 8
\t\tMinVelocity = 2
\tGibImpulseLimit = 900
\tGibWoundLimit = 5
\tGibSound = SoundContainer
\t\tCopyOf = Reaper Hit Bone


// ------------------------------------------------ руки
AddActor = Arm
\tPresetName = Black Skeleton Arm FG
\tMass = 26
\tHitsMOs = 0
\tGetsHitByMOs = 1
\tSpriteFile = ContentFile
\t\tFilePath = {MODULE}/Actors/Reaper/ArmFG.png
\tFrameCount = 1
\tSpriteOffset = Vector
\t\tX = 0
\t\tY = 0
\tEntryWound = AEmitter
\t\tCopyOf = Reaper Wound Entry
\tExitWound = AEmitter
\t\tCopyOf = Reaper Wound Exit
\tAtomGroup = AtomGroup
\t\tAutoGenerate = 1
\t\tMaterial = Material
\t\t\tCopyOf = Bone
\t\tResolution = 6
\t\tDepth = 0
\tJointStrength = 700
\tJointStiffness = 0.6
\tBreakWound = AEmitter
\t\tCopyOf = Reaper Wound Exit
\tParentBreakWound = AEmitter
\t\tCopyOf = Reaper Wound Entry
\tJointOffset = Vector
\t\tX = {num(arm['joint_offset'][0])}
\t\tY = {num(arm['joint_offset'][1])}
\tDrawAfterParent = 1
\tHand = ContentFile
\t\tFilePath = {MODULE}/Actors/Reaper/HandFG.png
\tGripStrength = 260
\tThrowStrength = 40
\tMaxLength = {num(arm['max_length'])}
\tIdleOffset = Vector
\t\tX = 4
\t\tY = 12
\tMoveSpeed = 0.4
\tAddGib = Gib
\t\tGibParticle = MOSParticle
\t\t\tCopyOf = Reaper Soul Wisp
\t\tCount = 1
\t\tSpread = 1.2
\t\tMaxVelocity = 6
\t\tMinVelocity = 1
\tGibImpulseLimit = 500
\tGibWoundLimit = 3
\tGibSound = SoundContainer
\t\tCopyOf = Reaper Hit Bone


AddActor = Arm
\tCopyOf = Black Skeleton Arm FG
\tPresetName = Black Skeleton Arm BG
\tSpriteFile = ContentFile
\t\tFilePath = {MODULE}/Actors/Reaper/ArmBG.png
\tHand = ContentFile
\t\tFilePath = {MODULE}/Actors/Reaper/HandBG.png


// ------------------------------------------------ ноги
AddActor = Leg
\tPresetName = Black Skeleton Leg FG
\tMass = 40
\tHitsMOs = 0
\tGetsHitByMOs = 1
\tSpriteFile = ContentFile
\t\tFilePath = {MODULE}/Actors/Reaper/LegFG.png
\tFrameCount = 1
\tSpriteOffset = Vector
\t\tX = 0
\t\tY = 0
\tEntryWound = AEmitter
\t\tCopyOf = Reaper Wound Entry
\tExitWound = AEmitter
\t\tCopyOf = Reaper Wound Exit
\tAtomGroup = AtomGroup
\t\tAutoGenerate = 1
\t\tMaterial = Material
\t\t\tCopyOf = Bone
\t\tResolution = 6
\t\tDepth = 0
\tJointStrength = 900
\tJointStiffness = 0.6
\tBreakWound = AEmitter
\t\tCopyOf = Reaper Wound Exit
\tParentBreakWound = AEmitter
\t\tCopyOf = Reaper Wound Entry
\tJointOffset = Vector
\t\tX = {num(leg['joint_offset'][0])}
\t\tY = {num(leg['joint_offset'][1])}
\tDrawAfterParent = 1
\tFoot = Attachable
\t\tCopyOf = Black Skeleton Foot FG
\t\tParentOffset = Vector
\t\t\tX = {num(leg['ankle_from_center'][0])}
\t\t\tY = {num(leg['ankle_from_center'][1])}
\tExtendedOffset = Vector
\t\tX = 20
\t\tY = 0
\tContractedOffset = Vector
\t\tX = 10
\t\tY = 0
\tIdleOffset = Vector
\t\tX = 0
\t\tY = 6
\tMoveSpeed = 0.5
\tAddGib = Gib
\t\tGibParticle = MOSParticle
\t\t\tCopyOf = Reaper Soul Wisp
\t\tCount = 1
\t\tSpread = 1.2
\t\tMaxVelocity = 6
\t\tMinVelocity = 1
\tGibImpulseLimit = 600
\tGibWoundLimit = 4
\tGibSound = SoundContainer
\t\tCopyOf = Reaper Hit Bone


AddActor = Leg
\tCopyOf = Black Skeleton Leg FG
\tPresetName = Black Skeleton Leg BG
\tSpriteFile = ContentFile
\t\tFilePath = {MODULE}/Actors/Reaper/LegBG.png
\tFoot = Attachable
\t\tCopyOf = Black Skeleton Foot BG
\t\tParentOffset = Vector
\t\t\tX = {num(leg['ankle_from_center'][0])}
\t\t\tY = {num(leg['ankle_from_center'][1])}
\tDrawAfterParent = 0


// ------------------------------------------------ ступни
AddActor = Attachable
\tPresetName = Black Skeleton Foot FG
\tMass = 16
\tHitsMOs = 0
\tGetsHitByMOs = 0
\tSpriteFile = ContentFile
\t\tFilePath = {MODULE}/Actors/Reaper/FootFG.png
\tFrameCount = 1
\tSpriteOffset = Vector
\t\tX = {num(foot['sprite_offset'][0])}
\t\tY = {num(foot['sprite_offset'][1])}
\tAtomGroup = AtomGroup
\t\tAutoGenerate = 1
\t\tMaterial = Material
\t\t\tCopyOf = Military Stuff
\t\tResolution = 5
\t\tDepth = 0
\tJointStrength = 800
\tJointStiffness = 1
\tDeepGroup = AtomGroup
\t\tAutoGenerate = 1
\t\tMaterial = Material
\t\t\tCopyOf = Military Stuff
\t\tResolution = 7
\t\tDepth = 2
\tDeepCheck = 0
\tDrawAfterParent = 1


AddActor = Attachable
\tCopyOf = Black Skeleton Foot FG
\tPresetName = Black Skeleton Foot BG
\tSpriteFile = ContentFile
\t\tFilePath = {MODULE}/Actors/Reaper/FootBG.png
\tDrawAfterParent = 0


// ------------------------------------------------ корпус
AddActor = AHuman
\tPresetName = Black Skeleton
\tDescription = Чёрный Скелет — трёхметровый жнец из костей и чёрного железа. Медленный, но сносит всё, до чего дотянется косой.
\tAddToGroup = Actors
\tAddToGroup = Actors - Heavy
\tMass = 220
\tGoldValue = 320
\tHitsMOs = 1
\tGetsHitByMOs = 1
\tScriptPath = Base.rte/AI/HumanAI.lua
\tSpriteFile = ContentFile
\t\tFilePath = {MODULE}/Actors/Reaper/Torso.png
\tFrameCount = 1
\tSpriteOffset = Vector
\t\tX = 0
\t\tY = 0
\tEntryWound = AEmitter
\t\tCopyOf = Reaper Wound Entry
\tExitWound = AEmitter
\t\tCopyOf = Reaper Wound Exit
\tAtomGroup = AtomGroup
\t\tAutoGenerate = 1
\t\tMaterial = Material
\t\t\tCopyOf = Bone
\t\tResolution = 8
\t\tDepth = 0
\tDeepGroup = AtomGroup
\t\tAutoGenerate = 1
\t\tMaterial = Material
\t\t\tCopyOf = Bone
\t\tResolution = 12
\t\tDepth = 3
\tDeepCheck = 0
\tBodyHitSound = SoundContainer
\t\tCopyOf = Reaper Hit Bone
\tPainSound = SoundContainer
\t\tCopyOf = Reaper Voice Smert
\tDeathSound = SoundContainer
\t\tCopyOf = Reaper Death Bell
\tDeviceSwitchSound = SoundContainer
\t\tCopyOf = Reaper Hit Metal
\tHealth = 900
\tImpulseDamageThreshold = 6000
\tAimDistance = 90
\tPerceptiveness = 1
\tCharHeight = 180
\tHolsterOffset = Vector
\t\tX = -10
\t\tY = -14
\tReloadOffset = Vector
\t\tX = 2
\t\tY = 6
\tJetpack = AEJetpack
\t\tCopyOf = Jetpack
\t\tParentOffset = Vector
\t\t\tX = -8
\t\t\tY = -6
\t\tParticlesPerMinute = 2400
\t\tJumpTime = 0.8
\t\tJumpReplenishRate = 0.8
\t\tJumpAngleRange = 0.16
\tHead = Attachable
\t\tCopyOf = Black Skeleton Head
\t\tParentOffset = Vector
\t\t\tX = {num(head_po[0])}
\t\t\tY = {num(head_po[1])}
\tFGArm = Arm
\t\tCopyOf = Black Skeleton Arm FG
\t\tParentOffset = Vector
\t\t\tX = {num(arm['parent_offset_fg'][0])}
\t\t\tY = {num(arm['parent_offset_fg'][1])}
\tBGArm = Arm
\t\tCopyOf = Black Skeleton Arm BG
\t\tParentOffset = Vector
\t\t\tX = {num(arm['parent_offset_bg'][0])}
\t\t\tY = {num(arm['parent_offset_bg'][1])}
\tFGLeg = Leg
\t\tCopyOf = Black Skeleton Leg FG
\t\tParentOffset = Vector
\t\t\tX = {num(leg['parent_offset_fg'][0])}
\t\t\tY = {num(leg['parent_offset_fg'][1])}
\tBGLeg = Leg
\t\tCopyOf = Black Skeleton Leg BG
\t\tParentOffset = Vector
\t\t\tX = {num(leg['parent_offset_bg'][0])}
\t\t\tY = {num(leg['parent_offset_bg'][1])}
\tHandGroup = AtomGroup
\t\tCopyOf = Human Hand
\tFGFootGroup = AtomGroup
\t\tCopyOf = Human Foot
\tBGFootGroup = AtomGroup
\t\tCopyOf = Human Foot
\tStrideSound = SoundContainer
\t\tCopyOf = Reaper Footstep
\tStandLimbPath = LimbPath
\t\tPresetName = Reaper Stand Path
\t\tStartOffset = Vector
\t\t\tX = 0
\t\t\tY = 34
\t\tStartSegCount = 0
\t\tTravelSpeed = 0.5
\t\tPushForce = 4200
\tStandLimbPathBG = LimbPath
\t\tCopyOf = Reaper Stand Path
\t\tPresetName = Reaper Stand Path BG
\t\tStartOffset = Vector
\t\t\tX = 6
\t\t\tY = 34
\tWalkLimbPath = LimbPath
\t\tCopyOf = Human Walk Path
\t\tPresetName = Reaper Walk Path
\t\tStartOffset = Vector
\t\t\tX = 16
\t\t\tY = -6
\t\tTravelSpeed = 2.2
\t\tPushForce = 9000
\tWalkRotAngleTarget = -0.05
\tRunLimbPath = LimbPath
\t\tCopyOf = Human Run Path
\t\tPresetName = Reaper Run Path
\t\tStartOffset = Vector
\t\t\tX = 18
\t\t\tY = -6
\t\tTravelSpeed = 3.2
\t\tPushForce = 11000
\tRunRotAngleTarget = -0.07
\tCrouchLimbPath = LimbPath
\t\tCopyOf = Human Crouch Path
\t\tPresetName = Reaper Crouch Path
\tCrouchLimbPathBG = LimbPath
\t\tCopyOf = Human Crouch Path BG
\t\tPresetName = Reaper Crouch Path BG
\tCrouchRotAngleTarget = -0.6
\tCrawlLimbPath = LimbPath
\t\tCopyOf = Human Crawl Path
\t\tPresetName = Reaper Crawl Path
\tArmCrawlLimbPath = LimbPath
\t\tCopyOf = Human Arm Crawl Path
\t\tPresetName = Reaper Arm Crawl Path
\tClimbLimbPath = LimbPath
\t\tCopyOf = Human Climb Path
\t\tPresetName = Reaper Climb Path
\tJumpLimbPath = LimbPath
\t\tCopyOf = Human Jump Path
\t\tPresetName = Reaper Jump Path
\tDislodgeLimbPath = LimbPath
\t\tCopyOf = Human Dislodge Path
\t\tPresetName = Reaper Dislodge Path
\tAddGib = Gib
\t\tGibParticle = MOSParticle
\t\t\tCopyOf = Reaper Soul Wisp
\t\tCount = 3
\t\tSpread = 1.6
\t\tMaxVelocity = 8
\t\tMinVelocity = 2
\tAddGib = Gib
\t\tGibParticle = MOPixel
\t\t\tCopyOf = Reaper Spark
\t\tCount = 8
\t\tSpread = 2.4
\t\tMaxVelocity = 12
\t\tMinVelocity = 3
\tGibImpulseLimit = 6000
\tGibWoundLimit = 12
\tGibSound = SoundContainer
\t\tCopyOf = Reaper Hit Bone
"""


def loadouts_ini() -> str:
    return f"""///////////////////////////////////////////////////////////////////////
// Готовый отряд: скелет с косой и фонарём


AddLoadout = Loadout
\tPresetName = Reaper Squad
\tDeliveryCraft = ACRocket
\t\tPresetName = Base.rte/Rocket MK1
\tAddCargoItem = AHuman
\t\tPresetName = {MODULE}/Black Skeleton
\tAddCargoItem = HDFirearm
\t\tPresetName = {MODULE}/Scythe of the Reaper
\tAddCargoItem = HDFirearm
\t\tPresetName = {MODULE}/Skull Lantern
"""


def main() -> int:
    files = {
        "Index.ini": index_ini(),
        "Sounds.ini": sounds_ini(),
        "Effects.ini": effects_ini(),
        "Devices.ini": devices_ini(),
        "Actors.ini": actors_ini(),
        "Loadouts.ini": loadouts_ini(),
    }
    for name, text in files.items():
        (RTE / name).write_text(text.replace("\n", "\r\n"), encoding="utf-8")
        lines = text.count("\n")
        print(f"  {name:14s} {lines:4d} строк")

    # Lua лежит в tools/lua и копируется как есть (правится руками, не генерится)
    lua_src = ROOT / "tools" / "lua"
    for lua in sorted(lua_src.glob("*.lua")):
        dst = RTE / "Devices" / "Weapons" / "Scythe" / lua.name
        dst.parent.mkdir(parents=True, exist_ok=True)
        dst.write_bytes(lua.read_bytes().replace(b"\r\n", b"\n").replace(b"\n", b"\r\n"))
        print(f"  {lua.name:14s} (Lua, скопирован)")
    print(f"INI собраны → {RTE}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
