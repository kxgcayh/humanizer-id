"""CLI options and editorial presets. Profiles never enable file writes."""
import argparse
from .unsia import CITATION_STYLES, IDS
from dataclasses import dataclass


@dataclass(frozen=True)
class Profile:
    preset: str
    checks: tuple[str, ...]


PROFILES = {
    "proofread": Profile("umum", ("cek_tanda_baca",)),
    "academic": Profile("akademik", ("cek_sitasi", "cek_miring", "cek_tanda_baca", "cek_wacana", "score")),
    "essay": Profile("jurnalistik", ("cek_wacana",)),
    "business": Profile("dinas", ("cek_wacana", "cek_tanda_baca")),
}


def parse_options(args, presets):
    parser = argparse.ArgumentParser(prog="humanizer-id", allow_abbrev=False)
    parser.add_argument("file", nargs="?")
    modes = parser.add_mutually_exclusive_group()
    for name in ("demo", "fix", "report", "extract"):
        modes.add_argument("--" + name, action="store_true")
    parser.add_argument("--write", "-w", action="store_true")
    for name in ("compact", "diff", "json", "cek-sitasi", "cek-miring", "cek-tanda-baca",
                 "cek-wacana", "score"):
        parser.add_argument("--" + name, action="store_true")
    parser.add_argument("--only")
    parser.add_argument("--top", type=int)
    parser.add_argument("--preset", choices=presets, type=str.lower)
    parser.add_argument("--kampus", type=str.lower)
    parser.add_argument("--citation-style", choices=CITATION_STYLES)
    parser.add_argument("--requirements", metavar="FILE.json")
    parser.add_argument("--profile", choices=PROFILES)
    parser.add_argument("--compare", metavar="ORIGINAL")
    options = parser.parse_args(args)
    if options.demo == bool(options.file):
        parser.error("Pilih satu berkas atau --demo.")
    if options.top is not None and options.top < 1:
        parser.error("--top membutuhkan angka positif.")
    if options.only is not None:
        options.only = {p.strip().upper() for p in options.only.split(",")}
        if not options.only <= {"HIGH", "MEDIUM", "LOW"}:
            parser.error("--only menerima HIGH, MEDIUM, LOW.")
    if (options.write or options.diff) and not options.fix:
        parser.error("--write dan --diff memerlukan --fix.")
    if (options.json and options.report) or ((options.json or options.compare) and (options.fix or options.extract or options.demo)):
        parser.error("--json dan --compare hanya tersedia untuk audit berkas.")
    if options.fix and any(getattr(options, key) for key in PROFILES["academic"].checks):
        parser.error("Jalankan pemeriksaan terpisah dari --fix.")
    if options.requirements and options.kampus not in IDS:
        parser.error("--requirements memerlukan preset UNSIA.")
    if (options.requirements or options.citation_style) and (options.demo or options.fix or options.extract):
        parser.error("Gunakan --requirements dan --citation-style untuk audit berkas.")
    if options.profile:
        profile = PROFILES[options.profile]
        options.preset = options.preset or profile.preset
        if not options.fix:
            for key in profile.checks:
                setattr(options, key, True)
            options.compact = True
    if options.kampus in IDS:
        options.preset = options.preset or "akademik"
        options.compact = True
    options.preset = options.preset or "umum"
    return options
