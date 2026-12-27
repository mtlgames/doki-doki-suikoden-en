"""Cold boot the original Japanese disc or an explicitly supplied build."""
import argparse
from pathlib import Path
import subprocess
import sys

from skill import SCRIPTS

ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("iso", nargs="?", type=Path, default=ROOT / "rom/Doki Doki Suikoden.iso")
    args = parser.parse_args()
    emulator = ROOT / "tools/ppsspp-headless/PPSSPPHeadless.exe"
    if not emulator.is_file():
        parser.error("Install PPSSPPHeadless with the command in README.md")
    return subprocess.call([
        sys.executable, "-X", "utf8", str(Path(SCRIPTS) / "emu.py"), str(args.iso.resolve()),
        "--emu", str(emulator), "--out", str(ROOT / "work/qa/smoke" / args.iso.stem),
        "--route", "tools/routes/boot.txt", "--smoke",
    ], cwd=ROOT)


if __name__ == "__main__":
    sys.exit(main())
