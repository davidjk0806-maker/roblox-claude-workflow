"""Draws a model's part boxes, dumped from the server, as shaded front, side and top
views (rows), one column per moment, into a PNG. It needs only Python and ffmpeg, so
poses can be seen while Studio isn't drawing (its window hidden) and straight from
what the server simulates.

    python3 tools/boxview.py dump.txt out.png

The dump is either JSON, {"frames": [{"label": str, "parts": [[name, px,py,pz,
r00,r01,r02,r10,r11,r12,r20,r21,r22, sx,sy,sz], ...]}, ...]} (r = CFrame rotation rows,
as CFrame:GetComponents gives them), or the compact text form `expand` reads: a first
line `name:sx,sy,sz;...`, then a line a moment, `label|px,py,pz,qx,qy,qz,qw;...` in the
same part order."""
import json, subprocess, sys

PX = 40          # pixels per stud
W, H = 280, 270  # one view
VIEWS = ["front", "side", "top"]

def colour(name):
    if name == "Head": return (236, 214, 190)
    if "Arm" in name or "Hand" in name: return (231, 150, 70) if name.startswith("Left") else (214, 96, 60)
    if "Leg" in name or "Foot" in name: return (90, 176, 110) if name.startswith("Left") else (60, 130, 160)
    if name == "Arrow": return (40, 40, 40)
    return (170, 178, 196)

def corners(p):
    _, px, py, pz, r00, r01, r02, r10, r11, r12, r20, r21, r22, sx, sy, sz = p
    out = []
    for dx in (-1, 1):
        for dy in (-1, 1):
            for dz in (-1, 1):
                x, y, z = dx * sx / 2, dy * sy / 2, dz * sz / 2
                out.append((px + r00 * x + r01 * y + r02 * z, py + r10 * x + r11 * y + r12 * z, pz + r20 * x + r21 * y + r22 * z))
    return out

FACES = [(0, 1, 3, 2), (4, 5, 7, 6), (0, 1, 5, 4), (2, 3, 7, 6), (0, 2, 6, 4), (1, 3, 7, 5)]

def project(view, v, centre):
    x, y, z = v[0] - centre[0], v[1], v[2] - centre[2]
    if view == "front":   # camera on +Z looking toward -Z (where the player stands)
        return (-x, y, z)
    if view == "side":    # camera on +X
        return (z, y, x)
    return (-x, -z, y)    # top: camera above

def fill(img, poly, rgb):
    ys = [p[1] for p in poly]
    y0, y1 = max(0, int(min(ys))), min(H - 1, int(max(ys)))
    n = len(poly)
    for yy in range(y0, y1 + 1):
        yc = yy + 0.5
        xs = []
        for i in range(n):
            (ax, ay), (bx, by) = poly[i], poly[(i + 1) % n]
            if (ay <= yc < by) or (by <= yc < ay):
                xs.append(ax + (yc - ay) * (bx - ax) / (by - ay))
        xs.sort()
        for k in range(0, len(xs) - 1, 2):
            for xx in range(max(0, int(xs[k])), min(W - 1, int(xs[k + 1])) + 1):
                img[yy][xx] = rgb

def draw(view, parts, label):
    img = [[(28, 30, 36)] * W for _ in range(H)]
    pelvis = next((p for p in parts if p[0] in ("Pelvis", "LowerTorso")), parts[0])
    centre = (pelvis[1], 0, pelvis[3])
    floor_v = H - 22 if view != "top" else None
    if floor_v:
        for xx in range(W):
            for yy in range(floor_v, H):
                img[yy][xx] = (52, 56, 66)
    faces = []
    for p in parts:
        cs = corners(p)
        pr = [project(view, c, centre) for c in cs]
        base = colour(p[0])
        for f in FACES:
            pts = [pr[i] for i in f]
            depth = sum(q[2] for q in pts) / 4
            # face normal in view space for shading
            a, b, c = pts[0], pts[1], pts[2]
            u = (b[0] - a[0], b[1] - a[1], b[2] - a[2]); w = (c[0] - a[0], c[1] - a[1], c[2] - a[2])
            nrm = (u[1] * w[2] - u[2] * w[1], u[2] * w[0] - u[0] * w[2], u[0] * w[1] - u[1] * w[0])
            ln = (nrm[0] ** 2 + nrm[1] ** 2 + nrm[2] ** 2) ** 0.5 or 1
            shade = 0.45 + 0.55 * abs((nrm[2] * 0.8 + nrm[1] * 0.45) / ln)
            rgb = tuple(min(255, int(ch * shade)) for ch in base)
            scr = []
            for q in pts:
                sx = W / 2 + q[0] * PX
                sy = (floor_v if floor_v else H / 2) - q[1] * PX if view != "top" else H / 2 - q[1] * PX
                scr.append((sx, sy))
            faces.append((depth, scr, rgb))
    faces.sort(key=lambda f: f[0])
    for _, scr, rgb in faces:
        fill(img, scr, rgb)
    return img

def quat_rows(qx, qy, qz, qw):
    return (1 - 2 * (qy * qy + qz * qz), 2 * (qx * qy - qz * qw), 2 * (qx * qz + qy * qw),
            2 * (qx * qy + qz * qw), 1 - 2 * (qx * qx + qz * qz), 2 * (qy * qz - qx * qw),
            2 * (qx * qz - qy * qw), 2 * (qy * qz + qx * qw), 1 - 2 * (qx * qx + qy * qy))

def expand(text):
    """Compact form: first line `name:sx,sy,sz;...`, then one line per frame:
    `label|px,py,pz,qx,qy,qz,qw;...` in the same part order."""
    lines = [l for l in text.strip().splitlines() if l.strip()]
    names, sizes = [], []
    for item in lines[0].split(";"):
        name, size = item.split(":")
        names.append(name)
        sizes.append([float(v) for v in size.split(",")])
    frames = []
    for line in lines[1:]:
        label, body = line.split("|")
        parts = []
        for name, size, item in zip(names, sizes, body.split(";")):
            px, py, pz, qx, qy, qz, qw = [float(v) for v in item.split(",")][:7]
            parts.append([name, px, py, pz, *quat_rows(qx, qy, qz, qw), *size])
        frames.append({"label": label, "parts": parts})
    return frames

def main(src, dst):
    raw = open(src).read()
    frames = json.loads(raw)["frames"] if raw.lstrip().startswith("{") else expand(raw)
    cols = len(frames)
    rows = len(VIEWS)
    full = [[(16, 17, 20)] * (W * cols + (cols - 1) * 4) for _ in range(H * rows + (rows - 1) * 4)]
    for c, fr in enumerate(frames):
        for r, view in enumerate(VIEWS):
            img = draw(view, fr["parts"], fr.get("label", ""))
            oy, ox = r * (H + 4), c * (W + 4)
            for yy in range(H):
                full[oy + yy][ox:ox + W] = img[yy]
    hh, ww = len(full), len(full[0])
    ppm = dst.rsplit(".", 1)[0] + ".ppm"
    with open(ppm, "wb") as f:
        f.write(b"P6 %d %d 255\n" % (ww, hh))
        for row in full:
            f.write(bytes(v for px in row for v in px))
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", ppm, dst], check=True)
    print("wrote", dst, ww, "x", hh, "columns:", [fr.get("label", "") for fr in frames])

if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
