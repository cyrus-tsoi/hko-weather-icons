# HKO Weather Icons

A complete collection of **50 Hong Kong Observatory (HKO) weather condition and weather warning icons**, rebuilt from scratch as pure-black (`#000000`) monochrome vectors and transparent rasters engineered for **e-ink displays** — especially **TRMNL**.

> **Disclaimer:** For **non-commercial use only**. Original icon designs and weather data conventions belong to the Government of the Hong Kong Special Administrative Region (Hong Kong Observatory). See [NOTICE.md](NOTICE.md) for the full required legal notice and conditions of use.

## Highlights

- **Complete 50-icon set:** 29 weather condition icons (`pic50`–`pic93`) and 21 weather warning icons (`tc1`–`tsunami-warn`).
- **Drop-in GitHub URL compatibility:** All original root `pic<code>.png` and `*.gif` paths are preserved and upgraded to sharp `256×256` transparent assets.
- **Font-free SVG masters (`svg/*.svg`) + warning PNGs (`warnings/*.png`):** Every Traditional Chinese (`Noto Sans CJK HK Bold`) and Latin/numeral (`Liberation Sans Bold`) label is compiled into vector `<path>` outlines, so SVGs render identically without CJK fonts installed.
- **TRMNL `image--adaptive` & dark-theme ready:** Pure `#000000` ink on a fully transparent canvas using true alpha cutouts (`<mask>` / `evenodd`) — zero opaque white fills or stray gray pixels.
- **1-bit monochrome hierarchy:** Symbol-only where immediately clear, bilingual Traditional Chinese + English where needed, and distinct visual fills for color-coded warning tiers:
  - **Rainstorm:** outlined cloud (`AMBER 黃`) → manga halftone dots (`RED 紅`) → solid black cloud (`BLACK 黑`)
  - **Fire Danger:** outlined double-flame (`YELLOW 黃`) → solid black flame with inner cutout (`RED 紅`)

## Quick Usage

Reference any icon directly via its raw GitHub URL:

```text
Weather PNG (drop-in):  https://raw.githubusercontent.com/cyrus-tsoi/hko-weather-icons/main/pic<code>.png
Warning GIF (drop-in):  https://raw.githubusercontent.com/cyrus-tsoi/hko-weather-icons/main/<warning>.gif
Warning PNG:            https://raw.githubusercontent.com/cyrus-tsoi/hko-weather-icons/main/warnings/<warning>.png
Vector SVG (all 50):    https://raw.githubusercontent.com/cyrus-tsoi/hko-weather-icons/main/svg/<name>.svg
```

### HTML / TRMNL Examples

Drop-in PNG & GIF (no template path changes required):

```html
<img src="https://raw.githubusercontent.com/cyrus-tsoi/hko-weather-icons/main/pic50.png" alt="Sunny" />
<img src="https://raw.githubusercontent.com/cyrus-tsoi/hko-weather-icons/main/tc8ne.gif" alt="Signal 8 NE" />
```

Crisp SVG with TRMNL Framework 3.4+ adaptive light/dark theme support:

```html
<img
  class="image--adaptive"
  src="https://raw.githubusercontent.com/cyrus-tsoi/hko-weather-icons/main/svg/pic50.svg"
  alt="Sunny"
/>
<img
  class="image--adaptive"
  src="https://raw.githubusercontent.com/cyrus-tsoi/hko-weather-icons/main/svg/rainr.svg"
  alt="Red Rainstorm Warning"
/>
```

### Choosing a Format

| Format | Path | Spec | Best For |
|--------|------|------|----------|
| **SVG** | `svg/<name>.svg` | `256×256` viewBox, font-free paths (0.3–13.7 KB) | Sharpest scaling at any layout size on TRMNL / modern web renderers |
| **PNG** | `pic<code>.png`, `warnings/<name>.png` | `256×256` pure-black `LA` transparent PNG (~0.8–8.8 KB) | Drop-in weather URLs; clean anti-aliased downscaling to 1-bit / 2-bit / 4-bit e-ink |
| **GIF** | `<warning>.gif` | `256×256` 2-color transparent GIF (~1.1–2.5 KB) | Drop-in compatibility with existing HKO warning `.gif` URLs |

## Repository Layout

```text
.
├── pic50.png .. pic93.png   # 29 weather condition PNGs (256×256 transparent LA)
├── *.gif                    # 21 weather warning GIFs (256×256 transparent 2-color)
├── warnings/*.png           # 21 weather warning PNGs (256×256 transparent LA)
├── svg/*.svg                # 50 font-free vector masters
├── scripts/
│   ├── glyph2svg.c          # FreeType C helper extracting exact font glyph outlines
│   ├── generate_svgs.py     # Generates all 50 SVG masters
│   └── build.py             # Renders PNG/GIF outputs via headless Chrome and validates all assets
└── NOTICE.md                # Required HKO legal notice and disclaimer
```

## Weather Condition Icons (`pic50`–`pic93`)

22 symbol-only icons and 7 bilingual (`中文` + `EN`) icons.

| Icon | Code | Style | Description | SVG |
|------|------|-------|-------------|-----|
| <img src="pic50.png" width="48" alt="pic50"> | `50` | Symbol | Sunny | [svg/pic50.svg](svg/pic50.svg) |
| <img src="pic51.png" width="48" alt="pic51"> | `51` | Symbol | Sunny Periods | [svg/pic51.svg](svg/pic51.svg) |
| <img src="pic52.png" width="48" alt="pic52"> | `52` | Symbol | Sunny Intervals | [svg/pic52.svg](svg/pic52.svg) |
| <img src="pic53.png" width="48" alt="pic53"> | `53` | Symbol | Sunny Periods with A Few Showers | [svg/pic53.svg](svg/pic53.svg) |
| <img src="pic54.png" width="48" alt="pic54"> | `54` | Symbol | Sunny Intervals with Showers | [svg/pic54.svg](svg/pic54.svg) |
| <img src="pic60.png" width="48" alt="pic60"> | `60` | Symbol | Cloudy | [svg/pic60.svg](svg/pic60.svg) |
| <img src="pic61.png" width="48" alt="pic61"> | `61` | Symbol | Overcast | [svg/pic61.svg](svg/pic61.svg) |
| <img src="pic62.png" width="48" alt="pic62"> | `62` | Symbol | Light Rain | [svg/pic62.svg](svg/pic62.svg) |
| <img src="pic63.png" width="48" alt="pic63"> | `63` | Symbol | Rain | [svg/pic63.svg](svg/pic63.svg) |
| <img src="pic64.png" width="48" alt="pic64"> | `64` | Symbol | Heavy Rain | [svg/pic64.svg](svg/pic64.svg) |
| <img src="pic65.png" width="48" alt="pic65"> | `65` | Symbol | Thunderstorms | [svg/pic65.svg](svg/pic65.svg) |
| <img src="pic70.png" width="48" alt="pic70"> | `70` | Symbol | Fine (night-time, 1st of Lunar Month) | [svg/pic70.svg](svg/pic70.svg) |
| <img src="pic71.png" width="48" alt="pic71"> | `71` | Symbol | Fine (night-time, 2nd–6th of Lunar Month) | [svg/pic71.svg](svg/pic71.svg) |
| <img src="pic72.png" width="48" alt="pic72"> | `72` | Symbol | Fine (night-time, 7th–13th of Lunar Month) | [svg/pic72.svg](svg/pic72.svg) |
| <img src="pic73.png" width="48" alt="pic73"> | `73` | Symbol | Fine (night-time, 14th–17th of Lunar Month) | [svg/pic73.svg](svg/pic73.svg) |
| <img src="pic74.png" width="48" alt="pic74"> | `74` | Symbol | Fine (night-time, 18th–24th of Lunar Month) | [svg/pic74.svg](svg/pic74.svg) |
| <img src="pic75.png" width="48" alt="pic75"> | `75` | Symbol | Fine (night-time, 25th–30th of Lunar Month) | [svg/pic75.svg](svg/pic75.svg) |
| <img src="pic76.png" width="48" alt="pic76"> | `76` | Symbol | Mainly Cloudy (night-time) | [svg/pic76.svg](svg/pic76.svg) |
| <img src="pic77.png" width="48" alt="pic77"> | `77` | Symbol | Mainly Fine (night-time) | [svg/pic77.svg](svg/pic77.svg) |
| <img src="pic80.png" width="48" alt="pic80"> | `80` | Symbol | Windy | [svg/pic80.svg](svg/pic80.svg) |
| <img src="pic81.png" width="48" alt="pic81"> | `81` | Bilingual | Dry (`乾燥` / `DRY`) | [svg/pic81.svg](svg/pic81.svg) |
| <img src="pic82.png" width="48" alt="pic82"> | `82` | Bilingual | Humid (`潮濕` / `HUMID`) | [svg/pic82.svg](svg/pic82.svg) |
| <img src="pic83.png" width="48" alt="pic83"> | `83` | Bilingual | Fog (`霧` / `FOG`) | [svg/pic83.svg](svg/pic83.svg) |
| <img src="pic84.png" width="48" alt="pic84"> | `84` | Bilingual | Mist (`薄霧` / `MIST`) | [svg/pic84.svg](svg/pic84.svg) |
| <img src="pic85.png" width="48" alt="pic85"> | `85` | Bilingual | Haze (`煙霞` / `HAZE`) | [svg/pic85.svg](svg/pic85.svg) |
| <img src="pic90.png" width="48" alt="pic90"> | `90` | Bilingual | Hot (`熱` / `HOT`) | [svg/pic90.svg](svg/pic90.svg) |
| <img src="pic91.png" width="48" alt="pic91"> | `91` | Symbol | Warm | [svg/pic91.svg](svg/pic91.svg) |
| <img src="pic92.png" width="48" alt="pic92"> | `92` | Symbol | Cool | [svg/pic92.svg](svg/pic92.svg) |
| <img src="pic93.png" width="48" alt="pic93"> | `93` | Bilingual | Cold (`冷` / `COLD`) | [svg/pic93.svg](svg/pic93.svg) |

## Weather Warning Icons (21 icons)

8 symbol/numeral-only icons and 13 bilingual icons.

| Icon | File | Style | Description | PNG | SVG |
|------|------|-------|-------------|-----|-----|
| <img src="tc1.gif" width="48" alt="tc1"> | `tc1.gif` | Symbol | Standby Signal No. 1 | [warnings/tc1.png](warnings/tc1.png) | [svg/tc1.svg](svg/tc1.svg) |
| <img src="tc3.gif" width="48" alt="tc3"> | `tc3.gif` | Symbol | Strong Wind Signal No. 3 | [warnings/tc3.png](warnings/tc3.png) | [svg/tc3.svg](svg/tc3.svg) |
| <img src="tc8ne.gif" width="48" alt="tc8ne"> | `tc8ne.gif` | Bilingual | No. 8 Northeast Gale or Storm Signal (`NE 東北`) | [warnings/tc8ne.png](warnings/tc8ne.png) | [svg/tc8ne.svg](svg/tc8ne.svg) |
| <img src="tc8b.gif" width="48" alt="tc8b"> | `tc8b.gif` | Bilingual | No. 8 Southeast Gale or Storm Signal (`SE 東南`) | [warnings/tc8b.png](warnings/tc8b.png) | [svg/tc8b.svg](svg/tc8b.svg) |
| <img src="tc8c.gif" width="48" alt="tc8c"> | `tc8c.gif` | Bilingual | No. 8 Southwest Gale or Storm Signal (`SW 西南`) | [warnings/tc8c.png](warnings/tc8c.png) | [svg/tc8c.svg](svg/tc8c.svg) |
| <img src="tc8d.gif" width="48" alt="tc8d"> | `tc8d.gif` | Bilingual | No. 8 Northwest Gale or Storm Signal (`NW 西北`) | [warnings/tc8d.png](warnings/tc8d.png) | [svg/tc8d.svg](svg/tc8d.svg) |
| <img src="tc9.gif" width="48" alt="tc9"> | `tc9.gif` | Symbol | Increasing Gale or Storm Signal No. 9 | [warnings/tc9.png](warnings/tc9.png) | [svg/tc9.svg](svg/tc9.svg) |
| <img src="tc10.gif" width="48" alt="tc10"> | `tc10.gif` | Symbol | Hurricane Signal No. 10 | [warnings/tc10.png](warnings/tc10.png) | [svg/tc10.svg](svg/tc10.svg) |
| <img src="raina.gif" width="48" alt="raina"> | `raina.gif` | Bilingual | Amber Rainstorm Warning Signal (`AMBER 黃`) | [warnings/raina.png](warnings/raina.png) | [svg/raina.svg](svg/raina.svg) |
| <img src="rainr.gif" width="48" alt="rainr"> | `rainr.gif` | Bilingual | Red Rainstorm Warning Signal (`RED 紅`) | [warnings/rainr.png](warnings/rainr.png) | [svg/rainr.svg](svg/rainr.svg) |
| <img src="rainb.gif" width="48" alt="rainb"> | `rainb.gif` | Bilingual | Black Rainstorm Warning Signal (`BLACK 黑`) | [warnings/rainb.png](warnings/rainb.png) | [svg/rainb.svg](svg/rainb.svg) |
| <img src="firey.gif" width="48" alt="firey"> | `firey.gif` | Bilingual | Yellow Fire Danger Warning (`YELLOW 黃`) | [warnings/firey.png](warnings/firey.png) | [svg/firey.svg](svg/firey.svg) |
| <img src="firer.gif" width="48" alt="firer"> | `firer.gif` | Bilingual | Red Fire Danger Warning (`RED 紅`) | [warnings/firer.png](warnings/firer.png) | [svg/firer.svg](svg/firer.svg) |
| <img src="cold.gif" width="48" alt="cold"> | `cold.gif` | Bilingual | Cold Weather Warning (`冷` / `COLD`) | [warnings/cold.png](warnings/cold.png) | [svg/cold.svg](svg/cold.svg) |
| <img src="vhot.gif" width="48" alt="vhot"> | `vhot.gif` | Bilingual | Very Hot Weather Warning (`熱` / `VERY HOT`) | [warnings/vhot.png](warnings/vhot.png) | [svg/vhot.svg](svg/vhot.svg) |
| <img src="frost.gif" width="48" alt="frost"> | `frost.gif` | Bilingual | Frost Warning (`霜` / `FROST`) | [warnings/frost.png](warnings/frost.png) | [svg/frost.svg](svg/frost.svg) |
| <img src="sms.gif" width="48" alt="sms"> | `sms.gif` | Bilingual | Strong Monsoon Signal (`季候風` / `MONSOON`) | [warnings/sms.png](warnings/sms.png) | [svg/sms.svg](svg/sms.svg) |
| <img src="ts.gif" width="48" alt="ts"> | `ts.gif` | Symbol | Thunderstorm Warning | [warnings/ts.png](warnings/ts.png) | [svg/ts.svg](svg/ts.svg) |
| <img src="landslip.gif" width="48" alt="landslip"> | `landslip.gif` | Symbol | Landslip Warning | [warnings/landslip.png](warnings/landslip.png) | [svg/landslip.svg](svg/landslip.svg) |
| <img src="ntfl.gif" width="48" alt="ntfl"> | `ntfl.gif` | Symbol | Special Announcement on Flooding in the Northern New Territories (`北` + flood waves) | [warnings/ntfl.png](warnings/ntfl.png) | [svg/ntfl.svg](svg/ntfl.svg) |
| <img src="tsunami-warn.gif" width="48" alt="tsunami-warn"> | `tsunami-warn.gif` | Symbol | Tsunami Warning | [warnings/tsunami-warn.png](warnings/tsunami-warn.png) | [svg/tsunami-warn.svg](svg/tsunami-warn.svg) |

## Design & E-Ink Engineering Notes

- **Unified geometric language:** Built on a `256×256` canvas (`[20, 236]` optical safe zone, validated inside `[12, 244]`). Weather icons use bold rounded monoline strokes (`14–15 px` primary, `11–13 px` secondary), while severe warning icons use heavy solid silhouettes (with crisp transparent `<mask>` cutouts where layered, e.g., `firer`, `cold`, `vhot`, `ts`, `tsunami-warn`) tuned to stay sharp down to `36×36`–`64×64` 1-bit rendering.
- **Zero white artifacts:** Overlapping elements (sun behind cloud, moon behind cloud, flame and wave foam cutouts, knocked-out warning text) use `<mask>` cutouts rather than opaque white shapes, preventing white boxes on inverted or tinted cards.
- **Authentic Hong Kong glyph shapes:** Traditional Chinese glyphs are extracted from `Noto Sans CJK HK Bold` (`NotoSansCJK-Bold.ttc`) and paired with `Liberation Sans Bold`.

## Rebuilding Locally

### Prerequisites

- `gcc`, `pkg-config`, and `freetype2` development headers
- Fonts: `Noto Sans CJK HK Bold` (`/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc`) and `Liberation Sans Bold` (`/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf`)
- Python 3 with `pillow` and `playwright`, plus `/usr/bin/google-chrome`

### Build & Validate

```bash
python3 scripts/build.py
```

Running `scripts/build.py`:
1. Compiles [`scripts/glyph2svg.c`](scripts/glyph2svg.c) into `/tmp/hko_glyph2svg` and runs [`scripts/generate_svgs.py`](scripts/generate_svgs.py) to regenerate all 50 `svg/*.svg` files.
2. Renders every SVG at `256×256` with transparent background in headless Google Chrome via Playwright, writing root `pic*.png`, root `*.gif`, and `warnings/*.png`.
3. Validates asset counts, zero `<text>` elements, zero white fills/strokes outside `<mask>`, zero non-black visible pixels, safe padding margins, and 2-color GIF transparency.

## Licence & Attribution

This repository is for **non-commercial use only**, in accordance with the Hong Kong Observatory conditions of use: https://www.hko.gov.hk/en/appweb/applink.htm

The original weather icon images are the intellectual property of the **Government of Hong Kong Special Administrative Region**, published by the **Hong Kong Observatory (HKO)**.

See [NOTICE.md](NOTICE.md) for the full HKO Intellectual Property Rights Notice, Disclaimer, Conditions of Use, and third-party font attributions.
