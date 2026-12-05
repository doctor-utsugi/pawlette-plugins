#!/usr/bin/env python3
"""Draws the tips of the brush packs and writes each pack's plugin.json and brushes.json.

    python tools/make_brushes.py

Everything is drawn here from a fixed seed, so the packs are original work (CC0).
"""
import json
import math
import pathlib
import random

from PIL import Image, ImageDraw, ImageFilter

PLUGINS = pathlib.Path(__file__).resolve().parent.parent / "plugins"
SIDE, S = 256, 4  # tips are SIDE px, drawn S times larger for smooth edges


def canvas():
    img = Image.new("L", (SIDE * S, SIDE * S), 0)
    return img, ImageDraw.Draw(img)


def finish(img, blur=0.0):
    img = img.resize((SIDE, SIDE), Image.LANCZOS)
    return img.filter(ImageFilter.GaussianBlur(blur)) if blur else img


def dot(d, x, y, rx, ry, v=255):
    d.ellipse([(x - rx) * S, (y - ry) * S, (x + rx) * S, (y + ry) * S], fill=v)


def stroke(d, points, widths, v=255):
    for i in range(len(points) - 1):
        (x0, y0), (x1, y1) = points[i], points[i + 1]
        for k in range(90):
            t = k / 90
            w = widths[i] + (widths[i + 1] - widths[i]) * t
            dot(d, x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, w / 2, w / 2, v)


# Strand tips run along x (the line's direction); their bristles are spread along y.
def bristle(r):
    img, d = canvas()
    for _ in range(26):
        y = 128 + r.gauss(0, 52)
        if 14 < y < 242:
            dot(d, r.uniform(108, 148), y, r.uniform(12, 30), r.uniform(1.2, 5), r.randint(170, 255))
    return finish(img)


def sumi(r):
    img, d = canvas()
    for lane in range(9):  # separate lanes keep the paper showing between the hairs
        y = 28 + lane * 25 + r.uniform(-5, 5)
        dot(d, r.uniform(110, 146), y, r.uniform(7, 24), r.uniform(2.5, 7.5), r.randint(110, 255))
    return finish(img, 0.8)


def splatter(r):
    img, d = canvas()
    for _ in range(34):
        a, far = r.uniform(0, math.tau), abs(r.gauss(0, 55))
        size = max(1.5, r.expovariate(1 / 7))
        x, y = 128 + math.cos(a) * far, 128 + math.sin(a) * far
        if 20 < x < 236 and 20 < y < 236:
            dot(d, x, y, min(size, 22), min(size, 22))
    return finish(img)


def graphite(r):
    img = Image.new("L", (SIDE, SIDE), 0)
    px = img.load()
    for y in range(SIDE):
        for x in range(SIDE):
            far = math.hypot(x - 128, y - 128) / 118
            if far < 1 and r.random() < 0.72 * (1 - far ** 3):
                px[x, y] = r.randint(120, 255)
    return img.filter(ImageFilter.GaussianBlur(1.1))


def stipple(r):
    img, d = canvas()
    for _ in range(14):
        a, far = r.uniform(0, math.tau), 100 * math.sqrt(r.random())
        size = r.uniform(6, 11)
        dot(d, 128 + math.cos(a) * far, 128 + math.sin(a) * far, size, size)
    return finish(img)


def fur(r):
    img, d = canvas()
    for _ in range(30):
        x, y = r.uniform(30, 150), r.uniform(40, 216)
        bend = r.uniform(-26, 26)
        stroke(d, [(x, y), (x + 40, y + bend * 0.35), (x + 86, y + bend)], [6.5, 3.5, 0.5])
    return finish(img)


def hair(r):
    img, d = canvas()
    for _ in range(15):
        y = 128 + r.gauss(0, 48)
        if 12 < y < 244:
            dot(d, 128, y, 46, r.uniform(0.9, 2.6), r.randint(150, 255))
    return finish(img)


def foliage(r):
    img = Image.new("L", (SIDE, SIDE), 0)
    for _ in range(17):
        a, far = r.uniform(0, math.tau), 78 * math.sqrt(r.random())
        leaf, d = canvas()
        long, wide = r.uniform(24, 40), r.uniform(10, 17)
        top = [(128 - long + i * long / 6, 128 - wide * math.sin(i * math.pi / 12)) for i in range(13)]
        low = [(x, 256 - y) for x, y in reversed(top)]
        d.polygon([(x * S, y * S) for x, y in top + low], fill=r.randint(185, 255))
        leaf = finish(leaf).rotate(r.uniform(0, 360), resample=Image.BICUBIC)
        shift = Image.new("L", (SIDE, SIDE), 0)
        shift.paste(leaf, (int(math.cos(a) * far), int(math.sin(a) * far)))
        img.paste(255, (0, 0), shift.point(lambda v: v * 9 // 10))
    return img


def tall_grass(r):
    img, d = canvas()
    for _ in range(13):
        x = r.uniform(60, 196)
        lean, high = r.uniform(-54, 54), r.uniform(120, 222)
        stroke(d, [(x, 240), (x + lean * 0.25, 240 - high * 0.55), (x + lean, 240 - high)], [11, 7, 0.5])
    return finish(img)


def smoke(r):
    img, d = canvas()
    for _ in range(38):
        a, far = r.uniform(0, math.tau), 62 * math.sqrt(r.random())
        size = r.uniform(14, 36)
        dot(d, 128 + math.cos(a) * far, 128 + math.sin(a) * far, size, size, r.randint(40, 120))
    return finish(img, 9)


def snow(r):
    img, d = canvas()
    dot(d, 128, 128, 70, 70)
    return finish(img, 17)


def brush(title, tip, width, **settings):
    base = {"title": title, "width": width, "min_size": 0.35, "curve": "0,0;1,1;", "hardness": 1.0,
            "flow": 1.0, "spacing": 0.1, "paint": True, "pressure_flow": True, "tip_png": tip + ".png"}
    base.update(settings)
    return base


PACKS = {
    "brushes-ink": {
        "name": "Ink and sketch brushes", "group": "Ink",
        "summary": "Bristle ink, dry sumi, splatter, a soft 6B pencil and stipple",
        "tips": {"bristle": bristle, "sumi": sumi, "splatter": splatter, "graphite": graphite, "stipple": stipple},
        "brushes": [
            brush("Bristle ink", "bristle", 40.0, min_size=0.25, spacing=0.06, tip_follow=True, pressure_flow=False, stab=2),
            brush("Dry sumi", "sumi", 90.0, flow=0.8, spacing=0.14, tip_follow=True, size_jitter=0.2, opacity_jitter=0.55),
            brush("Ink splatter", "splatter", 120.0, min_size=0.6, spacing=0.9, scatter=0.5, size_jitter=0.6, angle_jitter=1.0),
            brush("Soft 6B", "graphite", 22.0, min_size=0.4, flow=0.4, spacing=0.12, angle_jitter=1.0, even_spacing=True),
            brush("Stipple", "stipple", 60.0, min_size=0.7, spacing=0.7, scatter=0.25, angle_jitter=1.0, size_jitter=0.2),
        ],
    },
    "brushes-nature": {
        "name": "Nature brushes", "group": "Nature",
        "summary": "Fur, hair strands, foliage, tall grass, smoke and snow",
        "tips": {"fur": fur, "hair": hair, "foliage": foliage, "tall-grass": tall_grass, "smoke": smoke, "snow": snow},
        "brushes": [
            brush("Fur", "fur", 90.0, min_size=0.4, spacing=0.22, tip_follow=True, angle_jitter=0.05, size_jitter=0.25),
            brush("Hair strands", "hair", 50.0, min_size=0.15, spacing=0.07, tip_follow=True, pressure_flow=False, stab=3),
            brush("Foliage", "foliage", 150.0, min_size=0.6, spacing=0.55, scatter=0.45, size_jitter=0.45, angle_jitter=1.0, pressure_flow=False),
            brush("Tall grass", "tall-grass", 130.0, min_size=0.5, spacing=0.42, scatter=0.08, size_jitter=0.4, angle_jitter=0.02, pressure_flow=False),
            brush("Smoke", "smoke", 180.0, min_size=0.5, flow=0.16, spacing=0.3, scatter=0.3, size_jitter=0.35, angle_jitter=1.0),
            brush("Snow", "snow", 200.0, min_size=0.7, spacing=0.5, scatter=1.4, density=3, size_jitter=0.8, particle=0.15, pressure_flow=False),
        ],
    },
}


def main():
    for ident, pack in PACKS.items():
        folder = PLUGINS / ident
        folder.mkdir(exist_ok=True)
        for name, draw in pack["tips"].items():
            alpha = draw(random.Random(f"{ident}/{name}"))
            tip = Image.new("RGBA", alpha.size, (255, 255, 255, 0))
            tip.putalpha(alpha)
            tip.save(folder / f"{name}.png", optimize=True)
        (folder / "brushes.json").write_text(json.dumps({"group": pack["group"], "brushes": pack["brushes"]}, indent=1) + "\n")
        manifest = {"id": ident, "version": 1, "name": pack["name"], "summary": pack["summary"], "licence": "CC0-1.0",
                    "icon": "icon.png", "engine": "brush_pack",
                    "files": ["plugin.json", "icon.png", "brushes.json"] + [f"{n}.png" for n in pack["tips"]], "actions": []}
        (folder / "plugin.json").write_text(json.dumps(manifest, indent=1) + "\n")
        print(ident, len(pack["brushes"]), "brushes")


if __name__ == "__main__":
    main()
