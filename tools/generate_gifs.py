#!/usr/bin/env python3
"""
Render 4 crisp, lightweight looping animated GIFs highlighting signature agent behaviors
directly from real simulation trajectories (/tmp/curious_gif_moments.json + K2_pymunk_port/replays.json):
  1. site/media/gifs/sweep_circle.gif   — Large sweeping concave circling + follow-through solve
  2. site/media/gifs/nimble_finish.gif  — Nimble sub-pixel micro-adjustments into >95% Chipmunk2D overlap
  3. site/media/gifs/touch_sculpt.gif   — Blank-slate unseen U-Fork sculpting its own local touch map
  4. site/media/gifs/dynamics_shift.gif — Sudden dynamics shift + wind gust recovery & new physics card spawn
"""
import json
import math
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
OUT_DIR = ROOT / "site" / "media" / "gifs"
OUT_DIR.mkdir(parents=True, exist_ok=True)

W, H = 560, 390
FONT_REG = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
FONT_BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
FONT_MONO = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf"

_FC = {}
def F(sz, kind="reg"):
    k = (sz, kind)
    if k not in _FC:
        p = {"reg": FONT_REG, "bold": FONT_BOLD, "mono": FONT_MONO}[kind]
        _FC[k] = ImageFont.truetype(p, sz)
    return _FC[k]

SLATE    = (18, 23, 32)
SLATE2   = (24, 31, 43)
BORDER   = (50, 62, 82)
TEAL_LT  = (88, 184, 176)
BLUE_LT  = (110, 172, 234)
CORAL    = (196, 72, 49)
CORAL_LT = (240, 134, 107)
AMBER    = (228, 180, 87)
GREEN_LT = (121, 196, 135)
WHITE    = (255, 255, 255)
INK_LT   = (236, 234, 229)
MUTED_LT = (156, 164, 178)


def poly_box(cx, cy, th, box, xf):
    ct, st = math.cos(th), math.sin(th)
    bx, by, hx, hy = box["cx"], box["cy"], box["hx"], box["hy"]
    return [
        xf(cx + ct * lx - st * ly, cy + st * lx + ct * ly)
        for lx, ly in [(bx - hx, by - hy), (bx + hx, by - hy), (bx + hx, by + hy), (bx - hx, by + hy)]
    ]


def save_gif(frames_rgb, out_path, fps=20, hold_last_ms=900):
    # Quantize with a shared global-ish adaptive 96-color palette for razor-sharp small GIFs
    pal_img = frames_rgb[len(frames_rgb) // 2].quantize(colors=96, method=Image.Quantize.MEDIANCUT)
    q_frames = [im.quantize(palette=pal_img, dither=Image.Dither.NONE) for im in frames_rgb]
    dur_ms = int(round(1000 / fps))
    durs = [dur_ms] * len(q_frames)
    durs[-1] = hold_last_ms
    q_frames[0].save(
        out_path,
        save_all=True,
        append_images=q_frames[1:],
        duration=durs,
        loop=0,
        optimize=True,
    )
    kb = out_path.stat().st_size / 1024
    print(f"Wrote {out_path.name:20s} ({len(q_frames)} frames @ {fps} fps, {kb:.0f} KB)")


def draw_js_scene(dr, rect, f, boxes, ax, ay, r_push, show_path=True, show_cells=False):
    x0, y0, x1, y1 = rect
    dr.rounded_rectangle([x0, y0, x1, y1], radius=8, fill=SLATE2, outline=CORAL_LT if f["gust"] else BORDER, width=2 if f["gust"] else 1)
    pad = 8
    scale = min((x1 - x0 - 2 * pad) / (2 * ax), (y1 - y0 - 2 * pad) / (2 * ay))
    mx, my = (x0 + x1) / 2, (y0 + y1) / 2
    xf = lambda wx, wy: (mx + wx * scale, my - wy * scale)

    green_act = (f["pad"] == 0)
    bp, gp = f["bp"], f["gp"]
    for b in boxes:
        dr.polygon(poly_box(bp[0], bp[1], bp[2], b, xf),
                   fill=(90, 155, 230, 34 if green_act else 76),
                   outline=(106, 168, 232, 110 if green_act else 235))
        dr.polygon(poly_box(gp[0], gp[1], gp[2], b, xf),
                   fill=(88, 184, 176, 68 if green_act else 32),
                   outline=(88, 184, 176, 240 if green_act else 110))

    if f["rf"] > 0.02:
        gpx, gpy = xf(gp[0], gp[1]) if green_act else xf(bp[0], bp[1])
        rr = (0.34 + (1.0 - f["rf"]) * 0.25) * scale
        dr.ellipse([gpx - rr, gpy - rr, gpx + rr, gpy + rr], outline=(121, 196, 135, int(230 * f["rf"])), width=3)

    # Dijkstra planned circling path projected into world frame
    if show_path and f.get("path") and len(f["path"]) >= 2:
        ct, st = math.cos(f["th"]), math.sin(f["th"])
        ppts = [xf(f["tx"] + ct * lx - st * ly, f["ty"] + st * lx + ct * ly) for lx, ly in f["path"]]
        for k in range(1, len(ppts)):
            dr.line([ppts[k - 1], ppts[k]], fill=(228, 180, 87, 170), width=2)

    # Smooth curved pusher trail
    tr = f.get("tr") or []
    if len(tr) >= 2:
        tpts = [xf(tx, ty) for tx, ty in tr]
        for k in range(1, len(tpts)):
            al = int(28 + 185 * (k / len(tpts)) ** 1.3)
            dr.line([tpts[k - 1], tpts[k]], fill=(240, 158, 92, al), width=2)

    reg_cols = {
        "normal": ((186, 214, 242, 74), (168, 203, 240, 255)),
        "heavy_stem": ((236, 192, 116, 84), (232, 184, 97, 255)),
        "heavy_bar": ((238, 148, 108, 86), (239, 148, 108, 255)),
        "ice": ((146, 226, 246, 82), (134, 222, 245, 255)),
    }
    ofill, oout = reg_cols.get(f["regId"], reg_cols["normal"])
    for b in boxes:
        dr.polygon(poly_box(f["tx"], f["ty"], f["th"], b, xf), fill=ofill, outline=oout)

    if show_cells and f.get("cells"):
        ct, st = math.cos(f["th"]), math.sin(f["th"])
        cr = max(1.8, 0.025 * scale)
        for lx, ly, v in f["cells"]:
            cx, cy = xf(f["tx"] + ct * lx - st * ly, f["ty"] + st * lx + ct * ly)
            dr.ellipse([cx - cr, cy - cr, cx + cr, cy + cr], fill=(88, 184, 176, int(min(175, 55 + 120 * v))))

    px, py = xf(f["px"], f["py"])
    pr = r_push * scale
    dr.ellipse([px - pr, py - pr, px + pr, py + pr], fill=CORAL_LT if f["ic"] else CORAL, outline=WHITE, width=2)


def make_gif1_sweep(data):
    ax, ay, rp = data["arenaX"], data["arenaY"], data["rPush"]
    boxes = data["sweep"]["boxes"]
    frames = []
    for f in data["sweep"]["frames"]:
        img = Image.new("RGB", (W, H), SLATE)
        dr = ImageDraw.Draw(img, "RGBA")
        dr.text((14, 10), "Sweeping Concave Circling (Dijkstra Around Lobes)", fill=INK_LT, font=F(13, "bold"))
        rt = f"IoU {int(f['iou'] * 100)}%" + ("  GOAL!" if f["rf"] > 0.2 else "")
        rw = dr.textlength(rt, font=F(13, "mono"))
        dr.text((W - rw - 14, 10), rt, fill=GREEN_LT if (f["rf"] > 0.2 or f["iou"] >= 0.72) else AMBER, font=F(13, "mono"))
        draw_js_scene(dr, (12, 34, W - 12, H - 28), f, boxes, ax, ay, rp, show_path=True)
        dr.text((14, H - 21), "Amber curve = touch-grid Dijkstra path  ·  Orange = pusher sweep arc", fill=MUTED_LT, font=F(11, "reg"))
        frames.append(img)
    save_gif(frames, OUT_DIR / "sweep_circle.gif", fps=20)


def make_gif2_nimble():
    replays = json.loads((ROOT / "K2_pymunk_port" / "replays.json").read_text())
    # Pick Stationary #2 (185 steps, max_cov=0.955) final 72 steps showing delicate alternating micro-nudges into >95%!
    stat_eps = [e for e in replays["stationary_replays"] if e.get("success") and len(e["frames"]) >= 100]
    ep = stat_eps[0]
    all_f = ep["frames"]
    start = max(0, len(all_f) - 74)
    clip = all_f[start:]

    TEE_V1 = [(-60, 30), (60, 30), (60, 0), (-60, 0)]
    TEE_V2 = [(-15, 30), (-15, 120), (15, 120), (15, 30)]

    def draw_tee(dr, x, y, ang, sc, ox, oy, fill, outline):
        ca, sa = math.cos(ang), math.sin(ang)
        for poly in (TEE_V1, TEE_V2):
            pts = [(ox + (x + ca * lx - sa * ly) * sc, oy + (y + sa * lx + ca * ly) * sc) for lx, ly in poly]
            dr.polygon(pts, fill=fill, outline=outline)

    frames = []
    # Zoom smoothly around the goal region [96..416] x [96..416] so the sub-pixel micro-nudges are crystal clear!
    view_min, view_span = 96.0, 320.0
    for idx, f in enumerate(clip):
        img = Image.new("RGB", (W, H), SLATE)
        dr = ImageDraw.Draw(img, "RGBA")
        cov = f[5]
        passed = cov >= 0.95
        dr.text((14, 10), "Nimble Sub-Pixel Micro-Adjustments (Chipmunk2D PushT)", fill=INK_LT, font=F(13, "bold"))
        rt = f"{cov * 100:.1f}%" + (" PASS!" if passed else "")
        rw = dr.textlength(rt, font=F(13, "mono"))
        dr.text((W - rw - 14, 10), rt, fill=GREEN_LT if passed else AMBER, font=F(13, "mono"))

        # Arena box (zoomed 1.6x around target)
        ax0, ay0, ax1, ay1 = 12, 34, W - 12, H - 40
        dr.rounded_rectangle([ax0, ay0, ax1, ay1], radius=8, fill=SLATE2, outline=GREEN_LT if passed else BORDER, width=2 if passed else 1)
        sc = min((ax1 - ax0 - 16) / view_span, (ay1 - ay0 - 16) / view_span)
        ox = (ax0 + ax1 - view_span * sc) / 2 - view_min * sc
        oy = (ay0 + ay1 - view_span * sc) / 2 - view_min * sc

        # Subtle reference grid
        for gx in range(128, 416, 64):
            px = ox + gx * sc
            if ax0 + 4 < px < ax1 - 4:
                dr.line([(px, ay0 + 4), (px, ay1 - 4)], fill=(255, 255, 255, 10), width=1)
        for gy in range(128, 416, 64):
            py = oy + gy * sc
            if ay0 + 4 < py < ay1 - 4:
                dr.line([(ax0 + 4, py), (ax1 - 4, py)], fill=(255, 255, 255, 10), width=1)

        draw_tee(dr, 256, 256, math.pi / 4, sc, ox, oy, (88, 184, 176, 68), (88, 184, 176, 245))
        # Short local trail
        t0 = max(0, idx - 22)
        if idx > t0:
            tpts = [(ox + clip[k][0] * sc, oy + clip[k][1] * sc) for k in range(t0, idx + 1)]
            for k in range(1, len(tpts)):
                dr.line([tpts[k - 1], tpts[k]], fill=(240, 166, 102, int(40 + 170 * k / len(tpts))), width=2)
        draw_tee(dr, f[2], f[3], f[4], sc, ox, oy, (106, 168, 232, 82), (141, 180, 230, 255))
        ppx, ppy = ox + f[0] * sc, oy + f[1] * sc
        pr = 15 * sc
        dr.ellipse([ppx - pr, ppy - pr, ppx + pr, ppy + pr], fill=CORAL, outline=WHITE, width=2)

        # Bottom live overlap bar with 95% tick
        bx0, by0, bx1, by1 = 14, H - 28, W - 14, H - 12
        dr.rounded_rectangle([bx0, by0, bx1, by1], radius=6, fill=(32, 41, 56))
        fw = max(6, int((bx1 - bx0) * min(1.0, cov)))
        dr.rounded_rectangle([bx0, by0, bx0 + fw, by1], radius=6, fill=GREEN_LT if passed else TEAL_LT)
        x95 = bx0 + int((bx1 - bx0) * 0.95)
        dr.line([(x95, by0 - 3), (x95, by1 + 3)], fill=WHITE, width=2)
        dr.text((x95 - 30, by0 - 14), "95%", fill=INK_LT, font=F(10, "mono"))
        frames.append(img)
    save_gif(frames, OUT_DIR / "nimble_finish.gif", fps=15, hold_last_ms=1300)


def make_gif3_sculpt(data):
    ax, ay, rp, gcell = data["arenaX"], data["arenaY"], data["rPush"], data["gridCell"]
    boxes = data["sculpt"]["boxes"]
    frames = []
    for f in data["sculpt"]["frames"]:
        img = Image.new("RGB", (W, H), SLATE)
        dr = ImageDraw.Draw(img, "RGBA")
        cells = f.get("cells") or []
        dr.text((14, 10), "Sculpting Unseen U-Fork by Touch (0 Agent Edits)", fill=INK_LT, font=F(13, "bold"))
        rt = f"{len(cells)} cells · {f['goals']} goals"
        rw = dr.textlength(rt, font=F(12, "mono"))
        dr.text((W - rw - 14, 10), rt, fill=TEAL_LT, font=F(12, "mono"))

        # Left: Arena
        draw_js_scene(dr, (12, 34, 306, H - 28), f, boxes, ax, ay, rp, show_path=False, show_cells=True)

        # Right: Private Touch Map
        mx0, my0, mx1, my1 = 316, 34, W - 12, H - 28
        dr.rounded_rectangle([mx0, my0, mx1, my1], radius=8, fill=SLATE2, outline=BORDER, width=1)
        scale = min(mx1 - mx0 - 20, my1 - my0 - 20) / 1.08
        mx, my = (mx0 + mx1) / 2, (my0 + my1) / 2
        xf = lambda lx, ly: (mx + lx * scale, my - ly * scale)
        dr.line([(mx0 + 8, my), (mx1 - 8, my)], fill=(255, 255, 255, 18), width=1)
        dr.line([(mx, my0 + 8), (mx, my1 - 8)], fill=(255, 255, 255, 18), width=1)
        for b in boxes:
            dr.polygon(poly_box(0, 0, 0, b, xf), outline=(255, 255, 255, 48))
        cs = gcell * scale * 0.90
        for lx, ly, v in cells:
            cx, cy = xf(lx, ly)
            dr.rectangle([cx - cs / 2, cy - cs / 2, cx + cs / 2, cy + cs / 2], fill=(88, 184, 176, int(min(235, 65 + 170 * v))))
        for rx, ry, is_ltm in (f.get("affs") or []):
            cx, cy = xf(rx, ry)
            r = 4 if is_ltm else 3
            dr.ellipse([cx - r, cy - r, cx + r, cy + r], fill=GREEN_LT if is_ltm else AMBER)
        dx, dy = f["px"] - f["tx"], f["py"] - f["ty"]
        ct, st = math.cos(f["th"]), math.sin(f["th"])
        ppx, ppy = xf(ct * dx + st * dy, -st * dx + ct * dy)
        if mx0 + 6 < ppx < mx1 - 6 and my0 + 6 < ppy < my1 - 6:
            dr.ellipse([ppx - 5, ppy - 5, ppx + 5, ppy + 5], fill=CORAL_LT, outline=WHITE, width=1)

        dr.text((14, H - 21), f"Blank slate t={f['t']:.0f}s  ·  Left: Arena   |   Right: Agent's private touch silhouette", fill=MUTED_LT, font=F(11, "reg"))
        frames.append(img)
    save_gif(frames, OUT_DIR / "touch_sculpt.gif", fps=18, hold_last_ms=1100)


def make_gif4_recover(data):
    ax, ay, rp = data["arenaX"], data["arenaY"], data["rPush"]
    boxes = data["recover"]["boxes"]
    frames = []
    for idx, f in enumerate(data["recover"]["frames"]):
        img = Image.new("RGB", (W, H), SLATE)
        dr = ImageDraw.Draw(img, "RGBA")
        shifted = f["regId"] != "normal"
        title = "Dynamics Shift + Gust → New Card"
        dr.text((14, 10), title, fill=INK_LT, font=F(13, "bold"))
        badge = f"Cards: {f['slots']} · {f['reg']}"
        bw = dr.textlength(badge, font=F(12, "mono"))
        dr.text((W - bw - 14, 10), badge, fill=AMBER if shifted else TEAL_LT, font=F(12, "mono"))

        draw_js_scene(dr, (12, 34, W - 12, H - 36), f, boxes, ax, ay, rp, show_path=True)

        # Brief event callout pill when gust/shift hits or card spawns
        if f["gust"]:
            dr.rounded_rectangle([24, 46, 268, 72], radius=6, fill=(196, 72, 49, 220))
            dr.text((34, 52), "GUST + WEIGHTED BASE SHIFT!", fill=WHITE, font=F(12, "bold"))
        elif f["slots"] >= 2 and idx < 75:
            dr.rounded_rectangle([24, 46, 278, 72], radius=6, fill=(44, 138, 131, 220))
            dr.text((34, 52), f"CARD #{f['slots']} SPAWNED — ADAPTING", fill=WHITE, font=F(12, "bold"))
        elif f["rf"] > 0.15:
            dr.rounded_rectangle([24, 46, 210, 72], radius=6, fill=(56, 134, 72, 230))
            dr.text((34, 52), "RECOVERED — GOAL!", fill=WHITE, font=F(12, "bold"))

        # Surprise meter at bottom
        dr.text((14, H - 25), "Physics Surprise", fill=MUTED_LT, font=F(11, "bold"))
        bx0, by0, bx1, by1 = 126, H - 23, 350, H - 11
        dr.rounded_rectangle([bx0, by0, bx1, by1], radius=5, fill=(32, 41, 56))
        sv = max(0.0, min(1.0, f["surp"]))
        if sv > 0.01:
            dr.rounded_rectangle([bx0, by0, bx0 + max(6, int((bx1 - bx0) * sv)), by1], radius=5, fill=CORAL_LT if sv > 0.4 else AMBER)
        dr.text((366, H - 25), f"IoU {int(f['iou'] * 100)}% · Goals {f['goals']}", fill=GREEN_LT if f["goals"] > 0 else INK_LT, font=F(11, "mono"))
        frames.append(img)
    save_gif(frames, OUT_DIR / "dynamics_shift.gif", fps=20, hold_last_ms=1100)


if __name__ == "__main__":
    data = json.loads(Path("/tmp/curious_gif_moments.json").read_text())
    make_gif1_sweep(data)
    make_gif2_nimble()
    make_gif3_sculpt(data)
    make_gif4_recover(data)
