#!/usr/bin/env python3
"""
Render the Disney-Research-style calm narrated highlight video:
  - site/media/curious_manipulator.mp4  (1280x720 @ 30 FPS H.264 + 48kHz AAC stereo, +faststart)
  - site/media/curious_manipulator.vtt  (Synced WebVTT English closed captions)
  - site/media/poster.jpg               (Crisp poster thumbnail)

Timeline is locked directly to the PyAV-measured voiceover durations in
/tmp/curious_vo/manifest.json so every chapter title card, visual reveal,
regime switch, and >95% overlap finish hits cleanly on the spoken beat.
"""
import json
import math
import sys
import textwrap
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
import av

ROOT = Path(__file__).resolve().parent.parent
MEDIA_DIR = ROOT / "site" / "media"
MEDIA_DIR.mkdir(parents=True, exist_ok=True)

W, H = 1280, 720
FPS = 30
AUDIO_RATE = 48000

FONT_REG = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
FONT_BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
FONT_SERIF = "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf"
FONT_SERIF_REG = "/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf"
FONT_MONO = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf"

_FONTS = {}
def F(size, kind="reg"):
    key = (size, kind)
    if key not in _FONTS:
        p = {
            "reg": FONT_REG, "bold": FONT_BOLD,
            "serif": FONT_SERIF, "serif_reg": FONT_SERIF_REG,
            "mono": FONT_MONO,
        }[kind]
        _FONTS[key] = ImageFont.truetype(p, size)
    return _FONTS[key]

# Calm editorial palette (warm ivory paper + crisp deep slate canvases)
PAPER    = (249, 247, 242)
CARD     = (255, 254, 250)
RULE     = (224, 220, 211)
INK      = (28, 29, 31)
MUTED    = (106, 104, 98)
SLATE    = (18, 23, 32)
SLATE2   = (24, 31, 43)
BORDER   = (48, 60, 80)
TEAL     = (44, 138, 131)
TEAL_LT  = (88, 184, 176)
BLUE     = (42, 108, 176)
BLUE_LT  = (110, 172, 234)
CORAL    = (196, 72, 49)
CORAL_LT = (240, 134, 107)
AMBER    = (228, 180, 87)
GREEN    = (56, 134, 72)
GREEN_LT = (121, 196, 135)
WHITE    = (255, 255, 255)


def fmt_vtt_ts(sec):
    h = int(sec // 3600)
    m = int((sec % 3600) // 60)
    s = sec % 60.0
    return f"{h:02d}:{m:02d}:{s:06.3f}"


def decode_mp3_to_s16_mono_48k(mp3_path):
    """Decode MP3/WAV into exact 48kHz mono s16 PCM bytes (strictly slicing SIMD padding!)."""
    import struct
    resampler = av.AudioResampler(format="s16", layout="mono", rate=AUDIO_RATE)
    buf = bytearray()
    with av.open(str(mp3_path)) as c:
        for frame in c.decode(audio=0):
            for out_f in resampler.resample(frame):
                buf.extend(bytes(out_f.planes[0])[: out_f.samples * 2])
        for out_f in resampler.resample(None):
            buf.extend(bytes(out_f.planes[0])[: out_f.samples * 2])

    # Gentle 5 ms anti-pop micro-fade on segment start & end
    n_samples = len(buf) // 2
    fade = min(240, n_samples // 4)
    if fade > 0:
        samples = list(struct.unpack(f"<{n_samples}h", buf))
        for i in range(fade):
            g = i / float(fade)
            samples[i] = int(samples[i] * g)
            samples[n_samples - 1 - i] = int(samples[n_samples - 1 - i] * g)
        buf = bytearray(struct.pack(f"<{n_samples}h", *samples))
    return bytes(buf)


def draw_minimal_topbar(dr, chapter_num, title, right_note=""):
    dr.rectangle([0, 0, W, 56], fill=PAPER)
    dr.line([(0, 56), (W, 56)], fill=RULE, width=1)
    dr.text((32, 17), chapter_num, fill=TEAL, font=F(15, "mono"))
    dr.text((68, 15), title, fill=INK, font=F(20, "serif"))
    if right_note:
        rw = dr.textlength(right_note, font=F(13, "reg"))
        dr.text((W - rw - 32, 20), right_note, fill=MUTED, font=F(13, "reg"))


def draw_progress_line(dr, progress, color=TEAL):
    dr.rectangle([0, H - 3, int(W * max(0.0, min(1.0, progress))), H], fill=color)


def make_chapter_card(num, title, subtitle):
    """Calm, minimalist Disney-Research-style section divider card."""
    img = Image.new("RGB", (W, H), PAPER)
    dr = ImageDraw.Draw(img, "RGBA")
    # Small accent bar
    dr.rounded_rectangle([(W - 44) // 2, 248, (W + 44) // 2, 253], radius=2, fill=TEAL)
    nw = dr.textlength(num, font=F(15, "mono"))
    dr.text(((W - nw) / 2, 268), num, fill=TEAL, font=F(15, "mono"))
    tw = dr.textlength(title, font=F(42, "serif"))
    dr.text(((W - tw) / 2, 304), title, fill=INK, font=F(42, "serif"))
    sw = dr.textlength(subtitle, font=F(19, "reg"))
    dr.text(((W - sw) / 2, 372), subtitle, fill=MUTED, font=F(19, "reg"))
    return img


def make_title_card(hero_img):
    img = Image.new("RGB", (W, H), PAPER)
    dr = ImageDraw.Draw(img, "RGBA")

    kicker = "CORELLIALAB  ·  OPEN PERSPECTIVE"
    kw = dr.textlength(kicker, font=F(13, "bold"))
    dr.text(((W - kw) / 2, 48), kicker, fill=TEAL, font=F(13, "bold"))

    t1 = "Curious Manipulation in 2D"
    w1 = dr.textlength(t1, font=F(46, "serif"))
    dr.text(((W - w1) / 2, 80), t1, fill=INK, font=F(46, "serif"))

    sub = "Learning to push unknown objects by coaching and touch alone"
    ws = dr.textlength(sub, font=F(20, "serif_reg"))
    dr.text(((W - ws) / 2, 142), sub, fill=MUTED, font=F(20, "serif_reg"))

    pills = [
        ("0 Human Demos", TEAL),
        ("0 Shape Oracles", BLUE),
        ("0 Wrench Sensors", CORAL),
        ("60 FPS · 1 CPU", GREEN),
    ]
    total_w = sum(dr.textlength(p[0], font=F(14, "bold")) + 32 for p in pills) + 12 * (len(pills) - 1)
    px = (W - total_w) / 2
    for label, col in pills:
        pw = dr.textlength(label, font=F(14, "bold")) + 32
        dr.rounded_rectangle([px, 192, px + pw, 224], radius=16, fill=CARD, outline=col, width=2)
        dr.text((px + 16, 199), label, fill=col, font=F(14, "bold"))
        px += pw + 12

    hs = hero_img.resize((1140, int(1140 * hero_img.height / hero_img.width)), Image.Resampling.LANCZOS)
    hx = (W - hs.width) // 2
    hy = 260
    dr.rounded_rectangle([hx - 10, hy - 10, hx + hs.width + 10, hy + hs.height + 10], radius=14, fill=WHITE, outline=RULE, width=2)
    img.paste(hs, (hx, hy))

    by = "Von Simmons with Gemini  ·  516 Held-Out Runs  ·  corellialab.github.io/curious_tpush"
    wb = dr.textlength(by, font=F(14, "reg"))
    dr.text(((W - wb) / 2, H - 56), by, fill=MUTED, font=F(14, "reg"))
    return img


def poly_box(cx, cy, th, box, xf):
    ct, st = math.cos(th), math.sin(th)
    bx, by, hx, hy = box["cx"], box["cy"], box["hx"], box["hy"]
    return [
        xf(cx + ct * lx - st * ly, cy + st * lx + ct * ly)
        for lx, ly in [(bx - hx, by - hy), (bx + hx, by - hy), (bx + hx, by + hy), (bx - hx, by + hy)]
    ]


def draw_js_arena(dr, rect, frame, boxes, ax, ay, r_push, label, accent=GREEN_LT):
    x0, y0, x1, y1 = rect
    dr.rounded_rectangle([x0, y0, x1, y1], radius=12, fill=SLATE, outline=BORDER, width=2)
    pad = 16
    scale = min((x1 - x0 - 2 * pad) / (2 * ax), (y1 - y0 - 44 - pad) / (2 * ay))
    mx = (x0 + x1) / 2
    my = y0 + 36 + (y1 - y0 - 36 - pad) / 2
    xf = lambda wx, wy: (mx + wx * scale, my - wy * scale)

    tl, br = xf(-ax, ay), xf(ax, -ay)
    dr.rectangle([tl[0], tl[1], br[0], br[1]], fill=SLATE2, outline=CORAL_LT if frame["gust"] else BORDER, width=2 if frame["gust"] else 1)

    green_act = (frame["pad"] == 0)
    bp = frame["bp"]
    for b in boxes:
        dr.polygon(poly_box(bp[0], bp[1], bp[2], b, xf),
                   fill=(90, 155, 230, 34 if green_act else 76),
                   outline=(106, 168, 232, 115 if green_act else 235))
    gp = frame["gp"]
    for b in boxes:
        dr.polygon(poly_box(gp[0], gp[1], gp[2], b, xf),
                   fill=(88, 184, 176, 68 if green_act else 32),
                   outline=(88, 184, 176, 240 if green_act else 110))

    if frame["rf"] > 0.02:
        gpx, gpy = xf(gp[0], gp[1]) if green_act else xf(bp[0], bp[1])
        rr = (0.34 + (1.0 - frame["rf"]) * 0.28) * scale
        dr.ellipse([gpx - rr, gpy - rr, gpx + rr, gpy + rr], outline=(121, 196, 135, int(225 * frame["rf"])), width=3)

    # Smooth curved pusher trail from dense 3-tick ring buffer
    trail = frame.get("tr") or []
    if len(trail) >= 2:
        tpts = [xf(tx, ty) for tx, ty in trail]
        for k in range(1, len(tpts)):
            al = int(20 + 150 * (k / len(tpts)) ** 1.4)
            dr.line([tpts[k - 1], tpts[k]], fill=(240, 166, 102, al), width=2)

    reg_cols = {
        "normal": ((186, 214, 242, 74), (168, 203, 240, 255)),
        "heavy_stem": ((236, 192, 116, 80), (232, 184, 97, 255)),
        "heavy_bar": ((238, 148, 108, 80), (239, 148, 108, 255)),
        "ice": ((146, 226, 246, 80), (134, 222, 245, 255)),
    }
    ofill, oout = reg_cols.get(frame["regId"], reg_cols["normal"])
    for b in boxes:
        dr.polygon(poly_box(frame["tx"], frame["ty"], frame["th"], b, xf), fill=ofill, outline=oout)

    cells = frame.get("cells")
    if cells:
        ct, st = math.cos(frame["th"]), math.sin(frame["th"])
        cr = max(2.2, 0.024 * scale)
        for lx, ly, v in cells:
            wx = frame["tx"] + ct * lx - st * ly
            wy = frame["ty"] + st * lx + ct * ly
            cx, cy = xf(wx, wy)
            dr.ellipse([cx - cr, cy - cr, cx + cr, cy + cr], fill=(88, 184, 176, int(min(170, 50 + 120 * v))))

    px, py = xf(frame["px"], frame["py"])
    pr = r_push * scale
    dr.ellipse([px - pr, py - pr, px + pr, py + pr], fill=CORAL_LT if frame["ic"] else CORAL, outline=WHITE, width=2)

    dr.text((x0 + 16, y0 + 11), label, fill=(238, 236, 232), font=F(14, "bold"))
    gt = f"Goals: {frame['goals']}   IoU: {int(frame['iou'] * 100)}%"
    gw = dr.textlength(gt, font=F(14, "mono"))
    dr.text((x1 - gw - 16, y0 + 11), gt, fill=accent, font=F(14, "mono"))


def draw_touch_map(dr, rect, frame, boxes, grid_cell, title="Private Touch Map"):
    x0, y0, x1, y1 = rect
    dr.rounded_rectangle([x0, y0, x1, y1], radius=12, fill=SLATE, outline=BORDER, width=2)
    pad = 16
    span = 1.12
    scale = min((x1 - x0 - 2 * pad), (y1 - y0 - 38 - pad)) / span
    mx = (x0 + x1) / 2
    my = y0 + 30 + (y1 - y0 - 30 - pad) / 2
    xf = lambda lx, ly: (mx + lx * scale, my - ly * scale)

    dr.line([(x0 + 12, my), (x1 - 12, my)], fill=(255, 255, 255, 20), width=1)
    dr.line([(mx, y0 + 30), (mx, y1 - 12)], fill=(255, 255, 255, 20), width=1)
    for b in boxes:
        dr.polygon(poly_box(0, 0, 0, b, xf), outline=(255, 255, 255, 52))

    cells = frame.get("cells") or []
    cs = grid_cell * scale * 0.90
    for lx, ly, v in cells:
        cx, cy = xf(lx, ly)
        dr.rectangle([cx - cs / 2, cy - cs / 2, cx + cs / 2, cy + cs / 2],
                     fill=(88, 184, 176, int(min(235, 60 + 175 * v))))

    path = frame.get("path") or []
    if len(path) >= 2:
        ppts = [xf(px, py) for px, py in path]
        for k in range(1, len(ppts)):
            dr.line([ppts[k - 1], ppts[k]], fill=(228, 180, 87, 215), width=2)

    affs = frame.get("affs") or []
    ltm_cnt = 0
    for rx, ry, is_ltm in affs:
        if is_ltm:
            ltm_cnt += 1
        cx, cy = xf(rx, ry)
        r = 5 if is_ltm else 3.5
        dr.ellipse([cx - r, cy - r, cx + r, cy + r], fill=GREEN_LT if is_ltm else AMBER, outline=SLATE, width=1)

    dx, dy = frame["px"] - frame["tx"], frame["py"] - frame["ty"]
    ct, st = math.cos(frame["th"]), math.sin(frame["th"])
    plx, ply = ct * dx + st * dy, -st * dx + ct * dy
    ppx, ppy = xf(plx, ply)
    if x0 + 8 < ppx < x1 - 8 and y0 + 28 < ppy < y1 - 8:
        dr.ellipse([ppx - 6, ppy - 6, ppx + 6, ppy + 6], fill=CORAL_LT, outline=WHITE, width=2)

    dr.text((x0 + 14, y0 + 10), f"{title} ({len(cells)} cells · {ltm_cnt} LTM)", fill=(238, 236, 232), font=F(13, "bold"))


def draw_meters(dr, rect, frame):
    x0, y0, x1, y1 = rect
    dr.rounded_rectangle([x0, y0, x1, y1], radius=12, fill=CARD, outline=RULE, width=2)
    dr.text((x0 + 16, y0 + 12), "INTERNAL DRIVE METERS", fill=MUTED, font=F(12, "bold"))
    meters = [
        ("Goal Confidence", frame["gconf"], TEAL),
        ("Focus (precision)", frame["focus"], BLUE),
        ("Boredom (stall)", frame["bored"], AMBER),
        ("Physics Surprise", min(1.0, frame["surp"]), CORAL),
    ]
    row_y = y0 + 40
    bar_x0 = x0 + 160
    bar_x1 = x1 - 58
    for name, val, col in meters:
        v = max(0.0, min(1.0, val))
        dr.text((x0 + 16, row_y), name, fill=INK, font=F(13, "bold"))
        dr.rounded_rectangle([bar_x0, row_y + 2, bar_x1, row_y + 15], radius=6, fill=(235, 232, 225))
        if v > 0.01:
            dr.rounded_rectangle([bar_x0, row_y + 2, bar_x0 + max(8, int((bar_x1 - bar_x0) * v)), row_y + 15], radius=6, fill=col)
        dr.text((bar_x1 + 8, row_y), f"{int(v * 100):3d}%", fill=MUTED, font=F(12, "mono"))
        row_y += 31


def render_k2_frame(frame, trail, cells, affs, ep_label, step_idx, total_steps, progress):
    img = Image.new("RGB", (W, H), PAPER)
    dr = ImageDraw.Draw(img, "RGBA")
    draw_minimal_topbar(dr, "04", "Standard Dry-Friction Chipmunk2D PushT-v0", "5D state only · 0 wrench sensor · >95% Shapely overlap")

    TEE_V1 = [(-60, 30), (60, 30), (60, 0), (-60, 0)]
    TEE_V2 = [(-15, 30), (-15, 120), (15, 120), (15, 30)]

    def draw_tee(x, y, ang, sc, ox, oy, fill, outline):
        ca, sa = math.cos(ang), math.sin(ang)
        for poly in (TEE_V1, TEE_V2):
            pts = [(ox + (x + ca * lx - sa * ly) * sc, oy + (y + sa * lx + ca * ly) * sc) for lx, ly in poly]
            dr.polygon(pts, fill=fill, outline=outline)

    # Left: 512x512 Chipmunk2D arena + live overlap meter at bottom
    ax0, ay0, ax1, ay1 = 32, 74, 628, 694
    dr.rounded_rectangle([ax0, ay0, ax1, ay1], radius=12, fill=SLATE, outline=BORDER, width=2)
    sc = min((ax1 - ax0 - 32) / 512, (ay1 - ay0 - 96) / 512)
    ox = (ax0 + ax1 - 512 * sc) / 2
    oy = ay0 + 42 + (ay1 - ay0 - 96 - 512 * sc) / 2
    dr.rectangle([ox, oy, ox + 512 * sc, oy + 512 * sc], fill=SLATE2, outline=BORDER, width=1)

    draw_tee(256, 256, math.pi / 4, sc, ox, oy, (88, 184, 176, 62), (88, 184, 176, 245))
    if len(trail) >= 2:
        tpts = [(ox + tx * sc, oy + ty * sc) for tx, ty in trail]
        for k in range(1, len(tpts)):
            dr.line([tpts[k - 1], tpts[k]], fill=(240, 166, 102, int(28 + 150 * k / len(tpts))), width=2)
    draw_tee(frame[2], frame[3], frame[4], sc, ox, oy, (106, 168, 232, 78), (141, 180, 230, 255))
    ppx, ppy = ox + frame[0] * sc, oy + frame[1] * sc
    pr = 15 * sc
    dr.ellipse([ppx - pr, ppy - pr, ppx + pr, ppy + pr], fill=CORAL, outline=WHITE, width=2)

    cov = frame[5]
    passed = cov >= 0.95
    dr.text((ax0 + 16, ay0 + 12), f"Chipmunk2D 7.0.3 · {ep_label} · step {step_idx}/{total_steps}", fill=(238, 236, 232), font=F(14, "bold"))
    ct = f"{cov * 100:.1f}%" + ("  PASS" if passed else "")
    cw = dr.textlength(ct, font=F(15, "mono"))
    dr.text((ax1 - cw - 16, ay0 + 11), ct, fill=GREEN_LT if passed else AMBER, font=F(15, "mono"))

    # Crisp animated overlap bar with 95% pass tick
    bx0, by0, bx1, by1 = ax0 + 16, ay1 - 38, ax1 - 16, ay1 - 18
    dr.rounded_rectangle([bx0, by0, bx1, by1], radius=8, fill=(32, 41, 56))
    fill_w = max(8, int((bx1 - bx0) * min(1.0, cov)))
    dr.rounded_rectangle([bx0, by0, bx0 + fill_w, by1], radius=8, fill=GREEN_LT if passed else TEAL_LT)
    x95 = bx0 + int((bx1 - bx0) * 0.95)
    dr.line([(x95, by0 - 4), (x95, by1 + 4)], fill=WHITE, width=2)
    dr.text((x95 - 32, by0 - 18), "95%", fill=(215, 220, 228), font=F(11, "mono"))

    # Right top: Learned touch map + 48 affordances
    mx0, my0, mx1, my1 = 652, 74, 1248, 434
    dr.rounded_rectangle([mx0, my0, mx1, my1], radius=12, fill=SLATE, outline=BORDER, width=2)
    msc = min((mx1 - mx0 - 44) / 360, (my1 - my0 - 52) / 320)
    mcx = (mx0 + mx1) / 2
    mcy = my0 + 38 + (my1 - my0 - 48) / 2 - 22 * msc
    draw_tee(0, 0, 0, msc, mcx, mcy, None, (255, 255, 255, 62))
    for c in cells:
        cx, cy = mcx + c[0] * msc, mcy + c[1] * msc
        cs = 10 * msc
        dr.rectangle([cx - cs / 2, cy - cs / 2, cx + cs / 2, cy + cs / 2],
                     fill=(88, 184, 176, int(min(220, 60 + 150 * (c[2] if len(c) > 2 else 0.6)))))
    for a in affs:
        cx, cy = mcx + a[0] * msc, mcy + a[1] * msc
        dr.ellipse([cx - 3.5, cy - 3.5, cx + 3.5, cy + 3.5], fill=AMBER)
    dr.text((mx0 + 16, my0 + 11), f"Learned Touch Map ({len(cells)} cells · {len(affs)} affordances)", fill=(238, 236, 232), font=F(14, "bold"))

    # Right bottom: Calm benchmark card
    cx0, cy0, cx1, cy1 = 652, 452, 1248, 694
    dr.rounded_rectangle([cx0, cy0, cx1, cy1], radius=12, fill=CARD, outline=RULE, width=2)
    dr.text((cx0 + 20, cy0 + 16), "HELD-OUT STANDING (5D STATE PushT-v0, >95% OVERLAP)", fill=TEAL, font=F(13, "bold"))
    rows = [
        ("K2 Frozen (25 eps · 5,576 steps)", "80.0%  (40/50)", BLUE, True),
        ("K2 Continual Online (12,487 steps)", "88.0%  (44/50)", TEAL, True),
        ("Standard Online RL (PPO / SAC / TD3 · 4M)", "0.0%", CORAL, False),
        ("Online Diffusion RL (ESM · 4M steps)", "100.0%  (320× more steps)", MUTED, False),
    ]
    ry = cy0 + 54
    for name, score, col, bold in rows:
        dr.text((cx0 + 20, ry), name, fill=INK if bold else MUTED, font=F(14, "bold" if bold else "reg"))
        sw = dr.textlength(score, font=F(14, "mono"))
        dr.text((cx1 - sw - 20, ry), score, fill=col, font=F(14, "mono"))
        ry += 44

    draw_progress_line(dr, progress, BLUE)
    return img


def make_honest_outro(progress, highlight_right=False):
    img = Image.new("RGB", (W, H), PAPER)
    dr = ImageDraw.Draw(img, "RGBA")

    t1 = "Honest Audit — 516 Held-Out Runs"
    w1 = dr.textlength(t1, font=F(36, "serif"))
    dr.text(((W - w1) / 2, 36), t1, fill=INK, font=F(36, "serif"))
    sub = "Pre-registered Kill Tests K1–K5 (fresh seeds 5001–5552, 95% CIs, 0 static leak violations)"
    ws = dr.textlength(sub, font=F(15, "reg"))
    dr.text(((W - ws) / 2, 84), sub, fill=MUTED, font=F(15, "reg"))

    # Left card: KEEP / PASS
    l_width = 2 if highlight_right else 3
    r_width = 3 if highlight_right else 2
    dr.rounded_rectangle([54, 128, 622, 514], radius=12, fill=CARD, outline=GREEN, width=l_width)
    dr.rounded_rectangle([54, 128, 622, 174], radius=12, fill=(233, 245, 236))
    dr.text((76, 141), "EARNED ITS KEEP (3-PILLAR CORE)", fill=GREEN, font=F(15, "bold"))
    keeps = [
        ("K1 & K3 · Touch-Built Geometry", "Beat leaked Demo 10 (7.06 vs 6.13); 4/4 unseen shapes (L, C, U, I) solved cold with 0 agent edits."),
        ("K2 · 0-Wrench Chipmunk2D PushT-v0", "80.0% frozen (5.6k steps) / 88.0% online (12.5k steps) at strict >95% Shapely overlap."),
        ("K5 · Multi-Slot Frozen Physics Bank", "+6.70 ± 1.61* S1 / +6.13 ± 1.10* S2 vs Single-Slot Fast RLS (flips mode_switch_g)."),
        ("K5 · Boredom + Focus Homeostasis", "+5.07 ± 1.69* S1 / +4.83 ± 1.26* S2 (essential for tight final alignment precision)."),
    ]
    y = 192
    for head, desc in keeps:
        dr.text((76, y), head, fill=INK, font=F(15, "bold"))
        for li, line in enumerate(textwrap.wrap(desc, width=62)[:2]):
            dr.text((76, y + 22 + li * 18), line, fill=MUTED, font=F(13, "reg"))
        y += 76

    # Right card: KILL / PRUNE
    dr.rounded_rectangle([658, 128, 1226, 514], radius=12, fill=CARD, outline=CORAL, width=r_width)
    dr.rounded_rectangle([658, 128, 1226, 174], radius=12, fill=(251, 235, 231))
    dr.text((680, 141), "DID NOT HOLD UP ON 30 SEEDS (HONEST PRUNE)", fill=CORAL, font=F(15, "bold"))
    kills = [
        ("K4 KILL · Frustration / joltEscape", "Trailed Demo 09 across S1, S2 & Ice (1.03 vs 1.23); earlier 8-seed jump was dev-seed noise."),
        ("K5 PRUNE · Memory Reconsolidation", "+0.00 S1 / -0.03 S2 — redundant whenever bank capacity (6 cards) exceeds active regimes."),
        ("K5 NEUTRAL · Procedural Skill Macros", "-1.03 ± 1.86 S1 / +0.70 ± 1.45 S2 — CI spans zero; geometry & physics cards did the work."),
        ("Open Boundary · 5D State, Not Pixels", "Clean 2D rigid poses (not raw RGB); next step is 3-pillar core on dry-friction L/C/U/I."),
    ]
    y = 192
    for head, desc in kills:
        dr.text((680, y), head, fill=INK, font=F(15, "bold"))
        for li, line in enumerate(textwrap.wrap(desc, width=62)[:2]):
            dr.text((680, y + 22 + li * 18), line, fill=MUTED, font=F(13, "reg"))
        y += 76

    cta = "Every live simulation, leak guard, PDF paper & raw JSON is open — evaluate it yourself"
    wc = dr.textlength(cta, font=F(16, "bold"))
    dr.text(((W - wc) / 2, 544), cta, fill=INK, font=F(16, "bold"))

    url = "corellialab.github.io/curious_tpush"
    wu = dr.textlength(url, font=F(23, "mono"))
    ux = (W - wu - 48) / 2
    dr.rounded_rectangle([ux, 584, ux + wu + 48, 636], radius=26, fill=INK)
    dr.text((ux + 24, 597), url, fill=WHITE, font=F(23, "mono"))

    draw_progress_line(dr, progress, TEAL)
    return img


def main():
    tracks_path = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("/tmp/curious_video_tracks.json")
    vo_dir = Path(sys.argv[2]) if len(sys.argv) > 2 else Path("/tmp/curious_vo")

    data = json.loads(tracks_path.read_text())
    vo = json.loads((vo_dir / "manifest.json").read_text())
    replays = json.loads((ROOT / "K2_pymunk_port" / "replays.json").read_text())
    hero_img = Image.open(ROOT / "site" / "figures" / "hero_strip.png").convert("RGB")

    # Decode all 10 narration segments to 48kHz mono s16 PCM
    seg_pcm = {}
    seg_meta = {}
    for s in vo["segments"]:
        pcm = decode_mp3_to_s16_mono_48k(s["file"])
        seg_pcm[s["id"]] = pcm
        seg_meta[s["id"]] = {"dur": len(pcm) / (2.0 * AUDIO_RATE), "text": s["text"]}

    # Assemble exact audio-synced scene timeline (duration in frames + exact audio cues + VTT captions)
    # Each scene: (name, duration_sec, list of (offset_sec, seg_id))
    def d(sid): return seg_meta[sid]["dur"]

    SCENE_PLAN = [
        ("title",      d("seg01_intro") + 1.8,               [(0.6, "seg01_intro")]),
        ("card1",      1.8,                                  []),
        ("coaching",   d("seg02_coach_start") + d("seg03_coach_touch") + 1.8,
                                                             [(0.4, "seg02_coach_start"), (0.4 + d("seg02_coach_start") + 0.65, "seg03_coach_touch")]),
        ("card2",      1.8,                                  []),
        ("shapes",     d("seg04_shapes") + 1.6,              [(0.45, "seg04_shapes")]),
        ("card3",      1.8,                                  []),
        ("memory",     d("seg05_memory_ctx") + d("seg06_memory_race") + 1.8,
                                                             [(0.4, "seg05_memory_ctx"), (0.4 + d("seg05_memory_ctx") + 0.65, "seg06_memory_race")]),
        ("card4",      1.8,                                  []),
        ("pymunk",     d("seg07_k2_setup") + d("seg08_k2_result") + 2.0,
                                                             [(0.4, "seg07_k2_setup"), (0.4 + d("seg07_k2_setup") + 0.65, "seg08_k2_result")]),
        ("card5",      1.8,                                  []),
        ("outro",      d("seg09_honest_kills") + d("seg10_outro") + 2.6,
                                                             [(0.4, "seg09_honest_kills"), (0.4 + d("seg09_honest_kills") + 0.75, "seg10_outro")]),
    ]

    # Convert to integer video frames & build exact PCM audio track + WebVTT captions
    scene_frames = []
    cur_t = 0.0
    total_frames = 0
    for name, dur_s, cues in SCENE_PLAN:
        nf = int(round(dur_s * FPS))
        scene_frames.append((name, nf, cur_t, cues))
        cur_t += nf / FPS
        total_frames += nf

    total_sec = total_frames / FPS
    total_samples = int(round(total_sec * AUDIO_RATE))
    master_pcm = bytearray(total_samples * 2)  # 16-bit mono zeros (digital silence)
    vtt_lines = ["WEBVTT", ""]
    cue_idx = 1

    for name, nf, start_t, cues in scene_frames:
        for off_s, sid in cues:
            t0 = start_t + off_s
            pcm = seg_pcm[sid]
            s_idx = int(round(t0 * AUDIO_RATE)) * 2
            end_idx = min(len(master_pcm), s_idx + len(pcm))
            master_pcm[s_idx:end_idx] = pcm[: end_idx - s_idx]
            dur_seg = seg_meta[sid]["dur"]
            vtt_lines.append(str(cue_idx))
            vtt_lines.append(f"{fmt_vtt_ts(t0)} --> {fmt_vtt_ts(t0 + dur_seg)}")
            vtt_lines.append(seg_meta[sid]["text"])
            vtt_lines.append("")
            cue_idx += 1

    vtt_path = MEDIA_DIR / "curious_manipulator.vtt"
    vtt_path.write_text("\n".join(vtt_lines), encoding="utf-8")
    print(f"Wrote {vtt_path} ({cue_idx - 1} caption cues, total {total_sec:.1f} s)")

    # Prepare simulation tracks
    ax, ay, r_push, gcell = data["arenaX"], data["arenaY"], data["rPush"], data["gridCell"]
    tA, tBL, tBU, tC = data["trackA"], data["trackBL"], data["trackBU"], data["trackC"]
    stat_eps = [e for e in replays["stationary_replays"] if e.get("success") and 100 <= len(e["frames"]) <= 220]
    k2_ep = stat_eps[0] if stat_eps else replays["stationary_replays"][0]
    k2_cells = (k2_ep.get("mind_end") or {}).get("cells") or replays.get("learned_solid_cells") or []
    k2_affs = (k2_ep.get("mind_end") or {}).get("affs") or replays.get("learned_affordances") or []
    print(f"Selected K2 episode: {k2_ep.get('label')} ({len(k2_ep['frames'])} steps, max_cov={k2_ep['max_cov']:.3f})")

    # Pre-render static cards
    title_img = make_title_card(hero_img)
    title_img.save(MEDIA_DIR / "poster.jpg", quality=92)
    cards = {
        "card1": make_chapter_card("01 / 05", "Coaching & Touch Mapping", "Learning from blank slate without examples, shape models, or force sensors"),
        "card2": make_chapter_card("02 / 05", "Zero-Edit Unseen Shapes", "Swapping in unfamiliar L, C, U, and I blocks with zero changes to agent code"),
        "card3": make_chapter_card("03 / 05", "When Physics Suddenly Changes", "Multi-Slot Frozen Physics Bank vs. Single-Slot Fast RLS — the mode_switch_g flip"),
        "card4": make_chapter_card("04 / 05", "Standard Dry-Friction Push-T", "Native Chipmunk2D 7.0.3 · strict >95% Shapely overlap · 5D state only"),
        "card5": make_chapter_card("05 / 05", "Honest Audit: What Survived", "516 held-out runs across seeds 5001–5552 · passes, kills, and prune candidates"),
    }

    # Open MP4 container with H.264 video + 48kHz AAC stereo audio
    out_mp4 = MEDIA_DIR / "curious_manipulator.mp4"
    container = av.open(str(out_mp4), mode="w", options={"movflags": "+faststart"})
    vstream = container.add_stream("libx264", rate=FPS)
    vstream.width = W
    vstream.height = H
    vstream.pix_fmt = "yuv420p"
    vstream.options = {"crf": "23", "preset": "medium"}

    astream = container.add_stream("aac", rate=AUDIO_RATE)
    astream.layout = "stereo"
    astream.bit_rate = 128000
    a_resampler = av.AudioResampler(format="fltp", layout="stereo", rate=AUDIO_RATE)

    print(f"Rendering {total_frames} frames ({total_sec:.1f} s @ {FPS} FPS) with 48 kHz AAC voiceover...")

    prev_last = None
    f_global = 0
    FADE_N = 10

    def emit_video(pil_img, fade_in=False, i_in_scene=0):
        nonlocal f_global, prev_last
        if fade_in and prev_last is not None and i_in_scene < FADE_N:
            pil_img = Image.blend(prev_last, pil_img, (i_in_scene + 1) / float(FADE_N))
        vf = av.VideoFrame.from_image(pil_img)
        for pkt in vstream.encode(vf):
            container.mux(pkt)
        f_global += 1
        return pil_img

    for name, nf, start_t, cues in scene_frames:
        last_img = None
        if name == "title":
            split_intro = int(round(5.8 * FPS))
            preview_frames = tA["frames"][360:]
            for i in range(nf):
                if i < split_intro:
                    last_img = emit_video(title_img, False, i)
                else:
                    pi = i - split_intro
                    pidx = min(len(preview_frames) - 1, int((pi / max(1, nf - split_intro - 1)) * (len(preview_frames) - 1)))
                    f = preview_frames[pidx]
                    pimg = Image.new("RGB", (W, H), PAPER)
                    pdr = ImageDraw.Draw(pimg, "RGBA")
                    draw_minimal_topbar(pdr, "00", "Curious Manipulation in 2D", "Zero demonstrations · Zero neural networks · 60 FPS on 1 CPU")
                    draw_js_arena(pdr, (100, 74, 1180, 694), f, tA["boxes"], ax, ay, r_push,
                                  f"Live Zero-Oracle Control · Ch.{f['ch']} · {f['reg']}")
                    draw_progress_line(pdr, f_global / total_frames, TEAL)
                    if pi < FADE_N:
                        pimg = Image.blend(title_img, pimg, (pi + 1) / float(FADE_N))
                    last_img = emit_video(pimg, False, i)
        elif name in cards:
            cimg = cards[name]
            for i in range(nf):
                last_img = emit_video(cimg, True, i)
        elif name == "coaching":
            frames = tA["frames"]
            for i in range(nf):
                idx = min(len(frames) - 1, int((i / max(1, nf - 1)) * (len(frames) - 1)))
                f = frames[idx]
                img = Image.new("RGB", (W, H), PAPER)
                dr = ImageDraw.Draw(img, "RGBA")
                draw_minimal_topbar(dr, "01", "Learning by Coaching & Touch", "Zero demonstrations · Zero shape or force oracles")
                draw_js_arena(dr, (32, 74, 796, 694), f, tA["boxes"], ax, ay, r_push,
                              f"Arena · Ch.{f['ch']} · {f['reg']} · t={f['t']:.0f}s")
                draw_touch_map(dr, (814, 74, 1248, 496), f, tA["boxes"], gcell)
                draw_meters(dr, (814, 512, 1248, 694), f)
                draw_progress_line(dr, f_global / total_frames, TEAL)
                last_img = emit_video(img, True, i)
        elif name == "shapes":
            fLs, fUs = tBL["frames"], tBU["frames"]
            for i in range(nf):
                iL = min(len(fLs) - 1, int((i / max(1, nf - 1)) * (len(fLs) - 1)))
                iU = min(len(fUs) - 1, int((i / max(1, nf - 1)) * (len(fUs) - 1)))
                fL, fU = fLs[iL], fUs[iU]
                img = Image.new("RGB", (W, H), PAPER)
                dr = ImageDraw.Draw(img, "RGBA")
                draw_minimal_topbar(dr, "02", "Zero-Edit Unseen Shape Transfer", "K3 PASS · 4/4 unseen shapes (L, C, U, I) solved from blank slate")
                draw_js_arena(dr, (32, 74, 628, 502), fL, tBL["boxes"], ax, ay, r_push,
                              f"Unseen L-Block (0 edits) · Ch.{fL['ch']} · t={fL['t']:.0f}s")
                draw_touch_map(dr, (32, 514, 628, 694), fL, tBL["boxes"], gcell, "L-Block Touch Map")
                draw_js_arena(dr, (652, 74, 1248, 502), fU, tBU["boxes"], ax, ay, r_push,
                              f"Unseen U-Fork (0 edits) · Ch.{fU['ch']} · t={fU['t']:.0f}s")
                draw_touch_map(dr, (652, 514, 1248, 694), fU, tBU["boxes"], gcell, "U-Fork Touch Map")
                draw_progress_line(dr, f_global / total_frames, GREEN)
                last_img = emit_video(img, True, i)
        elif name == "memory":
            fLs, fRs = tC["left"], tC["right"]
            for i in range(nf):
                idx = min(len(fLs) - 1, int((i / max(1, nf - 1)) * (len(fLs) - 1)))
                fL, fR = fLs[idx], fRs[idx]
                img = Image.new("RGB", (W, H), PAPER)
                dr = ImageDraw.Draw(img, "RGBA")
                draw_minimal_topbar(dr, "03", "Multi-Slot Frozen Memory vs. Single-Slot Fast RLS",
                                    f"Identical seed ({tC['seed']}) · Regime: {fL['reg']} · t={fL['t']:.0f}s")
                draw_js_arena(dr, (32, 74, 628, 566), fL, tC["boxes"], ax, ay, r_push,
                              f"With Multi-Slot Bank ({fL['slots']} cards) · {fL['reg']}", accent=GREEN_LT)
                draw_js_arena(dr, (652, 74, 1248, 566), fR, tC["boxes"], ax, ay, r_push,
                              f"Single-Slot Fast RLS (no bank) · {fR['reg']}", accent=CORAL_LT)

                # Clean Disney-style comparison bars underneath
                dr.rounded_rectangle([32, 582, 628, 694], radius=12, fill=(235, 246, 238), outline=GREEN, width=2)
                dr.text((52, 596), f"WITH MULTI-SLOT MEMORY   ·   {fL['goals']} goals   ·   {fL['slots']} specialist cards", fill=GREEN, font=F(15, "bold"))
                dr.text((52, 624), "30-seed held-out K5 average:  6.70 S1  ·  6.97 S2  (+6.70* / +6.13*)", fill=INK, font=F(14, "reg"))
                # Live bar
                dr.rounded_rectangle([52, 656, 608, 674], radius=7, fill=(214, 232, 219))
                if fL["goals"] > 0:
                    gw = max(24, int(556 * min(1.0, fL["goals"] / 5.0)))
                    dr.rounded_rectangle([52, 656, 52 + gw, 674], radius=7, fill=GREEN)

                dr.rounded_rectangle([652, 582, 1248, 694], radius=12, fill=(252, 237, 233), outline=CORAL, width=2)
                dr.text((672, 596), f"SINGLE-SLOT FAST RLS   ·   {fR['goals']} goals   ·   no card freezing", fill=CORAL, font=F(15, "bold"))
                dr.text((672, 624), "30-seed held-out K5 average:  0.00 S1  ·  0.83 S2  (eroded by impacts)", fill=INK, font=F(14, "reg"))
                dr.rounded_rectangle([672, 656, 1228, 674], radius=7, fill=(238, 218, 213))
                if fR["goals"] > 0:
                    gw = max(24, int(556 * min(1.0, fR["goals"] / 5.0)))
                    dr.rounded_rectangle([672, 656, 672 + gw, 674], radius=7, fill=CORAL)

                draw_progress_line(dr, f_global / total_frames, BLUE)
                last_img = emit_video(img, True, i)
        elif name == "pymunk":
            k2_frames = k2_ep["frames"]
            n_k2 = len(k2_frames)
            play_nf = max(1, nf - 90)  # Hold crisp >95% PASS finish for final 3 s
            for i in range(nf):
                frac = min(1.0, i / float(play_nf))
                fidx = min(n_k2 - 1, int(frac * (n_k2 - 1)))
                f = k2_frames[fidx]
                tr = [(k2_frames[k][0], k2_frames[k][1]) for k in range(max(0, fidx - 42), fidx + 1)]
                img = render_k2_frame(f, tr, k2_cells, k2_affs, k2_ep.get("label", "Held-Out Eval"), fidx + 1, n_k2, f_global / total_frames)
                last_img = emit_video(img, True, i)
        elif name == "outro":
            split_f = int(round((0.4 + d("seg09_honest_kills") + 0.35) * FPS))
            img_r = make_honest_outro(0.96, highlight_right=True)
            img_l = make_honest_outro(1.0, highlight_right=False)
            for i in range(nf):
                if i < split_f:
                    last_img = emit_video(img_r, True, i)
                else:
                    # Subtle smooth highlight transition from right (kills) to left (3-pillar core)
                    a = min(1.0, (i - split_f) / 15.0)
                    blended = Image.blend(img_r, img_l, a) if a < 1.0 else img_l
                    last_img = emit_video(blended, False, i)
        prev_last = last_img

    # Flush video stream
    for pkt in vstream.encode():
        container.mux(pkt)

    # Encode full 48kHz stereo AAC audio track cleanly (exact frame_size chunks, zero padding glitches)
    chunk_samples = astream.codec_context.frame_size or 1024
    # Pad master_pcm cleanly with silence to an exact multiple of chunk_samples
    rem = total_samples % chunk_samples
    if rem:
        master_pcm.extend(b"\x00\x00" * (chunk_samples - rem))
    padded_samples = len(master_pcm) // 2
    pts = 0
    for off in range(0, padded_samples, chunk_samples):
        af = av.AudioFrame(format="s16", layout="mono", samples=chunk_samples)
        af.sample_rate = AUDIO_RATE
        af.pts = pts
        chunk = bytes(master_pcm[off * 2 : (off + chunk_samples) * 2])
        # Update only the active sample bytes (if plane buffer is wider due to SIMD alignment, zero-pad tail)
        pbuf = af.planes[0].buffer_size
        if pbuf > len(chunk):
            af.planes[0].update(chunk + b"\x00" * (pbuf - len(chunk)))
        else:
            af.planes[0].update(chunk)
        pts += chunk_samples
        for rf in a_resampler.resample(af):
            for pkt in astream.encode(rf):
                container.mux(pkt)
    for rf in a_resampler.resample(None):
        for pkt in astream.encode(rf):
            container.mux(pkt)
    for pkt in astream.encode():
        container.mux(pkt)

    container.close()
    sz_mb = out_mp4.stat().st_size / (1024 * 1024)
    print(f"Wrote {out_mp4} ({sz_mb:.2f} MB, {total_sec:.1f} s, H.264 + 48kHz AAC)")


if __name__ == "__main__":
    main()
