"""Local packaging checks that need neither the UMD nor the emulator."""
import zipfile
from types import SimpleNamespace

import pytest

from tools import release


def test_zip_roundtrip(tmp_path, monkeypatch):
    monkeypatch.setattr(release, "ROOT", tmp_path)
    for name, data in ((release.ORIGINAL, b"original"), (release.BUILT, b"translation"),
                       (release.ZIP_README, b"{VERSION} {BASE} {PATCHED}")):
        path = tmp_path / name
        path.parent.mkdir(parents=True)
        path.write_bytes(data)
    patch = tmp_path / "test.xdelta"
    patch.write_bytes(b"patch")
    dest = tmp_path / "test.zip"
    release.make_zip([patch], dest, "1.0")
    with zipfile.ZipFile(dest) as package:
        assert package.namelist() == ["test.xdelta", "README.md"]
        assert package.read("test.xdelta") == b"patch"
        readme = package.read("README.md").decode()
        assert readme.startswith("1.0 8 bytes")
        for name in (release.ORIGINAL, release.BUILT):
            _, crc, sha = release.sums(name)
            assert f"CRC32 {crc}, SHA-1 {sha}" in readme
    first = dest.read_bytes()
    release.make_zip([patch], dest, "1.0")
    assert dest.read_bytes() == first
    (tmp_path / release.ZIP_README).write_text("{TYPO}", encoding="utf8")
    with pytest.raises(SystemExit, match="TYPO"):
        release.make_zip([patch], dest, "1.0")
    assert dest.read_bytes() == first


def test_tour_requires_both_manifests_and_no_stale_scenes(tmp_path, monkeypatch):
    monkeypatch.setattr(release, "ROOT", tmp_path)
    qa = tmp_path / "work/qa"
    (qa / "story").mkdir(parents=True)
    (qa / "manifest.tsv").touch()
    assert release.tour("scripts")
    (qa / "story/manifest.tsv").touch()
    assert release.tour("scripts")
    record = qa / "manifest.tsv.build"
    record.write_text("digest\t../../build/english.iso", encoding="utf8")
    stale = "scene_01\tbuild changed"

    def run(cmd, **kwargs):
        return SimpleNamespace(returncode=0, stdout=stale if "scope" in cmd else "")

    monkeypatch.setattr(release.subprocess, "run", run)
    assert "scene_01" in release.tour("scripts")
    stale = ""
    assert release.tour("scripts") is None
    record.write_text("digest\t../../build/identity.iso", encoding="utf8")
    assert "identity.iso" in release.tour("scripts")
