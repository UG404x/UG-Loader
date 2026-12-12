#!/usr/bin/env python3
"""Regenerate the UG Loader app icons (UG 404 rebrand of iLoader X).

Draws the UG Loader mark -- a bold red "U" with a white download arrow
(shaft + head + tray bar) on pure black -- and writes every PNG the Xcode
asset catalog needs:

  ios-app/Assets.xcassets/AppIcon.appiconset/      (24 files, main set)
  ios-app/Assets.xcassets/AppIcon-iOS6.appiconset/ (24 files, + top gloss)
  ios-app/Assets.xcassets/AppLogo.imageset/        (2 files, in-app logo)
  docs/icon.png                                     (1024 master -> 512)

The design was reverse-engineered from the approved UG Loader icons:
  * The "U" is DejaVu Sans Bold at 640 pt, placed at (253, 89) in a
    1024x1024 canvas. It matches the approved glyph to within ~1 px.
  * The download arrow: shaft is a rounded rect (470,119)-(554,500) r=35;
    the head is a triangle (372,500)-(652,500)-(512,647); the tray is a
    rounded rect (300,781)-(724,853) r=35.
  * The Tinted variant is the whole mark (U + arrow + tray) in white.
  * The iOS 6 variant adds a white top gloss (see GLOSS_PROFILE).
  * The in-app logo is the whole mark in red on white (light) / black (dark).
  * Every small icon is a LANCZOS downscale of its 1024 master -- the
    approved icons were produced exactly that way.

Everything is drawn at 4x (4096) and downscaled, so edges are smooth.

Usage:
  python3 generate_ug_icons.py [--root DIR] [--font PATH]

  --root  Root of the checked-out iLoader X tree (default: current dir).
  --font  DejaVuSans-Bold.ttf to use. If omitted, the script looks for it in
          the current directory, then in the usual system font locations,
          then downloads it from jsDelivr (needs network).

Requires: Python 3.8+, Pillow.
"""

import argparse
import json
import os
import sys
import urllib.request

# --- Brand -----------------------------------------------------------------
RED = (255, 45, 85)      # UG red #FF2D55
WHITE = (255, 255, 255)
BLACK = (0, 0, 0)
MASTER = 1024            # master canvas size
SS = 4                   # supersample factor (draw at 4096, downscale)

# "U" glyph: DejaVu Sans Bold, 640 pt at (253, 89) in 1024 space.
FONT_SIZE = 640
FONT_POS = (253, 89)

# Download arrow geometry (1024 space).
SHAFT = (470, 119, 554, 500)      # rounded rect, radius 35
SHAFT_RADIUS = 35
HEAD = [(372, 500), (652, 500), (512, 647)]  # triangle
TRAY = (300, 781, 724, 853)       # rounded rect, radius 35
TRAY_RADIUS = 35

# iOS 6 gloss: white overlay alpha vs y (1024 space), measured from the
# approved iOS 6 icon. Flat ~0.275 at the top, fading to 0 around y=640.
GLOSS_PROFILE = [
    (0, 0.2745), (192, 0.2745), (256, 0.2667), (320, 0.2431),
    (384, 0.1882), (448, 0.1176), (512, 0.0510), (640, 0.0), (1023, 0.0),
]

FONT_URL = ("https://cdn.jsdelivr.net/npm/dejavu-fonts-ttf@2.37.3/"
            "ttf/DejaVuSans-Bold.ttf")


def gloss_alpha(y):
    """White-overlay alpha at row y (linear interpolation of the profile)."""
    pts = GLOSS_PROFILE
    if y <= pts[0][0]:
        return pts[0][1]
    for (y0, a0), (y1, a1) in zip(pts, pts[1:]):
        if y0 <= y <= y1:
            t = (y - y0) / (y1 - y0) if y1 > y0 else 0.0
            return a0 + (a1 - a0) * t
    return pts[-1][1]


def find_font(explicit=None):
    """Locate DejaVuSans-Bold.ttf, downloading it if needed."""
    candidates = []
    if explicit:
        candidates.append(explicit)
    candidates.append(os.path.join(os.getcwd(), "DejaVuSans-Bold.ttf"))
    candidates += [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/local/share/fonts/DejaVuSans-Bold.ttf",
        os.path.expanduser("~/Library/Fonts/DejaVuSans-Bold.ttf"),
        "/Library/Fonts/DejaVuSans-Bold.ttf",
    ]
    for path in candidates:
        if path and os.path.isfile(path):
            return path
    # Fall back to downloading it (DejaVu is a free, open-source font).
    dest = os.path.join(os.getcwd(), "DejaVuSans-Bold.ttf")
    print("DejaVuSans-Bold.ttf not found locally; downloading from", FONT_URL)
    try:
        urllib.request.urlretrieve(FONT_URL, dest)
    except Exception as exc:  # noqa: BLE001 - report clearly and stop
        print("ERROR: could not download the font:", exc, file=sys.stderr)
        print("Download DejaVuSans-Bold.ttf yourself and pass --font PATH.",
              file=sys.stderr)
        sys.exit(1)
    return dest


def draw_master(font_path, variant):
    """Draw one 1024x1024 master.

    variant: main | tinted | ios6 | ios6-tinted | logo-light | logo-dark.
    The ios6 variants add the white top gloss; the tinted variants draw
    the whole mark (U + arrow + tray) in white.
    Returns a PIL Image in RGB.
    """
    from PIL import Image, ImageDraw, ImageFont

    s = SS
    if variant == "logo-light":
        bg, mark = WHITE, RED
    elif variant == "logo-dark":
        bg, mark = BLACK, RED
    elif variant in ("tinted", "ios6-tinted"):
        bg, mark = BLACK, WHITE
    else:  # main, ios6
        bg, mark = BLACK, None
    big = Image.new("RGB", (MASTER * s, MASTER * s), bg)
    d = ImageDraw.Draw(big)

    def xy(box):
        return tuple(v * s for v in box)

    def pts(points):
        return [(x * s, y * s) for (x, y) in points]

    # The "U" (red for main/ios6/logo, white for tinted).
    u_color = mark if mark is not None else RED
    font = ImageFont.truetype(font_path, FONT_SIZE * s)
    d.text((FONT_POS[0] * s, FONT_POS[1] * s), "U", font=font, fill=u_color)

    # The download arrow (white for main/ios6/tinted, red for the logo).
    arrow_color = mark if mark is not None else WHITE
    d.rounded_rectangle(xy(SHAFT), radius=SHAFT_RADIUS * s, fill=arrow_color)
    d.polygon(pts(HEAD), fill=arrow_color)
    d.rounded_rectangle(xy(TRAY), radius=TRAY_RADIUS * s, fill=arrow_color)

    img = big.resize((MASTER, MASTER), Image.LANCZOS)

    if variant in ("ios6", "ios6-tinted"):
        # White top gloss, alpha from the measured profile.
        overlay = Image.new("RGB", (MASTER, MASTER), WHITE)
        # Build the alpha gradient as a 1x1024 strip, then stretch it:
        # much faster than setting 1M pixels one by one.
        strip = Image.new("L", (1, MASTER), 0)
        spx = strip.load()
        for y in range(MASTER):
            spx[0, y] = int(round(gloss_alpha(y) * 255))
        alpha = strip.resize((MASTER, MASTER), Image.LANCZOS)
        img = Image.composite(overlay, img, alpha)

    return img


def icon_sizes(contents_path):
    """Read an asset catalog Contents.json -> [(filename, pixels|None)]."""
    with open(contents_path, encoding="utf-8") as fh:
        data = json.load(fh)
    out = []
    for entry in data["images"]:
        name = entry["filename"]
        size = entry.get("size", "")
        scale = entry.get("scale", "1x")
        if size and "x" in size:
            w, _ = size.split("x")
            px = int(round(float(w) * float(scale.rstrip("x"))))
        else:
            px = None  # no size given (AppLogo): use the existing file size
        out.append((name, px))
    return out


def existing_px(path, default):
    """Pixel width of an existing PNG, or default if it is missing."""
    from PIL import Image
    if os.path.isfile(path):
        return Image.open(path).size[0]
    return default


def write_set(root, rel_dir, master, tinted_master=None):
    """Write one icon set from the 1024 master(s).

    Files whose name contains "Tinted" come from tinted_master; the rest
    from master. Returns the number of files written.
    """
    from PIL import Image

    d = os.path.join(root, rel_dir)
    count = 0
    for name, px in icon_sizes(os.path.join(d, "Contents.json")):
        target = os.path.join(d, name)
        if px is None:
            px = existing_px(target, MASTER)
        src = (tinted_master if (tinted_master is not None and "Tinted" in name)
               else master)
        if px == MASTER:
            src.save(target, "PNG")
        else:
            src.resize((px, px), Image.LANCZOS).save(target, "PNG")
        count += 1
    return count


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--root", default=".",
                    help="Root of the checked-out iLoader X tree")
    ap.add_argument("--font", default=None,
                    help="Path to DejaVuSans-Bold.ttf")
    args = ap.parse_args()
    root = args.root

    from PIL import Image  # noqa: F401 - used for LANCZOS resizes below

    font_path = find_font(args.font)
    print("Using font:", font_path)

    assets = os.path.join(root, "ios-app", "Assets.xcassets")
    total = 0

    main_master = draw_master(font_path, "main")
    tinted_master = draw_master(font_path, "tinted")
    total += write_set(root, os.path.join(assets, "AppIcon.appiconset"),
                       main_master, tinted_master)

    ios6_master = draw_master(font_path, "ios6")
    ios6_tinted_master = draw_master(font_path, "ios6-tinted")
    total += write_set(root, os.path.join(assets, "AppIcon-iOS6.appiconset"),
                       ios6_master, ios6_tinted_master)

    # In-app logo: the whole mark in red, light on white / dark on black.
    logo_light = draw_master(font_path, "logo-light")
    logo_dark = draw_master(font_path, "logo-dark")
    logo_dir = os.path.join(assets, "AppLogo.imageset")
    logo_px = existing_px(os.path.join(logo_dir, "AppLogo.png"), 256)
    logo_light.resize((logo_px, logo_px), Image.LANCZOS).save(
        os.path.join(logo_dir, "AppLogo.png"), "PNG")
    logo_dark.resize((logo_px, logo_px), Image.LANCZOS).save(
        os.path.join(logo_dir, "AppLogo-Dark.png"), "PNG")
    total += 2

    # README/docs icon: the main 1024 master, scaled to the existing size.
    docs_icon = os.path.join(root, "docs", "icon.png")
    docs_px = existing_px(docs_icon, 512)
    main_master.resize((docs_px, docs_px), Image.LANCZOS).save(docs_icon, "PNG")
    total += 1

    print(f"Wrote {total} icon PNGs.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
