"""Las Rosas: 10-second Instagram launch reel from the Blender render.

Uses the mobile camera's master frames (blender/renders/mobile, 1440x2560), grades them with
the same bloom as the site (tools/process_frames.bloom), and builds a 1080x1920 reel:

  0.0 - 8.0 s   the animation, 200 frames at 25 fps: petals fly in, the rose spins,
                the neon sign flickers on, the rose drops away
  8.0 - 10.0 s  the lit sign holds with a slow push-in under the LAS ROSAS end card

Type matches the site: Anton for the big words, Space Mono for the small lines.
Text stays inside Instagram's safe area (clear of the top bar and the caption at the bottom)
and inside the 4:5 grid crop.

Usage: python3 tools/make_reel.py [--fonts DIR] [--out out/reel]
Writes las-rosas-launch-reel.mp4 and cover.jpg (silent: add a song in Instagram).
"""
import os, sys, glob, argparse, subprocess
from multiprocessing import Pool
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
from process_frames import bloom  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--fonts", default="/Volumes/BIGGER ONE/CLAUDE FILES /ETSY SHIRT AGENT/assets/fonts")
ap.add_argument("--out", default=os.path.join(ROOT, "out", "reel"))
ap.add_argument("--frames", default=os.path.join(ROOT, "blender", "renders", "mobile"))
ap.add_argument("--preview", default="", help="comma list of output frame numbers to save as PNG only")
args = ap.parse_args()

W, H, FPS = 1080, 1920, 25
N_ANIM = 200
N_HOLD = 50                       # 2 s on the lit sign
TOTAL = N_ANIM + N_HOLD           # 250 frames = 10 s
BASE = os.path.join(args.out, "base")

BONE = (239, 228, 221)
ASH = (178, 160, 155)
BLOOD = (227, 20, 31)
NEON = (255, 42, 61)
NEON_HOT = (255, 231, 228)

def font(name, size):
    return ImageFont.truetype(os.path.join(args.fonts, name), size)

ANTON = "Anton-Regular.ttf"
MONO = "SpaceMono-Bold.ttf"

# ---------------------------------------------------------------- base frames
def grade(i):
    dst = os.path.join(BASE, f"b_{i:04d}.png")
    if os.path.exists(dst):
        return
    src = os.path.join(args.frames, f"mobile_{i:04d}.png")
    img = bloom(Image.open(src).convert("RGB")).resize((W, H), Image.LANCZOS)
    img.save(dst, compress_level=1)

# ---------------------------------------------------------------- text layers
def tracked(draw, xy, text, fnt, fill, tracking=0.0, anchor_center=True):
    """Draw text with letter spacing (tracking in em). Returns the drawn width."""
    widths = [draw.textlength(c, font=fnt) for c in text]
    total = sum(widths) + tracking * fnt.size * (len(text) - 1)
    x, y = xy
    if anchor_center:
        x -= total / 2
    for c, w in zip(text, widths):
        draw.text((x, y), c, font=fnt, fill=fill, anchor="ls")  # y is the baseline
        x += w + tracking * fnt.size
    return total

def layer(lines):
    """lines: list of (text, font, color, y, tracking). Returns an RGBA layer W x H."""
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    for text, fnt, color, y, tr in lines:
        tracked(d, (W / 2, y), text, fnt, color + (255,), tr)
    return im

def neon_layers(lines):
    """Neon tube type: hot core + red glow, both as float arrays to add onto the frame."""
    core = layer([(t, f, NEON_HOT, y, tr) for t, f, _, y, tr in lines])
    a = np.asarray(core.split()[3]).astype(np.float32) / 255.0
    m = Image.fromarray((a * 255).astype(np.uint8))
    glow = np.zeros((H, W), np.float32)
    for r, wgt in ((3, .9), (10, .8), (26, .6), (60, .35)):
        glow += np.asarray(m.filter(ImageFilter.GaussianBlur(r))).astype(np.float32) / 255.0 * wgt
    red = np.array(NEON, np.float32) / 255.0
    hot = np.array(NEON_HOT, np.float32) / 255.0
    add = glow[..., None] * red[None, None, :]
    return a, add, hot

def shadowed(lines, blur=22, alpha=.75):
    """Solid type with a soft dark shadow under it, like the site's hero words."""
    txt = layer(lines)
    sh = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    sa = txt.split()[3].filter(ImageFilter.GaussianBlur(blur)).point(lambda v: int(v * alpha))
    sh.putalpha(sa)
    out = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    out.alpha_composite(sh, (0, 10))
    out.alpha_composite(txt)
    return out

def build_layers():
    # every y is a baseline. Anton's capitals are 0.86 em tall, Space Mono's 0.70 em.
    # The sign's lit bottom edge sits near y 1140 at the end; everything stays above y 1500
    # (Instagram's caption) and below y 260 (its top bar).
    L = {}
    # beat 1: while the petals fly in (kicker, then the line one body line under it)
    L["petal"] = shadowed([
        ("ALLAPATTAH · MIAMI", font(MONO, 26), ASH, 1290, .32),
        ("PETAL BY PETAL.", font(ANTON, 118), BONE, 1421, .01),
    ])
    # beat 2: the sign flickers on
    L["lights"] = neon_layers([("LIGHTS ON.", font(ANTON, 150), None, 1430, .02)])
    # end card: the site's hero words on one line under the sign, the site under them
    L["city"] = shadowed([("MIAMI", font(MONO, 28), BONE, 300, .6)], blur=10)
    L["title"] = shadowed([("LAS ROSAS", font(ANTON, 190), BLOOD, 1378, .01)], blur=30, alpha=.8)
    L["site"] = shadowed([("THE NEW SITE IS LIVE", font(MONO, 27), BONE, 1436, .28)], blur=10)
    L["url"] = neon_layers([("LASROSASMIAMI.COM", font(ANTON, 46), None, 1496, .06)])
    return L

# ---------------------------------------------------------------- timing helpers
def ss(a, b, x):
    t = min(1.0, max(0.0, (x - a) / (b - a)))
    return t * t * (3 - 2 * t)

def window(f, a, b, fade=8):
    return ss(a, a + fade, f) * (1 - ss(b - fade, b, f))

FLICK = [1, 0, 1, 1, 0, .4, 1, 0, 1, 1, 1, .6, 1, 1, 1, 1]

def flicker(f, start):
    k = int(f - start)
    if k < 0:
        return 0.0
    return FLICK[k] if k < len(FLICK) else 1.0

def shift(rgba, dy):
    if abs(dy) < .5:
        return rgba
    out = Image.new("RGBA", rgba.size, (0, 0, 0, 0))
    out.alpha_composite(rgba, (0, int(round(dy))))
    return out

# ---------------------------------------------------------------- compose one output frame
def compose(f, L):
    src = min(f, N_ANIM - 1) + 1
    base = Image.open(os.path.join(BASE, f"b_{src:04d}.png")).convert("RGB")
    if f >= N_ANIM:  # hold: slow push-in on the lit sign
        s = 1 + 0.035 * ss(N_ANIM, TOTAL - 1, f)
        cw, ch = W / s, H / s
        cx, cy = W / 2, H * 0.40
        box = (cx - cw / 2, cy - ch * 0.40, cx + cw / 2, cy + ch * 0.60)
        base = base.resize((W, H), Image.LANCZOS, box=box)
    frame = np.asarray(base).astype(np.float32) / 255.0

    def put(rgba, op, dy=0.0):
        nonlocal frame
        if op <= 0.001:
            return
        im = shift(rgba, dy)
        a = np.asarray(im).astype(np.float32) / 255.0
        al = a[..., 3:4] * op
        frame = frame * (1 - al) + a[..., :3] * al

    def put_neon(nl, op):
        nonlocal frame
        if op <= 0.001:
            return
        a, add, hot = nl
        frame = frame + add * op
        al = (a * op)[..., None]
        frame = frame * (1 - al) + hot[None, None, :] * al

    # beat 1: 0.6 - 2.9 s
    o = window(f, 15, 72, 10)
    put(L["petal"], o, 18 * (1 - ss(15, 30, f)))
    # beat 2: 4.6 - 6.2 s, flickers on with the sign
    o = window(f, 114, 156, 8) * flicker(f, 114)
    put_neon(L["lights"], o)
    # end card: words land as the rose drops away (site: frames 178-196)
    put(L["city"], ss(176, 192, f))
    put(L["title"], ss(178, 194, f), 50 * (1 - ss(178, 198, f)))
    put(L["site"], ss(198, 212, f))
    put_neon(L["url"], ss(200, 214, f) * flicker(f, 200))

    # open from black
    if f < 9:
        frame *= ss(0, 9, f)
    return (np.clip(frame, 0, 1) * 255).astype(np.uint8)

# ---------------------------------------------------------------- main
if __name__ == "__main__":
    os.makedirs(BASE, exist_ok=True)
    have = sorted(glob.glob(os.path.join(args.frames, "mobile_*.png")))
    if len(have) < N_ANIM:
        sys.exit(f"only {len(have)} of {N_ANIM} mobile frames rendered")
    with Pool(6) as p:
        p.map(grade, range(1, N_ANIM + 1))
    L = build_layers()
    if args.preview:
        for f in [int(x) for x in args.preview.split(",")]:
            Image.fromarray(compose(f, L)).save(os.path.join(args.out, f"preview_{f:03d}.png"))
        sys.exit(0)
    out = os.path.join(args.out, "las-rosas-launch-reel.mp4")
    ff = subprocess.Popen([
        "ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
        "-i", "-", "-c:v", "libx264", "-preset", "slow", "-crf", "14", "-profile:v", "high", "-level", "4.2",
        "-pix_fmt", "yuv420p", "-movflags", "+faststart", out], stdin=subprocess.PIPE)
    for f in range(TOTAL):
        fr = compose(f, L)
        ff.stdin.write(fr.tobytes())
        if f == TOTAL - 12:
            Image.fromarray(fr).save(os.path.join(args.out, "cover.jpg"), quality=92)
    ff.stdin.close()
    ff.wait()
    print("wrote", out)
