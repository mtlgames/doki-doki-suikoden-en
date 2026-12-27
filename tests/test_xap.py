"""Small XapA fixtures. No disc or emulator required."""
import struct

import pytest

from tools.xap import directory, pack, payload, repack, unpack


@pytest.mark.parametrize("data", [
    b"", b"MIG.00.1PSP", bytes(range(256)) * 20,
    b"a" * 600, b"abc" * 91, b"a" * 18, b"a" * 19, b"a" * 274,
])
def test_lz_roundtrip(data):
    encoded = pack(data)
    assert struct.unpack_from("<I", encoded)[0] == len(encoded)
    assert unpack(encoded, len(data)) == data


def test_known_stream():
    # Two literals, overlapping 5-byte match, then extended 18-byte match.
    stream = b"\x0cAB\x02\x30\x01\x00\x00"
    assert unpack(struct.pack("<I", len(stream) + 4) + stream, 25) == b"ABABABA" + b"A" * 18


@pytest.mark.parametrize("stream", [b"\x01\x00\x10", b"\x01\x01\x10", b"\x00AB", b"\x01A", b"\x02A\x01\x00"])
def test_invalid_dictionary_or_size(stream):
    with pytest.raises(ValueError):
        unpack(struct.pack("<I", len(stream) + 4) + stream, 1)


def test_offsets_include_alignment_gaps():
    data = b"test" * 100
    enc = pack(data)
    blob = (struct.pack("<4sHHII", b"XapA", 2, 4, 0, 48)
            + struct.pack("<4sIII", b"TAD0", 4, 4, 48)
            + struct.pack("<4sIII", b"MIG2", len(enc), len(data), 64)
            + b"abcd" + b"padding here" + enc)
    assert [payload(blob, entry) for entry in directory(blob)] == [b"abcd", data]
    assert repack(blob + b"tail") == blob + b"tail"
    with pytest.raises(ValueError):
        list(directory(blob[:-1]))


def test_repack_rejects_overlap():
    blob = (struct.pack("<4sHHII", b"XapA", 2, 4, 0, 48)
            + struct.pack("<4sIII", b"TAD0", 4, 4, 48) * 2 + b"abcd")
    with pytest.raises(ValueError, match="overlapping"):
        repack(blob)
