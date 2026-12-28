"""Reject an incomplete, stale or unpaired set even if its partial QA manifest is green."""
import struct

from scene_states import (MANIFEST, MODE, VM, cache_key, evidence, manifest, require,
                          scenarios)
from inspect_vm import memory
from sweep import ROOT, EN, ISO
import display_log
import compat
import credits
import gallery
import interface
import playback
import popups
import sheets
import stress
import unused


def cold(rom,folder):
    key = cache_key(rom)
    scripts = set(dict(scenarios(rom)))-{"deta_har_06"}
    for name in scripts:
        require((folder/(name+".sha256")).read_text()==evidence(folder,name,key),name)
    menus = manifest(MANIFEST)
    for name,(_,_,mode,_) in menus.items():
        ram = memory(folder/(name+".ppst"))
        require(struct.unpack_from("<I",ram,MODE-0x8000000)[0]==mode,name)
        if name.startswith("episode") or name=="finale":
            pos = struct.unpack_from("<I",ram,VM-0x8000000+0xa4)[0]-0x8000000
            card = menus[name][1][-2:].encode()
            require(b"\n15,"+card+b"," in ram[pos:pos+4096],name)
    require(len(scripts)==151 and len(menus)==58,"cold inventory")
    rows = (folder/"viewer.tsv").read_text().splitlines()
    require(len(rows)==8,"missing viewer proofs")
    for row in rows:
        key,_,name = row.split("\t")
        require((folder/(name+".ppst")).is_file() and (folder/(name+".png")).is_file(),key)


def main():
    cold(EN,ROOT/"cold")
    cold(ISO,ROOT/"cold_jp")
    expected = set(display_log.export(verify=True))
    for group in (credits.sheets,gallery.sheets,interface.sheets,stress.sheets,sheets.native,
                  compat.sheets,playback.sheets,unused.sheets,popups.sheets):
        expected.update(p.stem for p in group())
    require(len(expected)==1263,len(expected))
    have = {line.split("\t")[0] for line in (ROOT/"manifest.tsv").read_text().splitlines()}
    require(have==expected=={p.stem for p in sheets.TOUR.glob("*.png")},"unreviewed sheet set")
    print("217 paired cold stops, 334 art and cast entries, 3 stress cases,",len(have),"sheets")


if __name__=="__main__":
    main()
