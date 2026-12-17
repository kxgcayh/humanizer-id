"""Derive dark and stacked README illustrations from the editable light SVGs."""
import argparse
from pathlib import Path
from xml.etree import ElementTree as ET

ASSETS = Path(__file__).resolve().parents[1] / "assets"
SOURCES = ("banner-light.svg", "compare/before-after-light.svg")
DARK = {
    "#faf7f0": "#191a20",  # paper
    "#201d1a": "#faf7f0",  # ink
    "#bd2134": "#ff7983",  # proofreader's marks
    "#ac1b30": "#941c33",  # example panel
}


def stacked(svg):
    """Place the second of two equal-width panels below the first."""
    root = ET.fromstring(svg, parser=ET.XMLParser(target=ET.TreeBuilder(insert_comments=True)))
    left, right = root.findall("{*}g")
    width, height = int(root.get("width")) // 2, int(root.get("height"))
    if left.get("transform") or right.get("transform") != f"translate({width} 0)":
        raise ValueError("Expected two side-by-side panels of equal width")
    right.set("transform", f"translate(0 {height})")
    divider = right.find("./*[@id='divider']")
    if divider is not None:
        divider.set("height", divider.get("width"))
        divider.set("width", str(width))
    root.set("viewBox", f"0 0 {width} {height * 2}")
    root.set("width", str(width))
    root.set("height", str(height * 2))
    ET.register_namespace("", "http://www.w3.org/2000/svg")
    return ET.tostring(root, encoding="unicode") + "\n"


def variants():
    for name in SOURCES:
        source = ASSETS / name
        light = source.read_text(encoding="utf-8")
        dark = light
        for old, new in DARK.items():
            dark = dark.replace(old, new)
        for theme, svg in (("light", light), ("dark", dark)):
            path = source.with_name(source.name.replace("light", theme))
            if theme == "dark":
                yield path, svg
            yield path.with_stem(path.stem + "-mobile"), stacked(svg)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--write", action="store_true")
    write = cli.parse_args().write
    for path, svg in variants():
        if write:
            path.write_text(svg, encoding="utf-8")
        elif not path.exists() or path.read_text(encoding="utf-8") != svg:
            raise SystemExit(f"Rebuild {path.name} with python -m tools.build_artwork --write")
