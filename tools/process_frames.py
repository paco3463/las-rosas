"""Turn the Blender renders into web frames.

For every master PNG in blender/renders/{desktop,mobile}:
  - adds neon bloom (soft red glow around the brightest parts) and a light vignette
  - writes WebP frames for each size the site loads:
      desktop 2560x1440 -> assets/frames/d2560/f_0001.webp and d1920
      mobile  1440x2560 -> assets/frames/m1440 and m1080
  - writes the final frame as the hero poster (JPEG) and a social share image

Skips frames already written, so it can run while Blender is still rendering.
Usage: python3 tools/process_frames.py [--force]
"""
import os, sys, glob
from multiprocessing import Pool
import numpy as np
from PIL import Image, ImageFilter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REN = os.path.join(ROOT, "blender", "renders")
OUT = os.path.join(ROOT, "assets", "frames")
FORCE = "--force" in sys.argv

SETS = {
    "desktop": [("d2560", (2560, 1440), 74), ("d1920", (1920, 1080), 76)],
    "mobile": [("m1440", (1440, 2560), 74), ("m1080", (1080, 1920), 76)],
}

def bloom(img):
    a = np.asarray(img).astype(np.float32) / 255.0
    h, w = a.shape[:2]
    short = min(w, h)
    # only the neon tube cores glow: they are near white, while lit petals and brick stay red
    # (low green), so key on the green channel
    key = np.clip((a[..., 1] - 0.42) / 0.45, 0, 1) ** 1.3
    # grade: push the hot orange-reds (petals close to the key light) back to crimson
    orange = np.clip((a[..., 0] - 0.5) / 0.45, 0, 1) * (1 - np.clip(key * 2, 0, 1))
    a = a.copy()
    a[..., 1] *= 1 - 0.45 * orange
    a[..., 2] *= 1 - 0.12 * orange
    hi = a * key[..., None]
    hi8 = Image.fromarray((hi * 255).astype(np.uint8))
    glow = np.zeros_like(a)
    for frac, wgt in ((0.004, 0.55), (0.012, 0.5), (0.032, 0.45), (0.07, 0.3)):
        b = np.asarray(hi8.filter(ImageFilter.GaussianBlur(short * frac))).astype(np.float32) / 255.0
        glow += b * wgt
    tint = np.array([1.0, 0.32, 0.36], np.float32)
    out = a + glow * tint
    # vignette
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    rx, ry = (xx / w - 0.5) * 2, (yy / h - 0.5) * 2
    v = 1 - 0.32 * np.clip((rx ** 2 + ry ** 2) / 2, 0, 1) ** 1.2
    out *= v[..., None]
    # soft shoulder instead of a hard clip
    out = np.where(out > 0.85, 0.85 + 0.15 * np.tanh((out - 0.85) / 0.15), out)
    return Image.fromarray((np.clip(out, 0, 1) * 255).astype(np.uint8))

def work(job):
    kind, src = job
    n = int(os.path.basename(src).split("_")[-1].split(".")[0])
    targets = [(os.path.join(OUT, name, f"f_{n:04d}.webp"), size, q) for name, size, q in SETS[kind]]
    if not FORCE and all(os.path.exists(t) for t, _, _ in targets):
        return None
    img = bloom(Image.open(src).convert("RGB"))
    for path, size, q in targets:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        im = img if img.size == size else img.resize(size, Image.LANCZOS)
        im.save(path, "WEBP", quality=q, method=5)
    return n

if __name__ == "__main__":
    jobs = []
    for kind in SETS:
        for src in sorted(glob.glob(os.path.join(REN, kind, f"{kind}_*.png"))):
            jobs.append((kind, src))
    with Pool(6) as p:
        done = [x for x in p.imap_unordered(work, jobs) if x is not None]
    print("processed", len(done), "of", len(jobs))
    # posters from the last frame
    for kind, name, poster in (("desktop", "d1920", "hero-desktop.jpg"), ("mobile", "m1080", "hero-mobile.jpg")):
        last = sorted(glob.glob(os.path.join(OUT, name, "f_*.webp")))
        if last and last[-1].endswith("f_0200.webp"):
            im = Image.open(last[-1]).convert("RGB")
            im.save(os.path.join(ROOT, "assets", "img", poster), quality=86)
            if kind == "desktop":
                w, h = im.size
                share = im.resize((1200, int(h * 1200 / w)), Image.LANCZOS)
                top = (share.size[1] - 630) // 2
                share.crop((0, top, 1200, top + 630)).save(os.path.join(ROOT, "assets", "img", "share.jpg"), quality=86)
    for name in ("d2560", "d1920", "m1440", "m1080"):
        fs = glob.glob(os.path.join(OUT, name, "*.webp"))
        if fs:
            print(name, len(fs), "frames", round(sum(os.path.getsize(f) for f in fs) / 1e6, 1), "MB")
