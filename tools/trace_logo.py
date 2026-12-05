"""Trace the Las Rosas rose line art into even-width neon outlines.

Input: a screenshot of the logo (white lines on red, with CRT scanlines).
Steps: isolate the white lines -> thin to a 1 px skeleton -> redraw the skeleton
with a round brush (even line width, like a neon tube) -> trace the outline.
Output (normalized -1..1, y up):
  rose_outline.json  closed loops (outer edges and holes) for Blender
  rose-neon.svg      the same as an even-odd filled path for the website
"""
import sys, json, cv2, numpy as np

src, outdir = sys.argv[1], sys.argv[2]
LINE_PX = int(sys.argv[3]) if len(sys.argv) > 3 else 13

im = cv2.imread(src)
g, b = im[:, :, 1].astype(np.float32), im[:, :, 0].astype(np.float32)
m = np.maximum(g, b)
m = cv2.dilate(m, cv2.getStructuringElement(cv2.MORPH_RECT, (1, 7)))
m = cv2.GaussianBlur(m, (0, 0), 1.6)
mask = (m > 80).astype(np.uint8)
mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8))
n, lab, stats, _ = cv2.connectedComponentsWithStats(mask, 8)
keep = np.zeros_like(mask)
for i in range(1, n):
    x, y, w, h, a = stats[i]
    if a > 400 and x + w < mask.shape[1] - 25:
        keep[lab == i] = 1
mask = keep
cnts, hier = cv2.findContours(mask.copy(), cv2.RETR_CCOMP, cv2.CHAIN_APPROX_NONE)
for i, c in enumerate(cnts):
    if hier[0][i][3] != -1 and cv2.contourArea(c) < 70:
        cv2.drawContours(mask, [c], -1, 1, -1)

def thin(img):
    img = img.copy().astype(np.uint8)
    while True:
        changed = False
        for step in (0, 1):
            P = np.pad(img, 1)
            p2 = P[:-2, 1:-1]; p3 = P[:-2, 2:]; p4 = P[1:-1, 2:]; p5 = P[2:, 2:]
            p6 = P[2:, 1:-1]; p7 = P[2:, :-2]; p8 = P[1:-1, :-2]; p9 = P[:-2, :-2]
            nb = [p2, p3, p4, p5, p6, p7, p8, p9]
            B = sum(x.astype(int) for x in nb)
            seq = nb + [p2]
            A = sum(((seq[i] == 0) & (seq[i + 1] == 1)).astype(int) for i in range(8))
            c = ((p2 * p4 * p6 == 0) & (p4 * p6 * p8 == 0)) if step == 0 else ((p2 * p4 * p8 == 0) & (p2 * p6 * p8 == 0))
            rm = (img == 1) & (B >= 2) & (B <= 6) & (A == 1) & c
            if rm.any():
                img[rm] = 0
                changed = True
        if not changed:
            return img

sk = thin(mask)
# prune short spurs: peel endpoints a few times, then grow back along the original skeleton
def endpoints(s):
    k = np.ones((3, 3), np.float32); k[1, 1] = 0
    nb = cv2.filter2D(s.astype(np.float32), -1, k, borderType=cv2.BORDER_CONSTANT)
    return (s == 1) & (nb == 1)
pr = sk.copy()
for _ in range(9):
    pr[endpoints(pr)] = 0
for _ in range(9):
    grow = cv2.dilate(pr, np.ones((3, 3), np.uint8)) & sk
    ep = endpoints(pr)
    near = cv2.dilate(ep.astype(np.uint8), np.ones((3, 3), np.uint8))
    pr = pr | (grow & near)
sk = pr
cv2.imwrite(f"{outdir}/skel.png", sk * 255)

# redraw with a round brush at 4x for smooth edges
S = 4
big = cv2.resize(sk, None, fx=S, fy=S, interpolation=cv2.INTER_NEAREST)
big = cv2.dilate(big, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (LINE_PX * S, LINE_PX * S)))
big = (cv2.GaussianBlur(big.astype(np.float32), (0, 0), S * 1.4) > 0.5).astype(np.uint8)
cv2.imwrite(f"{outdir}/neon_mask.png", cv2.resize(big * 255, None, fx=0.25, fy=0.25, interpolation=cv2.INTER_AREA))

cnts, hier = cv2.findContours(big, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_NONE)
ys, xs = np.nonzero(big)
cy, cx = (ys.min() + ys.max()) / 2, (xs.min() + xs.max()) / 2
scale = max(ys.max() - ys.min(), xs.max() - xs.min()) / 2
loops = []
for i, c in enumerate(cnts):
    if abs(cv2.contourArea(c)) < (3 * S) ** 2:
        continue
    ap = cv2.approxPolyDP(c, 1.1 * S, True).reshape(-1, 2).astype(float)
    if len(ap) < 3:
        continue
    q = 0.75 * ap + 0.25 * np.roll(ap, -1, 0)
    r = 0.25 * ap + 0.75 * np.roll(ap, -1, 0)
    sm = np.empty((2 * len(q), 2)); sm[0::2] = q; sm[1::2] = r
    pts = [[round((x - cx) / scale, 4), round(-(y - cy) / scale, 4)] for x, y in sm]
    loops.append({"hole": bool(hier[0][i][3] != -1), "pts": pts})
json.dump({"loops": loops, "aspect": float((xs.max() - xs.min()) / (ys.max() - ys.min()))},
          open(f"{outdir}/rose_outline.json", "w"))
d = " ".join("M" + " L".join(f"{x:.4f} {-y:.4f}" for x, y in L["pts"]) + "Z" for L in loops)
open(f"{outdir}/rose-neon.svg", "w").write(
    f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="-1.04 -1.04 2.08 2.08">'
    f'<path fill="currentColor" fill-rule="evenodd" d="{d}"/></svg>')
print("loops", len(loops), "points", sum(len(L["pts"]) for L in loops))
