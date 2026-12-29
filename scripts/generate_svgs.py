#!/usr/bin/env python3
"""Generate all 50 TRMNL/e-ink optimized HKO weather & warning SVG icons.

Design rules:
  - viewBox="0 0 256 256", optical safe zone [20, 236] x [20, 236].
  - Pure black (#000000) ink on fully transparent background.
  - Zero opaque white fills/strokes in visible artwork (cutouts use <mask> or evenodd)
    so icons work seamlessly on light, gray, dark, and TRMNL `image--adaptive` themes.
  - Zero <text> elements: all CJK (Noto Sans CJK HK Bold) and Latin/numeral
    (Liberation Sans Bold) glyphs are extracted via FreeType (glyph2svg.c) into
    exact vector <path> outlines.
  - Symbol-only wherever clear; bilingual Traditional Chinese + English where text
    disambiguates warning tiers, directions, or subtle atmospheric states.
"""

from __future__ import annotations

import json
import math
import os
import subprocess
import sys
from pathlib import Path
from typing import Dict, List, Tuple

REPO_ROOT = Path(__file__).resolve().parent.parent
SVG_DIR = REPO_ROOT / "svg"
GLYPH2SVG_SRC = Path(__file__).resolve().parent / "glyph2svg.c"
GLYPH2SVG_BIN = Path("/tmp/hko_glyph2svg")

CJK_FONT = "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc"
CJK_FAMILY = "Noto Sans CJK HK"
LATIN_FONT = "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"
LATIN_FAMILY = "Liberation Sans"

SIZE = 256
SW = 15.0  # Canonical primary outline stroke width (TRMNL 1-bit safe at 48-64px)

_GLYPH_CACHE: Dict[Tuple[str, str], dict] = {}


def ensure_glyph2svg() -> Path:
    if (
        not GLYPH2SVG_BIN.exists()
        or GLYPH2SVG_BIN.stat().st_mtime < GLYPH2SVG_SRC.stat().st_mtime
    ):
        cflags = subprocess.check_output(
            ["pkg-config", "--cflags", "--libs", "freetype2"], text=True
        ).split()
        cmd = ["gcc", "-O2", str(GLYPH2SVG_SRC), *cflags, "-o", str(GLYPH2SVG_BIN)]
        subprocess.check_call(cmd)
    return GLYPH2SVG_BIN


def fetch_glyphs(font_path: str, family: str, text: str) -> dict:
    key = (family, text)
    if key not in _GLYPH_CACHE:
        binary = ensure_glyph2svg()
        out = subprocess.check_output(
            [str(binary), font_path, family, text], text=True
        )
        _GLYPH_CACHE[key] = json.loads(out)
    return _GLYPH_CACHE[key]


def text_path_group(
    text: str,
    cx: float,
    cy: float,
    height: float | None = None,
    max_width: float | None = None,
    font_kind: str = "latin",
    tracking: float = 0.03,
    extra_stroke: float = 0.0,
    fill: str = "#000000",
    align: str = "center",
    anchor_x: float | None = None,
    anchor_y: float | None = None,
    vertical_gap: float | None = None,
) -> Tuple[str, Tuple[float, float, float, float]]:
    """Return (<g> SVG fragment, tight bbox (x0,y0,x1,y1)) for outlined text.

    Positioned using exact tight outline bounding boxes so text centers optically
    with millimeter precision.
    """
    if font_kind == "cjk":
        data = fetch_glyphs(CJK_FONT, CJK_FAMILY, text)
    else:
        data = fetch_glyphs(LATIN_FONT, LATIN_FAMILY, text)

    upem = data["units_per_em"]
    glyphs = data["glyphs"]

    if vertical_gap is not None:
        # Stack glyphs vertically (e.g. 季 / 候 / 風 in sms)
        y_cursor = 0.0
        placed = []
        max_w = 0.0
        for i, g in enumerate(glyphs):
            bx0, by0, bx1, by1 = g["bbox"]
            gw = (bx1 - bx0) / upem
            gh = (by1 - by0) / upem
            max_w = max(max_w, gw)
            placed.append((g, - (bx0 + bx1) / (2 * upem), y_cursor - by0 / upem))
            y_cursor += gh + (vertical_gap if i < len(glyphs) - 1 else 0.0)
        raw_x0, raw_x1 = -max_w / 2, max_w / 2
        raw_y0, raw_y1 = 0.0, y_cursor
    else:
        x_cursor = 0.0
        placed = []
        min_x = 1e9
        max_x = -1e9
        min_y = 1e9
        max_y = -1e9
        for i, g in enumerate(glyphs):
            bx0, by0, bx1, by1 = g["bbox"]
            adv = g["advance"] / upem
            if g["d"]:
                gx0 = x_cursor + bx0 / upem
                gx1 = x_cursor + bx1 / upem
                gy0 = by0 / upem
                gy1 = by1 / upem
                min_x = min(min_x, gx0)
                max_x = max(max_x, gx1)
                min_y = min(min_y, gy0)
                max_y = max(max_y, gy1)
                placed.append((g, x_cursor, 0.0))
            x_cursor += adv + (tracking if i < len(glyphs) - 1 else 0.0)
        raw_x0, raw_y0, raw_x1, raw_y1 = min_x, min_y, max_x, max_y

    raw_w = max(raw_x1 - raw_x0, 1e-6)
    raw_h = max(raw_y1 - raw_y0, 1e-6)

    scale_h = (height / raw_h) if height is not None else 1e9
    scale_w = (max_width / raw_w) if max_width is not None else 1e9
    scale = min(scale_h, scale_w)
    if scale == 1e9:
        scale = 40.0

    scaled_w = raw_w * scale
    scaled_h = raw_h * scale

    if anchor_x is not None:
        if align == "left":
            tx = anchor_x - raw_x0 * scale
        elif align == "right":
            tx = anchor_x - raw_x1 * scale
        else:
            tx = anchor_x - ((raw_x0 + raw_x1) / 2.0) * scale
    else:
        tx = cx - ((raw_x0 + raw_x1) / 2.0) * scale

    if anchor_y is not None:
        if align == "top":
            ty = anchor_y - raw_y0 * scale
        else:
            ty = anchor_y - ((raw_y0 + raw_y1) / 2.0) * scale
    else:
        ty = cy - ((raw_y0 + raw_y1) / 2.0) * scale

    u_scale = scale / upem
    parts = []
    for g, ox, oy in placed:
        if not g["d"]:
            continue
        gx = tx + ox * scale
        gy = ty + oy * scale
        parts.append(
            f'<path transform="translate({gx:.2f},{gy:.2f}) scale({u_scale:.5f})" d="{g["d"]}"/>'
        )

    attrs = f'fill="{fill}"'
    if extra_stroke > 0:
        attrs += (
            f' stroke="{fill}" stroke-width="{extra_stroke:.2f}"'
            f' stroke-linejoin="round" paint-order="stroke fill"'
        )
    svg = f"<g {attrs}>" + "".join(parts) + "</g>"
    bbox = (
        tx + raw_x0 * scale - extra_stroke / 2,
        ty + raw_y0 * scale - extra_stroke / 2,
        tx + raw_x1 * scale + extra_stroke / 2,
        ty + raw_y1 * scale + extra_stroke / 2,
    )
    return svg, bbox


def inline_mixed_row(
    segments: List[Tuple[str, str, float]],
    cx: float,
    cy: float,
    target_h: float,
    max_width: float,
    gap: float = 8.0,
    fill: str = "#000000",
    extra_cjk_stroke: float = 0.0,
    extra_latin_stroke: float = 0.0,
) -> str:
    """Render mixed Latin + CJK segments optically baseline/center aligned on one row."""
    rendered = []
    total_w = 0.0
    for text, kind, rel_h in segments:
        es = extra_cjk_stroke if kind == "cjk" else extra_latin_stroke
        svg, (x0, y0, x1, y1) = text_path_group(
            text, 0, 0, height=target_h * rel_h, font_kind=kind, tracking=0.04, extra_stroke=es, fill=fill
        )
        w = x1 - x0
        rendered.append((svg, x0, y0, x1, y1, w))
        total_w += w
    total_w += gap * (len(segments) - 1)
    fit = min(1.0, max_width / max(total_w, 1e-6))

    x_cur = -(total_w * fit) / 2.0
    out = []
    for svg, x0, y0, x1, y1, w in rendered:
        sw = w * fit
        yc = ((y0 + y1) / 2.0) * fit
        dx = x_cur - x0 * fit
        dy = -yc
        out.append(f'<g transform="translate({dx:.2f},{dy:.2f}) scale({fit:.5f})">{svg}</g>')
        x_cur += sw + gap * fit
    return f'<g transform="translate({cx:.2f},{cy:.2f})">' + "".join(out) + "</g>"


# ---------------------------------------------------------------------------
# Geometric primitives & exact circle-union cloud builder
# ---------------------------------------------------------------------------

def circle_intersect_upper(
    x1: float, y1: float, r1: float, x2: float, y2: float, r2: float
) -> Tuple[float, float]:
    """Return the upper (smaller Y in SVG coords) intersection of two circles."""
    dx = x2 - x1
    dy = y2 - y1
    d = math.hypot(dx, dy)
    a = (r1 * r1 - r2 * r2 + d * d) / (2 * d)
    h = math.sqrt(max(0.0, r1 * r1 - a * a))
    xm = x1 + a * dx / d
    ym = y1 + a * dy / d
    rx = -dy * h / d
    ry = dx * h / d
    p1 = (xm + rx, ym + ry)
    p2 = (xm - rx, ym - ry)
    return p1 if p1[1] < p2[1] else p2


def cloud_path(cx: float, by: float, scale: float = 1.0) -> str:
    """Canonical mathematically tangent-smooth 3-lobe cumulus cloud.

    Local coords before transform: width ~190 (-95..95), height ~114 (-114..0),
    flat baseline at y = 0.
    """
    xl, yl, rl = -53.0, -37.0, 37.0
    xc, yc, rc = 2.0, -64.0, 49.0
    xr, yr, rr = 55.0, -37.0, 37.0

    p_lc = circle_intersect_upper(xl, yl, rl, xc, yc, rc)
    p_cr = circle_intersect_upper(xc, yc, rc, xr, yr, rr)

    def tr(x: float, y: float) -> Tuple[float, float]:
        return cx + x * scale, by + y * scale

    b_l = tr(xl, 0.0)
    b_r = tr(xr, 0.0)
    q_lc = tr(*p_lc)
    q_cr = tr(*p_cr)
    return (
        f"M{b_l[0]:.2f} {b_l[1]:.2f} "
        f"A{rl*scale:.2f} {rl*scale:.2f} 0 0 1 {q_lc[0]:.2f} {q_lc[1]:.2f} "
        f"A{rc*scale:.2f} {rc*scale:.2f} 0 0 1 {q_cr[0]:.2f} {q_cr[1]:.2f} "
        f"A{rr*scale:.2f} {rr*scale:.2f} 0 0 1 {b_r[0]:.2f} {b_r[1]:.2f} Z"
    )


def cloud_outline(cx: float, by: float, scale: float = 1.0, sw: float = SW) -> str:
    d = cloud_path(cx, by, scale)
    return (
        f'<path d="{d}" fill="none" stroke="#000000" stroke-width="{sw:.2f}" '
        f'stroke-linejoin="round" stroke-linecap="round"/>'
    )


def cloud_mask_cutout(
    cx: float, by: float, scale: float = 1.0, sw: float = SW, halo: float = 11.0
) -> str:
    """Black shape for SVG <mask> that carves out cloud interior + clean gap halo."""
    d = cloud_path(cx, by, scale)
    return (
        f'<path d="{d}" fill="#000000" stroke="#000000" '
        f'stroke-width="{sw + 2 * halo:.2f}" stroke-linejoin="round" stroke-linecap="round"/>'
    )


def screentone_dots_group(
    clip_id: str,
    clip_path_d: str,
    dx: float = 24.0,
    dy: float = 12.0,
    r: float = 5.3,
) -> Tuple[str, str]:
    """Return (defs_clippath, dot_group) with staggered 45° manga screentone dots."""
    dots = []
    row = 0
    y = 0.0
    while y <= 256.0:
        x_start = (dx / 2.0) if (row % 2 == 1) else 0.0
        x = x_start
        while x <= 256.0:
            dots.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r:.2f}"/>')
            x += dx
        y += dy
        row += 1
    clip_def = f'<clipPath id="{clip_id}"><path d="{clip_path_d}"/></clipPath>'
    group = (
        f'<g clip-path="url(#{clip_id})">'
        f'<g fill="#000000">'
        + "".join(dots)
        + "</g></g>"
    )
    return clip_def, group


def sun_svg(
    cx: float,
    cy: float,
    r: float = 46.0,
    ray_in: float = 72.0,
    ray_out: float = 96.0,
    sw: float = SW,
    n_rays: int = 8,
    filled: bool = False,
    ray_angles_deg: List[float] | None = None,
) -> str:
    parts = []
    if filled:
        parts.append(f'<circle cx="{cx:.2f}" cy="{cy:.2f}" r="{r:.2f}" fill="#000000"/>')
    else:
        parts.append(
            f'<circle cx="{cx:.2f}" cy="{cy:.2f}" r="{r:.2f}" fill="none" '
            f'stroke="#000000" stroke-width="{sw:.2f}"/>'
        )
    angles = (
        ray_angles_deg
        if ray_angles_deg is not None
        else [i * 360.0 / n_rays for i in range(n_rays)]
    )
    for deg in angles:
        rad = math.radians(deg)
        x1 = cx + math.cos(rad) * ray_in
        y1 = cy + math.sin(rad) * ray_in
        x2 = cx + math.cos(rad) * ray_out
        y2 = cy + math.sin(rad) * ray_out
        parts.append(
            f'<line x1="{x1:.2f}" y1="{y1:.2f}" x2="{x2:.2f}" y2="{y2:.2f}" '
            f'stroke="#000000" stroke-width="{sw:.2f}" stroke-linecap="round"/>'
        )
    return "".join(parts)


def star_path(
    cx: float, cy: float, r_out: float, r_in: float | None = None, rot_deg: float = -90.0
) -> str:
    if r_in is None:
        r_in = r_out * 0.42
    pts = []
    for i in range(10):
        ang = math.radians(rot_deg + i * 36.0)
        r = r_out if i % 2 == 0 else r_in
        pts.append(f"{cx + r * math.cos(ang):.2f} {cy + r * math.sin(ang):.2f}")
    return "M" + " L".join(pts) + " Z"


def crescent_path(cx: float, cy: float, r: float, thickness_frac: float, facing: str = "right") -> str:
    """Create crisp geometric crescent using exact circular arcs (no flat 'D' edge!).

    facing='right': waxing moon (convex bulge on right, concave curve on left).
    facing='left': waning moon (mirror).
    thickness_frac controls crescent belly width: 0.25=thin, 0.45=thick.
    """
    # Inner circle shifted horizontally to carve a graceful circular crescent.
    # For thickness = t * 2r at equator:
    # Let outer circle be (0,0,r). Put cusps at angle +/- 82 deg (y_c = +-0.99r? No, wider cusps look sharper!)
    # Use outer circle (0,0,r) and inner circle centered at (d, 0) with radius ri = sqrt(d^2 + yc^2).
    # Actually simplest exact intersection:
    # Cusps at (0, -yc) and (0, +yc) where yc = r * 0.94, xc = -r * sqrt(1-0.94^2) if right-facing.
    # Better: shift inner circle center to (-dx, 0) and let it pass through (xc, +-yc)!
    # Equator gap on convex right side is r; inner equator point is at (-dx + ri).
    # So belly thickness w = r - (-dx + ri) = r + dx - ri.
    yc = r * 0.93
    xc = -r * 0.36  # slightly past vertical centerline for dramatic horn curve
    # Normalize cusps onto outer circle
    n = math.hypot(xc, yc)
    xc, yc = xc * r / n, yc * r / n
    # Choose inner circle center x_i so equator point matches desired thickness_frac
    # Inner circle passes through (xc, yc) and (x_eq, 0) where x_eq = r * (1 - 2 * thickness_frac)
    x_eq = r * (1.0 - 2.0 * thickness_frac)
    # Center (ci, 0) equidistant from (xc, yc) and (x_eq, 0):
    # (xc - ci)^2 + yc^2 = (x_eq - ci)^2  =>  xc^2 + yc^2 - x_eq^2 = 2 * ci * (xc - x_eq)
    denom = 2.0 * (xc - x_eq)
    if abs(denom) < 1e-4:
        ci = -r * 100.0
    else:
        ci = (r * r - x_eq * x_eq) / denom
    ri = abs(x_eq - ci)

    if facing == "right":
        p_top = (cx + xc, cy - yc)
        p_bot = (cx + xc, cy + yc)
        outer = f"M{p_top[0]:.2f} {p_top[1]:.2f} A{r:.2f} {r:.2f} 0 1 1 {p_bot[0]:.2f} {p_bot[1]:.2f}"
        # Sweep inner arc from bottom to top curving through (cx + x_eq, cy)
        sweep = 0 if ci < x_eq else 1
        inner = f"A{ri:.2f} {ri:.2f} 0 0 {sweep} {p_top[0]:.2f} {p_top[1]:.2f} Z"
    else:
        p_top = (cx - xc, cy - yc)
        p_bot = (cx - xc, cy + yc)
        outer = f"M{p_top[0]:.2f} {p_top[1]:.2f} A{r:.2f} {r:.2f} 0 1 0 {p_bot[0]:.2f} {p_bot[1]:.2f}"
        sweep = 1 if ci < x_eq else 0
        inner = f"A{ri:.2f} {ri:.2f} 0 0 {sweep} {p_top[0]:.2f} {p_top[1]:.2f} Z"
    return outer + " " + inner


def moon_with_craters(cx: float, cy: float, r: float, sw: float = SW) -> str:
    """Clean simple full moon outline (no inner crater circles)."""
    return f'<circle cx="{cx:.2f}" cy="{cy:.2f}" r="{r:.2f}" fill="none" stroke="#000000" stroke-width="{sw:.2f}"/>'


def teardrop_path(cx: float, cy: float, size: float, tilt_deg: float = 28.0) -> str:
    """Crisp teardrop centered roughly at (cx, cy), pointing upper-right when tilted."""
    r = size * 0.36
    yb = size * 0.24
    yt = -size * 0.68
    d = (
        f"M0 {yt:.2f} "
        f"C{r*0.6:.2f} {yt+size*0.30:.2f} {r:.2f} {yb-r*0.4:.2f} {r:.2f} {yb:.2f} "
        f"A{r:.2f} {r:.2f} 0 1 1 {-r:.2f} {yb:.2f} "
        f"C{-r:.2f} {yb-r*0.4:.2f} {-r*0.6:.2f} {yt+size*0.30:.2f} 0 {yt:.2f} Z"
    )
    return f'<path transform="translate({cx:.2f},{cy:.2f}) rotate({tilt_deg:.1f})" d="{d}"/>'


def rain_streak(x1: float, y1: float, length: float, angle_deg: float = 110.0, sw: float = 14.0) -> str:
    rad = math.radians(angle_deg)
    x2 = x1 + math.cos(rad) * length
    y2 = y1 + math.sin(rad) * length
    return (
        f'<line x1="{x1:.2f}" y1="{y1:.2f}" x2="{x2:.2f}" y2="{y2:.2f}" '
        f'stroke="#000000" stroke-width="{sw:.2f}" stroke-linecap="round"/>'
    )


def thermometer_svg(
    cx: float = 76.0,
    mercury_top_y: float = 64.0,
    sw: float = 14.0,
    stem_hw: float = 21.0,
    bulb_r: float = 42.0,
) -> str:
    """Canonical open thermometer outline with solid bulb & variable mercury level."""
    stem_top_y = 48.0
    bulb_cy = 178.0
    dy_j = math.sqrt(bulb_r * bulb_r - stem_hw * stem_hw)
    jy = bulb_cy - dy_j
    d = (
        f"M{cx - stem_hw:.2f} {jy:.2f} "
        f"L{cx - stem_hw:.2f} {stem_top_y:.2f} "
        f"A{stem_hw:.2f} {stem_hw:.2f} 0 0 1 {cx + stem_hw:.2f} {stem_top_y:.2f} "
        f"L{cx + stem_hw:.2f} {jy:.2f} "
        f"A{bulb_r:.2f} {bulb_r:.2f} 0 1 1 {cx - stem_hw:.2f} {jy:.2f} Z"
    )
    outline = (
        f'<path d="{d}" fill="none" stroke="#000000" stroke-width="{sw:.2f}" '
        f'stroke-linejoin="round" stroke-linecap="round"/>'
    )
    inner_bulb_r = bulb_r - sw / 2.0 - 13.0
    bulb = f'<circle cx="{cx:.2f}" cy="{bulb_cy:.2f}" r="{max(16.0, inner_bulb_r):.2f}" fill="#000000"/>'
    merc_w = 15.0 if bulb_r >= 40.0 else 13.5
    merc = (
        f'<line x1="{cx:.2f}" y1="{bulb_cy:.2f}" x2="{cx:.2f}" y2="{mercury_top_y:.2f}" '
        f'stroke="#000000" stroke-width="{merc_w:.2f}" stroke-linecap="round"/>'
    )
    return outline + merc + bulb


def thermometer_mask_cutout(
    cx: float = 76.0,
    sw: float = 14.0,
    halo: float = 10.0,
    stem_hw: float = 21.0,
    bulb_r: float = 42.0,
) -> str:
    stem_top_y = 48.0
    bulb_cy = 178.0
    dy_j = math.sqrt(bulb_r * bulb_r - stem_hw * stem_hw)
    jy = bulb_cy - dy_j
    d = (
        f"M{cx - stem_hw:.2f} {jy:.2f} "
        f"L{cx - stem_hw:.2f} {stem_top_y:.2f} "
        f"A{stem_hw:.2f} {stem_hw:.2f} 0 0 1 {cx + stem_hw:.2f} {stem_top_y:.2f} "
        f"L{cx + stem_hw:.2f} {jy:.2f} "
        f"A{bulb_r:.2f} {bulb_r:.2f} 0 1 1 {cx - stem_hw:.2f} {jy:.2f} Z"
    )
    return (
        f'<path d="{d}" fill="#000000" stroke="#000000" '
        f'stroke-width="{sw + 2 * halo:.2f}" stroke-linejoin="round"/>'
    )


def snowflake_svg(cx: float, cy: float, r: float = 48.0, sw: float = 10.0) -> str:
    """Crisp symmetrical 6-pointed geometric snowflake."""
    parts = [
        f'<circle cx="{cx:.2f}" cy="{cy:.2f}" r="{r * 0.2:.2f}" fill="none" stroke="#000000" stroke-width="{sw * 0.85:.2f}"/>'
    ]
    for i in range(6):
        ang = math.radians(i * 60.0 - 90.0)
        ca, sa = math.cos(ang), math.sin(ang)
        x0, y0 = cx + ca * r * 0.2, cy + sa * r * 0.2
        x1, y1 = cx + ca * r, cy + sa * r
        parts.append(
            f'<line x1="{x0:.2f}" y1="{y0:.2f}" x2="{x1:.2f}" y2="{y1:.2f}" '
            f'stroke="#000000" stroke-width="{sw:.2f}" stroke-linecap="round"/>'
        )
        bx, by = cx + ca * r * 0.62, cy + sa * r * 0.62
        blen = r * 0.30
        for sgn in (-1, 1):
            ba = ang + sgn * math.radians(52.0)
            parts.append(
                f'<line x1="{bx:.2f}" y1="{by:.2f}" '
                f'x2="{bx + math.cos(ba)*blen:.2f}" y2="{by + math.sin(ba)*blen:.2f}" '
                f'stroke="#000000" stroke-width="{sw * 0.85:.2f}" stroke-linecap="round"/>'
            )
    return "".join(parts)


def make_mask(mask_id: str, cutouts: str) -> str:
    return (
        f'<mask id="{mask_id}" maskUnits="userSpaceOnUse" x="0" y="0" width="256" height="256">'
        f'<rect x="0" y="0" width="256" height="256" fill="#ffffff"/>'
        f"{cutouts}</mask>"
    )


def wrap_svg(body: str, defs: str = "") -> str:
    defs_block = f"<defs>{defs}</defs>" if defs else ""
    return (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<svg xmlns="http://www.w3.org/2000/svg" width="256" height="256" '
        f'viewBox="0 0 {SIZE} {SIZE}">{defs_block}{body}</svg>\n'
    )


# ---------------------------------------------------------------------------
# 29 Weather Condition Icons (pic50 - pic93)
# ---------------------------------------------------------------------------

def build_weather_icons() -> Dict[str, str]:
    icons: Dict[str, str] = {}

    # pic50: Sunny
    icons["pic50"] = wrap_svg(sun_svg(128, 128, r=46, ray_in=72, ray_out=98, sw=16))

    # pic51: Sunny Periods (optically centered, zero ray stubs!)
    c_x, c_y, c_s = 158, 212, 0.72
    s_x, s_y = 104, 122
    m = make_mask("m51", cloud_mask_cutout(c_x, c_y, c_s, sw=15, halo=11))
    sun = sun_svg(s_x, s_y, r=40, ray_in=62, ray_out=80, sw=14,
                  ray_angles_deg=[135, 180, 225, 270, 315, 0, 90])
    body = f'<g mask="url(#m51)">{sun}</g>{cloud_outline(c_x, c_y, c_s, sw=15)}'
    icons["pic51"] = wrap_svg(body, m)

    # pic52: Sunny Intervals (sun tucked between two clouds, optically centered)
    c1 = (84, 108, 0.60)
    c2 = (160, 218, 0.74)
    m = make_mask(
        "m52",
        cloud_mask_cutout(*c1, sw=14, halo=10) + cloud_mask_cutout(*c2, sw=15, halo=10),
    )
    sun = sun_svg(132, 132, r=38, ray_in=58, ray_out=75, sw=13,
                  ray_angles_deg=[270, 315, 0, 135])
    body = (
        f'<g mask="url(#m52)">{sun}</g>'
        f'{cloud_outline(*c1, sw=14)}{cloud_outline(*c2, sw=15)}'
    )
    icons["pic52"] = wrap_svg(body, m)

    # pic53: Sunny Periods with A Few Showers (optically centered inside [20, 236])
    c_x, c_y, c_s = 158, 178, 0.70
    s_x, s_y = 102, 104
    m = make_mask("m53", cloud_mask_cutout(c_x, c_y, c_s, sw=15, halo=10))
    sun = sun_svg(s_x, s_y, r=37, ray_in=57, ray_out=73, sw=14,
                  ray_angles_deg=[135, 180, 225, 270, 315, 90])
    streaks = (
        rain_streak(130, 198, 28, 110, 13)
        + rain_streak(162, 198, 28, 110, 13)
        + rain_streak(194, 198, 28, 110, 13)
    )
    body = f'<g mask="url(#m53)">{sun}</g>{cloud_outline(c_x, c_y, c_s, sw=15)}{streaks}'
    icons["pic53"] = wrap_svg(body, m)

    # pic54: Sunny Intervals with Showers
    c_x, c_y, c_s = 150, 170, 0.79
    s_x, s_y = 100, 104
    m = make_mask("m54", cloud_mask_cutout(c_x, c_y, c_s, sw=15, halo=10))
    sun = sun_svg(s_x, s_y, r=37, ray_in=57, ray_out=73, sw=14,
                  ray_angles_deg=[135, 180, 225, 270, 315])
    streaks = (
        rain_streak(108, 190, 38, 110, 13)
        + rain_streak(140, 190, 25, 110, 13)
        + rain_streak(172, 190, 38, 110, 13)
        + rain_streak(204, 190, 25, 110, 13)
    )
    body = f'<g mask="url(#m54)">{sun}</g>{cloud_outline(c_x, c_y, c_s, sw=15)}{streaks}'
    icons["pic54"] = wrap_svg(body, m)

    # pic60: Cloudy (single bold canonical cumulus cloud)
    icons["pic60"] = wrap_svg(cloud_outline(128, 188, 1.02, sw=16))

    # pic61: Overcast (clean open-outlined 3-cloud cluster, no shadow)
    rear_c = (130, 182, 0.94)
    front1 = (78, 106, 0.54)
    front2 = (172, 220, 0.56)
    m = make_mask(
        "m61",
        cloud_mask_cutout(*front1, sw=14, halo=9) + cloud_mask_cutout(*front2, sw=14, halo=9),
    )
    body = (
        f'<g mask="url(#m61)">{cloud_outline(*rear_c, sw=15)}</g>'
        f'{cloud_outline(*front1, sw=14)}{cloud_outline(*front2, sw=14)}'
    )
    icons["pic61"] = wrap_svg(body, m)

    # pic62: Light Rain (canonical cloud + 4 tilted solid teardrops 2x2)
    drops62 = (
        teardrop_path(90, 180, 26, 26)
        + teardrop_path(168, 180, 26, 26)
        + teardrop_path(78, 216, 26, 26)
        + teardrop_path(156, 216, 26, 26)
    )
    icons["pic62"] = wrap_svg(cloud_outline(128, 146, 0.96, sw=15) + f'<g fill="#000000">{drops62}</g>')

    # pic63: Rain (canonical cloud + 8 tilted solid teardrops, 2 staggered rows of 4)
    drops63 = ""
    for x in (68, 114, 160, 204):
        drops63 += teardrop_path(x, 178, 25, 26)
    for x in (54, 100, 146, 190):
        drops63 += teardrop_path(x, 214, 25, 26)
    icons["pic63"] = wrap_svg(cloud_outline(128, 146, 0.96, sw=15) + f'<g fill="#000000">{drops63}</g>')

    # pic64: Heavy Rain (canonical cloud + 6 bold evenly spaced alternating streaks)
    streaks64 = ""
    for i, x in enumerate((70, 99, 128, 157, 186, 212)):
        length = 64 if i % 2 == 1 else 40
        streaks64 += rain_streak(x, 168, length, 110, 13)
    icons["pic64"] = wrap_svg(cloud_outline(128, 146, 0.96, sw=15) + streaks64)

    # pic65: Thunderstorms (dramatic lightning bolt cutting cloud + balanced streaks)
    bolt_pts = "M124 124 L168 124 L138 162 L170 162 L102 236 L124 178 L94 178 Z"
    m = make_mask(
        "m65",
        f'<path d="{bolt_pts}" fill="#000000" stroke="#000000" stroke-width="20" stroke-linejoin="round"/>',
    )
    streaks65 = (
        rain_streak(64, 160, 38, 110, 12.5)
        + rain_streak(86, 168, 56, 110, 12.5)
        + rain_streak(188, 168, 56, 110, 12.5)
        + rain_streak(210, 160, 38, 110, 12.5)
    )
    body = (
        f'<g mask="url(#m65)">{cloud_outline(128, 140, 0.96, sw=15)}{streaks65}</g>'
        f'<path d="{bolt_pts}" fill="#000000"/>'
    )
    icons["pic65"] = wrap_svg(body, m)

    # pic70: Fine Night (Lunar 1st — central outlined star + 4 solid stars)
    body70 = (
        f'<path d="{star_path(132, 138, 62, 26)}" fill="none" stroke="#000000" '
        f'stroke-width="14" stroke-linejoin="round"/>'
        f'<g fill="#000000">'
        f'<path d="{star_path(68, 64, 28)}"/>'
        f'<path d="{star_path(52, 198, 22)}"/>'
        f'<path d="{star_path(206, 78, 20)}"/>'
        f'<path d="{star_path(216, 210, 14)}"/>'
        f'</g>'
    )
    icons["pic70"] = wrap_svg(body70)

    # pic71: Fine Night (Lunar 2nd-6th — waxing thin crescent, sharp curved horns)
    body71 = (
        f'<path d="{crescent_path(110, 128, 86, 0.23, "right")}" fill="none" '
        f'stroke="#000000" stroke-width="14" stroke-linejoin="round"/>'
        f'<g fill="#000000">'
        f'<path d="{star_path(46, 56, 16)}"/>'
        f'<path d="{star_path(208, 72, 26)}"/>'
        f'<path d="{star_path(192, 202, 20)}"/>'
        f'</g>'
    )
    icons["pic71"] = wrap_svg(body71)

    # pic72: Fine Night (Lunar 7th-13th — waxing thick crescent, smooth circular terminator!)
    body72 = (
        f'<path d="{crescent_path(120, 128, 86, 0.44, "right")}" fill="none" '
        f'stroke="#000000" stroke-width="14" stroke-linejoin="round"/>'
        f'<g fill="#000000">'
        f'<path d="{star_path(46, 52, 16)}"/>'
        f'<path d="{star_path(198, 56, 22)}"/>'
        f'<path d="{star_path(208, 206, 24)}"/>'
        f'</g>'
    )
    icons["pic72"] = wrap_svg(body72)

    # pic73: Fine Night (Lunar 14th-17th — full moon with subtle asymmetric hollow craters)
    body73 = (
        moon_with_craters(132, 132, 74, sw=14)
        + f'<g fill="#000000">'
        f'<path d="{star_path(52, 54, 24)}"/>'
        f'<path d="{star_path(48, 208, 22)}"/>'
        f'<path d="{star_path(216, 206, 15)}"/>'
        f'</g>'
    )
    icons["pic73"] = wrap_svg(body73)

    # pic74: Fine Night (Lunar 18th-24th — waning thick crescent, smooth circular terminator!)
    body74 = (
        f'<path d="{crescent_path(136, 128, 86, 0.44, "left")}" fill="none" '
        f'stroke="#000000" stroke-width="14" stroke-linejoin="round"/>'
        f'<g fill="#000000">'
        f'<path d="{star_path(54, 54, 24)}"/>'
        f'<path d="{star_path(50, 198, 17)}"/>'
        f'<path d="{star_path(212, 210, 15)}"/>'
        f'</g>'
    )
    icons["pic74"] = wrap_svg(body74)

    # pic75: Fine Night (Lunar 25th-30th — waning thin crescent, sharp curved horns, padded!)
    body75 = (
        f'<path d="{crescent_path(146, 128, 86, 0.23, "left")}" fill="none" '
        f'stroke="#000000" stroke-width="14" stroke-linejoin="round"/>'
        f'<g fill="#000000">'
        f'<path d="{star_path(48, 56, 22)}"/>'
        f'<path d="{star_path(52, 202, 20)}"/>'
        f'<path d="{star_path(212, 208, 15)}"/>'
        f'</g>'
    )
    icons["pic75"] = wrap_svg(body75)

    # pic76: Mainly Cloudy Night (moon + subtle craters behind two clouds + 2 stars)
    c1 = (80, 104, 0.56)
    c2 = (164, 218, 0.72)
    m = make_mask(
        "m76",
        cloud_mask_cutout(*c1, sw=14, halo=10) + cloud_mask_cutout(*c2, sw=14, halo=10),
    )
    body76 = (
        f'<g mask="url(#m76)">{moon_with_craters(130, 128, 74, sw=14)}</g>'
        f'{cloud_outline(*c1, sw=14)}{cloud_outline(*c2, sw=14)}'
        f'<g fill="#000000">'
        f'<path d="{star_path(56, 176, 13)}"/>'
        f'<path d="{star_path(46, 212, 20)}"/>'
        f'</g>'
    )
    icons["pic76"] = wrap_svg(body76, m)

    # pic77: Mainly Fine Night (moon + subtle craters + 1 lower-left cloud + 2 stars)
    c1 = (98, 218, 0.72)
    m = make_mask("m77", cloud_mask_cutout(*c1, sw=15, halo=10))
    body77 = (
        f'<g mask="url(#m77)">{moon_with_craters(142, 118, 76, sw=14)}</g>'
        f'{cloud_outline(*c1, sw=15)}'
        f'<g fill="#000000">'
        f'<path d="{star_path(52, 54, 22)}"/>'
        f'<path d="{star_path(36, 98, 13)}"/>'
        f'</g>'
    )
    icons["pic77"] = wrap_svg(body77, m)

    # pic80: Windy (symbol-only: 3 aerodynamic curled streamlines)
    wind = (
        'M28 110 L132 110 C158 110 176 92 176 68 C176 48 160 34 142 34 '
        'C126 34 114 46 114 60 C114 72 124 82 135 82 C143 82 148 76 148 70'
        ' M28 138 L194 138 C216 138 230 154 230 174 C230 194 214 210 194 210 '
        'C178 210 166 198 166 184 C166 172 176 164 186 164 C194 164 198 170 198 176'
        ' M28 166 L96 166 C116 166 130 180 130 198 C130 214 116 226 100 226 '
        'C88 226 78 216 78 206 C78 198 86 192 94 192'
    )
    icons["pic80"] = wrap_svg(
        f'<path d="{wind}" fill="none" stroke="#000000" stroke-width="15" '
        f'stroke-linecap="round" stroke-linejoin="round"/>'
    )

    # pic81: Dry (bilingual 乾燥 / DRY + 3 falling leaves with clean vein cutouts)
    def leaf_svg(cx: float, cy: float, scale: float, rot: float, lid: str) -> Tuple[str, str]:
        outer = (
            f"M{cx - 42*scale:.2f} {cy:.2f} "
            f"C{cx - 18*scale:.2f} {cy - 34*scale:.2f} {cx + 18*scale:.2f} {cy - 30*scale:.2f} {cx + 42*scale:.2f} {cy:.2f} "
            f"C{cx + 18*scale:.2f} {cy + 30*scale:.2f} {cx - 18*scale:.2f} {cy + 34*scale:.2f} {cx - 42*scale:.2f} {cy:.2f} Z"
        )
        stem = (
            f'<line x1="{cx - 56*scale:.2f}" y1="{cy + 4*scale:.2f}" x2="{cx - 32*scale:.2f}" y2="{cy:.2f}" '
            f'stroke="#000000" stroke-width="{11*scale:.2f}" stroke-linecap="round"/>'
        )
        vein = (
            f'<path d="M{cx - 38*scale:.2f} {cy + 1*scale:.2f} Q{cx:.2f} {cy - 4*scale:.2f} {cx + 28*scale:.2f} {cy:.2f}" '
            f'fill="none" stroke="#000000" stroke-width="{7.5*scale:.2f}" stroke-linecap="round"/>'
        )
        m_leaf = make_mask(lid, vein)
        grp = (
            f'<g transform="rotate({rot:.1f} {cx:.2f} {cy:.2f})">'
            f'<g mask="url(#{lid})"><path d="{outer}" fill="#000000"/></g>{stem}</g>'
        )
        return m_leaf, grp

    ml1, l1 = leaf_svg(74, 58, 0.70, 62, "ml1")
    ml2, l2 = leaf_svg(54, 120, 0.65, -14, "ml2")
    ml3, l3 = leaf_svg(74, 192, 0.88, -26, "ml3")
    cjk81, _ = text_path_group("乾燥", 178, 102, height=60, max_width=112, font_kind="cjk", tracking=0.04, extra_stroke=1.2)
    en81, _ = text_path_group("DRY", 178, 162, height=44, max_width=108, font_kind="latin", tracking=0.04)
    icons["pic81"] = wrap_svg(l1 + l2 + l3 + cjk81 + en81, ml1 + ml2 + ml3)

    # pic82: Humid (bilingual 潮濕 / HUMID + 3 outlined water droplets)
    def outline_drop(cx: float, cy: float, h: float, sw: float = 12.0) -> str:
        r = h * 0.31
        yt = cy - h * 0.5
        yb = cy + h * 0.5 - r
        d = (
            f"M{cx:.2f} {yt:.2f} "
            f"C{cx + r*0.55:.2f} {yt + h*0.28:.2f} {cx + r:.2f} {yb - r*0.5:.2f} {cx + r:.2f} {yb:.2f} "
            f"A{r:.2f} {r:.2f} 0 1 1 {cx - r:.2f} {yb:.2f} "
            f"C{cx - r:.2f} {yb - r*0.5:.2f} {cx - r*0.55:.2f} {yt + h*0.28:.2f} {cx:.2f} {yt:.2f} Z"
        )
        return f'<path d="{d}" fill="none" stroke="#000000" stroke-width="{sw:.2f}" stroke-linejoin="round"/>'

    drops82 = (
        outline_drop(42, 60, 56, 10.5)
        + outline_drop(88, 86, 68, 11.5)
        + outline_drop(56, 174, 98, 12.5)
    )
    cjk82, _ = text_path_group("潮濕", 178, 106, height=58, max_width=114, font_kind="cjk", tracking=0.04, extra_stroke=1.0)
    en82, _ = text_path_group("HUMID", 178, 164, height=36, max_width=114, font_kind="latin", tracking=0.02, extra_stroke=0.9)
    icons["pic82"] = wrap_svg(drops82 + cjk82 + en82)

    # pic83: Fog (3 softly staggered atmospheric fog bars + 霧 / FOG)
    bars83 = (
        '<g stroke="#000000" stroke-width="16" stroke-linecap="round">'
        '<line x1="34" y1="38" x2="188" y2="38"/>'
        '<line x1="68" y1="67" x2="222" y2="67"/>'
        '<line x1="34" y1="96" x2="206" y2="96"/>'
        '</g>'
    )
    cjk83, _ = text_path_group("霧", 128, 150, height=64, max_width=130, font_kind="cjk", extra_stroke=1.2)
    en83, _ = text_path_group("FOG", 128, 208, height=44, max_width=140, font_kind="latin", tracking=0.06)
    icons["pic83"] = wrap_svg(bars83 + cjk83 + en83)

    # pic84: Mist (2 lighter staggered atmospheric mist bars + 薄霧 / MIST)
    bars84 = (
        '<g stroke="#000000" stroke-width="14" stroke-linecap="round">'
        '<line x1="34" y1="46" x2="196" y2="46"/>'
        '<line x1="60" y1="78" x2="222" y2="78"/>'
        '</g>'
    )
    cjk84, _ = text_path_group("薄霧", 128, 144, height=64, max_width=172, font_kind="cjk", tracking=0.05, extra_stroke=1.0)
    en84, _ = text_path_group("MIST", 128, 208, height=44, max_width=150, font_kind="latin", tracking=0.06)
    icons["pic84"] = wrap_svg(bars84 + cjk84 + en84)

    # pic85: Haze (rising sun masked behind 3 staggered haze lines + 煙霞 / HAZE)
    haze_lines = (
        '<g stroke="#000000" stroke-width="12.5" stroke-linecap="round">'
        '<line x1="108" y1="72" x2="228" y2="72"/>'
        '<line x1="42" y1="96" x2="202" y2="96"/>'
        '<line x1="88" y1="120" x2="224" y2="120"/>'
        '</g>'
    )
    m85 = make_mask(
        "m85",
        '<rect x="0" y="96" width="256" height="160" fill="#000000"/>'
        '<line x1="108" y1="72" x2="228" y2="72" stroke="#000000" stroke-width="28" stroke-linecap="round"/>',
    )
    sun85 = sun_svg(88, 92, r=32, ray_in=48, ray_out=61, sw=11.5,
                    ray_angles_deg=[180, 225, 270, 315])
    cjk85, _ = text_path_group("煙霞", 128, 162, height=58, max_width=168, font_kind="cjk", tracking=0.05, extra_stroke=1.0)
    en85, _ = text_path_group("HAZE", 128, 214, height=38, max_width=152, font_kind="latin", tracking=0.06)
    icons["pic85"] = wrap_svg(f'<g mask="url(#m85)">{sun85}</g>{haze_lines}{cjk85}{en85}', m85)

    # pic90: Hot (bilingual — thermometer + peeking sun + 熱 / HOT)
    th90 = thermometer_svg(64, mercury_top_y=52, sw=13.5, stem_hw=19.0, bulb_r=38.0)
    sun90 = sun_svg(90, 88, r=21, ray_in=32, ray_out=42, sw=8.5, filled=True,
                    ray_angles_deg=[-50, 0, 50])
    m90 = make_mask("m90", thermometer_mask_cutout(64, sw=13.5, halo=8.0, stem_hw=19.0, bulb_r=38.0))
    cjk90, _ = text_path_group("熱", 186, 90, height=68, max_width=94, font_kind="cjk", extra_stroke=1.2)
    en90, _ = text_path_group("HOT", 186, 164, height=44, max_width=100, font_kind="latin", tracking=0.04, extra_stroke=0.8)
    icons["pic90"] = wrap_svg(th90 + f'<g mask="url(#m90)">{sun90}</g>' + cjk90 + en90, m90)

    # pic91: Warm (symbol-only — high mercury + 4 tick marks + outlined up arrow)
    ticks = (
        '<g stroke="#000000" stroke-width="11" stroke-linecap="round">'
        '<line x1="150" y1="44" x2="200" y2="44"/>'
        '<line x1="150" y1="70" x2="218" y2="70"/>'
        '<line x1="150" y1="96" x2="200" y2="96"/>'
        '<line x1="150" y1="122" x2="218" y2="122"/>'
        '</g>'
    )
    up_arrow = (
        '<path d="M184 144 L222 184 L200 184 L200 224 L168 224 L168 184 L146 184 Z" '
        'fill="none" stroke="#000000" stroke-width="12" stroke-linejoin="round"/>'
    )
    icons["pic91"] = wrap_svg(thermometer_svg(74, mercury_top_y=78, sw=14) + ticks + up_arrow)

    # pic92: Cool (symbol-only — low mercury + 4 tick marks + outlined down arrow)
    down_arrow = (
        '<path d="M168 144 L200 144 L200 184 L222 184 L184 224 L146 184 L168 184 Z" '
        'fill="none" stroke="#000000" stroke-width="12" stroke-linejoin="round"/>'
    )
    icons["pic92"] = wrap_svg(thermometer_svg(74, mercury_top_y=118, sw=14) + ticks + down_arrow)

    # pic93: Cold (bilingual — thermometer + peeking snowflake + 冷 / COLD)
    th93 = thermometer_svg(64, mercury_top_y=142, sw=13.5, stem_hw=19.0, bulb_r=38.0)
    flake93 = snowflake_svg(90, 88, r=36, sw=7.5)
    m93 = make_mask("m93", thermometer_mask_cutout(64, sw=13.5, halo=8.0, stem_hw=19.0, bulb_r=38.0))
    cjk93, _ = text_path_group("冷", 184, 90, height=68, max_width=94, font_kind="cjk", extra_stroke=1.2)
    en93, _ = text_path_group("COLD", 182, 166, height=38, max_width=108, font_kind="latin", tracking=0.02, extra_stroke=0.9)
    icons["pic93"] = wrap_svg(th93 + f'<g mask="url(#m93)">{flake93}</g>' + cjk93 + en93, m93)

    return icons


# ---------------------------------------------------------------------------
# 21 Weather Warning Icons
# ---------------------------------------------------------------------------

def tri_up(cx: float, y_top: float, w: float, h: float) -> str:
    return f'<polygon points="{cx:.2f},{y_top:.2f} {cx - w/2:.2f},{y_top + h:.2f} {cx + w/2:.2f},{y_top + h:.2f}" fill="#000000"/>'


def tri_down(cx: float, y_top: float, w: float, h: float) -> str:
    return f'<polygon points="{cx - w/2:.2f},{y_top:.2f} {cx + w/2:.2f},{y_top:.2f} {cx:.2f},{y_top + h:.2f}" fill="#000000"/>'


def build_warning_icons() -> Dict[str, str]:
    icons: Dict[str, str] = {}

    # --- Tropical Cyclone Signals (official HKO geometry, flat crisp pure-black) ---
    # tc1: Standby Signal No. 1 (T + 1)
    t_sym = (
        '<rect x="24" y="68" width="104" height="28" rx="2" fill="#000000"/>'
        '<rect x="61" y="68" width="30" height="122" rx="2" fill="#000000"/>'
    )
    n1, _ = text_path_group("1", 184, 129, height=122, max_width=86, font_kind="latin")
    icons["tc1"] = wrap_svg(t_sym + n1)

    # tc3: Strong Wind Signal No. 3 (inverted T + 3)
    inv_t = (
        '<rect x="24" y="162" width="104" height="28" rx="2" fill="#000000"/>'
        '<rect x="61" y="68" width="30" height="122" rx="2" fill="#000000"/>'
    )
    n3, _ = text_path_group("3", 186, 129, height=124, max_width=92, font_kind="latin")
    icons["tc3"] = wrap_svg(inv_t + n3)

    # Helper for No. 8 signals (bold balanced bilingual direction below)
    def build_tc8(cones: str, en_dir: str, zh_dir: str) -> str:
        n8, _ = text_path_group("8", 184, 92, height=124, max_width=92, font_kind="latin")
        lbl = inline_mixed_row(
            [(en_dir, "latin", 0.80), (zh_dir, "cjk", 1.0)],
            cx=128, cy=200, target_h=58, max_width=214, gap=10, extra_cjk_stroke=1.8,
        )
        return cones + n8 + lbl

    icons["tc8ne"] = wrap_svg(build_tc8(tri_up(76, 28, 98, 58) + tri_up(76, 94, 98, 58), "NE", "東北"))
    icons["tc8b"] = wrap_svg(build_tc8(tri_down(76, 28, 98, 58) + tri_down(76, 94, 98, 58), "SE", "東南"))
    icons["tc8c"] = wrap_svg(build_tc8(tri_down(76, 56, 102, 70), "SW", "西南"))
    icons["tc8d"] = wrap_svg(build_tc8(tri_up(76, 56, 102, 70), "NW", "西北"))

    # tc9: Increasing Gale or Storm Signal No. 9 (hourglass + 9)
    hg = tri_down(76, 62, 102, 66) + tri_up(76, 128, 102, 66)
    n9, _ = text_path_group("9", 186, 128, height=126, max_width=92, font_kind="latin")
    icons["tc9"] = wrap_svg(hg + n9)

    # tc10: Hurricane Signal No. 10 (cross + 10)
    cross = (
        '<rect x="22" y="112" width="94" height="32" rx="2" fill="#000000"/>'
        '<rect x="53" y="81" width="32" height="94" rx="2" fill="#000000"/>'
    )
    n10, _ = text_path_group("10", 180, 128, height=96, max_width=108, font_kind="latin", tracking=0.01)
    icons["tc10"] = wrap_svg(cross + n10)

    # --- Rainstorm Warning Signals (instant B&W tiering + bilingual, safe [20, 236]) ---
    def rain_drops_row(style: str) -> str:
        out = []
        for x in (68, 102, 136, 170, 204):
            out.append(teardrop_path(x, 141, 21, 24))
        for x in (56, 90, 124, 158, 192):
            out.append(teardrop_path(x, 169, 21, 24))
        inner = "".join(out)
        if style == "outline":
            return f'<g fill="none" stroke="#000000" stroke-width="5.8" stroke-linejoin="round">{inner}</g>'
        return f'<g fill="#000000">{inner}</g>'

    # Cloud bottom at 118, scale 0.78 -> top at 118 - 113*0.78 = 30, minus half-stroke 6 = y=24 (safe!)
    rc_d = cloud_path(128, 118, 0.78)

    # raina: Amber Rainstorm (OPEN outlined cloud + crisp outlined drops + bold AMBER 黃)
    lbl_a = inline_mixed_row(
        [("AMBER", "latin", 0.74), ("黃", "cjk", 1.0)],
        cx=128, cy=211, target_h=48, max_width=214, gap=8, extra_cjk_stroke=1.6, extra_latin_stroke=0.9,
    )
    icons["raina"] = wrap_svg(
        f'<path d="{rc_d}" fill="none" stroke="#000000" stroke-width="11.5" stroke-linejoin="round"/>'
        + rain_drops_row("outline")
        + lbl_a
    )

    # rainr: Red Rainstorm (manga screentone dot-shaded cloud + solid drops + bold RED 紅)
    clip_rr, dots_rr = screentone_dots_group("cl_rr", rc_d, dx=24.0, dy=12.0, r=5.3)
    lbl_r = inline_mixed_row(
        [("RED", "latin", 0.74), ("紅", "cjk", 1.0)],
        cx=128, cy=211, target_h=48, max_width=210, gap=10, extra_cjk_stroke=1.6, extra_latin_stroke=0.9,
    )
    icons["rainr"] = wrap_svg(
        dots_rr
        + f'<path d="{rc_d}" fill="none" stroke="#000000" stroke-width="11.5" stroke-linejoin="round"/>'
        + rain_drops_row("solid")
        + lbl_r,
        clip_rr,
    )

    # rainb: Black Rainstorm (SOLID black cloud + solid drops + plain bold BLACK 黑 matching raina/rainr)
    lbl_b = inline_mixed_row(
        [("BLACK", "latin", 0.74), ("黑", "cjk", 1.0)],
        cx=128, cy=211, target_h=48, max_width=214, gap=8, extra_cjk_stroke=1.6, extra_latin_stroke=0.9,
    )
    icons["rainb"] = wrap_svg(
        f'<path d="{rc_d}" fill="#000000" stroke="#000000" stroke-width="10" stroke-linejoin="round"/>'
        + rain_drops_row("solid")
        + lbl_b
    )

    # --- Fire Danger Warnings (full-width top/bottom layout matching rainstorm tiers) ---
    flame_outer = (
        "M128 172 "
        "C92 172 68 148 68 114 "
        "C68 92 78 76 84 62 "
        "C92 74 96 86 98 96 "
        "C102 64 116 40 132 24 "
        "C136 48 148 66 150 90 "
        "C158 78 166 66 172 54 "
        "C184 76 188 98 188 114 "
        "C188 148 164 172 128 172 Z"
    )
    flame_inner_outline = (
        "M128 150 "
        "C112 150 104 138 106 122 "
        "C108 110 118 98 128 88 "
        "C138 98 148 110 150 122 "
        "C152 138 144 150 128 150 Z"
    )
    flame_inner_cut = (
        "M128 162 "
        "C106 162 96 144 100 122 "
        "C104 104 116 90 128 78 "
        "C140 90 152 104 156 122 "
        "C160 144 150 162 128 162 Z"
    )

    # firey: Yellow Fire (OPEN bold outlined double-flame + full-width YELLOW 黃)
    lbl_fy = inline_mixed_row(
        [("YELLOW", "latin", 0.70), ("黃", "cjk", 1.0)],
        cx=128, cy=211, target_h=48, max_width=216, gap=8, extra_cjk_stroke=1.6, extra_latin_stroke=0.9,
    )
    icons["firey"] = wrap_svg(
        f'<path d="{flame_outer}" fill="none" stroke="#000000" stroke-width="11.5" stroke-linejoin="round" stroke-linecap="round"/>'
        f'<path d="{flame_inner_outline}" fill="none" stroke="#000000" stroke-width="8.5" stroke-linejoin="round" stroke-linecap="round"/>'
        + lbl_fy
    )

    # firer: Red Fire (SOLID black flame with crisp transparent inner flame cutout + full-width RED 紅)
    m_fr = make_mask("m_fr", f'<path d="{flame_inner_cut}" fill="#000000"/>')
    lbl_fr = inline_mixed_row(
        [("RED", "latin", 0.74), ("紅", "cjk", 1.0)],
        cx=128, cy=211, target_h=48, max_width=210, gap=10, extra_cjk_stroke=1.6, extra_latin_stroke=0.9,
    )
    icons["firer"] = wrap_svg(
        f'<g mask="url(#m_fr)"><path d="{flame_outer}" fill="#000000" stroke="#000000" stroke-width="6" stroke-linejoin="round"/></g>'
        + lbl_fr,
        m_fr,
    )

    # --- Temperature, Frost & Monsoon Warnings (bilingual) ---
    # cold: Cold Weather Warning (downward notched HKO chevron arrow + knocked-out 冷 / COLD)
    cold_arrow = "M48 30 L128 52 L208 30 L194 118 L230 118 L128 230 L26 118 L62 118 Z"
    cold_cjk, _ = text_path_group("冷", 128, 96, height=60, max_width=92, font_kind="cjk")
    cold_en, _ = text_path_group("COLD", 128, 152, height=34, max_width=116, font_kind="latin", tracking=0.03)
    m_cold = make_mask("m_cold", cold_cjk + cold_en)
    cold_rays = (
        '<g stroke="#000000" stroke-width="9" stroke-linecap="round">'
        '<line x1="28" y1="162" x2="72" y2="210"/>'
        '<line x1="24" y1="188" x2="54" y2="220"/>'
        '<line x1="228" y1="162" x2="184" y2="210"/>'
        '<line x1="232" y1="188" x2="202" y2="220"/>'
        '</g>'
    )
    icons["cold"] = wrap_svg(
        f'<g mask="url(#m_cold)"><path d="{cold_arrow}" fill="#000000" stroke="#000000" stroke-width="6" stroke-linejoin="round"/></g>'
        + cold_rays,
        m_cold,
    )

    # vhot: Very Hot Weather Warning (upward HKO arrow + wide banner ribbon + heat waves + knocked-out 熱 / VERY HOT)
    vhot_arrow = "M128 26 L230 122 L192 122 L192 226 L128 202 L64 226 L64 122 L26 122 Z"
    vhot_ribbon = '<rect x="18" y="136" width="220" height="52" rx="8" fill="#000000"/>'
    vhot_cjk, _ = text_path_group("熱", 128, 100, height=60, max_width=88, font_kind="cjk")
    vhot_en, _ = text_path_group("VERY HOT", 128, 162, height=34, max_width=200, font_kind="latin", tracking=0.01)
    m_vhot = make_mask("m_vhot", vhot_cjk + vhot_en)
    heat_waves = (
        '<g fill="none" stroke="#000000" stroke-width="8.5" stroke-linecap="round">'
        '<path d="M36 96 C26 78 46 60 36 38"/>'
        '<path d="M68 72 C58 56 78 42 68 24"/>'
        '<path d="M188 72 C198 56 178 42 188 24"/>'
        '<path d="M220 96 C230 78 210 60 220 38"/>'
        '</g>'
    )
    icons["vhot"] = wrap_svg(
        f'<g mask="url(#m_vhot)"><path d="{vhot_arrow}" fill="#000000" stroke="#000000" stroke-width="6" stroke-linejoin="round"/>{vhot_ribbon}</g>'
        + heat_waves,
        m_vhot,
    )

    # frost: Frost Warning (hexagonal ice crystal frame with inward ticks + 霜 / FROST)
    hex_pts = []
    inward_ticks = []
    for i in range(6):
        ang = math.radians(i * 60.0 - 90.0)
        hx = 128 + 100 * math.cos(ang)
        hy = 128 + 100 * math.sin(ang)
        hex_pts.append(f"{hx:.2f},{hy:.2f}")
        tx = 128 + 74 * math.cos(ang)
        ty = 128 + 74 * math.sin(ang)
        inward_ticks.append(
            f'<line x1="{hx:.2f}" y1="{hy:.2f}" x2="{tx:.2f}" y2="{ty:.2f}" '
            f'stroke="#000000" stroke-width="13" stroke-linecap="round"/>'
        )
    hex_frame = (
        f'<polygon points="{" ".join(hex_pts)}" fill="none" stroke="#000000" '
        f'stroke-width="15" stroke-linejoin="round"/>' + "".join(inward_ticks)
    )
    cjk_fst, _ = text_path_group("霜", 128, 100, height=58, max_width=88, font_kind="cjk", extra_stroke=1.2)
    en_fst, _ = text_path_group("FROST", 128, 152, height=28, max_width=106, font_kind="latin", tracking=0.02, extra_stroke=0.9)
    icons["frost"] = wrap_svg(hex_frame + cjk_fst + en_fst)

    # sms: Strong Monsoon Signal (3 crisp swirling gusts wrapped in <path>! + vertical 季候風 + MONSOON)
    swirl_d = (
        # Top-right spiral
        "M70 28 L104 68 C118 84 140 82 146 66 C152 52 142 38 128 40 C118 42 112 50 116 58"
        # Mid-left spiral
        " M28 54 L48 76 C58 88 76 86 82 74 C86 64 78 54 68 56"
        # Main large lower spiral
        " M26 92 L66 138 C88 164 132 162 148 134 C162 108 148 80 122 78 "
        "C102 76 90 92 94 110 C96 122 108 130 120 126"
    )
    swirls = (
        f'<path d="{swirl_d}" fill="none" stroke="#000000" stroke-width="11.5" '
        f'stroke-linecap="round" stroke-linejoin="round"/>'
    )
    cjk_sms, _ = text_path_group("季候風", 204, 96, height=136, max_width=56, font_kind="cjk", vertical_gap=0.08, extra_stroke=1.2)
    en_sms, _ = text_path_group("MONSOON", 128, 206, height=36, max_width=212, font_kind="latin", tracking=0.02, extra_stroke=0.9)
    icons["sms"] = wrap_svg(swirls + cjk_sms + en_sms)

    # --- 4 Pure Symbol-Only Severe Weather Warnings ---
    # ts: Thunderstorm Warning (dramatic HKO double jagged lightning bolts)
    bolt1 = "M108 24 L42 126 L88 126 L56 232 L148 112 L100 112 Z"
    bolt2 = "M176 28 L128 118 L166 118 L138 222 L218 106 L174 106 Z"
    m_ts = make_mask(
        "m_ts",
        f'<path d="{bolt2}" fill="#000000" stroke="#000000" stroke-width="14" stroke-linejoin="round"/>',
    )
    icons["ts"] = wrap_svg(
        f'<g mask="url(#m_ts)"><path d="{bolt1}" fill="#000000"/></g>'
        f'<path d="{bolt2}" fill="#000000"/>',
        m_ts,
    )

    # landslip: Landslip Warning (clean steep slope + 5 tumbling faceted boulders)
    slope = '<polygon points="24,224 102,44 154,224" fill="#000000"/>'
    rocks = (
        '<g fill="#000000">'
        '<polygon points="122,66 142,58 148,78 128,84"/>'
        '<polygon points="146,102 184,92 178,126 150,122"/>'
        '<polygon points="158,150 182,140 190,162 162,168"/>'
        '<polygon points="200,118 222,126 216,148 196,140"/>'
        '<polygon points="186,184 226,174 232,216 192,224 176,204"/>'
        '</g>'
    )
    icons["landslip"] = wrap_svg(slope + rocks)

    # ntfl: Special Announcement on Flooding in Northern New Territories
    # Bold stylized「北」(slight dynamic slant like HKO official glyph) over sweeping floodwater waves
    bei_svg, _ = text_path_group(
        "北", cx=128, cy=88, height=118, max_width=164, font_kind="cjk", extra_stroke=2.0
    )
    bei_slanted = (
        f'<g transform="translate(128,88) skewX(-12) translate(-128,-88)">{bei_svg}</g>'
    )
    flood_waves = (
        '<g fill="none" stroke="#000000" stroke-linecap="round" stroke-linejoin="round">'
        '<path d="M26 172 Q58 156 90 172 T154 172 T230 168" stroke-width="14"/>'
        '<path d="M26 200 Q60 184 94 200 T162 200 T230 196" stroke-width="13"/>'
        '<path d="M40 226 Q74 214 108 226 T176 226 T218 222" stroke-width="11"/>'
        '</g>'
    )
    icons["ntfl"] = wrap_svg(bei_slanted + flood_waves)

    # tsunami-warn: Tsunami Warning (warning-synced solid wave + sculpted emoji-style <mask> white foam + swell)
    # 1) Solid bold breaking wave silhouette (exact G1-smooth curves & surging S-curve ocean base)
    tsunami_body = (
        "M30 184 "
        "C14 102 60 22 140 22 "
        "C194 22 232 58 222 100 "
        "C217 120 194 124 178 108 "
        "C156 86 128 86 116 110 "
        "C104 134 120 166 170 174 "
        "C196 178 216 178 232 172 "
        "C200 198 164 198 128 184 "
        "C92 170 56 172 30 184 Z"
    )
    # 2) Sculpted emoji-style breaking white foam cap (<mask> transparent cutout, zero white pixels)
    # Wraps outer crest head (~35px wide) with 2 sturdy curling foam bays tapering down the left back
    tsunami_foam = (
        "M42 152 "
        "C32 100 70 36 140 36 "
        "C186 36 216 64 208 96 "
        "C205 108 194 110 185 100 "
        "C164 78 128 64 90 72 "
        "C106 84 96 104 72 110 "
        "C88 126 70 148 42 152 Z"
    )
    m_tsunami = make_mask("m_tsunami", f'<path d="{tsunami_foam}" fill="#000000"/>')
    # 3) Bold sweeping lower ocean swell (synced with ntfl rounded wave strokes)
    tsunami_swell = (
        "M36 220 "
        "C72 204 104 204 138 218 "
        "C168 230 198 228 224 214"
    )
    icons["tsunami-warn"] = wrap_svg(
        f'<g mask="url(#m_tsunami)">'
        f'<path d="{tsunami_body}" fill="#000000" stroke="#000000" stroke-width="4" stroke-linejoin="round"/>'
        f'</g>'
        f'<path d="{tsunami_swell}" fill="none" stroke="#000000" stroke-width="13.5" stroke-linecap="round"/>',
        m_tsunami,
    )

    return icons


def main() -> None:
    SVG_DIR.mkdir(parents=True, exist_ok=True)
    weather = build_weather_icons()
    warnings = build_warning_icons()
    all_icons = {**weather, **warnings}

    for name, content in sorted(all_icons.items()):
        (SVG_DIR / f"{name}.svg").write_text(content, encoding="utf-8")

    print(f"Generated {len(weather)} weather + {len(warnings)} warning = {len(all_icons)} SVGs in {SVG_DIR}")


if __name__ == "__main__":
    main()
