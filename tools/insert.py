"""Insert reviewed text into the four live BDPC banks and the B4 executable."""
from collections import defaultdict
import struct

from . import batches, english, extract, literals, marker, romdiff
from .recon import require


def u32(data, at):
    return struct.unpack_from("<I", data, at)[0]


def audit(old, new, spans):
    errors, _ = romdiff.check(old, new, spans, [])
    require(not errors, errors[:3])


def database(name, source, rows):
    count, stride = struct.unpack_from("<HH", source, 8)
    base = 32 + count*stride
    require(base == len(source) or base == 32 + u32(source, 16), name)
    fields = list(extract.database_fields(name, source))
    require(len(fields) == len(rows), name)
    keys = english.sort_keys(rows) if name == "cmn_param" else {}
    require(name != "cmn_param" or len(keys) == count == 351, name)
    data = bytearray(source[:base])
    spans, expected = [], {}
    pool = []
    for (key, a, b, _, info), r in zip(fields, rows):
        require((key, a, b-a, info.get("ptr")) ==
                (r["id"], r["offset"], r["max"], r.get("ptr")), key)
        value = english.payload(r) if batches.active(r) else keys.get(a, source[a:b])
        expected[key] = value
        if "ptr" in info:
            ptr = info["ptr"]
            require(base+u32(source, ptr) == a and a%4 == 0, key)
            pool.append((a, b, ptr, value))
        elif a in keys or batches.active(r):
            capacity = 116 if r["box"] == "skilll_parameter.3c" else 32
            require(len(value)<capacity and not any(source[b:a+capacity]), key)
            data[a:a+capacity] = value.ljust(capacity, b"\0")
            spans.append(range(a,a+capacity))
    end = base
    for a, b, ptr, value in sorted(pool):
        require(end == a, f"{name} pool gap at {end}")
        end = (b+4)&~3
        require(not any(source[b:end]), name)
        struct.pack_into("<I", data, ptr, len(data)-base)
        spans.append(range(ptr,ptr+4))
        data.extend(value + bytes(4-len(value)%4))
    require(end == len(source), name)
    # Keep at least the original allocation, even if English used fewer bytes.
    data.extend(bytes(max(0, len(source)-len(data))))
    spans.append(range(base,len(data)))
    audit(source, data, spans)
    seen = set()
    for key, a, b, _, info in extract.database_fields(name, data):
        require(data[a:b] == expected[key] and key not in seen, key)
        if "ptr" in info:
            require(a>=base and a%4==0, key)
        seen.add(key)
    require(seen == expected.keys(), name)
    return bytes(data)


def allocate(src, rows):
    """Best fit inside vacated literal bytes only, all within PT_LOAD 0."""
    slots, blobs = [], {}
    for r in rows:
        a = r["offset"]
        term = b"\0\0" if r["encoding"] == "utf-16le" else b"\0"
        stop = a+r["max"]+len(term)
        require(0x16ac00 <= a < stop <= 0x1b4cd4, r["id"])
        require(src[a:stop] == r["jp"].replace("{lf}", "\n").encode(r["encoding"])+term, r["id"])
        blobs[a] = english.payload(r)+term
        slots.append((a,stop))
    # Index from the first heading with a 34-byte stride (32 + terminator).
    require(len(blobs[0x1a30c0]) == 34, "OSK stride")
    blobs[0x1a30c0] += blobs.pop(0x1a30ca)
    free = []
    dest = {}
    for a,b in sorted(slots):
        if a in blobs and len(blobs[a]) <= b-a:
            dest[a] = a
            a += len(blobs[a])
        if free and free[-1][1] == a:
            a = free.pop()[0]
        free.append((a,b))
    high = defaultdict(set)
    for addr, sites in literals.references(src).items():
        for site in sites:
            if len(site)==2:
                high[site[0]].add(addr)
    shared = {a for values in high.values() if len(values)>1 for a in values}
    def page(addr):
        return (addr-0xc0+0x8000)>>16
    for addr in sorted(blobs.keys()-dest.keys(), key=lambda x:(x not in shared,-len(blobs[x]),x)):
        n = len(blobs[addr])
        options = [(b-((a+3)&~3), a, b) for a,b in free if b-((a+3)&~3)>=n]
        if addr in shared:
            options = [opt for opt in options if page((opt[1]+3)&~3)==page(addr)]
        require(options, f"no B4 slot for {addr:x}, {n} bytes")
        _, a,b = min(options)
        free.remove((a,b))
        at = (a+3)&~3
        dest[addr] = at
        free.append((at+n,b))
    dest[0x1a30ca] = dest[0x1a30c0]+34
    return slots, blobs, dest


def check_branches(src, start, words):
    """Check nearby direct branch and jump targets before replacing a code span."""
    for pc in range(start-4096,start+4*words+4096,4):
        insn = u32(src,pc+0xc0)
        op = insn>>26
        if op in (2,3):
            target = (insn & 0x3ffffff)*4
        elif op in (1,4,5,6,7,20,21,22,23) or (op==17 and (insn>>21)&31==8):
            target = pc+4+4*struct.unpack_from("<h",src,pc+0xc0)[0]
        else:
            continue
        require(not start < target < start+words*4, f"branch {pc:x} enters patch at {target:x}")


def executable(source, rows):
    rows = [r for r in rows if batches.active(r)]
    slots, blobs, dest = allocate(source, rows)
    data = bytearray(source)
    spans = [range(a,b) for a,b in slots]
    for a,b in slots:
        data[a:b] = bytes(b-a)
    for old, payload in blobs.items():
        at = dest[old]
        data[at:at+len(payload)] = payload
    refs = literals.references(source)
    expected = defaultdict(list)
    for addr, sites in refs.items():
        expected[dest.get(addr, addr)].extend(sites)
    for r in rows:
        a = r["offset"]
        if a == 0x1a30ca:
            require(not r["ptr"], "unexpected independent second OSK heading")
            continue
        require(r["ptr"] == {"0":refs[a]} and refs[a], r["id"])
        value = dest[a]-0xc0
        for pair in refs[a]:
            if len(pair) == 1:
                at, = pair
                require(u32(source, at)+0xc0 == a, r["id"])
                struct.pack_into("<I", data, at, value)
                spans.append(range(at, at+4))
            else:
                hi, lo = pair
                require(u32(source,hi)>>26 == 15 and u32(source,lo)>>26 == 9, pair)
                require(((u32(source,hi)&65535)<<16)+struct.unpack_from("<h",source,lo)[0]+0xc0 == a, pair)
                struct.pack_into("<H", data, hi, (value+32768)>>16)
                struct.pack_into("<H", data, lo, value&65535)
                spans.extend([range(hi,hi+2),range(lo,lo+2)])
    # sll a1,a0,3 -> sll a1,a0,5. The two following adds supply +2.
    require(source[0x6e584:0x6e590] == bytes.fromhex("c02804002128850021288500"), "OSK index")
    struct.pack_into("<I",data,0x6e584,0x00042940)
    spans.append(range(0x6e584,0x6e588))
    # Use the full-width Latin keyboard for the game's four double-byte slots.
    require(u32(source,0x61d5c)==0x3404df00, "OSK character mask")
    struct.pack_into("<I",data,0x61d5c,0x34040300)
    spans.append(range(0x61d5c,0x61d60))
    marker.popup_width(data)
    for start, n in [(0x92f18,1),(0x92f34,2),(0x92fc8,3),(0x92ff8,6)]:
        check_branches(source,start,n)
        spans.append(range(start+0xc0,start+0xc0+n*4))
    audit(source, data, spans)
    actual = literals.references(data)
    require(actual == expected, "B4 relocation changed another target")
    for r in rows:
        ptr = dest[r["offset"]]
        end = b"\0\0" if r["encoding"] == "utf-16le" else b"\0"
        require(data.startswith(english.payload(r)+end, ptr), r["id"])
    print(len(rows), "executable fields,", sum(k!=v for k,v in dest.items()), "moved")
    return marker.sign(bytes(data))


def title(source, row):
    data = bytearray(source)
    ptr, a = row["ptr"], row["offset"]
    require(u32(data, ptr)+u32(data, 12)==a, "TITLE address")
    value = english.payload(row)+b"\0"
    size = u32(data,ptr-4)
    require(len(value)<=size==row["capacity"]+1, "TITLE capacity")
    struct.pack_into("<I",data,ptr-8,len(value))
    data[a:a+size] = value.ljust(size,b"\0")
    return bytes(data)
