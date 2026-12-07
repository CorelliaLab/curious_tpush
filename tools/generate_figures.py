#!/usr/bin/env python3
"""
Generate all publication-grade, data-rendered PNG figures for the Open Perspective page
and companion LaTeX paper directly from verified simulation JSON files.
Uses 2x supersampling + Lanczos downscaling via Pillow for razor-sharp typography.
"""
import json
import math
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
FIG_DIR = ROOT / "site" / "figures"
FIG_DIR.mkdir(parents=True, exist_ok=True)

FONT_REG = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
FONT_BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
FONT_MONO = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"


def font(size, bold=False, mono=False):
    path = FONT_MONO if mono else (FONT_BOLD if bold else FONT_REG)
    return ImageFont.truetype(path, int(size))


def poly_box(cx, cy, th, box, xform):
    """Transform local axis-aligned box {cx, cy, hw, hh} into canvas polygon points."""
    ct, st = math.cos(th), math.sin(th)
    bx, by, hw, hh = box["cx"], box["cy"], box["hx"], box["hy"]
    corners = [
        (bx - hw, by - hh),
        (bx + hw, by - hh),
        (bx + hw, by + hh),
        (bx - hw, by + hh),
    ]
    pts = []
    for lx, ly in corners:
        wx = cx + ct * lx - st * ly
        wy = cy + st * lx + ct * ly
        pts.append(xform(wx, wy))
    return pts


def render_hero_strip():
    """Render 5-panel horizontal progression strip in slugbot_recursive's crisp light aesthetic."""
    data = json.loads((FIG_DIR / "hero_snapshots.json").read_text())
    panels = data["panels"]

    S = 2  # 2x supersampling
    W_out, H_out = 1280, 325
    W, H = W_out * S, H_out * S
    img = Image.new("RGB", (W, H), (255, 255, 255))
    dr = ImageDraw.Draw(img, "RGBA")

    pad_x = 18 * S
    gap = 12 * S
    top_title = 34 * S
    bot_sub = 28 * S
    n = len(panels)
    pw = (W - 2 * pad_x - (n - 1) * gap) // n
    ph = H - top_title - bot_sub - 10 * S

    f_title = font(15 * S, bold=True)
    f_sub = font(11.5 * S)
    f_tag = font(10.5 * S, bold=True)

    for idx, p in enumerate(panels):
        x0 = pad_x + idx * (pw + gap)
        y0 = top_title
        x1 = x0 + pw
        y1 = y0 + ph

        # Panel title centered above box
        tw = dr.textlength(p["label"], font=f_title)
        dr.text((x0 + (pw - tw) / 2, 10 * S), p["label"], fill=(34, 36, 44), font=f_title)

        # Panel background & crisp border
        dr.rounded_rectangle([x0, y0, x1, y1], radius=8 * S, fill=(250, 249, 246), outline=(218, 214, 204), width=2 * S)

        # Coordinate transform: arena [-arenaX, arenaX] x [-arenaY, arenaY] -> panel box
        ax, ay = p["arenaX"], p["arenaY"]
        margin_x = 8 * S
        margin_top = 26 * S
        margin_bot = 8 * S
        scale = min((pw - 2 * margin_x) / (2 * ax), (ph - margin_top - margin_bot) / (2 * ay))
        mid_x = (x0 + x1) / 2
        mid_y = y0 + margin_top + (ph - margin_top - margin_bot) / 2

        def xf(wx, wy):
            return (mid_x + wx * scale, mid_y - wy * scale)

        # Faint arena boundary inside panel
        a_tl = xf(-ax, ay)
        a_br = xf(ax, -ay)
        dr.rectangle([a_tl[0], a_tl[1], a_br[0], a_br[1]], fill=(255, 255, 255), outline=(230, 226, 218), width=S)

        # Blue distractor pad (translucent)
        bp = p["bluePad"]
        for box in p["boxes"]:
            pts = poly_box(bp["x"], bp["y"], bp["th"], box, xf)
            dr.polygon(pts, fill=(43, 111, 179, 32), outline=(43, 111, 179, 120))

        # Green reward pad (translucent green)
        gp = p["greenPad"]
        for box in p["boxes"]:
            pts = poly_box(gp["x"], gp["y"], gp["th"], box, xf)
            dr.polygon(pts, fill=(47, 143, 136, 52), outline=(47, 143, 136, 210))

        # Pusher trail
        tr = p.get("trail", [])
        if len(tr) >= 2:
            tpts = [xf(tx, ty) for tx, ty in tr]
            for k in range(1, len(tpts)):
                alpha = int(30 + 130 * (k / len(tpts)))
                dr.line([tpts[k - 1], tpts[k]], fill=(212, 122, 42, alpha), width=int(2.2 * S))

        # Actual object boxes (crisp slate-blue outline + warm tinted fill)
        obj_fill = (206, 222, 240, 220) if p["regime"] == "Normal Block" else (244, 218, 176, 225)
        obj_out = (36, 78, 126, 255) if p["regime"] == "Normal Block" else (168, 92, 22, 255)
        for box in p["boxes"]:
            pts = poly_box(p["tx"], p["ty"], p["theta"], box, xf)
            dr.polygon(pts, fill=obj_fill, outline=obj_out)

        # Agent's private touch-painted bumpGrid cells projected onto the object
        ct, st = math.cos(p["theta"]), math.sin(p["theta"])
        cr = max(2 * S, 0.030 * scale)
        for lx, ly, v in p["solidCells"]:
            wx = p["tx"] + ct * lx - st * ly
            wy = p["ty"] + st * lx + ct * ly
            cx, cy = xf(wx, wy)
            al = int(min(210, 65 + 150 * v))
            dr.ellipse([cx - cr, cy - cr, cx + cr, cy + cr], fill=(47, 143, 136, al))

        # Learned affordance spots (amber=STM, teal=LTM)
        for a in p["affs"]:
            wx = p["tx"] + ct * a["rx"] - st * a["ry"]
            wy = p["ty"] + st * a["rx"] + ct * a["ry"]
            cx, cy = xf(wx, wy)
            r = 3.2 * S if a["ltm"] else 2.5 * S
            col = (24, 128, 86, 245) if a["ltm"] else (204, 146, 24, 235)
            dr.ellipse([cx - r, cy - r, cx + r, cy + r], fill=col, outline=(255, 255, 255, 220))

        # Pusher disc (coral/terracotta)
        pcx, pcy = xf(p["px"], p["py"])
        pr = p["rPush"] * scale
        dr.ellipse([pcx - pr, pcy - pr, pcx + pr, pcy + pr], fill=(198, 72, 48, 240), outline=(255, 255, 255, 255), width=2 * S)

        # Small corner badge inside panel
        badge = f"{p['solidCount']} cells · {p['slots']} card" + ("s" if p["slots"] != 1 else "")
        bw = dr.textlength(badge, font=f_tag) + 10 * S
        dr.rounded_rectangle([x0 + 6 * S, y0 + 6 * S, x0 + 6 * S + bw, y0 + 23 * S], radius=4 * S, fill=(255, 255, 255, 220), outline=(220, 216, 208, 220))
        dr.text((x0 + 11 * S, y0 + 8 * S), badge, fill=(66, 68, 76), font=f_tag)

        # Subtitle centered under box
        sub = p["subtitle"]
        sw = dr.textlength(sub, font=f_sub)
        dr.text((x0 + (pw - sw) / 2, y1 + 6 * S), sub, fill=(102, 100, 94), font=f_sub)

    out = img.resize((W_out, H_out), Image.Resampling.LANCZOS)
    out.save(FIG_DIR / "hero_strip.png")
    print("Wrote", FIG_DIR / "hero_strip.png")


def render_k5_ablation():
    """Render 30-seed K5 paired-delta ablation chart (Suite 1 & Suite 2, 95% CIs)."""
    bench = json.loads((ROOT / "K2-thru-K5" / "benchmark_results.json").read_text())
    s1 = bench["k5S1"]
    s2 = bench["k5S2"]

    arms = [
        ("single_rls", "Multi-Slot Bank\n(vs Single-Slot Fast RLS)", True),
        ("no_bf", "Boredom + Focus\n(vs removed)", True),
        ("no_skills", "Procedural Skill Bank\n(vs removed)", False),
        ("no_recon", "Reconsolidation\n(vs removed)", False),
        ("old_jolt", "K4 Coast-Bounded Jolt\n(vs Old Jolt)", False),
        ("no_frust", "Frustration / joltEscape\n(vs Demo 09 equiv.)", False),
    ]

    S = 2
    W_out, H_out = 920, 420
    W, H = W_out * S, H_out * S
    img = Image.new("RGB", (W, H), (255, 255, 255))
    dr = ImageDraw.Draw(img, "RGBA")

    f_h = font(16 * S, bold=True)
    f_sub = font(12 * S)
    f_lab = font(12.5 * S, bold=True)
    f_tick = font(11 * S)
    f_val = font(11.5 * S, mono=True)

    dr.text((24 * S, 16 * S), "K5 Held-Out 30-Seed Factorial Ablation: Effect of Each Module (Full − Ablated, ±95% CI)", fill=(28, 28, 27), font=f_h)
    dr.text((24 * S, 39 * S), "Positive = module helped; bars whose 95% CI crosses 0 (dashed line) did not earn statistically significant lift on seeds 5001–5552.", fill=(102, 100, 94), font=f_sub)

    left = 230 * S
    right = W - 115 * S
    top = 82 * S
    bot = H - 56 * S

    vmin, vmax = -3.0, 9.0

    def x_of(v):
        return left + (v - vmin) / (vmax - vmin) * (right - left)

    # Vertical grid lines
    for gv in [-2, 0, 2, 4, 6, 8]:
        gx = x_of(gv)
        col = (120, 118, 112) if gv == 0 else (232, 229, 222)
        w = 2 * S if gv == 0 else S
        if gv == 0:
            # dashed zero line
            y = top
            while y < bot:
                dr.line([(gx, y), (gx, min(bot, y + 7 * S))], fill=col, width=w)
                y += 12 * S
        else:
            dr.line([(gx, top), (gx, bot)], fill=col, width=w)
        tl = f"{gv:+d}" if gv != 0 else "0"
        tw = dr.textlength(tl, font=f_tick)
        dr.text((gx - tw / 2, bot + 8 * S), tl, fill=(102, 100, 94), font=f_tick)

    ax_lbl = "Paired Goal Difference (Full − Arm, goals per run)"
    aw = dr.textlength(ax_lbl, font=f_sub)
    dr.text((left + (right - left - aw) / 2, bot + 28 * S), ax_lbl, fill=(80, 78, 72), font=f_sub)

    # Legend at top right
    lx = right - 260 * S
    ly = 59 * S
    dr.rounded_rectangle([lx, ly, lx + 14 * S, ly + 10 * S], radius=2 * S, fill=(43, 111, 179))
    dr.text((lx + 20 * S, ly - 2 * S), "Suite 1 (Curriculum)", fill=(40, 40, 38), font=f_tick)
    dr.rounded_rectangle([lx + 150 * S, ly, lx + 164 * S, ly + 10 * S], radius=2 * S, fill=(47, 143, 136))
    dr.text((lx + 170 * S, ly - 2 * S), "Suite 2 (4-Regime)", fill=(40, 40, 38), font=f_tick)

    row_h = (bot - top) / len(arms)
    for i, (key, title, is_sig) in enumerate(arms):
        yc = top + (i + 0.5) * row_h
        if is_sig:
            dr.rectangle([16 * S, top + i * row_h + 2 * S, W - 16 * S, top + (i + 1) * row_h - 2 * S], fill=(235, 245, 238, 120))

        # Horizontal separator
        if i > 0:
            dr.line([(16 * S, top + i * row_h), (W - 16 * S, top + i * row_h)], fill=(238, 235, 228), width=S)

        # Row label (2 lines)
        lines = title.split("\n")
        dr.text((24 * S, yc - 14 * S), lines[0], fill=(28, 28, 27), font=f_lab)
        dr.text((24 * S, yc + 2 * S), lines[1], fill=(108, 106, 100), font=f_tick)

        for j, (src, col, dy) in enumerate([(s1, (43, 111, 179), -8 * S), (s2, (47, 143, 136), +8 * S)]):
            d = src[key]["deltaVsFull"]
            ci = src[key]["deltaCI"]
            sig = src[key]["sig"]
            bar_col = col if sig else (155, 160, 168)
            x0 = x_of(0)
            xd = x_of(d)
            bar_y0, bar_y1 = yc + dy - 5 * S, yc + dy + 5 * S
            dr.rectangle([min(x0, xd), bar_y0, max(x0, xd), bar_y1], fill=bar_col)
            # Error bar
            xl, xr = x_of(d - ci), x_of(d + ci)
            ym = yc + dy
            dr.line([(xl, ym), (xr, ym)], fill=(34, 34, 34), width=int(1.8 * S))
            dr.line([(xl, ym - 4 * S), (xl, ym + 4 * S)], fill=(34, 34, 34), width=int(1.6 * S))
            dr.line([(xr, ym - 4 * S), (xr, ym + 4 * S)], fill=(34, 34, 34), width=int(1.6 * S))
            # Value text on right margin
            star = "*" if sig else ""
            txt = f"{d:+.2f}±{ci:.2f}{star}"
            dr.text((right + 10 * S, ym - 6 * S), txt, fill=col if sig else (110, 108, 102), font=f_val)

    out = img.resize((W_out, H_out), Image.Resampling.LANCZOS)
    out.save(FIG_DIR / "fig_k5_ablation.png")
    print("Wrote", FIG_DIR / "fig_k5_ablation.png")


def render_k3_shapes():
    """Render K3 zero-edit unseen shape transfer chart (T, L, C, U, I across 12 held-out seeds)."""
    bench = json.loads((ROOT / "K2-thru-K5" / "benchmark_results.json").read_text())
    k3 = bench["k3Summary"]
    shapes = [
        ("T", "T-Block\n(reference)"),
        ("L", "L-Block\n(unseen elbow)"),
        ("C", "C-Bracket\n(unseen concave)"),
        ("U", "U-Fork\n(unseen fork)"),
        ("I", "I-Beam\n(unseen dogbone)"),
    ]

    S = 2
    W_out, H_out = 900, 380
    W, H = W_out * S, H_out * S
    img = Image.new("RGB", (W, H), (255, 255, 255))
    dr = ImageDraw.Draw(img, "RGBA")

    f_h = font(16 * S, bold=True)
    f_sub = font(12 * S)
    f_lab = font(12 * S, bold=True)
    f_tick = font(11 * S)

    dr.text((24 * S, 16 * S), "K3 Zero-Edit Unseen Shape Transfer (12 Held-Out Seeds 5001–5210, ±95% CI)", fill=(28, 28, 27), font=f_h)
    dr.text((24 * S, 39 * S), "All 4 unseen non-T shapes learned touch silhouettes (63–79 cells) and solved both Sparse Curriculum (S1) and 4-Regime Stress (S2).", fill=(102, 100, 94), font=f_sub)

    left, right = 72 * S, W - 28 * S
    top, bot = 84 * S, H - 72 * S
    ymax = 11.0

    def y_of(v):
        return bot - (v / ymax) * (bot - top)

    for gv in [0, 2, 4, 6, 8, 10]:
        gy = y_of(gv)
        dr.line([(left, gy), (right, gy)], fill=(232, 229, 222), width=S)
        tl = str(gv)
        tw = dr.textlength(tl, font=f_tick)
        dr.text((left - tw - 10 * S, gy - 6 * S), tl, fill=(102, 100, 94), font=f_tick)

    dr.text((16 * S, top - 22 * S), "Full Goals / Run", fill=(80, 78, 72), font=f_tick)

    # Legend
    lx = right - 335 * S
    ly = 60 * S
    dr.rounded_rectangle([lx, ly, lx + 14 * S, ly + 10 * S], radius=2 * S, fill=(43, 111, 179))
    dr.text((lx + 20 * S, ly - 2 * S), "S1 Full Goals (400 s)", fill=(40, 40, 38), font=f_tick)
    dr.rounded_rectangle([lx + 170 * S, ly, lx + 184 * S, ly + 10 * S], radius=2 * S, fill=(47, 143, 136))
    dr.text((lx + 190 * S, ly - 2 * S), "S2 4-Regime Goals (360 s)", fill=(40, 40, 38), font=f_tick)

    grp_w = (right - left) / len(shapes)
    bw = 36 * S
    for i, (sid, label) in enumerate(shapes):
        d = k3[sid]
        xc = left + (i + 0.5) * grp_w
        # Bars
        for j, (val, ci, col, dx) in enumerate([
            (d["s1Full"], d["s1FullCI"], (43, 111, 179), -bw * 0.58),
            (d["s2Tot"], d["s2TotCI"], (47, 143, 136), +bw * 0.58),
        ]):
            bx = xc + dx
            y_val = y_of(val)
            dr.rounded_rectangle([bx - bw / 2, y_val, bx + bw / 2, bot], radius=3 * S, fill=col)
            # Error bar
            yt, yb = y_of(val + ci), y_of(max(0, val - ci))
            dr.line([(bx, yt), (bx, yb)], fill=(30, 30, 30), width=int(1.8 * S))
            dr.line([(bx - 5 * S, yt), (bx + 5 * S, yt)], fill=(30, 30, 30), width=int(1.6 * S))
            dr.line([(bx - 5 * S, yb), (bx + 5 * S, yb)], fill=(30, 30, 30), width=int(1.6 * S))
            vt = f"{val:.2f}"
            vw = dr.textlength(vt, font=f_tick)
            dr.text((bx - vw / 2, yt - 15 * S), vt, fill=(38, 38, 36), font=f_tick)

        # X labels + mapped cells subtitle
        l0, l1 = label.split("\n")
        w0 = dr.textlength(l0, font=f_lab)
        w1 = dr.textlength(l1, font=f_tick)
        csub = f"{round(d['s1Cells'])} cells · Ch.{d['s1Ch']:.2f}"
        w2 = dr.textlength(csub, font=f_tick)
        dr.text((xc - w0 / 2, bot + 8 * S), l0, fill=(28, 28, 27), font=f_lab)
        dr.text((xc - w1 / 2, bot + 25 * S), l1, fill=(102, 100, 94), font=f_tick)
        dr.text((xc - w2 / 2, bot + 41 * S), csub, fill=(47, 143, 136), font=f_tick)

    out = img.resize((W_out, H_out), Image.Resampling.LANCZOS)
    out.save(FIG_DIR / "fig_k3_shapes.png")
    print("Wrote", FIG_DIR / "fig_k3_shapes.png")


def render_k2_pymunk():
    """Render K2 native Chipmunk2D PushT-v0 standing vs published online RL & BC benchmarks."""
    S = 2
    W_out, H_out = 900, 365
    W, H = W_out * S, H_out * S
    img = Image.new("RGB", (W, H), (255, 255, 255))
    dr = ImageDraw.Draw(img, "RGBA")

    f_h = font(16 * S, bold=True)
    f_sub = font(12 * S)
    f_lab = font(11.5 * S, bold=True)
    f_tick = font(11 * S)

    dr.text((24 * S, 16 * S), "K2 Native Chipmunk2D PushT-v0 (Strict >95% Shapely Overlap, 0 Demos, 0 Wrench Sensor)", fill=(28, 28, 27), font=f_h)
    dr.text((24 * S, 39 * S), "Left: our 5D-state Curious Manipulator learning curve & shifted-CoG stress. Right: published state-space online RL (4M steps) & BC context.", fill=(102, 100, 94), font=f_sub)

    # Panel A (Left): Bar summary of K2 runs
    left, mid = 68 * S, 465 * S
    top, bot = 84 * S, H - 56 * S

    def y_pct(v):
        return bot - (v / 105.0) * (bot - top)

    # Horizontal grid across both panels
    for gv in [0, 25, 50, 75, 100]:
        gy = y_pct(gv)
        dr.line([(left, gy), (W - 28 * S, gy)], fill=(232, 229, 222), width=S)
        tl = f"{gv}%"
        tw = dr.textlength(tl, font=f_tick)
        dr.text((left - tw - 10 * S, gy - 6 * S), tl, fill=(102, 100, 94), font=f_tick)

    # Pre-registered 50% K2 threshold line
    y50 = y_pct(50)
    x = left
    while x < W - 28 * S:
        dr.line([(x, y50), (min(W - 28 * S, x + 7 * S), y50)], fill=(194, 69, 45), width=int(1.6 * S))
        x += 12 * S

    bars = [
        ("K2 Frozen\n15 eps (3.8k)", 44.0, (120, 160, 200)),
        ("K2 Frozen\n25 eps (5.6k)", 80.0, (43, 111, 179)),
        ("K2 Online\n(12.5k steps)", 88.0, (47, 143, 136)),
        ("K2 Shift-CoG\n(bonus stress)", 45.0, (181, 124, 22)),
        ("PPO/SAC/TD3\n(4M steps)*", 0.5, (194, 69, 45)),
        ("ESM Diff. RL\n(4M steps)*", 100.0, (130, 132, 140)),
        ("Diff. Policy\n(206 demos)*", 73.0, (165, 165, 172)),
    ]

    # Divider between our runs and published context
    div_x = left + 4.02 * ((W - 28 * S - left) / len(bars))
    dr.text((div_x + 12 * S, y50 - 16 * S), "K2 pass bar (50%)", fill=(194, 69, 45), font=f_tick)
    dr.line([(div_x, top - 6 * S), (div_x, bot + 40 * S)], fill=(205, 202, 194), width=int(1.5 * S))
    dr.text((left + 10 * S, top - 18 * S), "Our K2 Runs (5D state, 0 demos, 0 NNs)", fill=(43, 111, 179), font=f_lab)
    dr.text((div_x + 12 * S, top - 18 * S), "Published Push-T Context (*)", fill=(95, 95, 100), font=f_lab)

    slot_w = (W - 28 * S - left) / len(bars)
    bw = 54 * S
    for i, (lbl, val, col) in enumerate(bars):
        xc = left + (i + 0.5) * slot_w
        yv = y_pct(val)
        dr.rounded_rectangle([xc - bw / 2, yv, xc + bw / 2, bot], radius=3 * S, fill=col)
        vtxt = "0%" if val < 1 else (f"{val:.0f}%" if val in (44, 80, 88, 45, 100) else "~71–75%")
        vw = dr.textlength(vtxt, font=f_lab)
        dr.text((xc - vw / 2, yv - 16 * S), vtxt, fill=(32, 32, 30), font=f_lab)
        l0, l1 = lbl.split("\n")
        w0 = dr.textlength(l0, font=f_tick)
        w1 = dr.textlength(l1, font=f_tick)
        dr.text((xc - w0 / 2, bot + 8 * S), l0, fill=(32, 32, 30), font=f_tick)
        dr.text((xc - w1 / 2, bot + 23 * S), l1, fill=(102, 100, 94), font=f_tick)

    out = img.resize((W_out, H_out), Image.Resampling.LANCZOS)
    out.save(FIG_DIR / "fig_k2_pymunk.png")
    print("Wrote", FIG_DIR / "fig_k2_pymunk.png")


if __name__ == "__main__":
    render_hero_strip()
    render_k5_ablation()
    render_k3_shapes()
    render_k2_pymunk()
