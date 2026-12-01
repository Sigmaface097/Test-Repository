#!/usr/bin/env python3
"""Генератор синтетических Unity-файлов для тестов.

Настоящие файлы игры в репозитории не лежат, поэтому тесты собирают
минимальный, но честный по формату SerializedFile формата v17 (Unity 5.x)
и упаковывают его в ассет-бандл UnityFS. Библиотека UnityPy читает эти
файлы так же, как читала бы настоящие, — на этом и проверяется тулчейн.

  python tests/make_fixture.py out_dir/
"""

from __future__ import annotations

import struct
import sys
from pathlib import Path

UNITY_VERSION = "5.3.4f1"
FORMAT_VERSION = 17


def _cstr(value: str) -> bytes:
    return value.encode() + b"\0"


def _pad4(data: bytes) -> bytes:
    return data + b"\0" * (-len(data) % 4)


def _unitypy_helpers():
    from UnityPy.helpers.Tpk import get_typetree_node
    from UnityPy.helpers.TypeTreeHelper import write_typetree
    from UnityPy.helpers.UnityVersion import UnityVersion
    from UnityPy.streams import EndianBinaryWriter

    return get_typetree_node, write_typetree, UnityVersion, EndianBinaryWriter


def _typetree_blob(version: int = FORMAT_VERSION) -> tuple[bytes, object]:
    get_typetree_node, _, UnityVersion, EndianBinaryWriter = _unitypy_helpers()
    node = get_typetree_node(49, UnityVersion.from_str(UNITY_VERSION))  # TextAsset
    for item in node.traverse():
        item.m_Index = item.m_Index or 0
        item.m_MetaFlag = item.m_MetaFlag or 0
        item.m_TypeFlags = item.m_TypeFlags or 0
        item.m_RefTypeHash = item.m_RefTypeHash or 0
    writer = EndianBinaryWriter(endian="<")
    node.dump_blob(writer, version)
    return writer.bytes, node


def build_serialized(text: str = "hello modding", name: str = "test_text") -> bytes:
    """Минимальный SerializedFile с одним TextAsset."""
    _, write_typetree, _, EndianBinaryWriter = _unitypy_helpers()
    blob, node = _typetree_blob()

    writer = EndianBinaryWriter(endian="<")
    write_typetree({"m_Name": name, "m_Script": text, "m_PathName": ""}, node, writer)
    data = writer.bytes

    meta = _pad4(_cstr(UNITY_VERSION))
    meta += struct.pack("<i", 5)      # target platform
    meta += b"\x01"                    # type tree есть
    meta += struct.pack("<i", 1)       # число типов
    meta += struct.pack("<i", 49)      # TextAsset
    meta += b"\x00"                    # is_stripped
    meta += struct.pack("<h", -1)      # script_type_index
    meta += b"\x00" * 16               # old type hash
    meta += blob
    meta += struct.pack("<i", 1)       # число объектов
    meta += b"\x00" * ((-(20 + len(meta))) % 4)   # выравнивание до 4 в абсолютных смещениях
    meta += struct.pack("<q", 1)       # path id
    meta += struct.pack("<I", 0)       # byte_start
    meta += struct.pack("<I", len(data))
    meta += struct.pack("<i", 0)       # type id
    meta += struct.pack("<i", 0)       # script types
    meta += struct.pack("<i", 0)       # externals
    meta += b"\x00"                    # userInformation

    data_offset = 20 + len(meta)
    header = struct.pack(">IIII", len(meta), data_offset + len(data), FORMAT_VERSION, data_offset)
    header += b"\x00" + b"\x00\x00\x00"
    return header + meta + data


def build_bundle(inner: bytes, name: str = "CAB-test") -> bytes:
    """UnityFS-бандл (формат 6, без сжатия) вокруг serialized-файла."""
    blocks_info = b"\x00" * 16
    blocks_info += struct.pack(">i", 1) + struct.pack(">IIH", len(inner), len(inner), 0)
    blocks_info += struct.pack(">i", 1) + struct.pack(">qqI", 0, len(inner), 0) + _cstr(name)

    head = bytearray(_cstr("UnityFS") + struct.pack(">I", 6) + _cstr("5.x.x") + _cstr(UNITY_VERSION))
    size_pos = len(head)
    head += struct.pack(">q", 0)
    head += struct.pack(">II", len(blocks_info), len(blocks_info)) + struct.pack(">I", 0x40)
    struct.pack_into(">q", head, size_pos, len(head) + len(blocks_info) + len(inner))
    return bytes(head) + blocks_info + inner


def main(argv: list[str]) -> int:
    out = Path(argv[1] if len(argv) > 1 else "fixtures")
    out.mkdir(parents=True, exist_ok=True)
    serialized = build_serialized()
    (out / "test.assets").write_bytes(serialized)
    (out / "test.bundle").write_bytes(build_bundle(serialized))
    print(f"готово: {out}/test.assets, {out}/test.bundle")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
