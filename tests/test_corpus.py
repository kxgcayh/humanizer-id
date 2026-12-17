import hashlib

import pytest

from tools import corpus


def test_controls():
    assert corpus.controls(corpus.load_data()) == 18
    assert sum(s["records"] for s in corpus.sources()) == 931


def test_download_is_explicit_verified_and_non_destructive(tmp_path, monkeypatch):
    path = tmp_path / "sample"
    monkeypatch.setattr(corpus, "fetch", lambda url: b"abc")
    digest = hashlib.sha256(b"abc").hexdigest()
    with pytest.raises(FileNotFoundError):
        corpus.verified_file(path, "sample", digest)
    with pytest.raises(ValueError):
        corpus.verified_file(path, "sample", "invalid", True)
    assert not path.exists()
    assert corpus.verified_file(path, "sample", digest, True) == "abc"
    path.write_bytes(b"other")
    with pytest.raises(ValueError):
        corpus.verified_file(path, "sample", digest, True)
    assert path.read_bytes() == b"other"
