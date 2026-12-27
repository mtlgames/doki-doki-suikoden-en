"""Full-disc integration test. The pinned Japanese UMD is required."""
from pathlib import Path
from tempfile import TemporaryDirectory

import build


def test_identity():
    build.OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=build.OUTPUT.parent) as folder:
        rebuilt = Path(folder) / "identity.iso"
        assert build.build(rebuilt) == (8226, 3288, 4309)
        assert rebuilt.stat().st_size == build.ISO.stat().st_size == 781254656
        with build.ISO.open("rb") as src, rebuilt.open("rb") as out:
            while expected := src.read(1024 * 1024):
                actual = out.read(len(expected))
                if actual != expected:
                    start = src.tell() - len(expected)
                    offset = next(i for i, (a, b) in enumerate(zip(expected, actual)) if a != b)
                    raise AssertionError(f"first ISO difference at {start + offset:#x}")
