#!/usr/bin/env python3
"""Generate high-resolution medical artwork, banners, and clinical graphics for ENDO-TWIN NEXUS."""
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

from src.disease_modules.ultrasound_cv_ai import UltrasoundFollicleAnalyzer

OUT_DIR = Path(__file__).resolve().parent / "disease_graphics"
OUT_DIR.mkdir(parents=True, exist_ok=True)


def draw_glow_circle(draw: ImageDraw.ImageDraw, cx: int, cy: int, radius: int, color: tuple, steps: int = 6):
    """Draw a soft concentric radial glow."""
    r, g, b = color[:3]
    for i in range(steps, 0, -1):
        rad = radius + i * 8
        alpha = int(24 / i)
        draw.ellipse([(cx - rad, cy - rad), (cx + rad, cy + rad)], outline=(r, g, b, alpha), width=3)


def generate_pcos_art(draw: ImageDraw.ImageDraw, w: int, h: int):
    # Ovarian follicle cluster & luteal feedback loops
    cx, cy = int(w * 0.74), int(h * 0.50)
    draw_glow_circle(draw, cx, cy, 65, (236, 72, 153), 7)

    # Central ovary body
    draw.ellipse([(cx - 60, cy - 48), (cx + 60, cy + 48)], fill=(30, 10, 36, 210), outline=(236, 72, 153, 200), width=2)
    # Stroma inner glow
    draw.ellipse([(cx - 30, cy - 24), (cx + 30, cy + 24)], fill=(45, 14, 52, 180), outline=(244, 63, 94, 140), width=1)

    # Peripheral string-of-pearls follicles
    follicles = [
        (-44, -14, 11), (-34, -30, 9), (-10, -40, 10), (16, -38, 12),
        (38, -26, 10), (46, -4, 11), (38, 20, 12), (18, 36, 11),
        (-8, 38, 10), (-32, 28, 9), (-42, 10, 10)
    ]
    for ox, oy, rad in follicles:
        draw.ellipse([(cx + ox - rad, cy + oy - rad), (cx + ox + rad, cy + oy + rad)],
                     fill=(14, 4, 18, 240), outline=(236, 72, 153, 240), width=2)
        draw.ellipse([(cx + ox - rad//2, cy + oy - rad//2), (cx + ox + rad//2, cy + oy + rad//2)],
                     fill=(244, 63, 94, 160))

    # Hormonal Surge Sine Wave
    pts = []
    for x in range(int(w * 0.44), w - 24, 3):
        phase = (x - w * 0.44) * 0.04
        y = cy + 54 + int(16 * math.sin(phase) + 8 * math.sin(phase * 2.1))
        pts.append((x, y))
    for i in range(len(pts) - 1):
        draw.line([pts[i], pts[i + 1]], fill=(251, 113, 133, 220), width=3)


def generate_endo_art(draw: ImageDraw.ImageDraw, w: int, h: int):
    # Pelvic 4-Quadrant pain touch radar & thermal shield
    cx, cy = int(w * 0.74), int(h * 0.50)
    draw_glow_circle(draw, cx, cy, 68, (225, 29, 72), 7)

    # Protective pelvic shield polygon
    shield_pts = [
        (cx, cy - 65),
        (cx + 60, cy - 40),
        (cx + 52, cy + 30),
        (cx, cy + 68),
        (cx - 52, cy + 30),
        (cx - 60, cy - 40)
    ]
    draw.polygon(shield_pts, fill=(38, 8, 20, 200), outline=(225, 29, 72, 220))

    # 4 Quadrants crosshairs
    draw.line([(cx - 50, cy), (cx + 50, cy)], fill=(192, 132, 252, 120), width=1)
    draw.line([(cx, cy - 55), (cx, cy + 55)], fill=(192, 132, 252, 120), width=1)

    # Infiltrating lesion hot-spots
    lesions = [(cx - 22, cy - 14, 9), (cx + 26, cy + 12, 12), (cx - 10, cy + 28, 8), (cx + 18, cy - 24, 7)]
    for lx, ly, lrad in lesions:
        draw.ellipse([(lx - lrad, ly - lrad), (lx + lrad, ly + lrad)], fill=(225, 29, 72, 230), outline=(251, 113, 133, 240), width=2)
        draw.ellipse([(lx - lrad//2, ly - lrad//2), (lx + lrad//2, ly + lrad//2)], fill=(255, 255, 255, 200))


def generate_diabetes_art(draw: ImageDraw.ImageDraw, w: int, h: int):
    # Continuous glycemic wave in 70-140 target green band + cellular battery
    cx, cy = int(w * 0.74), int(h * 0.50)
    draw_glow_circle(draw, cx, cy, 65, (16, 185, 129), 7)

    # Target glycemic band (70-140 mg/dL)
    band_top = cy - 26
    band_bot = cy + 26
    draw.rectangle([(cx - 75, band_top), (cx + 75, band_bot)], fill=(6, 78, 59, 110), outline=(16, 185, 129, 140), width=1)

    # Glucose spline wave through target band
    pts = []
    for x in range(cx - 75, cx + 76, 3):
        t = (x - (cx - 75)) / 150.0
        # Gentle smooth postprandial curve
        y = cy + int(18 * math.sin(t * math.pi * 3.2 - 0.5))
        pts.append((x, y))
    for i in range(len(pts) - 1):
        draw.line([pts[i], pts[i + 1]], fill=(52, 211, 153, 240), width=3)

    # Battery icon / Glycemic Recovery cell
    bx, by = cx - 40, cy + 42
    draw.rounded_rectangle([(bx, by), (bx + 80, by + 22)], radius=5, fill=(4, 40, 32, 220), outline=(6, 182, 212, 220), width=2)
    draw.rounded_rectangle([(bx + 3, by + 3), (bx + 64, by + 19)], radius=3, fill=(16, 185, 129, 210))
    # Battery positive terminal
    draw.rectangle([(bx + 80, by + 6), (bx + 85, by + 16)], fill=(6, 182, 212, 220))


def generate_pots_art(draw: ImageDraw.ImageDraw, w: int, h: int):
    # NASA active stand test HR jump (+30 bpm) & Autonomic vagal lightning
    cx, cy = int(w * 0.74), int(h * 0.50)
    draw_glow_circle(draw, cx, cy, 68, (2, 132, 199), 7)

    # Supine baseline -> Standing tachycardic step jump
    pts = []
    for x in range(cx - 75, cx + 76, 3):
        t = (x - (cx - 75)) / 150.0
        if t < 0.35:
            y = cy + 30 + int(3 * math.sin(t * 40))
        elif t < 0.55:
            # Stand event vertical delta step
            jump = (t - 0.35) / 0.20
            y = cy + 30 - int(jump * 55)
        else:
            y = cy - 25 + int(4 * math.sin(t * 30))
        pts.append((x, y))

    # Delta marker vertical arrow
    draw.line([(cx + 4, cy + 30), (cx + 4, cy - 25)], fill=(99, 102, 241, 200), width=2)
    draw.polygon([(cx, cy - 25), (cx + 8, cy - 25), (cx + 4, cy - 35)], fill=(99, 102, 241, 240))

    for i in range(len(pts) - 1):
        draw.line([pts[i], pts[i + 1]], fill=(56, 189, 248, 250), width=3)

    # Stand icon
    draw.ellipse([(cx - 48, cy - 42), (cx - 36, cy - 30)], fill=(56, 189, 248, 230))
    draw.line([(cx - 42, cy - 30), (cx - 42, cy - 6)], fill=(56, 189, 248, 230), width=3)
    draw.line([(cx - 42, cy - 6), (cx - 48, cy + 18)], fill=(56, 189, 248, 230), width=2)
    draw.line([(cx - 42, cy - 6), (cx - 36, cy + 18)], fill=(56, 189, 248, 230), width=2)


def generate_thyroid_art(draw: ImageDraw.ImageDraw, w: int, h: int):
    # Butterfly thyroid gland & Barnes basal body temperature diurnal nadir
    cx, cy = int(w * 0.74), int(h * 0.50)
    draw_glow_circle(draw, cx, cy, 65, (245, 158, 11), 7)

    # Thyroid butterfly left lobe
    draw.ellipse([(cx - 52, cy - 36), (cx - 10, cy + 32)], fill=(45, 28, 8, 210), outline=(245, 158, 11, 230), width=2)
    # Thyroid butterfly right lobe
    draw.ellipse([(cx + 10, cy - 36), (cx + 52, cy + 32)], fill=(45, 28, 8, 210), outline=(245, 158, 11, 230), width=2)
    # Isthmus central bridge
    draw.rectangle([(cx - 14, cy - 2), (cx + 14, cy + 16)], fill=(60, 36, 10, 240), outline=(251, 191, 36, 210), width=2)

    # Basal Body Temperature Diurnal Wave
    pts = []
    for x in range(cx - 70, cx + 71, 3):
        t = (x - (cx - 70)) / 140.0
        # Morning nadir curve
        y = cy + 48 - int(14 * math.cos(t * math.pi * 2.0))
        pts.append((x, y))
    for i in range(len(pts) - 1):
        draw.line([pts[i], pts[i + 1]], fill=(167, 139, 250, 230), width=3)


def make_full_banner(filename: str, bg_stops: list, primary_rgb: tuple, sec_rgb: tuple, title: str, subtitle: str, art_fn):
    w, h = 580, 220
    base = np.zeros((h, w, 4), dtype=np.uint8)
    for y in range(h):
        for x in range(w):
            t = (x / w) * 0.65 + (y / h) * 0.35
            c0, c1 = bg_stops[0], bg_stops[1]
            r = int(c0[0] * (1 - t) + c1[0] * t)
            g = int(c0[1] * (1 - t) + c1[1] * t)
            b = int(c0[2] * (1 - t) + c1[2] * t)
            base[y, x] = [r, g, b, 255]

    img = Image.fromarray(base)
    draw = ImageDraw.Draw(img, "RGBA")

    # High-tech cyber dot grid overlay
    for gx in range(16, w - 16, 24):
        for gy in range(16, h - 16, 24):
            draw.point((gx, gy), fill=(255, 255, 255, 18))

    # Ambient radial light flare on left
    flare_rad = 140
    for fr in range(flare_rad, 20, -12):
        alpha = int(18 / (fr / 20))
        draw.ellipse([(-30 - fr, -30 - fr), (-30 + fr, -30 + fr)], outline=primary_rgb + (alpha,), width=4)

    # Draw specific motif
    art_fn(draw, w, h)

    # Left-side Typography & Badges
    # Pill badge
    badge_bg = primary_rgb + (38,)
    badge_border = primary_rgb + (140,)
    draw.rounded_rectangle([(24, 26), (230, 52)], radius=7, fill=badge_bg, outline=badge_border, width=1)
    draw.text((34, 32), "CLINICAL DIGITAL TWIN", fill=primary_rgb + (255,))

    # Title text
    draw.text((24, 66), title, fill=(248, 250, 252, 255))
    # Subtitle text
    draw.text((24, 102), subtitle, fill=(148, 163, 184, 255))

    # Micro status indicator pill at bottom
    draw.rounded_rectangle([(24, 150), (250, 184)], radius=8, fill=(15, 23, 42, 200), outline=(51, 65, 85, 140), width=1)
    draw.ellipse([(36, 162), (46, 172)], fill=(52, 211, 153, 255))
    draw.text((54, 160), "Real-Time Adaptive Inference: ACTIVE", fill=(203, 213, 225, 230))

    # Outer rounded glowing border
    draw.rounded_rectangle([(0, 0), (w - 1, h - 1)], radius=14, outline=primary_rgb + (110,), width=2)

    img.save(OUT_DIR / filename)
    print(f"✓ Saved {filename}")


def main():
    print("Generating disease banner graphics...")
    make_full_banner(
        "pcos_banner.png",
        [(36, 12, 46), (12, 5, 20)],
        (236, 72, 153),
        (244, 63, 94),
        "PCOS & Reproductive-Endocrine",
        "Rotterdam 3/3 • HPO Axis 30-Day ODE Kinetics",
        generate_pcos_art
    )

    make_full_banner(
        "endometriosis_banner.png",
        [(44, 10, 24), (16, 4, 10)],
        (225, 29, 72),
        (192, 132, 252),
        "Endometriosis & Adenomyosis",
        "Peritoneal Lesion Staging • Pelvic Pain Heatmap",
        generate_endo_art
    )

    make_full_banner(
        "diabetes_banner.png",
        [(6, 42, 32), (3, 18, 14)],
        (16, 185, 129),
        (6, 182, 212),
        "Type 2 Diabetes & Metabolism",
        "Continuous Glycemic TIR (70-140) • eA1c & HOMA-IR",
        generate_diabetes_art
    )

    make_full_banner(
        "autonomic_pots_banner.png",
        [(8, 30, 58), (3, 12, 24)],
        (2, 132, 199),
        (99, 102, 241),
        "POTS & Autonomic Dysregulation",
        "NASA 10-Min Active Standing • ΔHR ≥ 30 bpm",
        generate_pots_art
    )

    make_full_banner(
        "thyroid_banner.png",
        [(48, 30, 8), (18, 11, 3)],
        (245, 158, 11),
        (167, 139, 250),
        "Thyroid & Basal Metabolism",
        "Barnes Morning BBT Nadir • TSH / FT3:FT4 Kinetics",
        generate_thyroid_art
    )

if __name__ == "__main__":
    main()
