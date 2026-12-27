"""Read and rebuild the fixed layout of the ULJS00380 UMD.

Directory traversal adapted from translate-retro-game's scripts/iso9660.py.
Keep listing() compatible with the survey and scene tools.
"""
import shutil
import struct

SECTOR = 2048
PVD = 16 * SECTOR


def _extent(record):
    lba, size = struct.unpack_from("<I4xI", record, 2)
    return lba, size


def _files(src, path, lba, size):
    base = lba * SECTOR
    src.seek(base)
    data = src.read(size)
    pos = 0
    while pos < size:
        length = data[pos]
        if not length:
            pos = (pos // SECTOR + 1) * SECTOR
            continue
        record = data[pos:pos + length]
        name = record[33:33 + record[32]]
        if name not in (b"\0", b"\1"):
            child = path + "/" + name.decode("latin1").split(";")[0]
            if record[25] & 2:
                yield from _files(src, child, *_extent(record))
            else:
                yield child, *_extent(record), base + pos
        pos += length


def listing(src):
    src.seek(PVD)
    descriptor = src.read(SECTOR)
    if descriptor[:7] != b"\x01CD001\x01":
        raise ValueError("missing ISO9660 primary volume descriptor")
    return list(_files(src, "", *_extent(descriptor[156:190])))


def _both(value):
    return struct.pack("<I", value) + struct.pack(">I", value)


def rebuild(src, out, transform):
    """Stream files in physical order, retaining the UMD's non-file regions."""
    files = sorted(listing(src), key=lambda entry: entry[1])
    src.seek(0)
    records = []
    for path, lba, size, record in files:
        gap = lba * SECTOR - src.tell()
        if gap < 0:
            raise ValueError(f"{path}: overlapping file")
        out.write(src.read(gap))
        start = out.tell()
        data = src.read(size)
        if len(data) != size:
            raise ValueError(f"{path}: truncated file")
        rebuilt = transform(path, data)
        if len(rebuilt) != size:
            raise ValueError(f"{path}: size change in fixed-layout build")
        out.write(rebuilt)
        records.append((record, start // SECTOR, len(rebuilt)))
    shutil.copyfileobj(src, out)
    sectors, remainder = divmod(out.tell(), SECTOR)
    if remainder:
        raise ValueError("incomplete final sector")
    out.seek(PVD + 80)
    out.write(_both(sectors))
    for record, lba, size in records:
        out.seek(record + 2)
        out.write(_both(lba) + _both(size))
    return len(records)
