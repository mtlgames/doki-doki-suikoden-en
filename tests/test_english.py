"""Regression checks for English author text and the script adapter."""
from tools import batches, english


def test_western_order_and_separators():
    row = dict(batches.index()["main_start:21"], en="Hi, @pl @p!")
    assert english.payload(row).decode("cp932") == "Hi， @p @pl!"
    notice = batches.index()["elf:176464"]
    assert b"@p10TM@p16" in english.payload(notice)


def test_english_fit():
    rows = batches.index()
    row = rows["main_start:23"]
    assert "{lf}" in batches.fitted(row, row["en"])
    assert not batches.width_problems(row, row["en"])
    assert batches.width_problems(row, "X"*49)
    assert batches.width_problems(row, "{lf}{lf}"+"X"*46)
    assert batches.width_problems(row, "@pl "+"x"*41+"{lf}next")
    assert batches.problems(row, "A stray @pl", [])
    assert batches.problems(rows["ending:12"], "Credits", [])


def test_speaker_corrections_and_sort_keys():
    from tools import extract
    records = batches.index()
    keys = english.sort_keys(records.values())
    assert len(keys) == 351
    assert keys[records["db:cmn_param:2:28"]["offset"]] == b"yuko hizel"
    fixes = {"mob_bat_after":(168, b"14"), "date_ros_02":(118, b"1")}
    for path, source, kind in extract.sources():
        if path.stem not in fixes:
            continue
        number, speaker = fixes.pop(path.stem)
        entries = [e for k,e in records.items() if k.startswith(path.stem+":")]
        data = english.scenario(source, entries)
        commands = list(extract.RECORDS(data.split(b"lbed\n", 1)[1]))
        assert commands[number-1][0].split(b",")[3] == speaker
        if not fixes:
            break
    assert not fixes
