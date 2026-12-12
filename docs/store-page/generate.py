# Copyright (c) 2026 MVdW-Software
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Generate the store-page artwork for MCDashboard-proxy.

Run from anywhere: `python3 docs/store-page/generate.py` (needs Pillow and a checkout of
`mcdashboard-server` and `mcdashboard-app` next to `mcdashboard-proxy`). Writes:

- `assets/proxy-icon.png` and `assets/proxy-icon-128.png`: the square mark, the app's cubes with a
  frosted-glass swap tile in front of them.
- `assets/proxy-logo.png`: the transparent banner at the top of the listing.
- `assets/proxy-sec-*.png`: section headers for the BBCode listing.
- `assets/proxy-diagram-direct.png` and `assets/proxy-diagram-tunnel.png`: the two topologies.

Pass `--publish` to copy everything to the site (`mcdashboard-server/docs/website/src/assets/store/`),
which serves it at https://mcdashboard.org/assets/store/. The listing points there; a site deploy is
needed before the images appear.
"""
import argparse
import shutil
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
SERVER = ROOT / "mcdashboard-server"
APP_ICON = ROOT / "mcdashboard-app" / "app" / "resources" / "icon.png"
FONTS = SERVER / "docs/website/node_modules/@fontsource"
OUT = HERE / "assets"
PUBLISH = SERVER / "docs/website/src/assets/store"

SS = 4  # draw at 4x and downsample, so text, arrows and corners are antialiased

BRAND = "#284cb5"
BRAND_LIGHT, GOLD = "#3b62d6", "#fcc419"
INK, MUTED = "#15171c", "#5a6175"


def hexc(value):
    value = value.lstrip("#")
    return tuple(int(value[i:i + 2], 16) for i in (0, 2, 4))


def font(package, weight, size):
    path = FONTS / package / "files" / f"{package}-latin-{weight}-normal.woff"
    return ImageFont.truetype(str(path), round(size * SS))


def canvas(w, h, bg=None):
    return Image.new("RGBA", (w * SS, h * SS), hexc(bg) + (255,) if bg else (0, 0, 0, 0))


def finish(img, w, h):
    return img.resize((w, h), Image.Resampling.LANCZOS)


# --- The square mark ---------------------------------------------------------------------------------

TILE_CENTRE = (675, 670)
TILE_SIZE = 320


def proxy_icon():
    """The app icon, with a frosted-glass swap tile in front of the cubes."""
    source = Image.open(APP_ICON).convert("RGBA")
    if source.width != source.height:
        raise SystemExit(f"{APP_ICON} is not square")

    size = 1024 * 2
    base = source.resize((size, size), Image.LANCZOS)

    def s(value):
        return int(round(value * 2))

    cx, cy = s(TILE_CENTRE[0]), s(TILE_CENTRE[1])
    tile = s(TILE_SIZE)
    half = tile // 2
    radius = int(tile * 0.28)
    centre = (cx, cy)

    def layer():
        return Image.new("RGBA", (size, size), (0, 0, 0, 0))

    def rotated(image):
        return image.rotate(-10, resample=Image.BICUBIC, center=centre, expand=False)

    mask = Image.new("L", (size, size), 0)
    ImageDraw.Draw(mask).rounded_rectangle(
        (cx - half, cy - half, cx + half, cy + half), radius=radius, fill=255
    )
    mask = rotated(mask)

    shadow = layer()
    ImageDraw.Draw(shadow).rounded_rectangle(
        (cx - half, cy - half + s(18), cx + half, cy + half + s(18)),
        radius=radius,
        fill=(8, 20, 54, 130),
    )
    shadow = rotated(shadow.filter(ImageFilter.GaussianBlur(s(26))))

    frost = layer()
    frost.paste(base.filter(ImageFilter.GaussianBlur(s(14))), (0, 0), mask)

    tile_mask = Image.new("L", (size, size), 0)
    ImageDraw.Draw(tile_mask).rounded_rectangle(
        (cx - half, cy - half, cx + half, cy + half), radius=radius, fill=255
    )
    tint = layer()
    tint_draw = ImageDraw.Draw(tint)
    for y in range(cy - half, cy + half + 1):
        progress = (y - (cy - half)) / (2 * half)
        tint_draw.line(
            (cx - half, y, cx + half, y),
            fill=(220, 232, 255, int(120 * (1 - progress) + 70 * progress)),
        )
    tint.putalpha(Image.composite(tint.split()[3], Image.new("L", (size, size), 0), tile_mask))
    tint = rotated(tint)

    border = layer()
    ImageDraw.Draw(border).rounded_rectangle(
        (cx - half, cy - half, cx + half, cy + half),
        radius=radius,
        outline=(255, 255, 255, 205),
        width=s(4),
    )
    border = rotated(border)

    glyph = layer()
    glyph_draw = ImageDraw.Draw(glyph)
    ink = (24, 42, 102, 252)
    scale = TILE_SIZE / 340
    thickness = s(32 * scale)
    corner = s(16 * scale)

    x0, x1 = s(TILE_CENTRE[0] - 108 * scale), s(TILE_CENTRE[0] + 52 * scale)
    y = s(TILE_CENTRE[1] - 48 * scale)
    glyph_draw.rounded_rectangle((x0, y - thickness // 2, x1, y + thickness // 2), radius=corner, fill=ink)
    glyph_draw.polygon(
        [(x1 - s(2), y - s(46 * scale)), (s(TILE_CENTRE[0] + 126 * scale), y),
         (x1 - s(2), y + s(46 * scale))],
        fill=ink,
    )

    x0, x1 = s(TILE_CENTRE[0] - 52 * scale), s(TILE_CENTRE[0] + 108 * scale)
    y = s(TILE_CENTRE[1] + 48 * scale)
    glyph_draw.rounded_rectangle((x0, y - thickness // 2, x1, y + thickness // 2), radius=corner, fill=ink)
    glyph_draw.polygon(
        [(x0 + s(2), y - s(46 * scale)), (s(TILE_CENTRE[0] - 126 * scale), y),
         (x0 + s(2), y + s(46 * scale))],
        fill=ink,
    )
    glyph = rotated(glyph)

    mark = base.copy()
    for element in (shadow, frost, tint, border, glyph):
        mark = Image.alpha_composite(mark, element)

    finish(mark, 512, 512).save(OUT / "proxy-icon.png", optimize=True)
    finish(mark, 128, 128).save(OUT / "proxy-icon-128.png", optimize=True)


# --- Section header: a word in Tektur with a brand rule ------------------------------------------------

def section(name, label):
    """A 560x86 transparent header: the title in brand blue with a gold-to-blue rule underneath."""
    w, h = 560, 86
    img = canvas(w, h)
    d = ImageDraw.Draw(img)
    d.text((4 * SS, 58 * SS), label, font=font("tektur", 700, 44), fill=hexc(BRAND_LIGHT), anchor="ls")

    y = 68 * SS
    bar = 3 * SS
    d.rounded_rectangle([2 * SS, y, 2 * SS + 36 * SS, y + bar], radius=bar / 2, fill=hexc(GOLD))
    start, end = 44 * SS, w * SS - 2 * SS
    for x in range(start, end):
        fade = 1 - (x - start) / max(end - start, 1)
        d.line([(x, y), (x, y + bar)], fill=hexc(BRAND) + (round(225 * fade ** 0.55),))
    finish(img, w, h).save(OUT / f"proxy-sec-{name}.png", optimize=True)


# --- Banner -------------------------------------------------------------------------------------------

def logo():
    """The transparent 900x200 banner: proxy mark, wordmark and one-line tagline, centred as a group."""
    w, h = 900, 200
    img = canvas(w, h)
    d = ImageDraw.Draw(img)

    size = 50
    f = font("tektur", 700, size)
    while d.textlength("MCDashboard-proxy", font=f) > 540 * SS:
        size -= 2
        f = font("tektur", 700, size)
    word_width = d.textlength("MCDashboard-proxy", font=f) / SS

    icon_size = 160
    gap = 24
    start = (w - (icon_size + gap + word_width)) / 2
    mark = Image.open(OUT / "proxy-icon.png").convert("RGBA").resize((icon_size * SS, icon_size * SS), Image.LANCZOS)  # the canvas is drawn at SS times the size
    img.alpha_composite(mark, (round(start * SS), (h - icon_size) // 2 * SS))

    text_x = start + icon_size + gap
    d.text((text_x * SS, 96 * SS), "MCDashboard-proxy", font=f, fill=hexc(BRAND), anchor="ls")

    rule_y = 111 * SS
    d.rounded_rectangle([text_x * SS, rule_y, (text_x + 64) * SS, rule_y + 3 * SS],
                        radius=1.5 * SS, fill=hexc(GOLD))
    d.text((text_x * SS, 139 * SS), "A caching, rate-limiting edge for your Minecraft server.",
           font=font("inter", 500, 20), fill=hexc(MUTED), anchor="ls")
    finish(img, w, h).save(OUT / "proxy-logo.png", optimize=True)


# --- Diagrams -----------------------------------------------------------------------------------------

DIAGRAM_W, DIAGRAM_H = 736, 260


def diagram_card(title):
    img = canvas(DIAGRAM_W, DIAGRAM_H)
    d = ImageDraw.Draw(img)
    d.rounded_rectangle(
        (1 * SS, 1 * SS, (DIAGRAM_W - 1) * SS, (DIAGRAM_H - 1) * SS),
        radius=16 * SS,
        fill=hexc("#f8f9fd") + (255,),
        outline=hexc("#e1e6f2") + (255,),
        width=1 * SS,
    )
    d.text((20 * SS, 27 * SS), title, font=font("inter", 700, 12.5), fill=hexc(BRAND_LIGHT), anchor="ls")
    return img, d


def box(d, x, y, w, h, title, subtitle, accent=False):
    d.rounded_rectangle(
        (x * SS, y * SS, (x + w) * SS, (y + h) * SS),
        radius=11 * SS,
        fill=hexc("#e9eefc" if accent else "#ffffff") + (255,),
        outline=hexc(BRAND if accent else "#cfd7ea") + (255,),
        width=int(1.4 * SS),
    )
    cx = (x + w / 2) * SS
    d.text((cx, (y + h / 2 - 7) * SS), title, font=font("inter", 600, 11.5),
           fill=hexc(INK), anchor="ms")
    d.text((cx, (y + h / 2 + 12) * SS), subtitle, font=font("inter", 400, 9.5),
           fill=hexc(MUTED), anchor="ms")


def arrow(d, x0, x1, y, color=BRAND_LIGHT, width=2.4, head=9):
    sign = 1 if x1 > x0 else -1
    d.rounded_rectangle(
        (min(x0, x1) * SS, (y - width / 2) * SS, (max(x0, x1) - head) * SS, (y + width / 2) * SS),
        radius=int((width / 2) * SS),
        fill=hexc(color) + (255,),
    )
    d.polygon(
        [
            (x1 * SS, y * SS),
            ((x1 - sign * head) * SS, (y - head * 0.62) * SS),
            ((x1 - sign * head) * SS, (y + head * 0.62) * SS),
        ],
        fill=hexc(color) + (255,),
    )


def dashed_line(d, x, y0, y1, color="#b7bdcf"):
    dash, gap, width = 5, 4, 1.6
    y = y0
    while y < y1:
        d.rounded_rectangle(
            (x * SS - width / 2 * SS, y * SS, x * SS + width / 2 * SS, min(y + dash, y1) * SS),
            radius=int(width / 2 * SS),
            fill=hexc(color) + (255,),
        )
        y += dash + gap


def diagram_bases(tunnel=False):
    title = ("Reverse tunnel: the plugin dials out" if tunnel
             else "Direct: the proxy calls the plugin")
    img, d = diagram_card(title)
    box(d, 20, 64, 164, 86, "Phone / app", "player device")
    box(d, 286, 64, 164, 86, "MCDashboard-proxy", "caching proxy", accent=True)
    box(d, 552, 64, 164, 86, "Minecraft server", "MCDashboard plugin")
    box(d, 286, 176, 164, 54, "Redis", "shared cache + limits")
    dashed_line(d, 368, 150, 176)

    arrow(d, 184, 286, 107)
    d.text((235 * SS, 94 * SS), "HTTPS / WSS", font=font("inter", 500, 9.5),
           fill=hexc(MUTED), anchor="ms")

    if tunnel:
        arrow(d, 552, 450, 107)
        d.text((501 * SS, 94 * SS), "one outbound WSS", font=font("inter", 500, 9.5),
               fill=hexc(MUTED), anchor="ms")
        d.text((501 * SS, 127 * SS), "no inbound port", font=font("inter", 500, 9),
               fill=hexc(MUTED), anchor="ms")
        note = "No inbound API port on the Minecraft server; only discovery stays reachable."
    else:
        arrow(d, 450, 552, 107)
        d.text((501 * SS, 94 * SS), "HTTP / WS", font=font("inter", 500, 9.5),
               fill=hexc(MUTED), anchor="ms")
        note = "The plugin's API ports stay private; only the proxy is public."

    d.text((20 * SS, 245 * SS), note, font=font("inter", 400, 9.5),
           fill=hexc(MUTED), anchor="ls")
    return img


def diagrams():
    finish(diagram_bases(False), DIAGRAM_W, DIAGRAM_H).save(
        OUT / "proxy-diagram-direct.png", optimize=True)
    finish(diagram_bases(True), DIAGRAM_W, DIAGRAM_H).save(
        OUT / "proxy-diagram-tunnel.png", optimize=True)


# --- Main ---------------------------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--publish", action="store_true",
                        help="copy the generated PNGs to the site's assets/store/")
    args = parser.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)

    proxy_icon()
    logo()
    for name, label in (
        ("why", "Why a proxy"),
        ("how", "How it works"),
        ("tunnel", "Reverse tunnel"),
        ("deploy", "Deployment"),
        ("ops", "Operations"),
        ("docs", "Documentation"),
    ):
        section(name, label)
    diagrams()

    if args.publish:
        PUBLISH.mkdir(parents=True, exist_ok=True)
        for path in sorted(OUT.glob("proxy-*.png")):
            shutil.copyfile(path, PUBLISH / path.name)
        print(f"published {len(list(OUT.glob('proxy-*.png')))} files to {PUBLISH}")
    print(f"wrote {len(list(OUT.glob('proxy-*.png')))} files to {OUT}")


if __name__ == "__main__":
    main()
