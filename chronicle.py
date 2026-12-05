#!/usr/bin/env python3
"""ВАНТА: ЛЕТОПИСИ — генератор комбинаторных хроник.

Только стандартная библиотека Python 3.8+. Никаких установок и сборок:
    python3 chronicle.py

Каждый мир: пять султанатов, у каждого 10-22 события с причинными связями
(реликвию сначала получают, потом теряют), любимые фракции, регионы и две
версии каждой записи — придворная («евангелие») и надгробная.
"""

from __future__ import annotations

import argparse
import html as html_mod
import json
import os
import random
import sys
from typing import Any, Dict, List, Optional, Set, Tuple

# --------------------------------------------------------------- фракции ---

FACTIONS: List[Dict[str, str]] = [
    {"nom": "крабы", "gen": "крабов"},
    {"nom": "грибники", "gen": "грибников"},
    {"nom": "птицеловы", "gen": "птицеловов"},
    {"nom": "моли", "gen": "молей"},
    {"nom": "виноградари", "gen": "виноградарей"},
    {"nom": "солевары", "gen": "солеваров"},
    {"nom": "стеклодувы", "gen": "стеклодувов"},
    {"nom": "черви", "gen": "червей"},
    {"nom": "зеркальщики", "gen": "зеркальщиков"},
    {"nom": "пепельники", "gen": "пепельников"},
    {"nom": "звонари", "gen": "звонарей"},
    {"nom": "иглоделы", "gen": "иглоделов"},
    {"nom": "коралловщики", "gen": "коралловщиков"},
    {"nom": "дымники", "gen": "дымников"},
    {"nom": "соляные вдовы", "gen": "соляных вдов"},
]

# ----------------------------------------------------------------- темы ----

THEMES: Dict[str, Dict[str, Any]] = {
    "лёд": {"nom": "лёд", "gen": "льда", "pre": "льде", "nom_form": "лёд",
            "cognomen": ["Ледоуст", "Морозный", "Инеистый"],
            "adj": ["Ледяной", "Морозный", "Стылый"]},
    "янтарь": {"nom": "янтарь", "gen": "янтаря", "pre": "янтаре", "nom_form": "янтарь",
               "cognomen": ["Янтарный", "Смолистый", "Тёплый"],
               "adj": ["Янтарный", "Смоляной", "Медовый"]},
    "зеркала": {"nom": "зеркала", "gen": "зеркал", "pre": "зеркалах", "nom_form": "зеркала",
                "cognomen": ["Зеркальный", "Двоякий", "Отражённый"],
                "adj": ["Зеркальный", "Гладкий", "Двойной"]},
    "тлен": {"nom": "тлен", "gen": "тлена", "pre": "тлене", "nom_form": "тлен",
             "cognomen": ["Тленный", "Тихий", "Осыпной"],
             "adj": ["Тленный", "Пыльный", "Сухой"]},
    "звёзды": {"nom": "звёзды", "gen": "звёзд", "pre": "звёздах", "nom_form": "звёзды",
               "cognomen": ["Звёздный", "Ночной", "Дальний"],
               "adj": ["Звёздный", "Ночной", "Компасный"]},
    "вино": {"nom": "вино", "gen": "вина", "pre": "вине", "nom_form": "вино",
             "cognomen": ["Хмельной", "Винный", "Щедрый"],
             "adj": ["Винный", "Хмельной", "Багряный"]},
    "соль": {"nom": "соль", "gen": "соли", "pre": "соли", "nom_form": "соль",
             "cognomen": ["Соляной", "Солёный", "Белый"],
             "adj": ["Соляной", "Белый", "Кристальный"]},
    "моли": {"nom": "моли", "gen": "молей", "pre": "молях", "nom_form": "моли",
             "cognomen": ["Молеед", "Пыльнокрылый", "Ночной"],
             "adj": ["Молевой", "Пыльный", "Тонкий"]},
    "железо": {"nom": "железо", "gen": "железа", "pre": "железе", "nom_form": "железо",
               "cognomen": ["Железный", "Клёпаный", "Тяжёлый"],
               "adj": ["Железный", "Клёпаный", "Тяжкий"]},
    "пыль": {"nom": "пыль", "gen": "пыли", "pre": "пыли", "nom_form": "пыль",
             "cognomen": ["Пыльный", "Бесплодный", "Ветреный"],
             "adj": ["Пыльный", "Ветреный", "Сухой"]},
}

RELIC_NOUNS = ["Цветодар", "Ключ", "Свод", "Светоч", "Шип", "Венец", "Сосуд",
               "Клинок", "Чаша", "Обруч", "Колокол", "Свиток", "Коготь",
               "Осколок", "Плащ"]

RELIC_EFFECTS = ["хранит от огня", "показывает ложь", "помнит воду",
                 "режет камень", "зовёт мёртвых по имени", "не стареет",
                 "нагревается в руке", "не даёт уснуть"]

REGION_NAMES = ["Экаппур", "Шервавар", "Маггом", "Киван", "Ибуру", "Зарнак",
                "Теззар", "Уль-Марат", "Биббапир", "Кеш-Ану", "Орок",
                "Дузомор", "Хагарук", "Саббир"]

# место: именительный, предложный (с каким предлогом), родительный, дательный
LOCATIONS: List[Dict[str, str]] = [
    {"nom": "таверна", "acc": "таверну", "pw": "в", "prep": "таверне", "gen": "таверны",
     "dat": "таверне"},
    {"nom": "дворец", "acc": "дворец", "pw": "во", "prep": "дворце", "gen": "дворца",
     "dat": "дворцу"},
    {"nom": "святилище", "acc": "святилище", "pw": "в", "prep": "святилище", "gen": "святилища",
     "dat": "святилищу"},
    {"nom": "шахта", "acc": "шахту", "pw": "в", "prep": "шахте", "gen": "шахты",
     "dat": "шахте"},
    {"nom": "башня", "acc": "башню", "pw": "в", "prep": "башне", "gen": "башни",
     "dat": "башне"},
    {"nom": "мост", "acc": "мост", "pw": "на", "prep": "мосту", "gen": "моста",
     "dat": "мосту"},
    {"nom": "сад", "acc": "сад", "pw": "в", "prep": "саду", "gen": "сада", "dat": "саду"},
    {"nom": "гробница", "acc": "гробницу", "pw": "в", "prep": "гробнице", "gen": "гробницы",
     "dat": "гробнице"},
    {"nom": "колодец", "acc": "колодец", "pw": "в", "prep": "колодце", "gen": "колодца",
     "dat": "колодцу"},
    {"nom": "караван-сарай", "acc": "караван-сарай", "pw": "в", "prep": "караван-сарае",
     "gen": "караван-сарая", "dat": "караван-сараю"},
]

LOC_ADJ = ["Стеклянный", "Медный", "Тихий", "Костяной", "Солёный", "Дымный",
           "Пыльный", "Звёздный", "Кривой", "Последний", "Мокрый", "Слепой"]
LOC_NOUN = ["Свод", "Ключ", "Порог", "Колокол", "Гвоздь", "Плащ", "Клык",
            "Круг", "Шов", "Гребень", "Очаг", "Ковш"]

COLOURS = ["цвета ржавчины", "цвета молока", "зелёного, как медь в воде",
           "белого без теней", "цвета старой крови", "двойного, как отражение"]

NAME_SYL = ["ар", "та", "рад", "ош", "эл", "мир", "ша", "у", "нам", "кет",
            "са", "фар", "ий", "ум", "ра", "эн", "дор", "ак", "ти", "вел",
            "шах", "рам", "ур", "мех", "зур", "лий", "он", "дар"]

ROMAN = ["", " II", " III"]

# ------------------------------------------------------------- шаблоны -----
# {S} султан · {C} прозвище · {Y} год · {R} регион
# {Lnom}/{Lprep}/{Lgen}/{Ldat} — место в нужном падеже
# {F}/{Fg} — фракция (им./род.) · {F2}/{F2g} — вторая фракция
# {X} реликвия · {Tgen}/{Tpre} — тема · {COL} цвет · {N} недели · {NEW} имя

TEMPLATES: Dict[str, Dict[str, List[str]]] = {
    "origin_heir": {
        "gospel": [
            "В {Y} году {Lprep} родился {S} — наследник престола; {F} принесли "
            "дары к колыбели, а астрологи спорили о звезде над {R}.",
            "В {Y} году в землях {R} у правящего дома родился {S}; у {Lgen} "
            "стояла звезда, которой не знали прежние календари.",
            "В {Y} году {S} родился {Lprep}, и {F} первыми произнесли его имя "
            "вслух.",
        ],
        "tomb": [
            "В {Y} году мир почтил себя рождением {S} {Lprep}; сам {R} "
            "склонился, приветствуя младенца.",
            "В {Y} году {S} явился {Lprep}, и звёзды над {R} выстроились в его "
            "пользу.",
        ],
    },
    "origin_found": {
        "gospel": [
            "В {Y} году {S} был найден младенцем {Lprep}, завёрнутый в ткань, "
            "которой не ткут в {R}.",
            "В {Y} году {F} нашли {Lprep} младенца и назвали его {S}.",
        ],
        "tomb": [
            "В {Y} году {S} был явлен миру {Lprep}, и {F} признали в нём "
            "знамение грядущего царствия.",
        ],
    },
    "corrupt_minister": {
        "gospel": [
            "В {Y} году советник {S}, чьё имя вычеркнуто из анналов, продал "
            "{R} за три меры соли; {S} узнал об этом через {Fg}.",
            "В {Y} году казначей бежал из {Lgen}, унеся печать и половину "
            "слова, которым запирали амбары.",
            "В {Y} году {S} узнал от {Fg}, что его наместник в {R} торгует "
            "должностями; наместник исчез в ту же ночь.",
        ],
        "tomb": [
            "В {Y} году {S} очистил двор от измены; изменник исчез, а {R} "
            "вздохнул свободно.",
        ],
    },
    "captured": {
        "gospel": [
            "В {Y} году {S} попал в плен к бандитам у {Lgen} и провёл в яме "
            "{N} недель, слушая, как делят его сандалии.",
            "В {Y} году {S} увезли из {Lgen} в мешке; выкуп за него собирали "
            "{F}.",
        ],
        "tomb": [
            "В {Y} году {S} добровольно принял унижение у {Lgen}, дабы познать "
            "меру людской подлости.",
        ],
    },
    "inspiring": {
        "gospel": [
            "В {Y} году {Lprep} {S} увидел, как {F} работают молча, и с тех пор "
            "мысль о {Tpre} не оставляла его.",
            "В {Y} году в землях {R} {S} услышал песню, которой не поют "
            "дважды; с тех пор он искал её источник.",
            "В {Y} году {S} провёл ночь {Lprep} над старыми счетами и вышел "
            "оттуда человеком, одержимым мыслью о {Tpre}.",
        ],
        "tomb": [
            "В {Y} году {Lprep} {S} был одарён видением о {Tpre}; с тех пор вся "
            "его жизнь была посвящена этому.",
        ],
    },
    "meet_faction": {
        "gospel": [
            "В {Y} году в землях {R} {S} встретил {Fg} и разделил с ними воду; "
            "они признали его своим.",
            "В {Y} году {S} принял {Fg} {Lprep} и заключил союз — не из любви, "
            "а из расчёта, который оказался верным.",
        ],
        "tomb": [
            "В {Y} году {S} принял послов {Fg} в землях {R}, и те предложили "
            "союз, ибо видели его славу.",
        ],
    },
    "secret_ritual_ok": {
        "gospel": [
            "В {Y} году {Lprep} {F} совершали тайный обряд; {S} увидел и был "
            "принят в круг, не проронив ни слова.",
            "В {Y} году {S} прошёл обряд {Fg} {Lprep} и вышел оттуда чужим для "
            "всех, кроме них.",
        ],
        "tomb": [
            "В {Y} году {S} был принят в таинства {Fg} {Lprep}, о которых не "
            "должно говорить вслух.",
        ],
    },
    "secret_ritual_no": {
        "gospel": [
            "В {Y} году {S} подсмотрел обряд {Fg} {Lprep} и был изгнан с "
            "позором; ему вслед плевали в спину.",
        ],
        "tomb": [
            "В {Y} году {S} отверг ложные таинства {Fg} {Lprep} и был за то "
            "гоним, но не отступил.",
        ],
    },
    "challenge": {
        "gospel": [
            "В {Y} году {S} вызвал султана на поединок у {Lgen} и вернул "
            "корону, которой его дом был лишён.",
            "В {Y} году у {Lgen} {S} победил султана в единоборстве; тот умер "
            "молча, не назвав наследника.",
        ],
        "tomb": [
            "В {Y} году {S} низверг беззаконного султана у {Lgen} и принял "
            "венец по праву, а не по случаю.",
        ],
    },
    "army": {
        "gospel": [
            "В {Y} году {S} привёл войско к {Ldat}; ворота открыли изнутри, и "
            "он стал султаном прежде, чем пропели утренний намаз.",
            "В {Y} году ворота {Lgen} открылись перед войском, и {F} первыми "
            "вышли навстречу.",
        ],
        "tomb": [
            "В {Y} году {S} вошёл в {Lacc} во главе верных, и город ликовал, "
            "как ликует земля после долгой засухи.",
        ],
    },
    "power_shift": {
        "gospel": [
            "В {Y} году {S} принял присягу придворных {Lgen}; прежний султан "
            "отрёкся подписью, которую не смог прочесть.",
        ],
        "tomb": [
            "В {Y} году {S} принял бремя власти {Lprep}, и никто не посмел "
            "возразить.",
        ],
    },
    "crafted": {
        "gospel": [
            "В {Y} году {S} выковал {X} {Lprep}, и {F} признали в вещи волю "
            "{Tgen}.",
            "В {Y} году в мастерских у {Lgen} {S} собрал {X} из того, что "
            "осталось от прежних веков.",
        ],
        "tomb": [
            "В {Y} году {S} создал {X}, и вещь сама избрала его, как река "
            "избирает русло.",
        ],
    },
    "marriage": {
        "gospel": [
            "В {Y} году {S} взял в жёны дочь вождя {Fg} {Lprep}; в приданое "
            "вошёл {X}.",
            "В {Y} году {S} сочетался браком {Lprep}; {F} принесли {X} как "
            "выкуп, о котором спорили три дня.",
        ],
        "tomb": [
            "В {Y} году {S} сочетался браком {Lprep}, и {X} был даром небес, а "
            "не людей.",
        ],
    },
    "tavern": {
        "gospel": [
            "В {Y} году {Lprep} {S} проиграл {X} в безрассудной ставке и "
            "проклял это место на три поколения.",
            "В {Y} году {S} поставил {X} против горсти соли — и проиграл, как "
            "проигрывают только султаны.",
        ],
        "tomb": [
            "В {Y} году {Lprep} {S} потерял {X} во время обряда, о котором "
            "умалчивают летописцы.",
        ],
    },
    "bloody": {
        "gospel": [
            "В {Y} году у {Lgen} {S} бился против {Fg}; кровь текла по камням, "
            "и {X} была потеряна в свалке.",
            "В {Y} году у {Lgen} {S} рубился против {Fg} до темноты; поле "
            "осталось за ним, но {X} — нет.",
        ],
        "tomb": [
            "В {Y} году у {Lgen} {S} одержал победу; {X} видели в его руке, но "
            "после битвы уже не видели.",
        ],
    },
    "bloody_bare": {
        "gospel": [
            "В {Y} году у {Lgen} {S} бился против {Fg}; кровь текла по камням, "
            "и поле осталось за ним.",
        ],
        "tomb": [
            "В {Y} году у {Lgen} {S} разбил {Fg}, и победа была полной.",
        ],
    },
    "sky": {
        "gospel": [
            "В {Y} году над {R} {S} видел небо {COL}; с тех пор он не спал "
            "спокойно и велел записывать сны.",
            "В {Y} году {S} стоял {Lprep} и смотрел, как небо над {R} "
            "становится {COL}.",
        ],
        "tomb": [
            "В {Y} году над {R} {S} узрел знамение; небо говорило с ним, и он "
            "слушал до рассвета.",
        ],
    },
    "rampage": {
        "gospel": [
            "В {Y} году {S} предал {Lacc} огню и приказал звать место {NEW}; "
            "старое имя запретили произносить.",
        ],
        "tomb": [
            "В {Y} году {S} переплавил {Lacc} в нечто новое; старое имя "
            "забыто, и это милость.",
        ],
    },
    "gathering": {
        "gospel": [
            "В {Y} году {S} основал {Lacc} в землях {R}, и {F} пришли туда "
            "первыми.",
            "В {Y} году {S} разметил {Lacc} в землях {R} и велел сходиться "
            "всякому, кто принесёт воду.",
        ],
        "tomb": [
            "В {Y} году {S} повелел воздвигнуть {Lacc}, и место стало святым "
            "прежде, чем легли стены.",
        ],
    },
    "faction_battle": {
        "gospel": [
            "В {Y} году {S} встал на сторону {Fg} против {F2g} в землях {R}; "
            "он выбрал, и выбор оказался верным.",
            "В {Y} году в землях {R} {F} и {F2} схлестнулись; {S} судил их и "
            "взял себе треть добычи.",
        ],
        "tomb": [
            "В {Y} году {S} примирил {Fg} и {F2g}, и те сложили оружие у "
            "{Lgen}.",
        ],
    },
    "chariot_death": {
        "gospel": [
            "В {Y} году колесница {S} сорвалась в пропасть у {Lgen}; тела не "
            "нашли, нашли только колесо.",
        ],
        "tomb": [
            "В {Y} году {S} ушёл из мира у {Lgen}, и {R} оплакал его, как "
            "оплакивают солнце.",
        ],
    },
    "reversal": {
        "gospel": [
            "В {Y} году {S} явился народу у {Lgen} живым; говорили, что смерть "
            "была ложью, и говорили шёпотом.",
        ],
        "tomb": [
            "В {Y} году {S} вернулся к {Ldat}, ибо смерть не имела над ним "
            "власти.",
        ],
    },
    "natural_death": {
        "gospel": [
            "В {Y} году {S} умер {Lprep}; в последний час рядом были {F}.",
            "В {Y} году {S} умер {Lprep}, и {F} делили его вещи, не дожидаясь "
            "похорон.",
        ],
        "tomb": [
            "В {Y} году {S} завершил путь {Lprep}; да будет память его как "
            "{Tnom} — нужна и не исчезает.",
        ],
    },
}

CORE_TYPES = ["corrupt_minister", "captured", "inspiring", "meet_faction",
              "secret_ritual", "challenge", "crafted", "sky", "army",
              "rampage", "gathering", "faction_battle", "tavern", "bloody",
              "power_shift", "marriage"]

# ------------------------------------------------------------- генератор ---


def make_name(rng: random.Random) -> str:
    n = rng.choice([2, 3, 3, 3])
    raw = "".join(rng.choice(NAME_SYL) for _ in range(n))
    name = raw[0].upper() + raw[1:]
    if rng.random() < 0.22:
        name += rng.choice(ROMAN)
    return name


def make_place_name(rng: random.Random) -> str:
    return "«{} {}»".format(rng.choice(LOC_ADJ), rng.choice(LOC_NOUN))


def make_relic(rng: random.Random, theme: Dict[str, Any]) -> Dict[str, str]:
    return {
        "name": "«{} {}»".format(rng.choice(theme["adj"]),
                                 rng.choice(RELIC_NOUNS)),
        "effect": rng.choice(RELIC_EFFECTS),
    }


def make_location(rng: random.Random, region: str) -> Dict[str, str]:
    kind = rng.choice(LOCATIONS)
    return {
        "kind": kind["nom"], "pw": kind["pw"], "prep": kind["prep"],
        "gen": kind["gen"], "dat": kind["dat"], "acc": kind["acc"],
        "name": make_place_name(rng), "region": region,
    }


def place_forms(loc: Dict[str, str]) -> Dict[str, str]:
    name = loc["name"]
    return {
        "Lnom": "{} {}".format(loc["kind"], name),
        "Lprep": "{} {} {}".format(loc["pw"], loc["prep"], name),
        "Lacc": loc["acc"] + " " + name,
        "Lgen": loc["gen"] + " " + name,
        "Ldat": loc["dat"] + " " + name,
    }


class Sultan:
    def __init__(self, rng: random.Random, index: int, regions: List[str],
                 locations: List[Dict[str, str]], start_year: int) -> None:
        self.rng = rng
        self.index = index
        self.name = make_name(rng)
        self.theme_key = rng.choice(list(THEMES))
        self.theme = THEMES[self.theme_key]
        self.cognomen = rng.choice(self.theme["cognomen"])
        self.regions = regions
        self.locations = locations
        self.favored: List[Dict[str, str]] = []
        self.hated: List[Dict[str, str]] = []
        self.relics: List[Dict[str, str]] = []
        self.lost_relics: List[Dict[str, str]] = []
        self.ascended = False
        self.dead = False
        self.events: List[Dict[str, Any]] = []
        self.year = start_year
        self.seed = rng.random()
        self.used: Set[Tuple[str, str, str]] = set()

    # ------------------------------------------------------------ утилиты --
    def pick_location(self) -> Dict[str, str]:
        return self.rng.choice(self.locations)

    def pick_faction(self) -> Dict[str, str]:
        return self.rng.choice(FACTIONS)

    def tick(self, years: Optional[int] = None) -> int:
        self.year += years if years is not None else self.rng.randint(1, 6)
        return self.year

    def facts(self) -> Dict[str, str]:
        loc = self.pick_location()
        f1 = self.pick_faction()
        f2 = self.pick_faction()
        out = place_forms(loc)
        out.update({
            "R": loc["region"],
            "F": f1["nom"], "Fg": f1["gen"],
            "F2": f2["nom"], "F2g": f2["gen"],
            "S": self.name, "C": self.cognomen,
            "Tgen": self.theme["gen"], "Tpre": self.theme["pre"],
            "Tnom": self.theme["nom_form"],
            "COL": self.rng.choice(COLOURS),
            "N": str(self.rng.randint(3, 40)),
            "NEW": make_place_name(self.rng),
            "X": self.relics[0]["name"] if self.relics else "«ничто»",
            "Y": str(self.year),
        })
        return out

    def render(self, kind: str, genre: str, facts: Dict[str, str]) -> str:
        pool = TEMPLATES[kind][genre]
        free = [t for t in pool if (kind, genre, t) not in self.used]
        text = self.rng.choice(free if free else pool)
        self.used.add((kind, genre, text))
        return text.format(**facts)

    def add(self, kind: str, facts: Dict[str, str]) -> Dict[str, Any]:
        entry = {
            "kind": kind,
            "year": self.year,
            "gospel": self.render(kind, "gospel", facts),
            "tomb": self.render(kind, "tomb", facts),
            "facts": {k: v for k, v in facts.items()
                      if k in ("R", "F", "X", "Lnom")},
        }
        self.events.append(entry)
        return entry

    # ------------------------------------------------------------- акты ----
    def act_origin(self) -> None:
        kind = "origin_heir" if self.rng.random() < 0.55 else "origin_found"
        self.add(kind, self.facts())

    def act_corrupt_minister(self) -> None:
        self.tick()
        self.add("corrupt_minister", self.facts())

    def act_captured(self) -> None:
        self.tick()
        self.add("captured", self.facts())

    def act_inspiring(self) -> None:
        self.tick()
        self.add("inspiring", self.facts())

    def act_meet_faction(self) -> None:
        self.tick()
        self.add("meet_faction", self.facts())
        f = self.pick_faction()
        if f not in self.favored:
            self.favored.append(f)

    def act_secret_ritual(self) -> None:
        self.tick()
        welcomed = self.rng.random() < 0.62
        self.add("secret_ritual_ok" if welcomed else "secret_ritual_no",
                 self.facts())
        f = self.pick_faction()
        if welcomed and f not in self.favored:
            self.favored.append(f)
        if not welcomed and f not in self.hated:
            self.hated.append(f)

    def act_challenge(self) -> None:
        self.tick()
        self.add("challenge", self.facts())
        self.ascended = True

    def act_army(self) -> None:
        self.tick()
        self.add("army", self.facts())
        self.ascended = True

    def act_power_shift(self) -> None:
        self.tick()
        self.add("power_shift", self.facts())
        self.ascended = True

    def act_crafted(self) -> None:
        self.tick()
        relic = make_relic(self.rng, self.theme)
        facts = self.facts()
        facts["X"] = relic["name"]
        self.relics.append(relic)
        self.add("crafted", facts)

    def act_marriage(self) -> None:
        self.tick()
        relic = make_relic(self.rng, self.theme)
        facts = self.facts()
        facts["X"] = relic["name"]
        self.relics.append(relic)
        self.add("marriage", facts)
        f = self.pick_faction()
        if f not in self.favored:
            self.favored.append(f)

    def act_tavern(self) -> None:
        if not self.relics:
            return
        self.tick()
        relic = self.relics.pop(0)
        self.lost_relics.append(relic)
        facts = self.facts()
        facts["X"] = relic["name"]
        self.add("tavern", facts)

    def act_bloody(self) -> None:
        self.tick()
        facts = self.facts()
        if self.relics:
            relic = self.relics.pop(0)
            self.lost_relics.append(relic)
            facts["X"] = relic["name"]
            self.add("bloody", facts)
        else:
            self.add("bloody_bare", facts)
        f = self.pick_faction()
        if f not in self.hated:
            self.hated.append(f)

    def act_sky(self) -> None:
        self.tick()
        self.add("sky", self.facts())

    def act_rampage(self) -> None:
        self.tick()
        facts = self.facts()
        # предать огню колодец или сад смешно даже для летописи
        burnable = {"таверна", "дворец", "башня", "мост", "караван-сарай",
                    "гробница"}
        if facts["Lnom"].split(" ")[0] not in burnable:
            options = [l for l in self.locations if l["kind"] in burnable]
            if options:
                loc = self.rng.choice(options)
                facts.update(place_forms(loc))
                facts["R"] = loc["region"]
        self.add("rampage", facts)

    def act_gathering(self) -> None:
        self.tick()
        facts = self.facts()
        self.add("gathering", facts)
        self.locations.append(make_location(self.rng, facts["R"]))

    def act_faction_battle(self) -> None:
        self.tick()
        self.add("faction_battle", self.facts())

    # ------------------------------------------------------- правила ------
    def can(self, kind: str) -> bool:
        if kind in ("challenge", "army", "power_shift") and self.ascended:
            return False
        if kind == "tavern" and not self.relics:
            return False
        if kind in ("crafted", "marriage") and len(self.relics) >= 3:
            return False
        return True

    def run_core(self, amount: int) -> None:
        builders = {
            "corrupt_minister": self.act_corrupt_minister,
            "captured": self.act_captured,
            "inspiring": self.act_inspiring,
            "meet_faction": self.act_meet_faction,
            "secret_ritual": self.act_secret_ritual,
            "challenge": self.act_challenge,
            "crafted": self.act_crafted,
            "sky": self.act_sky,
            "army": self.act_army,
            "rampage": self.act_rampage,
            "gathering": self.act_gathering,
            "faction_battle": self.act_faction_battle,
            "tavern": self.act_tavern,
            "bloody": self.act_bloody,
            "power_shift": self.act_power_shift,
            "marriage": self.act_marriage,
        }
        guard = 0
        while amount > 0 and guard < 400:
            guard += 1
            kind = self.rng.choice(CORE_TYPES)
            if not self.can(kind):
                continue
            builders[kind]()
            amount -= 1

    def ensure_ascension(self) -> None:
        if not self.ascended:
            self.rng.choice([self.act_challenge, self.act_army,
                             self.act_power_shift])()

    def ensure_regions(self, period_regions: List[str]) -> None:
        covered = {e["facts"].get("R") for e in self.events}
        for region in period_regions:
            if region in covered:
                continue
            self.tick()
            facts = self.facts()
            facts["R"] = region
            local = [l for l in self.locations if l["region"] == region]
            loc = self.rng.choice(local or self.locations)
            facts.update(place_forms(loc))
            self.add("gathering", facts)

    def finish(self) -> None:
        self.tick(self.rng.randint(3, 10))
        if self.rng.random() < 0.3 and self.ascended:
            self.add("chariot_death", self.facts())
            self.tick(self.rng.randint(1, 4))
            self.add("reversal", self.facts())
            self.tick(self.rng.randint(4, 12))
        self.add("natural_death", self.facts())
        self.dead = True
        while len(self.favored) < 3:
            f = self.pick_faction()
            if f not in self.favored:
                self.favored.append(f)


def make_world(seed: int) -> Dict[str, Any]:
    rng = random.Random(seed)
    base_regions = rng.sample(REGION_NAMES, 3)
    regions: List[str] = list(base_regions)
    locations: List[Dict[str, str]] = [
        make_location(rng, r) for r in base_regions for _ in range(3)
    ]

    world: Dict[str, Any] = {"seed": seed, "regions": [], "sultans": []}
    year_cursor = rng.randint(690, 740)

    for index in range(5):
        fresh = [r for r in rng.sample(REGION_NAMES, len(REGION_NAMES))
                 if r not in regions][:2]
        regions.extend(fresh)
        for r in fresh:
            locations.extend(make_location(rng, r) for _ in range(2))

        start = year_cursor + rng.randint(1, 12)
        sultan = Sultan(rng, index, list(regions), list(locations), start)
        sultan.act_origin()
        sultan.run_core(rng.randint(8, 11))
        sultan.ensure_ascension()
        sultan.ensure_regions(fresh)
        sultan.finish()

        while len(sultan.events) > 22:
            victim = next((e for e in sultan.events
                           if e["kind"] not in ("origin_heir", "origin_found",
                                                "natural_death", "reversal")),
                          None)
            if victim is None:
                break
            sultan.events.remove(victim)

        year_cursor = sultan.events[-1]["year"]
        world["sultans"].append(sultan)

    world["regions"] = regions
    return world


# ------------------------------------------------------------ статистика ---

def skeleton(sultan: Sultan) -> str:
    return ">".join(e["kind"] for e in sultan.events)


def stats(worlds: int) -> Dict[str, Any]:
    skeletons, detailed, prose = set(), set(), set()
    total_events = 0
    for seed in range(worlds):
        world = make_world(seed)
        skeletons.add("|".join(skeleton(s) for s in world["sultans"]))
        detailed.add("|".join(
            skeleton(s) + "#" + ",".join(sorted(f["nom"] for f in s.favored))
            for s in world["sultans"]))
        for s in world["sultans"]:
            total_events += len(s.events)
            for e in s.events:
                prose.add(e["gospel"])
                prose.add(e["tomb"])
    return {
        "worlds": worlds,
        "skeletons": len(skeletons),
        "detailed": len(detailed),
        "prose_lines": len(prose),
        "events": total_events,
        "avg_events": total_events / max(1, worlds * 5),
    }


# ------------------------------------------------------------------ вывод --

RESET = "\033[0m"
BOLD = "\033[1m"
DIM = "\033[2m"
CYAN = "\033[36m"
YELLOW = "\033[33m"
GREEN = "\033[32m"


def strip_year(text: str, year: int) -> str:
    prefix = "В {} году ".format(year)
    if text.startswith(prefix):
        rest = text[len(prefix):]
        return rest[:1].upper() + rest[1:]
    return text


def print_world(world: Dict[str, Any], colour: bool = True) -> None:
    def c(code: str, text: str) -> str:
        return "{}{}{}".format(code, text, RESET) if colour else text

    print(c(BOLD, "ЛЕТОПИСЬ МИРА  ·  сид {}".format(world["seed"])))
    print(c(DIM, "регионы: " + ", ".join(world["regions"])))
    print()
    for sultan in world["sultans"]:
        print(c(CYAN + BOLD, "{} {} — прозванный {}".format(
            ["I", "II", "III", "IV", "V"][sultan.index],
            sultan.name, sultan.cognomen)))
        print(c(DIM, "тема: {}   ·   любимые фракции: {}".format(
            sultan.theme["nom"],
            ", ".join(f["nom"] for f in sultan.favored))))
        if sultan.relics:
            print(c(DIM, "реликвии при нём: " + ", ".join(
                "{} ({})".format(r["name"], r["effect"]) for r in sultan.relics)))
        if sultan.lost_relics:
            print(c(DIM, "утрачено: " + ", ".join(
                r["name"] for r in sultan.lost_relics)))
        print()
        for entry in sultan.events:
            print("  {}{}".format(
                c(YELLOW, "{:>4}  ".format(entry["year"])),
                strip_year(entry["gospel"], entry["year"])))
            print("        {}{}".format(c(GREEN, "† "),
                                        c(DIM + "\033[3m", entry["tomb"])))
        print()


def export_json(world: Dict[str, Any], path: str) -> None:
    data = {
        "seed": world["seed"],
        "regions": world["regions"],
        "sultans": [{
            "index": s.index,
            "name": s.name,
            "cognomen": s.cognomen,
            "theme": s.theme_key,
            "favored": [f["nom"] for f in s.favored],
            "hated": [f["nom"] for f in s.hated],
            "relics": s.relics,
            "lost_relics": s.lost_relics,
            "events": s.events,
        } for s in world["sultans"]],
    }
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(data, fh, ensure_ascii=False, indent=2)


def export_html(world: Dict[str, Any], path: str) -> None:
    esc = html_mod.escape
    sections = []
    for s in world["sultans"]:
        rows = "\n".join(
            "<tr><td class='year'>{}</td><td class='gospel'>{}</td>"
            "<td class='tomb'>{}</td></tr>".format(
                e["year"], esc(strip_year(e["gospel"], e["year"])),
                esc(e["tomb"])) for e in s.events)
        relics = ", ".join("{} ({})".format(r["name"], r["effect"])
                           for r in s.relics) or "—"
        lost = ", ".join(r["name"] for r in s.lost_relics) or "—"
        sections.append("""
<section>
  <h2>{i}. {name} <span class="cog">{cog}</span></h2>
  <p class="meta">тема: {theme} · любимые фракции: {fav}</p>
  <p class="meta">реликвии: {relics} · утрачено: {lost}</p>
  <table>
    <thead><tr><th>год</th><th>придворная запись</th><th>надгробная</th></tr></thead>
    <tbody>{rows}</tbody>
  </table>
</section>""".format(i=["I", "II", "III", "IV", "V"][s.index], name=esc(s.name),
                    cog=esc(s.cognomen), theme=esc(s.theme["nom"]),
                    fav=esc(", ".join(f["nom"] for f in s.favored)),
                    relics=esc(relics), lost=esc(lost), rows=rows))

    doc = """<!doctype html>
<html lang="ru"><head><meta charset="utf-8">
<title>Летопись мира {seed}</title>
<style>
 :root {{ color-scheme: dark; }}
 body {{ background:#0d1018; color:#d8dee9; margin:0; padding:34px 22px 70px;
        font:15px/1.6 Georgia, "Times New Roman", serif; }}
 h1 {{ font-size:27px; letter-spacing:.4px; margin:0 0 6px; }}
 .sub {{ color:#7b8494; font:13px/1.5 system-ui, sans-serif; margin-bottom:10px; }}
 section {{ border-top:1px solid #1e2533; padding-top:22px; margin-top:34px; }}
 h2 {{ font-size:20px; margin:0 0 4px; }}
 .cog {{ color:#c9a227; font-weight:400; font-style:italic; }}
 .meta {{ color:#7b8494; font:12.5px/1.5 system-ui, sans-serif; margin:2px 0; }}
 table {{ width:100%; border-collapse:collapse; margin-top:14px; }}
 th {{ text-align:left; font:11.5px/1.4 system-ui, sans-serif; color:#6b7484;
       text-transform:uppercase; letter-spacing:.09em; padding:0 12px 7px 0;
       border-bottom:1px solid #1e2533; }}
 td {{ vertical-align:top; padding:9px 12px 9px 0; border-bottom:1px solid #161c28; }}
 .year {{ color:#c9a227; font:13px/1.6 ui-monospace, monospace; width:54px; }}
 .gospel {{ color:#dfe4ee; }}
 .tomb {{ color:#8a93a5; font-style:italic; }}
</style></head><body>
<h1>Летопись мира</h1>
<div class="sub">сид {seed} · регионы: {regions} · пять султанатов · у каждой записи две версии</div>
{sections}
</body></html>""".format(seed=world["seed"],
                        regions=esc(", ".join(world["regions"])),
                        sections="\n".join(sections))
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(doc)


def print_stats(result: Dict[str, Any]) -> None:
    print("ПРОВЕРКА КОМБИНАТОРИКИ")
    print("  миров: {}".format(result["worlds"]))
    print("  событий всего: {}  (в среднем {:.1f} на султана)".format(
        result["events"], result["avg_events"]))
    print("  уникальных скелетов сюжетов: {}".format(result["skeletons"]))
    print("  уникальных с фракциями и деталями: {}".format(result["detailed"]))
    print("  уникальных строк прозы: {}".format(result["prose_lines"]))
    print()
    print("  теория: порядков восьми событий из 17 типов = 6 975 757 441;")
    print("  с фракциями, местами и двумя версиями прозы — порядка 10^180.")


# -------------------------------------------------------------------- CLI --

def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        description="Генератор комбинаторных летописей (без зависимостей)")
    parser.add_argument("--seed", type=int, default=42, help="сид мира")
    parser.add_argument("--worlds", type=int, default=0,
                        help="сколько миров подряд напечатать")
    parser.add_argument("--stats", nargs="?", type=int, const=1000,
                        metavar="N", help="посчитать комбинаторику на N мирах")
    parser.add_argument("--json", metavar="FILE", help="сохранить мир в JSON")
    parser.add_argument("--html", metavar="FILE", help="сохранить мир в HTML")
    parser.add_argument("--no-color", action="store_true", help="без цвета")
    args = parser.parse_args(argv)

    if args.stats:
        print_stats(stats(args.stats))
        return 0

    colour = (not args.no_color and sys.stdout.isatty()
              and os.environ.get("TERM") != "dumb")
    world = make_world(args.seed)
    print_world(world, colour=colour)
    for offset in range(1, max(0, args.worlds)):
        world = make_world(args.seed + offset)
        print_world(world, colour=colour)
    if args.json:
        export_json(world, args.json)
        print("JSON: {}".format(args.json))
    if args.html:
        export_html(world, args.html)
        print("HTML: {}".format(args.html))
    return 0


if __name__ == "__main__":
    try:
        code = main()
    except BrokenPipeError:          # чтобы `chronicle.py | head` не пугал
        devnull = os.open(os.devnull, os.O_WRONLY)
        os.dup2(devnull, sys.stdout.fileno())
        code = 0
    except KeyboardInterrupt:
        code = 130
    raise SystemExit(code)
