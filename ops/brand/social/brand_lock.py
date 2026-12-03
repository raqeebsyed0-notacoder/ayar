#!/usr/bin/env python3
"""Ayar brand lock — one logo size and one position on every 2000x2000 asset.

Founder ruling 2026-12-03, refined after he marked the paper card "completely accurate":
the mark sits bottom-right at a fixed size, the source line sits directly under it,
right-aligned to the same edge, and the site url sits at the bottom-left on the same
baseline. Every card imports this; no card sets its own geometry.

Canvas reference on a 2000x2000 asset:
    mark    x 1563..1863   y 1587..1777   (300 x 190)
    source  right 1863     y 1799..1885
    url     left   137     y 1851..1885
"""
from __future__ import annotations

import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parents[3]

# --- the lock (do not vary per card) ---------------------------------------
CANVAS = 2000
LOGO_WIDTH = 300        # element width, px
INSET_X = 136           # band inset from both canvas edges
BAND_BOTTOM = 115       # px from the canvas bottom to the band's baseline
GAP = 22                # px between the mark and the source row
SRC_SIZE = 26
SRC_LINE = 43           # px, gives the 86px two-line block
URL_SIZE = 26.5

SOURCE_HTML = (
    "<b>المصدر:</b> معيار عيار <bdi>v0.1</bdi> · ١ ديسمبر ٢٠٢٦<br>"
    "أرقام منشورة، ليست تشغيلاً من عيار. لا درجة بدون مصدر وتاريخ."
)
SITE_URL = "ayar-orpin.vercel.app"

SIGNATURE_CSS = f"""
  /* direction:rtl pins the band: the mark stays bottom-right and the url bottom-left
     even on an LTR (English) page. The band never mirrors. */
  .ayar-sig {{ position:absolute; right:{INSET_X}px; left:{INSET_X}px; bottom:{BAND_BOTTOM}px;
              display:flex; flex-direction:column; align-items:flex-start; gap:{GAP}px; z-index:9;
              direction:rtl; }}
  .ayar-sig .sig-mark {{ width:{LOGO_WIDTH}px; }}
  .ayar-sig .sig-mark svg {{ width:100%; height:auto; display:block; }}
  .ayar-sig .sig-row {{ width:100%; display:flex; justify-content:space-between;
              align-items:flex-end; gap:40px; }}
  .ayar-sig .sig-src {{ font-size:{SRC_SIZE}px; line-height:{SRC_LINE}px; text-align:right; }}
  .ayar-sig .sig-src b {{ font-weight:600; }}
  .ayar-sig .sig-url {{ font-family:'IBM Plex Mono','DejaVu Sans Mono',monospace;
              direction:ltr; unicode-bidi:isolate; font-size:{URL_SIZE}px;
              letter-spacing:.09em; white-space:nowrap; }}
  .ayar-sig.sig-light .sig-src {{ color:#5f6a64; }}
  .ayar-sig.sig-light .sig-src b {{ color:#33403b; }}
  .ayar-sig.sig-light .sig-url {{ color:#8a948e; }}
  .ayar-sig.sig-dark .sig-src {{ color:rgba(244,241,232,.72); }}
  .ayar-sig.sig-dark .sig-src b {{ color:rgba(244,241,232,.94); }}
  .ayar-sig.sig-dark .sig-url {{ color:rgba(244,241,232,.70); }}
"""


def _logo(dark: bool) -> str:
    name = "ayar-logo-light.svg" if dark else "ayar-logo.svg"
    raw = (ROOT / "site/static" / name).read_text(encoding="utf-8")
    return re.sub(r"<\?xml[^>]*\?>", "", raw).strip()


def signature(dark: bool, source_html: str = SOURCE_HTML, site_url: str = SITE_URL) -> str:
    """The fixed band: mark bottom-right, source under it, url bottom-left. Same on every card."""
    return (
        f'<div class="ayar-sig {"sig-dark" if dark else "sig-light"}">'
        f'<div class="sig-mark">{_logo(dark)}</div>'
        f'<div class="sig-row">'
        f'<div class="sig-src">{source_html}</div>'
        f'<div class="sig-url">{site_url}</div>'
        f"</div></div>"
    )
