#!/usr/bin/env python3
"""Минимальный парсер HJSON в том виде, в каком его понимает Mindustry.

Зачем свой: python-библиотека `hjson` не разбирает конструкцию
`consumes: { items: [ sand/2, coal/1 ] }` (массивы без кавычек внутри объекта)
и молча возвращает строку вместо структуры. Java-парсер Mindustry такое ест,
поэтому его поведение здесь и воспроизводим — ровно столько, сколько нужно
для валидации мода.

Поддерживается: комментарии #, //, /* */; объекты, массивы, строки в кавычках
и без, числа, true/false/null; корневой объект без внешних скобок;
необязательные запятые и переводы строк как разделители.
Не поддерживается: многострочные строки '''...''' (в модах не встречаются).

    >>> parse("type: Block\\nsize: 2")["size"]
    2
"""

from __future__ import annotations

import re

# Признак того, что после запятой начинается новая пара "ключ:", а не продолжение строки.
KEY_AHEAD = re.compile(r"[A-Za-z_][\w.\-]*\s*:")


class HjsonError(ValueError):
    pass


class _Parser:
    def __init__(self, text: str):
        self.s = text
        self.i = 0
        self.n = len(text)

    # --- низкоуровневое ---

    def error(self, msg: str) -> HjsonError:
        line = self.s.count("\n", 0, self.i) + 1
        return HjsonError(f"{msg} (строка {line})")

    def skip_space(self, newlines: bool = True) -> None:
        while self.i < self.n:
            c = self.s[self.i]
            if c in " \t\r" or (newlines and c in "\n;"):
                self.i += 1
            elif c == "#" or (c == "/" and self.s.startswith("//", self.i)):
                while self.i < self.n and self.s[self.i] != "\n":
                    self.i += 1
            elif c == "/" and self.s.startswith("/*", self.i):
                end = self.s.find("*/", self.i + 2)
                if end < 0:
                    raise self.error("незакрытый комментарий /*")
                self.i = end + 2
            else:
                return

    def string(self) -> str:
        quote = self.s[self.i]
        self.i += 1
        out: list[str] = []
        while self.i < self.n:
            c = self.s[self.i]
            if c == "\\" and self.i + 1 < self.n:
                nxt = self.s[self.i + 1]
                out.append({"n": "\n", "t": "\t", "r": "\r"}.get(nxt, nxt))
                self.i += 2
                continue
            if c == quote:
                self.i += 1
                return "".join(out)
            out.append(c)
            self.i += 1
        raise self.error("незакрытая кавычка")

    def bare(self, in_array: bool) -> str:
        """Строка без кавычек. В массиве кончается на запятой, в объекте —
        на переводе строки; запятая внутри значения остаётся частью строки,
        если после неё не идёт новая пара "ключ:".
        """
        start = self.i
        while self.i < self.n:
            c = self.s[self.i]
            if c in "\n}]":
                break
            if c == ",":
                if in_array:
                    break
                tail = self.s[self.i + 1:self.i + 80].lstrip(" \t")
                if KEY_AHEAD.match(tail):
                    break
            self.i += 1
        return self.s[start:self.i].strip()

    def number(self, text: str):
        text = text.strip()
        for cast in (int, float):
            try:
                return cast(text)
            except ValueError:
                pass
        return text

    # --- структуры ---

    def value(self, in_array: bool = False):
        self.skip_space()
        if self.i >= self.n:
            raise self.error("неожиданный конец файла")
        c = self.s[self.i]
        if c == "{":
            self.i += 1
            return self.object(braced=True)
        if c == "[":
            self.i += 1
            return self.array()
        if c in "\"'":
            return self.string()
        text = self.bare(in_array)
        if text == "true":
            return True
        if text == "false":
            return False
        if text == "null":
            return None
        if text == "":
            raise self.error("пустое значение")
        return self.number(text)

    def object(self, braced: bool) -> dict:
        out: dict = {}
        while True:
            self.skip_space()
            if self.i >= self.n:
                if braced:
                    raise self.error("незакрытая фигурная скобка")
                return out
            if braced and self.s[self.i] == "}":
                self.i += 1
                return out
            if self.s[self.i] == ",":
                self.i += 1
                continue
            if self.s[self.i] in "\"'":
                key = self.string()
            else:
                start = self.i
                while self.i < self.n and self.s[self.i] not in ":\n,}":
                    self.i += 1
                key = self.s[start:self.i].strip()
            self.skip_space(newlines=False)
            if self.i >= self.n or self.s[self.i] != ":":
                raise self.error(f"после ключа '{key}' ожидалось двоеточие")
            self.i += 1
            out[key] = self.value()

    def array(self) -> list:
        out: list = []
        while True:
            self.skip_space()
            if self.i >= self.n:
                raise self.error("незакрытая квадратная скобка")
            if self.s[self.i] == "]":
                self.i += 1
                return out
            if self.s[self.i] == ",":
                self.i += 1
                continue
            out.append(self.value(in_array=True))


def parse(text: str) -> dict:
    """Разобрать HJSON-текст мода в обычный dict."""
    p = _Parser(text)
    result = p.object(braced=False)
    p.skip_space()
    if p.i < p.n:
        raise p.error("лишние данные после конца объекта")
    return result


def parse_file(path) -> dict:
    with open(path, encoding="utf-8") as fh:
        return parse(fh.read())
