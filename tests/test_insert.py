"""Insertion invariants independent of any existing output ISO."""
import json
import struct

import pytest

from tools import batches, disc, extract, fit, insert, romdiff


def test_pool_guard_and_relocation():
    name = "card_param_event"
    # Two adjacent records, zero is a live offset and ffffffff is absent.
    base = 32+2*32
    bank = bytearray(base)
    struct.pack_into("<4sH2xHH4xI",bank,0,b"BDPC",32,2,32,64)
    for i in range(2):
        struct.pack_into("<III",bank,52+i*32,i*4,0xffffffff,0xffffffff)
    bank.extend(b"ABC\0DEF\0")
    rows = [dict(id=k,offset=a,max=b-a,encoding=enc,jp=bank[a:b].decode(),status="done",
                 en="A longer line" if i==0 else "Other",**info)
            for i,(k,a,b,enc,info) in enumerate(extract.database_fields(name,bank))]
    out = insert.database(name,bank,rows)
    assert insert.u32(out,52)==0 and insert.u32(out,84)==16
    assert out[base+16:].startswith(b"Other\0")
    assert out[56:64]==b"\xff"*8
    rows[1]["ptr"] -= 4
    with pytest.raises(ValueError):
        insert.database(name,bank,rows)


def test_writes_outside_log_and_overlap():
    data = b"abcdef"
    change = (1,b"b",b"B","field")
    assert romdiff.check(data,b"aBcdef",[],[change]) == ([],1)
    for altered,log in [(b"aBcdEf",[change]), (b"aBcdef",[change,change]),
                        (b"aBcdef",[(1,b"z",b"B","wrong revision")])]:
        assert romdiff.check(data,altered,[],log)[0]


def test_osk_and_shared_high_halves(monkeypatch):
    path, src, _ = next(x for x in extract.sources() if x[2]=="elf")
    rows = json.loads(path.read_text(encoding="utf8"))
    monkeypatch.setattr(insert.marker,"sign",lambda data:data)
    out = insert.executable(src,rows)
    a = out.index("Enter First Name\0".encode("utf-16le"))
    assert out.startswith("Enter Last Name\0".encode("utf-16le"),a+34)
    assert insert.u32(out,0x6e584)==0x00042940
    assert len(src)==len(out)
    first = next(r for r in rows if r["id"]=="elf:16c178")
    first["ptr"]["0"][0][1] += 4
    with pytest.raises(ValueError):
        insert.executable(src,rows)


def test_speaker_fields_in_rebuilt_commands():
    wanted = {"mob_bat_after:168":"14","date_ros_02:118":"1",
              "date_hiz_01:133":"12","date_hiz_03:262":"1","mob:628":"10",
              "date_ros_02:386":"0","date_ros_03:87":"7"}
    for path, src, kind in extract.sources():
        if kind!="scenario" or not any(k.startswith(path.stem+":") for k in wanted):
            continue
        rows = json.loads(path.read_text(encoding="utf8"))
        data = disc.scenarios(path.stem,src,rows)
        for key, (_,args,_,_) in extract.index({path.stem:(None,data)},extract.RECORDS):
            if key in wanted:
                assert args[3].decode()==wanted.pop(key)
    assert not wanted


def test_longest_format_values():
    rows = batches.index()
    assert fit.display(rows["elf:173404"],"@c1Start as %s %s?") == "Start as WWWWWWWW WWWWWWWW?"
    assert fit.display(rows["elf:176464"],"Stick@p10TM@p16")=="StickTM"
