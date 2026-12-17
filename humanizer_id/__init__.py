"""Humanizer ID: mesin editorial bahasa Indonesia berbasis 1.100 kaidah preskriptif."""

__version__ = "3.0.0"

from .academic import check_citations, check_italic_foreign, check_punctuation_conjunctions, compute_readiness_score  # noqa: F401
from .audit import audit_text  # noqa: F401
from .engine import fix_text, review_text   # noqa: F401
from .readers import read_document  # noqa: F401
from .report import tulis_laporan, render_laporan, klasifikasi_prioritas  # noqa: F401
from .discourse import check_discourse, rhythm  # noqa: F401
from .integrity import compare_texts  # noqa: F401
