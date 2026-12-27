"""Irem XapA resource directory and type 2 LZ streams. Offsets are file-relative."""
import struct


def unpack(src, size):
    if len(src) < 4 or struct.unpack_from("<I", src)[0] != len(src):
        raise ValueError("bad compressed length")
    out = bytearray()
    pos = 4
    while pos < len(src):
        flags = src[pos]
        pos += 1
        for bit in range(8):
            if pos == len(src):
                break
            if flags & (1 << bit):
                if pos + 2 > len(src):
                    raise ValueError("truncated LZ word")
                word, = struct.unpack_from("<H", src, pos)
                pos += 2
                distance = word & 4095
                length = (word >> 12) + 2
                if length == 2:
                    if pos == len(src):
                        raise ValueError("truncated LZ length")
                    length = src[pos] + 18
                    pos += 1
                if not 0 < distance <= len(out):
                    raise ValueError("invalid LZ distance")
                start = len(out) - distance
                unit = out[start:start + length]
                out.extend((unit * ((length + distance - 1) // distance))[:length])
            else:
                out.append(src[pos])
                pos += 1
        if len(out) > size:
            raise ValueError("LZ overrun")
    if len(out) != size:
        raise ValueError(f"LZ size {len(out)} != {size}")
    return bytes(out)


def pack(data):
    """Greedy most recent 3-byte match. Keep original streams on untouched assets."""
    out = bytearray(4)
    recent = {}
    pos = 0
    while pos < len(data):
        at = len(out)
        out.append(0)
        for bit in range(8):
            if pos == len(data):
                break
            prev = recent.get(data[pos:pos + 3], -4096)
            length = 1
            if pos - prev <= 4095:
                length = 3
                while length < 273 and pos + length < len(data) and data[prev + length] == data[pos + length]:
                    length += 1
                out[at] |= 1 << bit
                out.extend(struct.pack("<H", (pos - prev) | ((length - 2) << 12 if length < 18 else 0)))
                if length >= 18:
                    out.append(length - 18)
            else:
                out.append(data[pos])
            for i in range(pos, pos + length):
                recent[data[i:i + 3]] = i
            pos += length
    struct.pack_into("<I", out, 0, len(out))
    return bytes(out)


def directory(data):
    magic, count, version, _, start = struct.unpack_from("<4sHHII", data)
    if magic != b"XapA" or start != 16 * (1 + count) or version != 4:
        raise ValueError(f"unexpected header {data[:16]!r}")
    for i in range(count):
        tag, stored, size, off = struct.unpack_from("<4sIII", data, 16 + i * 16)
        if off < start or off + stored > len(data):
            raise ValueError(f"bad XapA entry {i}")
        yield tag, stored, size, off


def payload(data, entry):
    tag, stored, size, off = entry
    raw = data[off:off + stored]
    if tag.endswith(b"0") and stored == size:
        return raw
    if tag.endswith(b"2"):
        return unpack(raw, size)
    raise ValueError(f"unknown XapA method {tag!r}")


def repack(data):
    """Rebuild the XapA directory around the original stored streams."""
    entries = list(directory(data))
    end = 16 * (1 + len(entries))
    out = bytearray(data[:16]) + bytearray(end - 16)
    for i, (tag, stored, size, offset) in enumerate(entries):
        if offset < end:
            raise ValueError(f"overlapping or unordered XapA entry {i}")
        out.extend(data[end:offset])
        end = offset + stored
        member = data[offset:end]
        struct.pack_into("<4sIII", out, 16 + i * 16, tag, len(member), size, len(out))
        out.extend(member)
    out.extend(data[end:])
    return bytes(out)
