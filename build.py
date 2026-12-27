"""Rebuild the supported Japanese UMD with no edits."""
from pathlib import Path
from tempfile import TemporaryDirectory

from tools import check_rom, iso9660, xap

ROOT = Path(__file__).resolve().parent
ISO = ROOT / "rom/Doki Doki Suikoden.iso"
OUTPUT = ROOT / "build/identity.iso"


def build(output=OUTPUT):
    check_rom.check()
    if output.resolve() == ISO.resolve():
        raise ValueError("cannot overwrite the source disc")
    archives = members = 0

    def transform(path, data):
        nonlocal archives, members
        if path.endswith(".xap") and data.startswith(b"XapA"):
            data = xap.repack(data)
            archives += 1
            members += int.from_bytes(data[4:6], "little")
        return data

    output.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=output.parent) as folder:
        temp = Path(folder) / "disc.iso"
        with ISO.open("rb") as src, temp.open("wb") as out:
            files = iso9660.rebuild(src, out, transform)
        temp.replace(output)
    print(f"{output}: {files} files, {archives} XapA archives, {members} members")
    return files, archives, members


if __name__ == "__main__":
    build()
