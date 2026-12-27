"""Check the dump validator without needing a PSP image in CI."""
from hashlib import sha1

import pytest

from tools.check_rom import check


def test_dump_with_spaces(tmp_path):
    image = tmp_path / "game image.iso"
    listing = tmp_path / "rom.sha1"
    data = b"example"
    listing.write_text(f"# expected dump\n{sha1(data).hexdigest()}  {image}\n", encoding="utf-8")
    with pytest.raises(SystemExit, match="missing"):
        check(listing)
    image.write_bytes(data)
    check(listing)
    image.write_bytes(b"changed")
    with pytest.raises(SystemExit, match="Wrong revision"):
        check(listing)
