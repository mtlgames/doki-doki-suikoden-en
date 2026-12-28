"""Convert validated, semantic author text to the bytes used on the English disc."""
import re

from .batches import fitted, speaker_id


def payload(row):
    text = fitted(row, row["en"]).replace("{lf}", "\n")
    if "op" in row:
        # Buffer order is now First Last. Never apply this to ELF @p10 size tags.
        text = re.sub("@pl?", lambda m: "@p" if m[0] == "@pl" else "@pl", text)
        if "," in text:
            raise ValueError(row["id"])
    return text.encode(row["encoding"])


def scenario(source, entries):
    """Apply dialogue and speaker edits together before rebuilding labels."""
    from .marker import scenario as rebuild
    changes = {}
    for e in entries:
        if not e["en"]:
            continue
        pos = e["offset"]
        changes[pos] = payload(e)
        if speaker_id(e) != e.get("speaker", ""):
            at = pos + e["max"]
            if e["arg"] != 1 or not source.startswith(b",,"+e["speaker"].encode("ascii")+b",", at):
                raise ValueError(e["id"])
            changes[at+2] = speaker_id(e).encode("ascii")
    return rebuild(source, changes)


def sort_keys(entries):
    """Derive English readings in the same row as the name, within the 32-byte slot."""
    names = {e["id"].rsplit(":",1)[0]:e["en"] for e in entries if e["box"] == "cmn_param.8"}
    keys = {}
    for e in entries:
        if e["box"] == "cmn_param.28":
            key = names[e["id"].rsplit(":",1)[0]].lower().encode("cp932")
            if not 0 < len(key) < 32:
                raise ValueError(e["id"])
            keys[e["offset"]] = key
    return keys
