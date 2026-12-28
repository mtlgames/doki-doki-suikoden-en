"""Regression checks for English author text and the script adapter."""
from tools import batches, english


def test_western_order_and_separators():
    row = dict(batches.index()["main_start:21"], en="Hi, @pl @p!")
    assert english.payload(row).decode("cp932") == "Hi， @p @pl!"
    notice = batches.index()["elf:176464"]
    assert b"@p10TM@p16" in english.payload(notice)


def test_save_slot_currency_spacing():
    rows = batches.index()
    title = english.payload(rows["elf:176868"]).decode("ascii")
    assert title % ("Alex","West","Level: ",99) == "Alex West Level: 99"
    template = english.payload(rows["elf:1768ac"]).decode("utf8")
    unit = english.payload(rows["elf:1768d8"]).decode("utf8")
    label = template % ("","Term 1","Money: ",76543,unit,"","",5,"m ",43,"s")
    assert label.splitlines()[1].endswith("76543 yen")


def test_credit_columns_and_solo_name():
    index = batches.index()
    for key in ("ending:29","ending:30","ending:31"):
        rows = english.payload(index[key]).decode("cp932").split("\n")
        assert list(map(len,rows)) == [39]*4
        if key == "ending:30":
            assert rows.pop() == "Tomoari Morooka".center(39)
        assert all(row[18:21] == "   " for row in rows)


def test_tour_inventory(tmp_path):
    from tools import tour_index
    ids = tour_index.export(tmp_path)
    rows = (tmp_path/"text.tsv").read_text(encoding="utf8").splitlines()
    assert rows[0] == "id\tgroup\tjp\ten"
    fields = [row.split("\t") for row in rows[1:]]
    assert all(len(row)==4 for row in fields)
    assert [row[0] for row in fields] == sorted(ids)
    assert len(set(ids.values())) == 9656
    assert sum(bool(row[3]) for row in fields) == 9653
    assert {row[0] for row in fields if not row[3]} >= {"rei_05:43","youko_01:69"}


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
