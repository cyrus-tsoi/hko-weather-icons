#!/usr/bin/env python3
"""Compile all 50 SVG icons into TRMNL/e-ink optimized PNG and GIF assets.

Pipeline:
  1. Runs scripts/generate_svgs.py to regenerate svg/*.svg.
  2. Launches a single headless Google Chrome instance via Playwright and renders
     every SVG at 256x256 with transparent background (matching TRMNL's Blink/Skia
     renderer).
  3. Writes:
       - Root pic50.png .. pic93.png     (29 x 256x256 pure-black LA transparent PNG)
       - Root <warning>.gif              (21 x 256x256 transparent 2-color GIF)
       - warnings/<warning>.png          (21 x 256x256 pure-black LA transparent PNG)
  4. Runs strict automated validation assertions and prints a file-size report.
"""

from __future__ import annotations

import io
import re
import subprocess
import sys
from pathlib import Path
from typing import List

from PIL import Image
from playwright.sync_api import sync_playwright

REPO_ROOT = Path(__file__).resolve().parent.parent
SVG_DIR = REPO_ROOT / "svg"
WARNINGS_DIR = REPO_ROOT / "warnings"
GEN_SCRIPT = Path(__file__).resolve().parent / "generate_svgs.py"
CHROME_PATH = "/usr/bin/google-chrome"

WEATHER_NAMES: List[str] = [
    "pic50", "pic51", "pic52", "pic53", "pic54",
    "pic60", "pic61", "pic62", "pic63", "pic64", "pic65",
    "pic70", "pic71", "pic72", "pic73", "pic74", "pic75", "pic76", "pic77",
    "pic80", "pic81", "pic82", "pic83", "pic84", "pic85",
    "pic90", "pic91", "pic92", "pic93",
]

WARNING_NAMES: List[str] = [
    "cold", "firer", "firey", "frost", "landslip", "ntfl",
    "raina", "rainb", "rainr", "sms",
    "tc1", "tc3", "tc8b", "tc8c", "tc8d", "tc8ne", "tc9", "tc10",
    "ts", "tsunami-warn", "vhot",
]

ALL_NAMES = WEATHER_NAMES + WARNING_NAMES


def save_pure_black_png(rgba: Image.Image, out_path: Path) -> None:
    """Save 256x256 pure-black LA transparent PNG (zero non-black RGB pixels)."""
    alpha = rgba.getchannel("A")
    black = Image.new("L", rgba.size, 0)
    la = Image.merge("LA", (black, alpha))
    la.save(out_path, format="PNG", optimize=True, compress_level=9)


def save_transparent_gif(rgba: Image.Image, out_path: Path, threshold: int = 128) -> None:
    """Save 256x256 crisp 2-color transparent GIF (index 0=transparent, index 1=#000000)."""
    alpha = rgba.getchannel("A")
    # Threshold alpha to crisp 1-bit index image
    idx = alpha.point(lambda a: 1 if a >= threshold else 0, mode="P")
    # Palette: index 0 = white (transparent), index 1 = black (#000000)
    palette = [255, 255, 255, 0, 0, 0] + [0, 0, 0] * 254
    idx.putpalette(palette)
    idx.save(out_path, format="GIF", transparency=0, disposal=2, optimize=True)


def render_svgs() -> None:
    WARNINGS_DIR.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as p:
        browser = p.chromium.launch(
            executable_path=CHROME_PATH,
            args=["--no-sandbox", "--disable-gpu-sandbox"],
        )
        page = browser.new_page(viewport={"width": 256, "height": 256}, device_scale_factor=1)
        for name in ALL_NAMES:
            svg_path = SVG_DIR / f"{name}.svg"
            svg_markup = svg_path.read_text(encoding="utf-8")
            # Strip XML prolog for clean HTML embedding
            svg_inline = re.sub(r"<\?xml[^>]*\?>\s*", "", svg_markup)
            html = (
                "<!doctype html><html><head><style>"
                "html,body{margin:0;padding:0;width:256px;height:256px;"
                "background:transparent;overflow:hidden;}"
                "svg{display:block;width:256px;height:256px;}"
                f"</style></head><body>{svg_inline}</body></html>"
            )
            page.set_content(html, wait_until="load")
            png_bytes = page.screenshot(omit_background=True, clip={"x": 0, "y": 0, "width": 256, "height": 256})
            rgba = Image.open(io.BytesIO(png_bytes)).convert("RGBA")

            if name in WEATHER_NAMES:
                save_pure_black_png(rgba, REPO_ROOT / f"{name}.png")
            else:
                save_pure_black_png(rgba, WARNINGS_DIR / f"{name}.png")
                save_transparent_gif(rgba, REPO_ROOT / f"{name}.gif")
        browser.close()


def validate() -> None:
    errors: List[str] = []

    svgs = sorted(SVG_DIR.glob("*.svg"))
    root_pngs = sorted(REPO_ROOT.glob("pic*.png"))
    root_gifs = sorted(REPO_ROOT.glob("*.gif"))
    warn_pngs = sorted(WARNINGS_DIR.glob("*.png"))

    if len(svgs) != 50:
        errors.append(f"Expected 50 SVGs, found {len(svgs)}")
    if len(root_pngs) != 29:
        errors.append(f"Expected 29 root pic*.png, found {len(root_pngs)}")
    if len(root_gifs) != 21:
        errors.append(f"Expected 21 root *.gif, found {len(root_gifs)}")
    if len(warn_pngs) != 21:
        errors.append(f"Expected 21 warnings/*.png, found {len(warn_pngs)}")

    # SVG hygiene: zero <text>, zero white fills/strokes outside <mask>
    for sp in svgs:
        txt = sp.read_text(encoding="utf-8")
        if "<text" in txt:
            errors.append(f"{sp.name}: contains <text> element")
        stripped = re.sub(r"<mask\b[^>]*>.*?</mask>", "", txt, flags=re.DOTALL)
        if re.search(r'(fill|stroke)\s*=\s*"(#fff(fff)?|white)"', stripped, flags=re.IGNORECASE):
            errors.append(f"{sp.name}: contains white fill/stroke outside <mask>")

    # PNG purity & safe padding checks
    print(f"\n{'Icon':16s} {'SVG':>7s} {'PNG':>7s} {'GIF':>7s}  {'BBox (x0,y0)-(x1,y1)':22s}")
    print("-" * 68)
    total_svg = total_png = total_gif = 0
    for name in ALL_NAMES:
        sp = SVG_DIR / f"{name}.svg"
        pp = (REPO_ROOT / f"{name}.png") if name in WEATHER_NAMES else (WARNINGS_DIR / f"{name}.png")
        gp = (REPO_ROOT / f"{name}.gif") if name in WARNING_NAMES else None

        im = Image.open(pp).convert("RGBA")
        if im.size != (256, 256):
            errors.append(f"{pp.name}: unexpected size {im.size}")

        data = list(im.get_flattened_data()) if hasattr(im, "get_flattened_data") else list(im.getdata())
        bad_rgb = sum(1 for r, g, b, a in data if a > 0 and (r != 0 or g != 0 or b != 0))
        if bad_rgb:
            errors.append(f"{pp.name}: {bad_rgb} visible non-black pixels")

        alpha_mask = im.getchannel("A").point(lambda a: 255 if a >= 32 else 0)
        bbox = alpha_mask.getbbox()
        if not bbox:
            errors.append(f"{pp.name}: image is completely empty!")
        else:
            x0, y0, x1, y1 = bbox
            if x0 < 12 or y0 < 12 or x1 > 244 or y1 > 244:
                errors.append(f"{pp.name}: bbox {bbox} violates safe margin [12, 244]")

        gif_size_str = "   -   "
        if gp is not None:
            gim = Image.open(gp)
            if gim.size != (256, 256):
                errors.append(f"{gp.name}: unexpected GIF size {gim.size}")
            if "transparency" not in gim.info:
                errors.append(f"{gp.name}: missing GIF transparency")
            grgba = gim.convert("RGBA")
            gcolors = grgba.getcolors(maxcolors=16)
            if gcolors is None or len(gcolors) > 2:
                errors.append(f"{gp.name}: expected <=2 colors in GIF, got {len(gcolors) if gcolors else '>16'}")
            gsz = gp.stat().st_size
            total_gif += gsz
            gif_size_str = f"{gsz:6d}B"

        ssz = sp.stat().st_size
        psz = pp.stat().st_size
        total_svg += ssz
        total_png += psz
        bbox_str = f"({bbox[0]:3d},{bbox[1]:3d})-({bbox[2]:3d},{bbox[3]:3d})" if bbox else "EMPTY"
        print(f"{name:16s} {ssz:6d}B {psz:6d}B {gif_size_str}  {bbox_str}")

    print("-" * 68)
    print(f"{'TOTAL':16s} {total_svg/1024:6.1f}K {total_png/1024:6.1f}K {total_gif/1024:6.1f}K")

    if errors:
        print("\nVALIDATION FAILED:")
        for e in errors:
            print("  -", e)
        sys.exit(1)
    print("\nALL VALIDATION CHECKS PASSED!")


def main() -> None:
    subprocess.check_call([sys.executable, str(GEN_SCRIPT)])
    render_svgs()
    validate()


if __name__ == "__main__":
    main()
