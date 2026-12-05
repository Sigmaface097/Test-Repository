#!/usr/bin/env python3
"""ucn_mod.py — добавляет нового аниматроника в проект UltraCN: Open Source
(GDevelop) без ручного кликанья в редакторе.

Что делает команда `add`:
  1. берёт существующего персонажа как «донора» (объекты, анимации, события);
  2. дублирует его объекты в сценах Night и Roster Screen;
  3. дублирует все события, где он упоминается (ростер, ночная логика);
  4. копирует его спрайты в Data/Images/Mods/<Имя>/ и регистрирует ресурсы;
  5. добавляет запись в глобальную переменную Animatronics;
  6. проверяет ссылки и пишет изменённый game.json (оригинал — в game.json.bak).

Работает только со стандартной библиотекой Python. Запуск:
    python3 ucn_mod.py list  --project /путь/к/UltraCN-Open-Source
    python3 ucn_mod.py add   --project ... --from Freddy_Fazbear --name Vanta_Bear
    python3 ucn_mod.py check --project ...
"""

import argparse
import copy
import json
import os
import shutil
import sys

GAME_FILE = "game.json"
BACKUP_FILE = "game.json.bak"
VAR_NAME = "Animatronics"


# ---------------------------------------------------------------- утилиты

def load(project):
    path = os.path.join(project, GAME_FILE)
    if not os.path.isfile(path):
        sys.exit(f"не найден {path} — укажи папку, где лежит game.json")
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f), path


def containers(game):
    """Все места, где лежат объекты и события: сцены и внешние слои/события."""
    out = []
    for lay in game.get("layouts", []):
        out.append(("scene:" + lay["name"], lay, lay.get("objects", []), lay.setdefault("events", [])))
    for lay in game.get("externalLayouts", []):
        out.append(("layer:" + lay["name"], lay, lay.get("objects", []), lay.setdefault("events", [])))
    for ext in game.get("externalEvents", []):
        out.append(("events:" + ext["name"], ext, [], ext.setdefault("events", [])))
    return out


def event_strings(ev):
    """Все строковые параметры события (без рекурсии в children)."""
    out = []
    for part in ("conditions", "actions"):
        for inst in ev.get(part, []):
            for p in inst.get("parameters", []):
                if isinstance(p, str):
                    out.append(p)
    return out


def walk(events):
    """Обход дерева событий: (event, parent_list, index)."""
    for i, ev in enumerate(events):
        yield ev, events, i
        if ev.get("events"):
            yield from walk(ev["events"])


def subtree_mentions(ev, needles):
    for s in event_strings(ev):
        for n in needles:
            if n in s:
                return True
    for child in ev.get("events", []):
        if subtree_mentions(child, needles):
            return True
    return False


class Renamer:
    """Последовательная замена имён: длинные строки раньше коротких."""

    def __init__(self, pairs):
        self.pairs = sorted({(a, b) for a, b in pairs if a and a != b},
                            key=lambda p: len(p[0]), reverse=True)

    def __call__(self, s):
        for a, b in self.pairs:
            if a in s:
                s = s.replace(a, b)
        return s

    def json(self, obj):
        if isinstance(obj, str):
            return self(obj)
        if isinstance(obj, list):
            return [self.json(x) for x in obj]
        if isinstance(obj, dict):
            return {k: self.json(v) for k, v in obj.items()}
        return obj


# ---------------------------------------------------------------- разбор проекта

def animatronics_var(game):
    for v in game.get("variables", []):
        if v.get("name") == VAR_NAME:
            v.setdefault("children", [])
            return v
    v = {"name": VAR_NAME, "type": "structure", "children": []}
    game.setdefault("variables", []).append(v)
    return v


def character_names(game):
    return [c.get("name") for c in animatronics_var(game).get("children", [])]


def character_objects(game, char):
    """Объекты донора: имя персонажа, <имя>_AI и всё, что начинается с <имя>_."""
    names = set()
    for _, _, objects, _ in containers(game):
        for o in objects:
            n = o.get("name", "")
            if n == char or n.startswith(char + "_"):
                names.add(n)
    return names


def animations_of(objects):
    out = set()
    for o in objects:
        for a in o.get("animations", []):
            if a.get("name"):
                out.add(a["name"])
    return out


def sprite_images(objects):
    out = []
    for o in objects:
        for a in o.get("animations", []):
            for d in a.get("directions", []):
                for s in d.get("sprites", []):
                    if s.get("image"):
                        out.append(s["image"])
    return out


# ---------------------------------------------------------------- добавление

def add_character(project, src, dst, display=None, images=None, dry_run=False):
    game, path = load(project)
    display = display or dst.replace("_", " ")

    if dst in character_names(game):
        sys.exit(f"персонаж '{dst}' уже есть в переменной {VAR_NAME}")
    existing = character_objects(game, dst)
    if existing:
        sys.exit(f"имена уже заняты: {', '.join(sorted(existing)[:5])}")

    src_objects = character_objects(game, src)
    if not src_objects:
        sys.exit(f"не нашёл объекты донора '{src}'. Посмотри список: --help / команда list")
    src_objects_full = [o for _, _, objects, _ in containers(game) for o in objects
                        if o.get("name") in src_objects]
    src_anims = animations_of(src_objects_full)
    src_display = src.replace("_", " ")

    # карта переименований: объекты, анимации, отображаемое имя
    pairs = [(o, o.replace(src, dst, 1)) for o in src_objects]
    pairs += [(a, a.replace(src_display, display)) for a in src_anims]
    if display != src_display:
        pairs.append((src_display, display))
    ren = Renamer(pairs)

    created_resources = []
    created_files = []
    stats = {"objects": 0, "events": 0, "animations": 0}

    def relocate_images(obj, rename_animations=False):
        for a in obj.get("animations", []):
            old_name = a.get("name", "")
            if rename_animations:
                a["name"] = ren(old_name)
                if a["name"] != old_name:
                    stats["animations"] += 1
            for d in a.get("directions", []):
                for s in d.get("sprites", []):
                    img = s.get("image")
                    if not img:
                        continue
                    base = os.path.basename(img)
                    new_rel = os.path.join("Data", "Images", "Mods", dst, base).replace("\\", "/")
                    src_abs = os.path.join(project, img)
                    new_abs = os.path.join(project, new_rel)
                    os.makedirs(os.path.dirname(new_abs), exist_ok=True)
                    if images and os.path.isfile(os.path.join(images, base)):
                        if not dry_run:
                            shutil.copyfile(os.path.join(images, base), new_abs)
                        created_files.append(new_rel + " (из " + images + ")")
                    elif os.path.isfile(src_abs):
                        if not dry_run:
                            shutil.copyfile(src_abs, new_abs)
                        created_files.append(new_rel)
                    else:
                        print(f"  ! нет файла {img} — оставляю как есть")
                        continue
                    s["image"] = new_rel
                    created_resources.append({"name": new_rel, "file": new_rel, "kind": "image"})

    # 1. объекты
    for label, container, objects, _events in containers(game):
        for o in objects:
            if o.get("name") in src_objects:
                new_obj = copy.deepcopy(o)
                relocate_images(new_obj)
                new_obj["name"] = ren(o["name"])
                objects.append(new_obj)
                stats["objects"] += 1
                print(f"  + объект {new_obj['name']}  ({label})")

    # 2. события: дублируем каждый лист, где упомянут донор
    needles = sorted(src_objects | {VAR_NAME + "." + src}, key=len, reverse=True)

    def clone_list(events, where):
        i = 0
        while i < len(events):
            ev = events[i]
            if ev.get("type") == "BuiltinCommonInstructions::Group":
                clone_list(ev.setdefault("events", []), where)
            elif event_strings(ev) and any(n in s for n in needles for s in event_strings(ev)):
                duplicate = ren.json(copy.deepcopy(ev))
                events.insert(i + 1, duplicate)
                stats["events"] += 1
                i += 1
            i += 1

    for label, container, _objects, events in containers(game):
        clone_list(events, label)

    # 3. ресурсы
    res_root = game.setdefault("resources", {}).setdefault("resources", [])
    known = {r.get("file") for r in res_root}
    for r in created_resources:
        if r["file"] not in known:
            res_root.append(r)
            known.add(r["file"])

    # 4. переменная
    animatronics_var(game).setdefault("children", []).append(
        {"name": dst, "type": "structure", "children": []})

    print()
    print(f"объектов добавлено: {stats['objects']}")
    print(f"событий добавлено:  {stats['events']}")
    print(f"анимаций переименовано: {stats['animations']}")
    print(f"картинок скопировано: {len(created_files)} -> Data/Images/Mods/{dst}/")
    print(f"персонажей в {VAR_NAME}: {len(character_names(game))}")

    if dry_run:
        print("\n--dry-run: файл не записан")
        return 0

    if not os.path.isfile(os.path.join(project, BACKUP_FILE)):
        shutil.copyfile(path, os.path.join(project, BACKUP_FILE))
        print(f"резервная копия: {BACKUP_FILE}")

    with open(path, "w", encoding="utf-8") as f:
        json.dump(game, f, ensure_ascii=False)
    print(f"записан {path}")
    return check(project, quiet=True)


# ---------------------------------------------------------------- проверка

def check(project, quiet=False):
    game, _ = load(project)
    problems = []

    res_root = game.get("resources", {}).get("resources", [])
    missing = [r.get("file") for r in res_root if r.get("file") and not os.path.isfile(os.path.join(project, r["file"]))]

    names_by_label = {}
    for label, _c, objects, _e in containers(game):
        seen = set()
        for o in objects:
            n = o.get("name")
            if n in seen:
                problems.append(f"{label}: объект '{n}' объявлен дважды")
            seen.add(n)
        names_by_label[label] = seen

    # события внешних слоёв используют объекты сцены Night
    scene_objects = names_by_label.get("scene:Night", set())
    for label, _c, objects, events in containers(game):
        if label.startswith(("events:", "layer:")):
            allow = scene_objects
        else:
            allow = names_by_label.get(label, set())
        for ev, _parent, _i in walk(events):
            for s in event_strings(ev):
                for tok in s.replace("(", " ").replace(")", " ").split():
                    tok = tok.strip('"\'')
                    if "." in tok:
                        tok = tok.split(".")[0]
                    if tok in scene_objects and tok not in allow:
                        problems.append(f"{label}: событие ссылается на '{tok}', которого нет в этом контейнере")

    # переменная Animatronics vs объекты
    chars = character_names(game)
    dup = {c for c in chars if chars.count(c) > 1}
    for c in dup:
        problems.append(f"{VAR_NAME}: персонаж '{c}' записан дважды")

    instances = 0
    for lay in game.get("layouts", []):
        for layer in lay.get("layers", []):
            instances += len(layer.get("instances", []))

    if not quiet:
        print(f"расставлено объектов в сценах (instances): {instances}")
        if instances == 0:
            print("  ! в проекте нет ни одного расставленного объекта: это каркас,")
            print("    сцены пустые — сначала их надо собрать в редакторе GDevelop")
        print(f"ресурсов: {len(res_root)}, файлов нет: {len(missing)}")
        for m in missing:
            print(f"  - отсутствует файл: {m}")
        print(f"персонажей в {VAR_NAME}: {len(chars)}")

    if problems:
        print(f"\nПРОБЛЕМЫ ({len(problems)}):")
        for p in problems:
            print("  !", p)
        return 1
    print("\nструктура в порядке: дублей объектов нет, ссылки разрешаются")
    return 0


# ---------------------------------------------------------------- CLI

def main():
    ap = argparse.ArgumentParser(description="моды для UltraCN: Open Source без редактора")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p_list = sub.add_parser("list", help="показать персонажей и доноров")
    p_list.add_argument("--project", required=True)

    p_add = sub.add_parser("add", help="добавить персонажа клоном донора")
    p_add.add_argument("--project", required=True)
    p_add.add_argument("--from", dest="src", required=True, help="донор, напр. Freddy_Fazbear")
    p_add.add_argument("--name", dest="dst", required=True, help="новое имя объекта, латиницей, напр. Vanta_Bear")
    p_add.add_argument("--display", help="имя, которое увидят игроки")
    p_add.add_argument("--images", help="папка с твоими PNG (имена как у донора)")
    p_add.add_argument("--dry-run", action="store_true")

    p_chk = sub.add_parser("check", help="проверить структуру проекта")
    p_chk.add_argument("--project", required=True)

    a = ap.parse_args()

    if a.cmd == "list":
        game, _ = load(a.project)
        chars = character_names(game)
        print(f"персонажи в {VAR_NAME} ({len(chars)}):")
        for c in chars:
            objs = character_objects(game, c)
            print(f"  {c:<24} объектов: {len(objs):<3} {'(нет объектов, только логика)' if not objs else ''}")
        print("\nдоноры с полным набором объектов:")
        for c in chars:
            if len(character_objects(game, c)) >= 2:
                print("  ", c)
        return 0

    if a.cmd == "add":
        return add_character(a.project, a.src, a.dst, a.display, a.images, a.dry_run)

    if a.cmd == "check":
        return check(a.project)


if __name__ == "__main__":
    sys.exit(main())
