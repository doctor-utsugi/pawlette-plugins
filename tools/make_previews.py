#!/usr/bin/env python3
"""Before and after pictures for the plugin details window, plugins/<id>/before.png and after.png.

    python -I tools/make_previews.py

The "before" pictures are abstract shapes drawn here; each "after" is that plugin's own model
run on it (Flat colours: the same fill the app does). Needs numpy, scipy, Pillow and onnxruntime,
and the models next to their plugin.json.
"""
import math
import pathlib

import numpy as np
import onnxruntime
from PIL import Image, ImageChops, ImageDraw, ImageFilter
from scipy import ndimage

ROOT = pathlib.Path(__file__).resolve().parent.parent / "plugins"
W, H = 600, 300
SS = 3  # drawn this many times larger, then shrunk, for smooth edges
PASTELS = [(159, 195, 245), (246, 194, 122), (242, 166, 181), (134, 207, 195), (199, 182, 245), (255, 217, 107),
           (171, 214, 140), (245, 170, 140)]


def shapes():
    """Closed outlines as point lists, in preview pixels: a blob, a ring of petals, a wave band, a circle."""
    out = []
    blob = [(160 + (110 + 18 * math.sin(3 * a)) * math.cos(a), 165 + (85 + 14 * math.cos(2 * a)) * math.sin(a))
            for a in np.linspace(0, 2 * math.pi, 240)]
    out.append(blob)
    out.append([(160 + 45 * math.cos(a), 165 + 38 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 120)])
    for k in range(5):
        c = 2 * math.pi * k / 5 - math.pi / 2
        out.append([(430 + 62 * math.cos(c) + 34 * math.cos(a) * math.cos(c) - 18 * math.sin(a) * math.sin(c),
                     110 + 62 * math.sin(c) + 34 * math.cos(a) * math.sin(c) + 18 * math.sin(a) * math.cos(c))
                    for a in np.linspace(0, 2 * math.pi, 90)])
    out.append([(430 + 26 * math.cos(a), 110 + 26 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 90)])
    top = [(x, 245 + 14 * math.sin(x / 38)) for x in np.linspace(300, 590, 120)]
    out.append(top + [(x, 278 + 10 * math.sin(x / 30 + 1)) for x in np.linspace(590, 300, 120)])
    return out


def line_art(width=3.0, jitter=0.0, passes=1, ink=(36, 38, 47), seed=1):
    """The shapes' outlines on a clear page, RGBA at preview size."""
    rng = np.random.default_rng(seed)
    big = Image.new("RGBA", (W * SS, H * SS), (0, 0, 0, 0))
    d = ImageDraw.Draw(big)
    for shape in shapes():
        for _ in range(passes):
            wobble = rng.normal(0, jitter, (len(shape), 2)) if jitter else np.zeros((len(shape), 2))
            wobble = ndimage.gaussian_filter1d(wobble, 6, axis=0, mode="wrap")
            pts = [((x + dx) * SS, (y + dy) * SS) for (x, y), (dx, dy) in zip(shape, wobble)]
            d.line(pts + pts[:1], fill=ink + (255,), width=round(width * SS), joint="curve")
    return big.resize((W, H), Image.LANCZOS)


def on_white(rgba, paper=(255, 255, 255)):
    page = Image.new("RGB", rgba.size, paper)
    page.paste(rgba, mask=rgba.getchannel("A"))
    return page


def flats(lines):
    """Every closed area under the lines its own pastel, as the app's Flat colours fills them."""
    open_ = np.asarray(lines.getchannel("A")) < 128
    labels, n = ndimage.label(open_)
    out = np.zeros((H, W, 3), np.uint8) + 255
    sizes = ndimage.sum(open_, labels, range(1, n + 1))
    outside = labels[0, 0]
    for k in range(1, n + 1):
        if k != outside and sizes[k - 1] > 40:
            out[labels == k] = PASTELS[k % len(PASTELS)]
    grown = ndimage.grey_dilation(out, size=(3, 3, 1))  # the fill runs under the lines
    page = Image.fromarray(np.where(open_[..., None], out, grown))
    page.paste(lines, mask=lines.getchannel("A"))
    return page


def photo_of_sketch(seed=2):
    """The shapes in pencil, some hatching, on grainy paper under uneven light, slightly soft."""
    rng = np.random.default_rng(seed)
    pencil = line_art(width=1.4, jitter=1.2, passes=3, ink=(70, 66, 62), seed=seed)
    sheet = on_white(pencil, (236, 230, 218))
    d = ImageDraw.Draw(sheet)
    for k in range(14):
        x = 120 + 7 * k
        d.line([(x, 205), (x + 22, 180)], fill=(110, 104, 98), width=1)
    a = np.asarray(sheet, float)
    a += rng.normal(0, 6, (H, W, 1))
    yy, xx = np.mgrid[0:H, 0:W]
    light = 1.05 - 0.45 * (((xx - 180) / W) ** 2 + ((yy - 90) / H) ** 2)
    a = np.clip(a * light[..., None], 0, 255).astype(np.uint8)
    return Image.fromarray(a).filter(ImageFilter.GaussianBlur(0.7))


def jpeg(img, quality):
    import io
    buf = io.BytesIO()
    img.save(buf, "JPEG", quality=quality)
    return Image.open(buf).convert("RGB")


def run_tiled(model, img, tile, scale, pad=16):
    """A 4x model over overlapping tiles, as the app runs tiled_image plugins."""
    s = onnxruntime.InferenceSession(str(model))
    name = s.get_inputs()[0].name
    a = np.asarray(img, np.float32) / 255
    h0, w0 = a.shape[:2]
    a = np.pad(a, ((0, max(0, tile - h0)), (0, max(0, tile - w0)), (0, 0)), mode="edge")
    h, w = a.shape[:2]
    out = np.zeros((h * scale, w * scale, 3), np.float32)
    step = tile - 2 * pad
    for y in range(0, h, step):
        for x in range(0, w, step):
            x0, y0 = max(0, min(x - pad, w - tile)), max(0, min(y - pad, h - tile))
            patch = a[y0:y0 + tile, x0:x0 + tile].transpose(2, 0, 1)[None]
            got = s.run(None, {name: patch})[0][0].transpose(1, 2, 0)
            ix0, iy0 = (x - x0), (y - y0)
            cw, ch = min(step, w - x), min(step, h - y)
            out[y * scale:(y + ch) * scale, x * scale:(x + cw) * scale] = \
                got[iy0 * scale:(iy0 + ch) * scale, ix0 * scale:(ix0 + cw) * scale]
    out = out[:h0 * scale, :w0 * scale]
    return Image.fromarray((np.clip(out, 0, 1) * 255).round().astype(np.uint8))


def read_lines(model, img):
    s = onnxruntime.InferenceSession(str(model))
    a = np.asarray(img, np.float32).transpose(2, 0, 1)[None] / 255
    g = s.run(None, {"image": a})[0][0, 0]
    return Image.fromarray((np.clip(g, 0, 1) * 255).round().astype(np.uint8)).convert("RGB")


def matte(model, img, side, mean, std):
    s = onnxruntime.InferenceSession(str(model))
    a = np.asarray(img.resize((side, side), Image.BILINEAR), np.float32) / 255
    a = ((a - mean) / std).transpose(2, 0, 1)[None].astype(np.float32)
    m = s.run(None, {s.get_inputs()[0].name: a})[0][0, 0]
    m = (m - m.min()) / max(1e-6, m.max() - m.min())
    alpha = Image.fromarray((m * 255).astype(np.uint8)).resize(img.size, Image.BILINEAR)
    checks = Image.new("RGB", img.size, (255, 255, 255))
    d = ImageDraw.Draw(checks)
    for y in range(0, H, 15):
        for x in range(0, W, 15):
            if (x // 15 + y // 15) % 2:
                d.rectangle([x, y, x + 14, y + 14], fill=(228, 228, 232))
    checks.paste(img, mask=alpha)
    return checks


def ball_scene(flat=False, cx=300, cy=160, r=95, clear=0):
    """A glossy (or cel-shaded) ball and ring on a busy background."""
    big = Image.new("RGB", (W * SS, H * SS))
    a = np.zeros((H * SS, W * SS, 3), float)
    yy, xx = np.mgrid[0:H * SS, 0:W * SS] / SS
    a[...] = np.array([120, 170, 150]) * (1 - yy[..., None] / H) + np.array([60, 90, 120]) * (yy[..., None] / H)
    if flat:
        a[yy > 200 + 12 * np.sin(xx / 50)] = (110, 150, 95)
    big = Image.fromarray(a.astype(np.uint8))
    d = ImageDraw.Draw(big)
    rng = np.random.default_rng(5)
    for _ in range(26):
        x, y, b = rng.uniform(0, W), rng.uniform(0, H), rng.uniform(6, 26)
        c = tuple(int(v) for v in rng.uniform(150, 240, 3))
        if math.hypot(x - cx, y - cy) > clear + b:
            d.ellipse([(x - b) * SS, (y - b) * SS, (x + b) * SS, (y + b) * SS], fill=c)
    body = np.hypot(xx - cx, yy - cy) < r
    shade = np.clip(((xx - cx) * -0.5 + (yy - cy) * -0.7) / r * 0.5 + 0.6, 0, 1)
    if flat:
        shade = np.where(shade > 0.45, 1.0, 0.72)
    ball = np.array([226, 92, 110])[None, None] * (0.45 + 0.6 * shade[..., None])
    arr = np.asarray(big, float)
    arr[body] = np.clip(ball[body], 0, 255)
    if not flat:
        glint = np.hypot(xx - cx + r * 0.37, yy - cy + r * 0.42) < r * 0.19
        arr[glint] = arr[glint] * 0.3 + 255 * 0.7
    big = Image.fromarray(arr.astype(np.uint8))
    if flat:
        ImageDraw.Draw(big).ellipse([(cx - r) * SS, (cy - r) * SS, (cx + r) * SS, (cy + r) * SS], outline=(40, 30, 40), width=4 * SS)
    return big.resize((W, H), Image.LANCZOS)


def erase(model, scene, box):
    """The selection painted over by the eraser model, on a 512 px square round it."""
    s = onnxruntime.InferenceSession(str(model))
    x0, y0 = (box[0] + box[2]) // 2 - 150, 0
    crop = scene.crop((x0, y0, x0 + 300, y0 + 300)).resize((512, 512), Image.LANCZOS)
    mask = Image.new("L", (300, 300), 0)
    ImageDraw.Draw(mask).ellipse([box[0] - x0 - 8, box[1] - 8, box[2] - x0 + 8, box[3] + 8], fill=255)
    m = np.asarray(mask.resize((512, 512), Image.NEAREST)) > 0
    known = np.where(m, 0.0, 1.0).astype(np.float32)
    rgb = np.asarray(crop, np.float32) / 127.5 - 1
    inp = np.concatenate([(known - 0.5)[None], (rgb * known[..., None]).transpose(2, 0, 1)])[None].astype(np.float32)
    got = s.run(None, {s.get_inputs()[0].name: inp})[0][0].transpose(1, 2, 0)
    drawn = Image.fromarray(np.clip((got * 0.5 + 0.5) * 255, 0, 255).astype(np.uint8)).resize((300, 300), Image.LANCZOS)
    out = scene.copy()
    out.paste(drawn, (x0, y0), mask.filter(ImageFilter.GaussianBlur(1)))
    return out


def save(plugin, before, after):
    folder = ROOT / plugin
    before.convert("RGB").save(folder / "before.png", optimize=True)
    after.convert("RGB").save(folder / "after.png", optimize=True)
    print(plugin, (folder / "before.png").stat().st_size + (folder / "after.png").stat().st_size, "bytes")


def main():
    lines = line_art()
    save("flat-colours", on_white(lines), flats(lines))
    sketch = photo_of_sketch()
    save("line-art", sketch, read_lines(ROOT / "line-art/model.onnx", sketch))
    grainy = np.asarray(photo_of_sketch(seed=3), float) + np.random.default_rng(4).normal(0, 14, (H, W, 1))
    scan = jpeg(Image.fromarray(np.clip(grainy, 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.3)), 12)
    save("clean-scans", scan, run_tiled(ROOT / "clean-scans/model.onnx", scan, 192, 4).resize((W, H), Image.LANCZOS))
    small = jpeg(flats(lines).resize((W // 2, H // 2), Image.BILINEAR), 30)
    save("upscale-anime", small.resize((W, H), Image.BILINEAR),
         run_tiled(ROOT / "upscale-anime/model.onnx", small, 192, 4).resize((W, H), Image.LANCZOS))
    mean = np.array([0.485, 0.456, 0.406], np.float32)
    scene = ball_scene()
    save("remove-background", scene, matte(ROOT / "remove-background/model.onnx", scene, 320, mean,
                                           np.array([0.229, 0.224, 0.225], np.float32)))
    # Remove background (HQ) is made for drawn characters, which these previews never show: no picture.
    small_ball = ball_scene(cx=300, cy=170, r=42, clear=70)
    picked = small_ball.copy()
    d = ImageDraw.Draw(picked)
    for a in range(0, 360, 12):  # a dashed selection round the ball
        d.arc([250, 120, 350, 220], a, a + 7, fill=(30, 30, 30), width=2)
    save("local-ai-tools", picked, erase(ROOT / "local-ai-tools/model.onnx", small_ball, (258, 128, 342, 212)))

if __name__ == "__main__":
    main()
