#!/usr/bin/env python3
"""
Render a broadcast-crisp 1280x720 @ 30 FPS H.264 MP4 highlight video
(site/media/curious_manipulator.mp4) and poster frame (site/media/poster.jpg)
directly from real simulation trajectories (/tmp/curious_video_tracks.json)
and native Chipmunk2D PushT-v0 recordings (K2_pymunk_port/replays.json).

Zero external media dependencies beyond Pillow + PyAV (libx264).
"""
import json
import math
import sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
import av

ROOT = Path(__file__).resolve().parent.parent
MEDIA_DIR = ROOT / "site" / "media"
MEDIA_DIR.mkdir(parents=True, exist_ok=True)

W, H = 1280, 720
FPS = 30

FONT_REG = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
FONT_BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
FONT_SERIF = "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf"
FONT_MONO = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf"

_FONTS = {}
def F(size, kind="reg"):
    key = (size, kind)
    if key not in _FONTS:
        p = {"reg": FONT_REG, "bold": FONT_BOLD, "serif": FONT_SERIF, "mono": FONT_MONO}[kind]
        _FONTS[key] = ImageFont.truetype(p, size)
    return _FONTS[key]

# Palette (matching Open Perspective + dark lab canvases)
PAPER   = (251, 250, 247)
CARD    = (255, 253, 249)
RULE    = (222, 219, 210)
INK     = (29, 29, 27)
MUTED   = (102, 100, 94)
SLATE   = (17, 22, 31)
SLATE2  = (22, 29, 41)
BORDER  = (45, 58, 78)
TEAL    = (47, 143, 136)
TEAL_LT = (88, 184, 176)
BLUE    = (43, 111, 179)
BLUE_LT = (106, 168, 232)
CORAL   = (198, 72, 48)
CORAL_LT= (240, 134, 107)
AMBER   = (228, 180, 87)
GREEN   = (61, 138, 74)
GREEN_LT= (121, 196, 135)
WHITE   = (255, 255, 255)


def draw_header(dr, act_tag, title, subtitle):
    dr.rectangle([0, 0, W, 86], fill=PAPER)
    dr.line([(0, 86), (W, 86)], fill=RULE, width=2)
    # Tag pill
    tw = dr.textlength(act_tag, font=F(13, "bold"))
    dr.rounded_rectangle([32, 16, 52 + tw, 40], radius=12, fill=(227, 241, 239), outline=TEAL, width=1)
    dr.text((42, 20), act_tag, fill=TEAL, font=F(13, "bold"))
    dr.text((66 + tw, 14), title, fill=INK, font=F(24, "serif"))
    dr.text((34, 52), subtitle, fill=MUTED, font=F(15, "reg"))


def draw_footer_bar(dr, text, accent=TEAL, progress=0.0):
    dr.rectangle([0, H - 46, W, H], fill=PAPER)
    dr.line([(0, H - 46), (W, H - 46)], fill=RULE, width=2)
    dr.rounded_rectangle([32, H - 35, 42, H - 15], radius=3, fill=accent)
    dr.text((54, H - 35), text, fill=INK, font=F(15, "bold"))
    # Subtle global progress bar at very bottom edge
    if progress > 0:
        dr.rectangle([0, H - 4, int(W * min(1.0, progress)), H], fill=accent)


def poly_box(cx, cy, th, box, xf):
    ct, st = math.cos(th), math.sin(th)
    bx, by, hx, hy = box["cx"], box["cy"], box["hx"], box["hy"]
    pts = []
    for lx, ly in [(bx - hx, by - hy), (bx + hx, by - hy), (bx + hx, by + hy), (bx - hx, by + hy)]:
        pts.append(xf(cx + ct * lx - st * ly, cy + st * lx + ct * ly))
    return pts


def draw_js_arena(dr, rect, frame, boxes, ax, ay, r_push, trail, label, badge_col=GREEN_LT):
    x0, y0, x1, y1 = rect
    dr.rounded_rectangle([x0, y0, x1, y1], radius=10, fill=SLATE, outline=BORDER, width=2)
    pad = 16
    scale = min((x1 - x0 - 2 * pad) / (2 * ax), (y1 - y0 - 44 - pad) / (2 * ay))
    mx = (x0 + x1) / 2
    my = y0 + 34 + (y1 - y0 - 34 - pad) / 2
    xf = lambda wx, wy: (mx + wx * scale, my - wy * scale)

    tl, br = xf(-ax, ay), xf(ax, -ay)
    dr.rectangle([tl[0], tl[1], br[0], br[1]], fill=SLATE2, outline=CORAL_LT if frame["gust"] else BORDER, width=2 if frame["gust"] else 1)

    # Pads
    green_act = (frame["pad"] == 0)
    bp = frame["bp"]
    for b in boxes:
        dr.polygon(poly_box(bp[0], bp[1], bp[2], b, xf),
                   fill=(90, 155, 230, 36 if green_act else 76),
                   outline=(106, 168, 232, 120 if green_act else 235))
    gp = frame["gp"]
    for b in boxes:
        dr.polygon(poly_box(gp[0], gp[1], gp[2], b, xf),
                   fill=(88, 184, 176, 70 if green_act else 34),
                   outline=(88, 184, 176, 240 if green_act else 110))

    # Reward flash
    if frame["rf"] > 0.02:
        gpx, gpy = xf(gp[0], gp[1]) if green_act else xf(bp[0], bp[1])
        rr = (0.34 + (1.0 - frame["rf"]) * 0.28) * scale
        dr.ellipse([gpx - rr, gpy - rr, gpx + rr, gpy + rr], outline=(121, 196, 135, int(220 * frame["rf"])), width=3)

    # Pusher trail
    if len(trail) >= 2:
        tpts = [xf(tx, ty) for tx, ty in trail]
        for k in range(1, len(tpts)):
            al = int(28 + 140 * (k / len(tpts)))
            dr.line([tpts[k - 1], tpts[k]], fill=(239, 160, 96, al), width=2)

    # Object
    reg_cols = {
        "normal": ((186, 214, 242, 72), (168, 203, 240, 255)),
        "heavy_stem": ((236, 192, 116, 78), (232, 184, 97, 255)),
        "heavy_bar": ((238, 148, 108, 78), (239, 148, 108, 255)),
        "ice": ((146, 226, 246, 78), (134, 222, 245, 255)),
    }
    ofill, oout = reg_cols.get(frame["regId"], reg_cols["normal"])
    for b in boxes:
        dr.polygon(poly_box(frame["tx"], frame["ty"], frame["th"], b, xf), fill=ofill, outline=oout)

    # Projected touch cells if present
    cells = frame.get("cells")
    if cells:
        ct, st = math.cos(frame["th"]), math.sin(frame["th"])
        cr = max(2.2, 0.024 * scale)
        for lx, ly, v in cells:
            wx = frame["tx"] + ct * lx - st * ly
            wy = frame["ty"] + st * lx + ct * ly
            cx, cy = xf(wx, wy)
            dr.ellipse([cx - cr, cy - cr, cx + cr, cy + cr], fill=(88, 184, 176, int(min(175, 55 + 120 * v))))

    # Pusher
    px, py = xf(frame["px"], frame["py"])
    pr = r_push * scale
    dr.ellipse([px - pr, py - pr, px + pr, py + pr], fill=CORAL_LT if frame["ic"] else CORAL, outline=WHITE, width=2)

    # Top overlay bar inside canvas
    dr.text((x0 + 14, y0 + 10), label, fill=(235, 233, 228), font=F(14, "bold"))
    gt = f"Goals: {frame['goals']}   IoU: {int(frame['iou'] * 100)}%"
    gw = dr.textlength(gt, font=F(14, "mono"))
    dr.text((x1 - gw - 14, y0 + 10), gt, fill=badge_col, font=F(14, "mono"))


def draw_touch_map(dr, rect, frame, boxes, grid_cell, title="Private Touch Map"):
    x0, y0, x1, y1 = rect
    dr.rounded_rectangle([x0, y0, x1, y1], radius=10, fill=SLATE, outline=BORDER, width=2)
    pad = 16
    span = 1.12
    scale = min((x1 - x0 - 2 * pad), (y1 - y0 - 38 - pad)) / span
    mx = (x0 + x1) / 2
    my = y0 + 30 + (y1 - y0 - 30 - pad) / 2
    xf = lambda lx, ly: (mx + lx * scale, my - ly * scale)

    dr.line([(x0 + 12, my), (x1 - 12, my)], fill=(255, 255, 255, 22), width=1)
    dr.line([(mx, y0 + 30), (mx, y1 - 12)], fill=(255, 255, 255, 22), width=1)

    # Faint ground-truth outline for viewer verification
    for b in boxes:
        dr.polygon(poly_box(0, 0, 0, b, xf), outline=(255, 255, 255, 58))

    cells = frame.get("cells") or []
    cs = grid_cell * scale * 0.90
    for lx, ly, v in cells:
        cx, cy = xf(lx, ly)
        dr.rectangle([cx - cs / 2, cy - cs / 2, cx + cs / 2, cy + cs / 2],
                     fill=(88, 184, 176, int(min(235, 60 + 175 * v))))

    # Dijkstra path
    path = frame.get("path") or []
    if len(path) >= 2:
        ppts = [xf(px, py) for px, py in path]
        for k in range(1, len(ppts)):
            dr.line([ppts[k - 1], ppts[k]], fill=(228, 180, 87, 210), width=2)

    # Affordances
    affs = frame.get("affs") or []
    ltm_cnt = 0
    for rx, ry, is_ltm in affs:
        if is_ltm:
            ltm_cnt += 1
        cx, cy = xf(rx, ry)
        r = 5 if is_ltm else 3.5
        dr.ellipse([cx - r, cy - r, cx + r, cy + r], fill=GREEN_LT if is_ltm else AMBER, outline=SLATE, width=1)

    # Pusher in local object frame
    dx, dy = frame["px"] - frame["tx"], frame["py"] - frame["ty"]
    ct, st = math.cos(frame["th"]), math.sin(frame["th"])
    plx, ply = ct * dx + st * dy, -st * dx + ct * dy
    ppx, ppy = xf(plx, ply)
    if x0 + 8 < ppx < x1 - 8 and y0 + 28 < ppy < y1 - 8:
        dr.ellipse([ppx - 6, ppy - 6, ppx + 6, ppy + 6], fill=CORAL_LT, outline=WHITE, width=2)

    dr.text((x0 + 12, y0 + 9), f"{title} ({len(cells)} cells · {ltm_cnt} LTM)", fill=(235, 233, 228), font=F(13, "bold"))


def draw_meters(dr, rect, frame):
    x0, y0, x1, y1 = rect
    dr.rounded_rectangle([x0, y0, x1, y1], radius=10, fill=CARD, outline=RULE, width=2)
    dr.text((x0 + 14, y0 + 10), "LIVE INTERNAL METERS", fill=MUTED, font=F(12, "bold"))
    meters = [
        ("Goal Confidence", frame["gconf"], TEAL),
        ("Focus (precision)", frame["focus"], BLUE),
        ("Boredom (stall)", frame["bored"], AMBER),
        ("Physics Surprise", min(1.0, frame["surp"]), CORAL),
    ]
    row_y = y0 + 36
    bar_x0 = x0 + 158
    bar_x1 = x1 - 58
    for name, val, col in meters:
        v = max(0.0, min(1.0, val))
        dr.text((x0 + 14, row_y), name, fill=INK, font=F(13, "bold"))
        dr.rounded_rectangle([bar_x0, row_y + 2, bar_x1, row_y + 15], radius=6, fill=(235, 232, 225))
        if v > 0.01:
            dr.rounded_rectangle([bar_x0, row_y + 2, bar_x0 + max(8, int((bar_x1 - bar_x0) * v)), row_y + 15], radius=6, fill=col)
        dr.text((bar_x1 + 8, row_y), f"{int(v * 100):3d}%", fill=MUTED, font=F(12, "mono"))
        row_y += 28


def make_act1_title(hero_img):
    img = Image.new("RGB", (W, H), PAPER)
    dr = ImageDraw.Draw(img, "RGBA")
    # Kicker
    kicker = "OPEN PERSPECTIVE · ZERO-DEMO ADAPTIVE MANIPULATION"
    kw = dr.textlength(kicker, font=F(14, "bold"))
    dr.text(((W - kw) / 2, 46), kicker, fill=TEAL, font=F(14, "bold"))

    t1 = "Curious Manipulation in 2D"
    w1 = dr.textlength(t1, font=F(48, "serif"))
    dr.text(((W - w1) / 2, 78), t1, fill=INK, font=F(48, "serif"))

    sub = "Can a small transparent controller learn to push unknown shapes by coaching and touch alone?"
    ws = dr.textlength(sub, font=F(20, "reg"))
    dr.text(((W - ws) / 2, 142), sub, fill=MUTED, font=F(20, "reg"))

    # 4 clean feature pills
    pills = [
        ("0 Human Demos", TEAL),
        ("0 Shape Oracles", BLUE),
        ("0 Wrench Sensors", CORAL),
        ("60 FPS on 1 CPU", GREEN),
    ]
    total_w = sum(dr.textlength(p[0], font=F(15, "bold")) + 34 for p in pills) + 14 * (len(pills) - 1)
    px = (W - total_w) / 2
    for label, col in pills:
        pw = dr.textlength(label, font=F(15, "bold")) + 34
        dr.rounded_rectangle([px, 192, px + pw, 228], radius=18, fill=CARD, outline=col, width=2)
        dr.text((px + 17, 200), label, fill=col, font=F(15, "bold"))
        px += pw + 14

    # Embedded hero strip card
    hs = hero_img.resize((1140, int(1140 * hero_img.height / hero_img.width)), Image.Resampling.LANCZOS)
    hx = (W - hs.width) // 2
    hy = 264
    dr.rounded_rectangle([hx - 10, hy - 10, hx + hs.width + 10, hy + hs.height + 10], radius=14, fill=WHITE, outline=RULE, width=2)
    img.paste(hs, (hx, hy))

    # Epistemic subtitle
    ep = "What we set out to build, what passed, and what failed across 516 held-out runs — evaluate it yourself."
    we = dr.textlength(ep, font=F(16, "bold"))
    dr.text(((W - we) / 2, hy + hs.height + 36), ep, fill=INK, font=F(16, "bold"))

    by = "CorelliaLab  ·  Von Simmons with Gemini  ·  corellialab.github.io/curious_tpush"
    wb = dr.textlength(by, font=F(14, "reg"))
    dr.text(((W - wb) / 2, H - 50), by, fill=MUTED, font=F(14, "reg"))
    return img


def make_act5_pymunk(frame, trail, cells, affs, ep_label, step_idx, total_steps, progress):
    img = Image.new("RGB", (W, H), PAPER)
    dr = ImageDraw.Draw(img, "RGBA")
    draw_header(
        dr,
        "ACT 4 · K2 STANDARD BENCHMARK",
        "Standard Chipmunk2D PushT-v0 — Zero Wrench Sensor",
        "Native libchipmunk.so.7 dry-friction physics + strict >95% Shapely overlap · 5D state only · 0 demos · 0 neural nets",
    )

    TEE_V1 = [(-60, 30), (60, 30), (60, 0), (-60, 0)]
    TEE_V2 = [(-15, 30), (-15, 120), (15, 120), (15, 30)]

    def draw_tee(x, y, ang, sc, ox, oy, fill, outline):
        ca, sa = math.cos(ang), math.sin(ang)
        for poly in (TEE_V1, TEE_V2):
            pts = [(ox + (x + ca * lx - sa * ly) * sc, oy + (y + sa * lx + ca * ly) * sc) for lx, ly in poly]
            dr.polygon(pts, fill=fill, outline=outline)

    # Left: 512x512 Chipmunk2D arena
    ax0, ay0, ax1, ay1 = 32, 104, 620, 654
    dr.rounded_rectangle([ax0, ay0, ax1, ay1], radius=10, fill=SLATE, outline=BORDER, width=2)
    sc = min((ax1 - ax0 - 28) / 512, (ay1 - ay0 - 60) / 512)
    ox = (ax0 + ax1 - 512 * sc) / 2
    oy = ay0 + 42 + (ay1 - ay0 - 42 - 14 - 512 * sc) / 2
    dr.rectangle([ox, oy, ox + 512 * sc, oy + 512 * sc], fill=SLATE2, outline=BORDER, width=1)

    # Goal T
    draw_tee(256, 256, math.pi / 4, sc, ox, oy, (88, 184, 176, 62), (88, 184, 176, 245))
    # Trail
    if len(trail) >= 2:
        tpts = [(ox + tx * sc, oy + ty * sc) for tx, ty in trail]
        for k in range(1, len(tpts)):
            dr.line([tpts[k - 1], tpts[k]], fill=(239, 160, 96, int(35 + 145 * k / len(tpts))), width=2)
    # Live T
    draw_tee(frame[2], frame[3], frame[4], sc, ox, oy, (106, 168, 232, 76), (141, 180, 230, 255))
    # Pusher
    ppx, ppy = ox + frame[0] * sc, oy + frame[1] * sc
    pr = 15 * sc
    dr.ellipse([ppx - pr, ppy - pr, ppx + pr, ppy + pr], fill=CORAL, outline=WHITE, width=2)

    cov = frame[5]
    dr.text((ax0 + 14, ay0 + 11), f"Chipmunk2D 7.0.3 · {ep_label} · step {step_idx}/{total_steps}", fill=(235, 233, 228), font=F(14, "bold"))
    ct = f"Overlap: {cov * 100:.1f}%" + ("  PASS!" if cov >= 0.95 else "")
    cw = dr.textlength(ct, font=F(14, "mono"))
    dr.text((ax1 - cw - 14, ay0 + 11), ct, fill=GREEN_LT if cov >= 0.95 else AMBER, font=F(14, "mono"))

    # Right top: Learned local touch map + 48 affordances
    mx0, my0, mx1, my1 = 644, 104, 1248, 430
    dr.rounded_rectangle([mx0, my0, mx1, my1], radius=10, fill=SLATE, outline=BORDER, width=2)
    msc = min((mx1 - mx0 - 40) / 360, (my1 - my0 - 52) / 320)
    mcx = (mx0 + mx1) / 2
    mcy = my0 + 36 + (my1 - my0 - 46) / 2 - 24 * msc
    draw_tee(0, 0, 0, msc, mcx, mcy, None, (255, 255, 255, 65))
    for c in cells:
        cx, cy = mcx + c[0] * msc, mcy + c[1] * msc
        cs = 10 * msc
        dr.rectangle([cx - cs / 2, cy - cs / 2, cx + cs / 2, cy + cs / 2],
                     fill=(88, 184, 176, int(min(220, 60 + 150 * (c[2] if len(c) > 2 else 0.6)))))
    for a in affs:
        cx, cy = mcx + a[0] * msc, mcy + a[1] * msc
        dr.ellipse([cx - 3.5, cy - 3.5, cx + 3.5, cy + 3.5], fill=AMBER)
    dr.text((mx0 + 14, my0 + 10), f"Private Touch Map ({len(cells)} cells · {len(affs)} push affordances)", fill=(235, 233, 228), font=F(14, "bold"))

    # Right bottom: Benchmark standing card
    bx0, by0, bx1, by1 = 644, 446, 1248, 654
    dr.rounded_rectangle([bx0, by0, bx1, by1], radius=10, fill=CARD, outline=RULE, width=2)
    dr.text((bx0 + 18, by0 + 14), "WHY THIS MATTERS (5D STATE PushT-v0, >95% OVERLAP)", fill=TEAL, font=F(13, "bold"))
    rows = [
        ("K2 Frozen (25 eps · 5,576 steps)", "80.0%  (40/50)", BLUE, True),
        ("K2 Continual Online (12,487 steps)", "88.0%  (44/50)", TEAL, True),
        ("Standard Online RL (PPO/SAC/TD3 · 4M steps)", "0.0%", CORAL, False),
        ("Online Diffusion RL (ESM · 4M steps)", "100.0%  (320x–700x more steps)", MUTED, False),
    ]
    ry = by0 + 46
    for name, score, col, bold in rows:
        dr.text((bx0 + 18, ry), name, fill=INK if bold else MUTED, font=F(14, "bold" if bold else "reg"))
        sw = dr.textlength(score, font=F(14, "mono"))
        dr.text((bx1 - sw - 18, ry), score, fill=col, font=F(14, "mono"))
        ry += 38

    draw_footer_bar(dr, "K2 PASS · Static Leak Guard: 0 violations · 80% frozen in 5.6k steps, 88% online in 12.5k steps", accent=BLUE, progress=progress)
    return img


def make_act6_outro(progress):
    img = Image.new("RGB", (W, H), PAPER)
    dr = ImageDraw.Draw(img, "RGBA")

    t1 = "Honest Scoreboard — What Survived 516 Held-Out Runs"
    w1 = dr.textlength(t1, font=F(34, "serif"))
    dr.text(((W - w1) / 2, 42), t1, fill=INK, font=F(34, "serif"))
    sub = "Pre-registered Kill Tests K1–K5 (fresh seeds 5001–5552, 95% CIs, 0 leak violations)"
    ws = dr.textlength(sub, font=F(16, "reg"))
    dr.text(((W - ws) / 2, 90), sub, fill=MUTED, font=F(16, "reg"))

    # Left card: KEEP / PASS
    dr.rounded_rectangle([54, 138, 622, 514], radius=12, fill=CARD, outline=GREEN, width=2)
    dr.rounded_rectangle([54, 138, 622, 182], radius=12, fill=(233, 245, 236))
    dr.text((76, 150), "PROVEN & LOAD-BEARING (PASS / KEEP)", fill=GREEN, font=F(16, "bold"))
    keeps = [
        ("K1 & K3 · Touch-Built Geometry", "Beat leaked Demo 10 (7.06 vs 6.13); 4/4 unseen shapes (L, C, U, I) solved cold with 0 edits."),
        ("K2 · 0-Wrench Chipmunk2D PushT-v0", "80.0% frozen (5.6k steps) / 88.0% online (12.5k steps) at strict >95% Shapely overlap."),
        ("K5 · Multi-Slot Frozen Physics Bank", "+6.70 ± 1.61* S1 / +6.13 ± 1.10* S2 vs Single-Slot Fast RLS (flips mode_switch_g!)."),
        ("K5 · Boredom + Focus Homeostasis", "+5.07 ± 1.69* S1 / +4.83 ± 1.26* S2 (essential for tight final alignment precision)."),
    ]
    import textwrap
    y = 200
    for head, desc in keeps:
        dr.text((76, y), head, fill=INK, font=F(15, "bold"))
        for li, line in enumerate(textwrap.wrap(desc, width=64)[:2]):
            dr.text((76, y + 22 + li * 18), line, fill=MUTED, font=F(13, "reg"))
        y += 74

    # Right card: KILL / PRUNE
    dr.rounded_rectangle([658, 138, 1226, 514], radius=12, fill=CARD, outline=CORAL, width=2)
    dr.rounded_rectangle([658, 138, 1226, 182], radius=12, fill=(251, 235, 231))
    dr.text((680, 150), "KILLED OR NEUTRAL ON 30 SEEDS (HONEST PRUNE)", fill=CORAL, font=F(16, "bold"))
    kills = [
        ("K4 KILL · Frustration / joltEscape", "Trailed Demo 09 across S1, S2 & Ice (1.03 vs 1.23); earlier 8-seed jump was dev-seed noise."),
        ("K5 PRUNE · Memory Reconsolidation", "+0.00 S1 / -0.03 S2 — redundant whenever bank capacity (6 cards) exceeds active regimes."),
        ("K5 NEUTRAL · Procedural Skill Macros", "-1.03 ± 1.86 S1 / +0.70 ± 1.45 S2 — CI spans zero; geometry & physics cards did the work."),
        ("Open Boundary · 5D State, Not Pixels", "Clean 2D rigid poses (not raw RGB); next step is 3-pillar core on dry-friction L/C/U/I."),
    ]
    y = 200
    for head, desc in kills:
        dr.text((680, y), head, fill=INK, font=F(15, "bold"))
        for li, line in enumerate(textwrap.wrap(desc, width=64)[:2]):
            dr.text((680, y + 22 + li * 18), line, fill=MUTED, font=F(13, "reg"))
        y += 74

    # Bottom CTA pill
    cta = "Try the live simulations, read the 11-page PDF & audit the code yourself"
    wc = dr.textlength(cta, font=F(17, "bold"))
    dr.text(((W - wc) / 2, 546), cta, fill=INK, font=F(17, "bold"))

    url = "corellialab.github.io/curious_tpush"
    wu = dr.textlength(url, font=F(24, "mono"))
    ux = (W - wu - 48) / 2
    dr.rounded_rectangle([ux, 586, ux + wu + 48, 638], radius=26, fill=INK)
    dr.text((ux + 24, 598), url, fill=WHITE, font=F(24, "mono"))

    dr.rectangle([0, H - 4, int(W * progress), H], fill=TEAL)
    return img


def main():
    tracks_path = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("/tmp/curious_video_tracks.json")
    data = json.loads(tracks_path.read_text())
    replays = json.loads((ROOT / "K2_pymunk_port" / "replays.json").read_text())
    hero_img = Image.open(ROOT / "site" / "figures" / "hero_strip.png").convert("RGB")

    ax, ay, r_push, gcell = data["arenaX"], data["arenaY"], data["rPush"], data["gridCell"]
    tA = data["trackA"]
    tBL = data["trackBL"]
    tBU = data["trackBU"]
    tC = data["trackC"]

    # Pick the crispest strict >95% stationary episode from K2 replays (~90-180 steps)
    stat_eps = [e for e in replays["stationary_replays"] if e.get("success") and 55 <= len(e["frames"]) <= 200]
    k2_ep = stat_eps[0] if stat_eps else replays["stationary_replays"][0]
    k2_cells = (k2_ep.get("mind_end") or {}).get("cells") or replays.get("learned_solid_cells") or []
    k2_affs = (k2_ep.get("mind_end") or {}).get("affs") or replays.get("learned_affordances") or []
    print(f"Selected K2 episode: {k2_ep.get('label')} ({len(k2_ep['frames'])} steps, max_cov={k2_ep['max_cov']:.3f})")

    # Build frame generators per act
    act1_len = 135   # 4.5 s
    act2_len = min(390, len(tA["frames"]))  # ~13 s
    act3_len = min(330, len(tBL["frames"]), len(tBU["frames"]))  # 11 s
    act4_len = min(330, len(tC["left"]))    # 11 s
    act5_len = 225   # 7.5 s
    act6_len = 180   # 6.0 s
    total_frames = act1_len + act2_len + act3_len + act4_len + act5_len + act6_len
    print(f"Rendering {total_frames} frames ({total_frames / FPS:.1f} s @ {FPS} FPS)...")

    out_mp4 = MEDIA_DIR / "curious_manipulator.mp4"
    container = av.open(str(out_mp4), mode="w", options={"movflags": "+faststart"})
    stream = container.add_stream("libx264", rate=FPS)
    stream.width = W
    stream.height = H
    stream.pix_fmt = "yuv420p"
    stream.options = {"crf": "23", "preset": "medium"}

    prev_act_last = None
    frame_global = 0

    def emit(pil_img, blend_from=None, alpha=1.0):
        nonlocal frame_global
        if blend_from is not None and alpha < 1.0:
            pil_img = Image.blend(blend_from, pil_img, alpha)
        vf = av.VideoFrame.from_image(pil_img)
        for pkt in stream.encode(vf):
            container.mux(pkt)
        frame_global += 1
        return pil_img

    # --- Act 1: Title ---
    title_img = make_act1_title(hero_img)
    title_img.save(MEDIA_DIR / "poster.jpg", quality=92)
    print("Wrote", MEDIA_DIR / "poster.jpg")
    for i in range(act1_len):
        prev_act_last = emit(title_img)

    # --- Act 2: Blank-slate Coaching & Touch Map ---
    trailA = []
    for i in range(act2_len):
        f = tA["frames"][i]
        trailA.append((f["px"], f["py"]))
        if len(trailA) > 45:
            trailA.pop(0)
        img = Image.new("RGB", (W, H), PAPER)
        dr = ImageDraw.Draw(img, "RGBA")
        draw_header(
            dr,
            "ACT 1 · COACHING & TOUCH",
            "Learning from Blank Slate by Coaching — Not Examples",
            "0 shape vertices · 0 demos · 5-Chapter Adaptive Textbook + private 19×19 touch map & live drive meters",
        )
        draw_js_arena(dr, (32, 104, 790, 654), f, tA["boxes"], ax, ay, r_push, trailA,
                      f"T-Block · Ch.{f['ch']} · {f['reg']} · t={f['t']:.0f}s")
        draw_touch_map(dr, (810, 104, 1248, 476), f, tA["boxes"], gcell)
        draw_meters(dr, (810, 492, 1248, 654), f)
        draw_footer_bar(dr, f"K1 PASS · Self-IoU from painted touch cells beats leaked Demo 10 (7.06 vs 6.13) · Blind pose collapses to 0.00",
                        accent=TEAL, progress=frame_global / total_frames)
        last = emit(img, prev_act_last if i < 10 else None, (i + 1) / 10 if i < 10 else 1.0)
    prev_act_last = last

    # --- Act 3: Unseen Shapes L & U ---
    trailL, trailU = [], []
    for i in range(act3_len):
        fL = tBL["frames"][i]
        fU = tBU["frames"][i]
        trailL.append((fL["px"], fL["py"]))
        trailU.append((fU["px"], fU["py"]))
        if len(trailL) > 35: trailL.pop(0)
        if len(trailU) > 35: trailU.pop(0)

        img = Image.new("RGB", (W, H), PAPER)
        dr = ImageDraw.Draw(img, "RGBA")
        draw_header(
            dr,
            "ACT 2 · K3 UNSEEN SHAPES",
            "Swap in Unseen Shapes — Zero Agent Code Edits",
            "Starting from 0 touch cells on unfamiliar asymmetric (L) and deep concave (U) blocks",
        )
        draw_js_arena(dr, (32, 104, 628, 494), fL, tBL["boxes"], ax, ay, r_push, trailL,
                      f"Unseen L-Block · Ch.{fL['ch']} · t={fL['t']:.0f}s")
        draw_touch_map(dr, (32, 506, 628, 654), fL, tBL["boxes"], gcell, "L-Block Touch Map")

        draw_js_arena(dr, (652, 104, 1248, 494), fU, tBU["boxes"], ax, ay, r_push, trailU,
                      f"Unseen U-Fork · Ch.{fU['ch']} · t={fU['t']:.0f}s")
        draw_touch_map(dr, (652, 506, 1248, 654), fU, tBU["boxes"], gcell, "U-Fork Touch Map")

        draw_footer_bar(dr, "K3 PASS · 4/4 unseen shapes (L, C, U, I) mapped 63–79 cells & solved both Curriculum and 4-Regime Stress",
                        accent=GREEN, progress=frame_global / total_frames)
        last = emit(img, prev_act_last if i < 10 else None, (i + 1) / 10 if i < 10 else 1.0)
    prev_act_last = last

    # --- Act 4: Multi-Slot Physics Bank vs Single-Slot Fast RLS ---
    trailCL, trailCR = [], []
    for i in range(act4_len):
        fL = tC["left"][i]
        fR = tC["right"][i]
        trailCL.append((fL["px"], fL["py"]))
        trailCR.append((fR["px"], fR["py"]))
        if len(trailCL) > 35: trailCL.pop(0)
        if len(trailCR) > 35: trailCR.pop(0)

        img = Image.new("RGB", (W, H), PAPER)
        dr = ImageDraw.Draw(img, "RGBA")
        draw_header(
            dr,
            "ACT 3 · THE mode_switch_g FLIP",
            "Multi-Slot Frozen Physics Bank vs. Single-Slot Fast RLS",
            f"Identical seed ({tC['seed']}) & abrupt physics shifts: Normal → Weighted Tip → Weighted Base → Casters + Ice",
        )
        draw_js_arena(dr, (32, 104, 628, 560), fL, tC["boxes"], ax, ay, r_push, trailCL,
                      f"Multi-Slot Bank ({fL['slots']} cards) · {fL['reg']}", badge_col=GREEN_LT)
        draw_js_arena(dr, (652, 104, 1248, 560), fR, tC["boxes"], ax, ay, r_push, trailCR,
                      f"Single-Slot Fast RLS (1 card) · {fR['reg']}", badge_col=CORAL_LT)

        # Comparison score cards under each canvas
        dr.rounded_rectangle([32, 574, 628, 654], radius=10, fill=(233, 245, 236), outline=GREEN, width=2)
        dr.text((52, 586), f"FULL MULTI-SLOT BANK  ·  {fL['goals']} goals  ·  {fL['slots']} frozen specialist cards", fill=GREEN, font=F(16, "bold"))
        dr.text((52, 616), "30-seed K5 held-out average: 6.70 S1 · 6.97 S2  (+6.70* / +6.13*)", fill=INK, font=F(14, "reg"))

        dr.rounded_rectangle([652, 574, 1248, 654], radius=10, fill=(251, 235, 231), outline=CORAL, width=2)
        dr.text((672, 586), f"SINGLE-SLOT FAST RLS  ·  {fR['goals']} goals  ·  no card freezing", fill=CORAL, font=F(16, "bold"))
        dr.text((672, 616), "30-seed K5 avg: 0.00 S1 · 0.83 S2  (contact transients erode model)", fill=INK, font=F(14, "reg"))

        draw_footer_bar(dr, f"t = {fL['t']:.0f}s  |  Regime: {fL['reg']}  |  In mode_switch_g Single-RLS won; in concave pushing Multi-Slot wins massively",
                        accent=BLUE, progress=frame_global / total_frames)
        last = emit(img, prev_act_last if i < 10 else None, (i + 1) / 10 if i < 10 else 1.0)
    prev_act_last = last

    # --- Act 5: K2 Native Chipmunk2D PushT-v0 ---
    k2_frames = k2_ep["frames"]
    n_k2 = len(k2_frames)
    for i in range(act5_len):
        # Play episode across first 185 frames, hold final >95% PASS frame for 40 frames
        frac = min(1.0, i / 185.0)
        fidx = min(n_k2 - 1, int(frac * (n_k2 - 1)))
        f = k2_frames[fidx]
        tr = [(k2_frames[k][0], k2_frames[k][1]) for k in range(max(0, fidx - 35), fidx + 1)]
        img = make_act5_pymunk(f, tr, k2_cells, k2_affs, k2_ep.get("label", "Held-Out Eval"), fidx + 1, n_k2, frame_global / total_frames)
        last = emit(img, prev_act_last if i < 10 else None, (i + 1) / 10 if i < 10 else 1.0)
    prev_act_last = last

    # --- Act 6: Honest Scoreboard Outro ---
    for i in range(act6_len):
        img = make_act6_outro(frame_global / total_frames)
        last = emit(img, prev_act_last if i < 10 else None, (i + 1) / 10 if i < 10 else 1.0)

    # Flush encoder
    for pkt in stream.encode():
        container.mux(pkt)
    container.close()
    sz_mb = out_mp4.stat().st_size / (1024 * 1024)
    print(f"Wrote {out_mp4} ({sz_mb:.2f} MB, {total_frames / FPS:.1f} s)")


if __name__ == "__main__":
    main()
