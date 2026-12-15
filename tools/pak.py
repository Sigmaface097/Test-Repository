import struct, os, sys

def collect(root):
    out = []
    for dirpath, _, files in os.walk(root):
        for f in files:
            full = os.path.join(dirpath, f)
            rel = os.path.relpath(full, os.path.dirname(root)).replace(os.sep, "/")
            out.append((rel, full))
    return sorted(out)

def build(root, dest):
    files = collect(root)
    blobs = [(name, open(path, "rb").read()) for name, path in files]
    body = bytearray(b"PACK" + struct.pack("<I", 0))
    table = bytearray()
    for name, data in blobs:
        start = len(body)
        body += data
        nb = name.encode("ascii") + b"\x00"
        table += struct.pack("<III", 12 + len(nb), start, len(data)) + nb
    toff = len(body)
    body += table
    body += struct.pack("<I", toff)
    open(dest, "wb").write(body)
    return len(blobs), len(body)

def verify(pak):
    d = open(pak, "rb").read()
    assert d[:4] == b"PACK", "bad magic"
    toff = struct.unpack("<I", d[-4:])[0]
    p, names, errors = toff, [], []
    while p < len(d) - 4:
        rl, st, sz = struct.unpack("<III", d[p:p+12])
        if rl <= 12 or p + rl > len(d):
            break
        name = d[p+12:p+rl].split(b"\x00")[0].decode("latin1")
        if st + sz > toff:
            errors.append("overflow " + name)
        names.append(name)
        p += rl
    return names, errors

if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "build":
        root, dest = sys.argv[2], sys.argv[3]
        n, size = build(root, dest)
        print(f"files: {n}  pak bytes: {size}")
    elif cmd == "verify":
        names, errors = verify(sys.argv[2])
        print(f"entries: {len(names)} errors: {errors}")
        for n in names[:10]: print("  ", n)
