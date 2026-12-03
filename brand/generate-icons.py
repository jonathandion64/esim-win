#!/usr/bin/env python3
"""
Generate the esim.win brand icon at all required sizes.

Produces (relative to repo root):
- favicon.svg       — vector master (used as <link rel="icon" type="image/svg+xml">)
- favicon.ico       — multi-resolution ICO (16, 32, 48 px) for legacy browsers
- favicon-48.png    — 48×48 PNG (Google's minimum favicon size for ads)
- favicon-192.png   — 192×192 PNG (Android home-screen icon, PWA standard)
- favicon-512.png   — 512×512 PNG (high-DPI displays, PWA standard)
- apple-touch-icon.png — 180×180 PNG for iOS

Design:
- Gold-gradient SIM card with a notched top-right corner
- 2x2 rounded-square chip pattern in ink (#111B24) (forms a plus via the gaps)
- Four gold circuit traces extending out the left side, each ending
  in a small filled dot

Run:
    python3 brand/generate-icons.py

This script is the SINGLE SOURCE OF TRUTH for the icon. Re-run it after
any design change. Don't hand-edit the output files.
"""

from __future__ import annotations
import os
from pathlib import Path
from PIL import Image, ImageDraw

# ---------------------------------------------------------------------------
# Canonical design — defined in viewBox-style coordinates (256x256 units).
# All raster sizes scale from this single design.
# ---------------------------------------------------------------------------

VIEWBOX = 256

# Brand gradient stops (top-left → bottom-right)
GRADIENT_START = (216, 178, 74)   # #d8b24a (eSIM.win chip gold)
GRADIENT_END   = (180, 140, 34)   # #b48c22

# SIM card body — rounded with a notched top-right corner.
# Path described as a sequence of points; rounded corners handled by Pillow.
CARD_RECT = (88, 40, 224, 224)   # left, top, right, bottom
CARD_RADIUS = 20
NOTCH_DEPTH = 24                  # how far the corner is cut inward

# 2x2 chip pattern (white rounded squares)
CHIP_RECTS = [
    (120, 100, 152, 132),
    (160, 100, 192, 132),
    (120, 140, 152, 172),
    (160, 140, 192, 172),
]
CHIP_RADIUS = 4

# Trace lines extending out the left side: (x_start, y_center, length)
TRACES = [
    (50,  91,  44),   # short, top
    (24,  125, 70),   # longest
    (38,  159, 56),   # medium
    (62,  193, 32),   # shortest, bottom
]
TRACE_THICKNESS = 10
TRACE_DOT_RADIUS = 7


# ---------------------------------------------------------------------------
# SVG output — the vector master.
# ---------------------------------------------------------------------------

def build_svg() -> str:
    """Return the SVG document as a string."""
    chips = "\n    ".join(
        f'<rect x="{x0}" y="{y0}" width="{x1-x0}" height="{y1-y0}" rx="{CHIP_RADIUS}" fill="#111B24"/>'
        for x0, y0, x1, y1 in CHIP_RECTS
    )

    traces = "\n    ".join(
        # Each trace: a rounded rectangle + an end-cap circle
        f'<rect x="{x}" y="{y - TRACE_THICKNESS/2}" width="{length}" height="{TRACE_THICKNESS}" rx="{TRACE_THICKNESS/2}"/>\n    '
        f'<circle cx="{x}" cy="{y}" r="{TRACE_DOT_RADIUS}"/>'
        for x, y, length in TRACES
    )

    # SIM card body — rounded rect with a notched corner top-right.
    # Path moves clockwise from top-left.
    l, t, r, b = CARD_RECT
    rad = CARD_RADIUS
    notch = NOTCH_DEPTH
    card_path = (
        f"M {l+rad} {t} "
        f"L {r-notch} {t} "
        f"L {r} {t+notch} "
        f"L {r} {b-rad} "
        f"Q {r} {b} {r-rad} {b} "
        f"L {l+rad} {b} "
        f"Q {l} {b} {l} {b-rad} "
        f"L {l} {t+rad} "
        f"Q {l} {t} {l+rad} {t} "
        f"Z"
    )

    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {VIEWBOX} {VIEWBOX}" fill="none">
  <defs>
    <linearGradient id="b" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="rgb({GRADIENT_START[0]},{GRADIENT_START[1]},{GRADIENT_START[2]})"/>
      <stop offset="100%" stop-color="rgb({GRADIENT_END[0]},{GRADIENT_END[1]},{GRADIENT_END[2]})"/>
    </linearGradient>
  </defs>
  <path d="{card_path}" fill="url(#b)"/>
  <g>
    {chips}
  </g>
  <g fill="url(#b)">
    {traces}
  </g>
</svg>
'''


# ---------------------------------------------------------------------------
# Raster output — render the same design via Pillow at each target size.
# Pillow doesn't render SVG directly, so we redraw using the same coords.
# ---------------------------------------------------------------------------

def render_png(size: int) -> Image.Image:
    """Render the icon at `size`×`size` pixels using Pillow primitives."""
    scale = size / VIEWBOX
    # Render at 4× then downsample for crisper anti-aliasing.
    ss = 4
    canvas = Image.new("RGBA", (size * ss, size * ss), (0, 0, 0, 0))
    draw = ImageDraw.Draw(canvas)

    def s(v: float) -> int:
        """Scale a viewBox coordinate to pixel space (with supersampling)."""
        return round(v * scale * ss)

    # Approximate the gradient with a single midpoint color. SIM card body
    # is small enough at favicon sizes that the gradient reads as flat
    # orange; the SVG keeps the true gradient for big rasters.
    mid = (
        (GRADIENT_START[0] + GRADIENT_END[0]) // 2,
        (GRADIENT_START[1] + GRADIENT_END[1]) // 2,
        (GRADIENT_START[2] + GRADIENT_END[2]) // 2,
    )

    # SIM card body — approximate the notched corner with a rounded rect
    # then mask the corner.
    l, t, r, b = CARD_RECT
    draw.rounded_rectangle(
        (s(l), s(t), s(r), s(b)),
        radius=s(CARD_RADIUS),
        fill=mid,
    )
    # Cut the notch: triangle from (r-notch, t) → (r, t) → (r, t+notch)
    draw.polygon(
        [
            (s(r - NOTCH_DEPTH), s(t)),
            (s(r) + 1, s(t)),
            (s(r) + 1, s(t + NOTCH_DEPTH)),
        ],
        fill=(0, 0, 0, 0),
    )
    # Re-draw the diagonal edge of the notch so it's a clean angle, not stepped.
    # We draw a thin orange line along the diagonal.
    draw.line(
        [
            (s(r - NOTCH_DEPTH), s(t)),
            (s(r), s(t + NOTCH_DEPTH)),
        ],
        fill=mid,
        width=max(1, ss),
    )

    # Chips (white rounded squares)
    for x0, y0, x1, y1 in CHIP_RECTS:
        draw.rounded_rectangle(
            (s(x0), s(y0), s(x1), s(y1)),
            radius=s(CHIP_RADIUS),
            fill=(17, 27, 36, 255),
        )

    # Traces with end-cap dots
    for x, y, length in TRACES:
        # Horizontal rounded bar
        draw.rounded_rectangle(
            (
                s(x),
                s(y - TRACE_THICKNESS / 2),
                s(x + length),
                s(y + TRACE_THICKNESS / 2),
            ),
            radius=s(TRACE_THICKNESS / 2),
            fill=mid,
        )
        # End-cap dot at the LEFT edge
        draw.ellipse(
            (
                s(x - TRACE_DOT_RADIUS),
                s(y - TRACE_DOT_RADIUS),
                s(x + TRACE_DOT_RADIUS),
                s(y + TRACE_DOT_RADIUS),
            ),
            fill=mid,
        )

    return canvas.resize((size, size), Image.LANCZOS)


# ---------------------------------------------------------------------------
# Main — write all output files relative to the repo root.
# ---------------------------------------------------------------------------

def main() -> None:
    repo_root = Path(__file__).resolve().parent.parent
    print(f"Writing icons to {repo_root}/")

    # SVG master
    svg_path = repo_root / "favicon.svg"
    svg_path.write_text(build_svg())
    print(f"  ✓ {svg_path.name}")

    # PNG variants
    sizes = {
        "favicon-48.png": 48,
        "favicon-192.png": 192,
        "favicon-512.png": 512,
        "apple-touch-icon.png": 180,
    }
    for name, size in sizes.items():
        img = render_png(size)
        out = repo_root / name
        img.save(out, "PNG", optimize=True)
        print(f"  ✓ {name} ({size}×{size})")

    # ICO — bundle 16, 32, 48 inside a single .ico
    ico_sizes = [(16, 16), (32, 32), (48, 48)]
    ico_imgs = [render_png(s).convert("RGBA") for s, _ in ico_sizes]
    ico_path = repo_root / "favicon.ico"
    ico_imgs[0].save(
        ico_path,
        format="ICO",
        sizes=ico_sizes,
        append_images=ico_imgs[1:],
    )
    print(f"  ✓ favicon.ico (16, 32, 48)")

    print("Done.")


if __name__ == "__main__":
    main()
