import re
from xml.etree import ElementTree as ET

import pytest

from tools import build_artwork, build_data


def test_readme_stats_update_only_the_generated_block():
    before = "Introduction\n<!-- stats:start -->"
    after = "<!-- stats:end -->\nMore text\n"
    old = before + "\n\nold counts\n\n" + after
    updated = build_data.readme_stats(old, 1234, 456, 78)
    assert updated.startswith(before) and updated.endswith(after)
    assert "old counts" not in updated
    for label in ("**1.234** kaidah", "**456** istilah", "**78** preset"):
        assert label in updated
    assert build_data.readme_stats(updated, 1234, 456, 78) == updated
    assert "**79** preset" in build_data.readme_stats(updated, 1234, 456, 79)
    for broken in (before, after + before, old + old):
        with pytest.raises(ValueError, match="stats block"):
            build_data.readme_stats(broken, 1, 2, 3)


def test_readme_artwork_is_current():
    root = build_data.ROOT
    readme = (root / "README.md").read_text(encoding="utf-8")
    paths = {build_artwork.ASSETS / name for name in build_artwork.SOURCES}
    for path, expected in build_artwork.variants():
        assert path.read_text(encoding="utf-8") == expected, "Run python -m tools.build_artwork --write"
        paths.add(path)
    linked = re.findall(r'(?:src|srcset)="(assets/[^"]+)"', readme)
    assert {root / link for link in linked} == paths
    for path in paths:
        svg = ET.parse(path).getroot()
        assert svg.findtext("{*}title") and svg.findtext("{*}desc")
        assert int(svg.get("width")) == (800 if "-mobile" in path.stem else 1600)
