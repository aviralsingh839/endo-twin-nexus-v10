#!/usr/bin/env python3
"""
High-DPI Visual Asset Generator for ENDO-TWIN NEXUS (V10.0) 18-Slide Presentation.

Generates Dark Clinical Glassmorphism canvas backdrops, publication-grade matplotlib
data visualizations, hardware schematic diagrams, and antialiased geometric vector icons.
Strict Hardware Constraint: ESP32-S3 Wearable & Custom JLCPCB/LCSC PCB ONLY.
"""

from __future__ import annotations

import math
import os
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.patches import FancyBboxPatch, Circle, Wedge, FancyArrowPatch

# ==============================================================================
# COLOR PALETTE — DARK CLINICAL GLASSMORPHISM
# ==============================================================================
HEX_BG = "#0B0F19"
HEX_CARD = "#161F30"
HEX_CARD_DEEP = "#111827"
HEX_BORDER = "#263654"
HEX_CYAN = "#00E5FF"
HEX_VIOLET = "#7C4DFF"
HEX_VIOLET_SOFT = "#A78BFA"
HEX_EMERALD = "#00E676"
HEX_AMBER = "#FFB300"
HEX_CORAL = "#FF5252"
HEX_WHITE = "#F8FAFC"
HEX_TEXT = "#CBD5E1"
HEX_MUTED = "#8B9BB4"

# Configure Matplotlib typography globally
plt.rcParams.update({
    "font.family": "sans-serif",
    "font.sans-serif": ["Inter", "DejaVu Sans"],
    "axes.edgecolor": HEX_BORDER,
    "axes.linewidth": 0.9,
    "text.color": HEX_WHITE,
    "axes.labelcolor": HEX_TEXT,
    "xtick.color": HEX_TEXT,
    "ytick.color": HEX_TEXT,
    "figure.facecolor": "none",
    "axes.facecolor": "none",
    "savefig.transparent": True,
})


def _hex_to_rgb(h: str) -> tuple[int, int, int]:
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


# ==============================================================================
# 1. AMBIENT GLASSMORPHISM BACKDROPS (1920x1080)
# ==============================================================================
def generate_backdrops(out_dir: Path) -> dict[str, Path]:
    """Generate 3 sleek dark-clinical ambient mesh backdrops with radial aurora glows."""
    W, H = 1920, 1080
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    xn = xx / W
    yn = yy / H

    def make_bg(glows: list[tuple[float, float, float, float, str, float]], grid_alpha: float = 0.08) -> Image.Image:
        base_r, base_g, base_b = _hex_to_rgb(HEX_BG)
        r = np.full((H, W), base_r, dtype=np.float32)
        g = np.full((H, W), base_g, dtype=np.float32)
        b = np.full((H, W), base_b, dtype=np.float32)

        # Subtle vertical depth gradient
        depth = (1.0 - yn) * 5.0
        r += depth * 0.3
        g += depth * 0.5
        b += depth * 1.1

        for cx, cy, rx, ry, col_hex, strength in glows:
            cr, cg, cb = _hex_to_rgb(col_hex)
            dist2 = ((xn - cx) / rx) ** 2 + ((yn - cy) / ry) ** 2
            falloff = np.exp(-dist2 * 1.8) * strength
            r += (cr - base_r) * falloff
            g += (cg - base_g) * falloff
            b += (cb - base_b) * falloff

        # Subtle clinical precision micro-dot grid
        if grid_alpha > 0:
            step = 48
            gx = (xx.astype(np.int32) % step == 0)
            gy = (yy.astype(np.int32) % step == 0)
            dots = (gx & gy).astype(np.float32)
            # Expand dots slightly to 2x2 for crispness
            dots_2 = np.zeros_like(dots)
            dots_2[:-1, :-1] = np.maximum(dots[:-1, :-1], dots[1:, 1:])
            r += (90 - base_r) * dots_2 * grid_alpha
            g += (130 - base_g) * dots_2 * grid_alpha
            b += (185 - base_b) * dots_2 * grid_alpha

        arr = np.stack([np.clip(r, 0, 255), np.clip(g, 0, 255), np.clip(b, 0, 255)], axis=-1).astype(np.uint8)
        return Image.fromarray(arr, mode="RGB")

    variants = {
        "bg_hero": [
            (0.82, 0.25, 0.38, 0.48, HEX_CYAN, 0.20),
            (0.18, 0.85, 0.42, 0.45, HEX_VIOLET, 0.22),
            (0.62, 0.72, 0.30, 0.35, HEX_EMERALD, 0.08),
        ],
        "bg_standard": [
            (0.92, 0.12, 0.36, 0.42, HEX_CYAN, 0.14),
            (0.08, 0.88, 0.38, 0.45, HEX_VIOLET, 0.15),
            (0.50, 0.02, 0.45, 0.25, "#1E3A5F", 0.12),
        ],
        "bg_data": [
            (0.14, 0.16, 0.36, 0.40, HEX_CYAN, 0.13),
            (0.86, 0.82, 0.40, 0.44, HEX_VIOLET, 0.15),
            (0.82, 0.18, 0.26, 0.28, HEX_EMERALD, 0.09),
        ],
        "bg_closing": [
            (0.50, 0.22, 0.55, 0.40, HEX_CYAN, 0.16),
            (0.20, 0.82, 0.42, 0.42, HEX_VIOLET, 0.20),
            (0.82, 0.80, 0.36, 0.38, HEX_EMERALD, 0.14),
        ],
    }

    paths: dict[str, Path] = {}
    for name, glows in variants.items():
        img = make_bg(glows, grid_alpha=0.14 if name == "bg_hero" else 0.09)
        p = out_dir / f"{name}.png"
        img.save(p, "PNG", optimize=True)
        paths[name] = p
    return paths


# ==============================================================================
# 2. BESPOKE HIGH-DPI VISUALIZATIONS & DIAGRAMS
# ==============================================================================
def generate_s1_hero_visual(out_dir: Path) -> Path:
    """Slide 1 Hero Visual: Digital Hormone Twin Circadian Orbit + PPG Biometric Wave."""
    fig = plt.figure(figsize=(5.4, 5.4), dpi=300)
    ax = fig.add_axes([0.02, 0.02, 0.96, 0.96])
    ax.set_xlim(-1.25, 1.25)
    ax.set_ylim(-1.25, 1.25)
    ax.set_aspect("equal")
    ax.axis("off")

    # Outer concentric clinical radar rings
    for radius, alpha, ls in [(1.06, 0.22, "-"), (0.86, 0.18, "--"), (0.64, 0.25, "-"), (0.42, 0.18, ":")]:
        ring = Circle((0, 0), radius, fill=False, edgecolor=HEX_BORDER, linewidth=1.3, linestyle=ls, alpha=0.9)
        ax.add_patch(ring)

    # Radial degree ticks
    for deg in range(0, 360, 15):
        rad = math.radians(deg)
        r0 = 1.06
        r1 = 1.12 if deg % 45 == 0 else 1.09
        ax.plot([r0 * math.cos(rad), r1 * math.cos(rad)],
                [r0 * math.sin(rad), r1 * math.sin(rad)],
                color=HEX_CYAN if deg % 90 == 0 else HEX_BORDER,
                linewidth=1.5 if deg % 90 == 0 else 0.8, alpha=0.75)

    # Hormone & Autonomic Orbital Arcs (LH/FSH, Estrogen/Progesterone, HRV, Basal Temp)
    arcs = [
        (0.96, 20, 155, HEX_CYAN, 6.0, 0.92),
        (0.96, 175, 290, HEX_VIOLET, 5.5, 0.88),
        (0.96, 305, 365, HEX_EMERALD, 5.0, 0.90),
        (0.75, -30, 115, HEX_VIOLET_SOFT, 4.0, 0.72),
        (0.75, 140, 260, HEX_CYAN, 3.8, 0.65),
    ]
    for rad, t1, t2, col, lw, alp in arcs:
        theta = np.linspace(math.radians(t1), math.radians(t2), 200)
        # Soft glow under-stroke
        ax.plot(rad * np.cos(theta), rad * np.sin(theta), color=col, linewidth=lw * 2.4, alpha=alp * 0.18, solid_capstyle="round")
        ax.plot(rad * np.cos(theta), rad * np.sin(theta), color=col, linewidth=lw, alpha=alp, solid_capstyle="round")

    # Central dark-glass core medallion
    core_bg = Circle((0, 0), 0.56, facecolor="#101828", edgecolor=HEX_CYAN, linewidth=1.6, alpha=0.92)
    ax.add_patch(core_bg)
    core_inner = Circle((0, 0), 0.51, facecolor="none", edgecolor=HEX_VIOLET, linewidth=0.9, alpha=0.55)
    ax.add_patch(core_inner)

    # Real-time PPG waveform across center
    t = np.linspace(-0.45, 0.45, 360)
    # Realistic pulsatile PPG wave with dicrotic notch
    phase = (t + 0.45) * 2.2 * 2 * math.pi
    ppg = (
        0.13 * np.exp(-((np.mod(phase, 2 * math.pi) - 1.3) ** 2) / 0.12)
        + 0.055 * np.exp(-((np.mod(phase, 2 * math.pi) - 2.35) ** 2) / 0.25)
        - 0.045
    )
    ax.plot(t, ppg + 0.02, color=HEX_CYAN, linewidth=5.5, alpha=0.20)
    ax.plot(t, ppg + 0.02, color=HEX_CYAN, linewidth=2.1, alpha=0.98)

    # Center typography inside core
    ax.text(0, 0.25, "DIGITAL TWIN CORE", ha="center", va="center", fontsize=7.5,
            fontweight="bold", color=HEX_CYAN, family="monospace")
    ax.text(0, -0.22, "N = 1  ADAPTIVE", ha="center", va="center", fontsize=8.5,
            fontweight="bold", color=HEX_WHITE, family="monospace")
    ax.text(0, -0.34, "5 BRANCHES • CONFORMAL", ha="center", va="center", fontsize=6.5,
            color=HEX_EMERALD, family="monospace")

    # 5 Disease / Telemetry Orbit Nodes
    nodes = [
        (0.96, 85, "HRV / PPG", HEX_CYAN),
        (0.96, 18, "CIRCADIAN", HEX_EMERALD),
        (0.96, 160, "ENDOCRINE", HEX_VIOLET_SOFT),
        (0.96, 232, "AUTONOMIC", HEX_VIOLET_SOFT),
        (0.96, 322, "METABOLIC", HEX_EMERALD),
    ]
    for rad, deg, label, col in nodes:
        r_ang = math.radians(deg)
        nx, ny = rad * math.cos(r_ang), rad * math.sin(r_ang)
        ax.scatter([nx], [ny], s=180, color=col, alpha=0.22, zorder=5)
        ax.scatter([nx], [ny], s=48, color=col, edgecolors=HEX_WHITE, linewidths=1.0, zorder=6)
        lx, ly = (rad + 0.19) * math.cos(r_ang), (rad + 0.16) * math.sin(r_ang)
        ax.text(lx, ly, label, ha="center", va="center", fontsize=7.2,
                fontweight="bold", color=col, family="monospace",
                bbox=dict(boxstyle="round,pad=0.24", facecolor="#131C2E", edgecolor=col, linewidth=0.8, alpha=0.92))

    p = out_dir / "s1_hero_twin.png"
    fig.savefig(p, dpi=300, transparent=True)
    plt.close(fig)
    return p


def generate_s5_hardware_diagram(out_dir: Path) -> Path:
    """Slide 5 Hardware Schematic: ESP32-S3 Wearable GPIO Sensors -> Dual-Mode Connectivity."""
    fig = plt.figure(figsize=(6.2, 4.1), dpi=300)
    ax = fig.add_axes([0.01, 0.01, 0.98, 0.98])
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 6.6)
    ax.axis("off")

    def draw_box(x, y, w, h, title, sub, edge_col, bg_col="#161F30", title_col=HEX_WHITE, mono_tag=None):
        box = FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.06,rounding_size=0.18",
                             facecolor=bg_col, edgecolor=edge_col, linewidth=1.4)
        ax.add_patch(box)
        if mono_tag:
            tag = FancyBboxPatch((x + w - 1.28, y + h - 0.38), 1.18, 0.28,
                                 boxstyle="round,pad=0.02,rounding_size=0.08",
                                 facecolor="#0D1422", edgecolor=edge_col, linewidth=0.8)
            ax.add_patch(tag)
            ax.text(x + w - 0.69, y + h - 0.24, mono_tag, ha="center", va="center",
                    fontsize=6.6, fontweight="bold", color=edge_col, family="monospace")
        ax.text(x + 0.18, y + h * 0.64, title, ha="left", va="center",
                fontsize=9.0, fontweight="bold", color=title_col)
        ax.text(x + 0.18, y + h * 0.28, sub, ha="left", va="center",
                fontsize=7.3, color=HEX_TEXT)

    # Left: 4 On-Board Sensors with clean staggered PCB trace connections
    sensors = [
        (0.15, 5.15, "Analog PPG", "Pulse & HRV Optical Wave", HEX_CYAN, "GPIO4", 4.35),
        (0.15, 3.65, "GSR / EDA", "Sympathetic Arousal", HEX_VIOLET_SOFT, "GPIO5", 3.65),
        (0.15, 2.15, "DS18B20 Temp", "Basal Skin Thermometry", HEX_EMERALD, "GPIO6", 2.95),
        (0.15, 0.65, "MPU6050 IMU", "6-DoF Posture & Motion", HEX_CYAN, "I2C", 2.25),
    ]
    for sx, sy, stitle, ssub, scol, spin, target_y in sensors:
        draw_box(sx, sy, 3.15, 1.12, stitle, ssub, scol, mono_tag=spin)
        arr = FancyArrowPatch((sx + 3.22, sy + 0.56), (4.02, target_y),
                              connectionstyle="arc3,rad=0.0",
                              arrowstyle="-|>,head_length=5,head_width=3",
                              color=scol, linewidth=1.45, alpha=0.88)
        ax.add_patch(arr)

    # Center: ESP32-S3 MCU Hero Node
    mcu_glow = FancyBboxPatch((4.06, 1.65), 2.38, 3.30, boxstyle="round,pad=0.08,rounding_size=0.22",
                              facecolor="#0E1729", edgecolor=HEX_CYAN, linewidth=2.2)
    ax.add_patch(mcu_glow)
    ax.text(5.25, 4.48, "PRIMARY MCU", ha="center", va="center", fontsize=7.0,
            fontweight="bold", color=HEX_CYAN, family="monospace")
    ax.text(5.25, 3.88, "ESP32-S3", ha="center", va="center", fontsize=14.0,
            fontweight="bold", color=HEX_WHITE)
    ax.text(5.25, 3.32, "Wearable Core", ha="center", va="center", fontsize=9.0,
            color=HEX_TEXT)
    # Packet badge inside MCU
    pkt = FancyBboxPatch((4.30, 2.28), 1.90, 0.66, boxstyle="round,pad=0.04,rounding_size=0.12",
                         facecolor="#162238", edgecolor=HEX_EMERALD, linewidth=1.1)
    ax.add_patch(pkt)
    ax.text(5.25, 2.71, "$CP3 PACKET", ha="center", va="center", fontsize=7.5,
            fontweight="bold", color=HEX_EMERALD, family="monospace")
    ax.text(5.25, 2.45, "XOR CRC-Verified", ha="center", va="center", fontsize=6.6,
            color=HEX_TEXT, family="monospace")
    ax.text(5.25, 1.92, "JLCPCB / LCSC PCB", ha="center", va="center", fontsize=7.0,
            fontweight="bold", color=HEX_VIOLET_SOFT, family="monospace")

    # Right: Dual-Mode Transport Outputs with clean staggered PCB outputs
    transports = [
        (7.15, 4.55, "USB Serial", "Wired Low-Latency Stream", HEX_CYAN, "115.2k", 4.15),
        (7.15, 2.75, "Wi-Fi TCP", "Local LAN Telemetry", HEX_VIOLET_SOFT, "$CP3", 3.30),
        (7.15, 0.95, "BLE GATT", "Low-Power Android & PC", HEX_EMERALD, "GATT", 2.45),
    ]
    for tx, ty, ttitle, tsub, tcol, ttag, src_y in transports:
        draw_box(tx, ty, 2.72, 1.22, ttitle, tsub, tcol, mono_tag=ttag)
        arr = FancyArrowPatch((6.52, src_y), (tx - 0.08, ty + 0.61),
                              arrowstyle="-|>,head_length=5,head_width=3",
                              color=tcol, linewidth=1.55, alpha=0.92)
        ax.add_patch(arr)

    p = out_dir / "s5_hardware_arch.png"
    fig.savefig(p, dpi=300, transparent=True)
    plt.close(fig)
    return p


def generate_s6_dsp_gating(out_dir: Path) -> Path:
    """Slide 6 Visual: Real-time PPG DSP Quality Gating — Clean Pass vs Motion Reject."""
    fig, ax = plt.subplots(figsize=(5.3, 2.6), dpi=300)
    fig.patch.set_facecolor("#121A2B")
    ax.set_facecolor("#0E1525")

    rng = np.random.default_rng(42)
    t = np.linspace(0, 12, 720)
    freq = 1.2
    ph = (t * freq) % 1.0
    clean = (
        0.95 * np.exp(-((ph - 0.24) ** 2) / 0.0055)
        + 0.38 * np.exp(-((ph - 0.46) ** 2) / 0.012)
        - 0.22
        + rng.normal(0, 0.016, size=t.shape)
    )

    sig = clean.copy()
    mask_bad = (t >= 4.5) & (t <= 7.6)
    sig[mask_bad] += (
        0.48 * np.sin(2 * math.pi * 3.7 * t[mask_bad])
        + 0.36 * np.cos(2 * math.pi * 6.1 * t[mask_bad])
        + rng.normal(0, 0.14, size=mask_bad.sum())
    )
    sig[mask_bad] = np.clip(sig[mask_bad], -0.92, 1.15)

    ax.axvspan(0, 4.5, color=HEX_EMERALD, alpha=0.07)
    ax.axvspan(4.5, 7.6, color=HEX_CORAL, alpha=0.14)
    ax.axvspan(7.6, 12.0, color=HEX_EMERALD, alpha=0.07)

    m1 = t <= 4.5
    m2 = (t >= 4.48) & (t <= 7.62)
    m3 = t >= 7.6
    ax.plot(t[m1], sig[m1], color=HEX_CYAN, linewidth=1.8)
    ax.plot(t[m2], sig[m2], color=HEX_CORAL, linewidth=1.45, alpha=0.92)
    ax.plot(t[m3], sig[m3], color=HEX_CYAN, linewidth=1.8)

    ax.axvline(4.5, color=HEX_CORAL, linestyle="--", linewidth=1.0, alpha=0.85)
    ax.axvline(7.6, color=HEX_EMERALD, linestyle="--", linewidth=1.0, alpha=0.85)

    ax.text(2.25, 1.56, "PASS • SNR OK", ha="center", va="center", fontsize=7.5,
            fontweight="bold", color=HEX_EMERALD, family="monospace",
            bbox=dict(boxstyle="round,pad=0.26", facecolor="#0B1F1A", edgecolor=HEX_EMERALD, linewidth=0.9))
    ax.text(6.05, 1.56, "GATED • MOTION REJECT", ha="center", va="center", fontsize=7.4,
            fontweight="bold", color=HEX_CORAL, family="monospace",
            bbox=dict(boxstyle="round,pad=0.26", facecolor="#261016", edgecolor=HEX_CORAL, linewidth=0.9))
    ax.text(9.80, 1.56, "PASS • RESUMED", ha="center", va="center", fontsize=7.5,
            fontweight="bold", color=HEX_EMERALD, family="monospace",
            bbox=dict(boxstyle="round,pad=0.26", facecolor="#0B1F1A", edgecolor=HEX_EMERALD, linewidth=0.9))

    ax.set_xlim(0, 12)
    ax.set_ylim(-1.05, 1.92)
    ax.set_xlabel("Time (seconds) — Live ESP32-S3 PPG Stream", fontsize=8.0, color=HEX_TEXT, labelpad=4)
    ax.set_ylabel("Normalized PPG", fontsize=8.0, color=HEX_TEXT)
    ax.tick_params(labelsize=7.4, colors=HEX_TEXT)
    ax.grid(True, color=HEX_BORDER, alpha=0.40, linewidth=0.6)
    for spine in ["top", "right"]:
        ax.spines[spine].set_visible(False)

    plt.tight_layout(pad=0.45)
    p = out_dir / "s6_dsp_gating.png"
    fig.savefig(p, dpi=300, facecolor="#121A2B", transparent=False)
    plt.close(fig)
    return p


def generate_s7_bayesian_chart(out_dir: Path) -> Path:
    """Slide 7 Visual: Wide Population Prior -> Tight N=1 Personal Bayesian Baseline."""
    fig, ax = plt.subplots(figsize=(11.6, 2.4), dpi=300)
    fig.patch.set_facecolor("#121A2B")
    ax.set_facecolor("#0E1525")

    x = np.linspace(48, 104, 500)
    pop = (1.0 / (11.0 * np.sqrt(2 * np.pi))) * np.exp(-0.5 * ((x - 74.0) / 11.0) ** 2)
    pers = (1.0 / (3.4 * np.sqrt(2 * np.pi))) * np.exp(-0.5 * ((x - 64.0) / 3.4) ** 2)

    ax.fill_between(x, pop, color=HEX_VIOLET, alpha=0.16)
    ax.plot(x, pop, color=HEX_VIOLET_SOFT, linewidth=1.9, linestyle="--",
            label="Population Prior (Broad Reference: 60–100 bpm)")

    ax.fill_between(x, pers, color=HEX_CYAN, alpha=0.22)
    ax.plot(x, pers, color=HEX_CYAN, linewidth=2.4,
            label="Personal N=1 Baseline (Welford + Bayesian: μ = 64 ± 3.4 bpm)")

    alert_x = 73.0
    ax.axvspan(70.8, 78.2, color=HEX_AMBER, alpha=0.12)
    ax.axvline(64.0, color=HEX_CYAN, linestyle=":", linewidth=1.2, alpha=0.85)
    ax.axvline(alert_x, color=HEX_AMBER, linestyle="-", linewidth=1.9)
    ax.scatter([alert_x], [0.004], color=HEX_AMBER, s=68, zorder=6, edgecolors=HEX_WHITE, linewidth=0.9)

    ax.annotate(
        "73 bpm: Normal in Population,\nbut Z = +2.65σ Personal Shift!",
        xy=(alert_x, 0.056), xytext=(78.6, 0.042),
        fontsize=8.2, fontweight="bold", color=HEX_AMBER,
        bbox=dict(boxstyle="round,pad=0.32", facecolor="#1E1A10", edgecolor=HEX_AMBER, linewidth=1.0),
        arrowprops=dict(arrowstyle="->,head_width=0.25,head_length=0.35", color=HEX_AMBER, lw=1.4),
    )

    ax.text(64.0, 0.123, "μ_personal = 64 bpm", ha="center", va="bottom", fontsize=7.8,
            fontweight="bold", color=HEX_CYAN, family="monospace",
            bbox=dict(boxstyle="round,pad=0.18", facecolor="#0D1829", edgecolor=HEX_CYAN, linewidth=0.7))

    ax.set_xlim(48, 104)
    ax.set_ylim(0, 0.152)
    ax.set_xlabel("Resting Heart Rate (bpm) — Self-Relative Deviation Detection", fontsize=8.4, color=HEX_TEXT, labelpad=4)
    ax.set_ylabel("Density", fontsize=8.2, color=HEX_TEXT)
    ax.set_yticks([])
    ax.tick_params(axis="x", labelsize=8.0, colors=HEX_TEXT)
    ax.grid(True, axis="x", color=HEX_BORDER, alpha=0.40, linewidth=0.6)
    for spine in ["top", "right", "left"]:
        ax.spines[spine].set_visible(False)

    leg = ax.legend(loc="upper right", frameon=True, facecolor="#141E33", edgecolor=HEX_BORDER,
                    fontsize=7.9, labelcolor=HEX_WHITE)
    leg.get_frame().set_alpha(0.95)

    plt.tight_layout(pad=0.40)
    p = out_dir / "s7_bayesian_twin.png"
    fig.savefig(p, dpi=300, facecolor="#121A2B", transparent=False)
    plt.close(fig)
    return p


def generate_s12_benchmark_chart(out_dir: Path) -> Path:
    """Slide 12 Chart: Verified Tier A, B, C Benchmark Bars with Exact 95% Bootstrap CIs."""
    fig, ax = plt.subplots(figsize=(6.0, 3.85), dpi=300)
    fig.patch.set_facecolor("#121A2B")
    ax.set_facecolor("#0E1525")

    tiers = ["Tier A\nWearable + Sx\n(15 feat)", "Tier B\n+ Lab Panel\n(22 feat)", "Tier C\n+ Ultrasound\n(25 feat)"]
    x = np.arange(len(tiers))
    w = 0.24

    roc = np.array([0.8842, 0.8844, 0.9569])
    roc_lo = roc - np.array([0.8706, 0.8703, 0.9490])
    roc_hi = np.array([0.8982, 0.8977, 0.9648]) - roc

    pr = np.array([0.7890, 0.7801, 0.9248])
    pr_lo = pr - np.array([0.7599, 0.7501, 0.9098])
    pr_hi = np.array([0.8178, 0.8109, 0.9394]) - pr

    sens = np.array([0.6994, 0.6734, 0.8859])
    sens_lo = sens - np.array([0.6486, 0.6289, 0.8627])
    sens_hi = np.array([0.7416, 0.7203, 0.9083]) - sens

    b1 = ax.bar(x - w, roc, width=w, color=HEX_CYAN, alpha=0.92, edgecolor="#7DF9FF", linewidth=0.7,
                label="ROC-AUC (95% CI)", yerr=[roc_lo, roc_hi], capsize=3.5,
                error_kw=dict(ecolor=HEX_WHITE, lw=1.1, capthick=1.1))
    b2 = ax.bar(x, pr, width=w, color=HEX_VIOLET, alpha=0.92, edgecolor="#B794F4", linewidth=0.7,
                label="PR-AUC (95% CI)", yerr=[pr_lo, pr_hi], capsize=3.5,
                error_kw=dict(ecolor=HEX_WHITE, lw=1.1, capthick=1.1))
    b3 = ax.bar(x + w, sens, width=w, color=HEX_EMERALD, alpha=0.90, edgecolor="#69F0AE", linewidth=0.7,
                label="Sens @ 90% Spec", yerr=[sens_lo, sens_hi], capsize=3.5,
                error_kw=dict(ecolor=HEX_WHITE, lw=1.1, capthick=1.1))

    # Gate lines included cleanly in legend (zero bar-label collision)
    ax.axhline(0.75, color=HEX_CYAN, linestyle="--", linewidth=1.1, alpha=0.70, zorder=1, label="AUC Gate ≥ 0.75")
    ax.axhline(0.60, color=HEX_EMERALD, linestyle=":", linewidth=1.25, alpha=0.75, zorder=1, label="Sens Gate ≥ 0.60")

    for bars, hi_err, col in [(b1, roc_hi, HEX_CYAN), (b2, pr_hi, HEX_VIOLET_SOFT), (b3, sens_hi, HEX_EMERALD)]:
        for bar, err in zip(bars, hi_err):
            val = bar.get_height()
            ax.text(bar.get_x() + bar.get_width() / 2, val + err + 0.018,
                    f"{val:.3f}", ha="center", va="bottom", fontsize=7.2,
                    fontweight="bold", color=col, family="monospace",
                    bbox=dict(boxstyle="round,pad=0.10", facecolor="#0E1525", edgecolor="none", alpha=0.88))

    ax.set_xticks(x)
    ax.set_xticklabels(tiers, fontsize=8.0, fontweight="bold", color=HEX_WHITE)
    ax.set_xlim(-0.48, 2.48)
    ax.set_ylim(0.45, 1.15)
    ax.set_ylabel("Score (5×5 Stratified CV, N=541)", fontsize=8.2, color=HEX_TEXT)
    ax.tick_params(axis="y", labelsize=7.8, colors=HEX_TEXT)
    ax.grid(True, axis="y", color=HEX_BORDER, alpha=0.40, linewidth=0.6)
    ax.set_axisbelow(True)
    for spine in ["top", "right"]:
        ax.spines[spine].set_visible(False)

    leg = ax.legend(loc="upper left", ncol=2, frameon=True, facecolor="#141E33",
                    edgecolor=HEX_BORDER, fontsize=7.0, labelcolor=HEX_WHITE, columnspacing=1.0)
    leg.get_frame().set_alpha(0.95)

    plt.tight_layout(pad=0.45)
    p = out_dir / "s12_benchmark_chart.png"
    fig.savefig(p, dpi=300, facecolor="#121A2B", transparent=False)
    plt.close(fig)
    return p


def generate_s13_calibration_plot(out_dir: Path) -> Path:
    """Slide 13 Visual: Tight Probability Calibration Curve & Conformal Abstain Zone."""
    fig, ax = plt.subplots(figsize=(5.6, 4.35), dpi=300)
    fig.patch.set_facecolor("#121A2B")
    ax.set_facecolor("#0E1525")

    diag = np.linspace(0, 1, 100)
    ax.plot(diag, diag, color=HEX_MUTED, linestyle="--", linewidth=1.3, label="Ideal Calibration (ECE = 0.000)")

    ax.axvspan(0.38, 0.62, color=HEX_AMBER, alpha=0.11)
    ax.text(0.50, 0.11, "CONFORMAL ABSTAIN\n/ LOW-CONFIDENCE ZONE", ha="center", va="center",
            fontsize=7.1, fontweight="bold", color=HEX_AMBER, family="monospace",
            bbox=dict(boxstyle="round,pad=0.25", facecolor="#1E1A10", edgecolor=HEX_AMBER, linewidth=0.8))

    bins_p = np.array([0.07, 0.18, 0.30, 0.44, 0.56, 0.70, 0.83, 0.93])
    tier_a_obs = np.array([0.06, 0.16, 0.33, 0.42, 0.60, 0.68, 0.86, 0.90])
    tier_c_obs = np.array([0.05, 0.15, 0.28, 0.48, 0.54, 0.74, 0.86, 0.95])

    ax.fill_between(bins_p, np.clip(tier_c_obs - 0.06, 0, 1), np.clip(tier_c_obs + 0.06, 0, 1),
                    color=HEX_EMERALD, alpha=0.16, label="MAPIE Conformal Envelope (90% Cov.)")

    ax.plot(bins_p, tier_a_obs, marker="o", markersize=5.5, color=HEX_CYAN, linewidth=2.2,
            label="Tier A Soft-Voting (ECE = 0.0318 • PASS)")
    ax.plot(bins_p, tier_c_obs, marker="s", markersize=5.5, color=HEX_EMERALD, linewidth=2.2,
            label="Tier C Multimodal (ECE = 0.0411 • PASS)")

    ax.text(0.96, 0.24, "CLINICAL GATE:\nECE ≤ 0.100\nBOTH TIERS PASS", ha="right", va="center",
            fontsize=7.2, fontweight="bold", color=HEX_EMERALD, family="monospace",
            bbox=dict(boxstyle="round,pad=0.30", facecolor="#0B1F1A", edgecolor=HEX_EMERALD, linewidth=0.9))

    ax.set_xlim(0.0, 1.0)
    ax.set_ylim(0.0, 1.02)
    ax.set_xlabel("Mean Predicted Screening Probability", fontsize=8.4, color=HEX_TEXT, labelpad=4)
    ax.set_ylabel("Observed Cohort Frequency", fontsize=8.4, color=HEX_TEXT)
    ax.set_title("Sigmoid-Calibrated Reliability & Conformal Envelope", fontsize=9.2,
                 fontweight="bold", color=HEX_WHITE, pad=8)
    ax.tick_params(labelsize=7.8, colors=HEX_TEXT)
    ax.grid(True, color=HEX_BORDER, alpha=0.40, linewidth=0.6)
    for spine in ["top", "right"]:
        ax.spines[spine].set_visible(False)

    leg = ax.legend(loc="upper left", frameon=True, facecolor="#141E33", edgecolor=HEX_BORDER,
                    fontsize=7.2, labelcolor=HEX_WHITE)
    leg.get_frame().set_alpha(0.95)

    plt.tight_layout(pad=0.45)
    p = out_dir / "s13_calibration_plot.png"
    fig.savefig(p, dpi=300, facecolor="#121A2B", transparent=False)
    plt.close(fig)
    return p


# ==============================================================================
# 3. CRISP GEOMETRIC VECTOR ICONS (ANTIAILISED 256x256 TRANSPARENT PNGS)
# ==============================================================================
def generate_icons(out_dir: Path) -> dict[str, Path]:
    """Generate razor-sharp glowing dark-glassmorphism geometric icons (no emoji variance)."""
    icons: dict[str, Path] = {}

    def render_icon(name: str, color_hex: str, draw_fn) -> Path:
        S = 256
        img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
        rgb = _hex_to_rgb(color_hex)

        # Glowing outer circle backdrop
        bg_layer = Image.new("RGBA", (S, S), (0, 0, 0, 0))
        d_bg = ImageDraw.Draw(bg_layer)
        d_bg.ellipse([18, 18, S - 18, S - 18], fill=(*rgb, 26), outline=(*rgb, 155), width=6)
        img = Image.alpha_composite(img, bg_layer)

        # Foreground stroke + subtle bloom
        fg = Image.new("RGBA", (S, S), (0, 0, 0, 0))
        d = ImageDraw.Draw(fg)
        draw_fn(d, S, (*rgb, 255))
        glow = fg.filter(ImageFilter.GaussianBlur(radius=5))
        img = Image.alpha_composite(img, glow)
        img = Image.alpha_composite(img, fg)

        out = img.resize((128, 128), Image.Resampling.LANCZOS)
        p = out_dir / f"icon_{name}.png"
        out.save(p, "PNG")
        icons[name] = p
        return p

    # Clock (Diagnostic Delays)
    def draw_clock(d, S, c):
        d.ellipse([64, 64, S - 64, S - 64], outline=c, width=10)
        d.line([(128, 128), (128, 84)], fill=c, width=10)
        d.line([(128, 128), (164, 146)], fill=c, width=10)
        d.ellipse([120, 120, 136, 136], fill=c)

    # Blood drop / lab tube (Single-Point Lab Blindness)
    def draw_droplet(d, S, c):
        pts = [(128, 60), (176, 138), (170, 168), (148, 188), (108, 188), (86, 168), (80, 138)]
        d.polygon(pts, outline=c)
        for i in range(len(pts)):
            d.line([pts[i], pts[(i + 1) % len(pts)]], fill=c, width=10)
        d.line([(106, 150), (128, 170), (154, 136)], fill=c, width=9)

    # Disconnected Silos (Fragmented Care)
    def draw_silos(d, S, c):
        for bx, by in [(66, 68), (138, 68), (66, 140), (138, 140)]:
            d.rounded_rectangle([bx, by, bx + 52, by + 52], radius=10, outline=c, width=9)

    # Black-Box Cube (Opaque AI)
    def draw_blackbox(d, S, c):
        d.polygon([(128, 58), (188, 92), (188, 164), (128, 198), (68, 164), (68, 92)], outline=c)
        pts = [(128, 58), (188, 92), (188, 164), (128, 198), (68, 164), (68, 92)]
        for i in range(len(pts)):
            d.line([pts[i], pts[(i + 1) % len(pts)]], fill=c, width=9)
        d.line([(128, 128), (128, 198)], fill=c, width=8)
        d.line([(128, 128), (68, 92)], fill=c, width=8)
        d.line([(128, 128), (188, 92)], fill=c, width=8)

    # Pulse Wave (ESP32-S3 Telemetry)
    def draw_pulse(d, S, c):
        pts = [(54, 132), (84, 132), (102, 86), (126, 178), (148, 102), (166, 132), (202, 132)]
        d.line(pts, fill=c, width=11, joint="curve")

    # Twin Orbit (Self-Learning Baselines)
    def draw_orbit(d, S, c):
        d.ellipse([60, 88, 196, 168], outline=c, width=9)
        d.ellipse([90, 58, 166, 198], outline=c, width=9)
        d.ellipse([114, 114, 142, 142], fill=c)

    # 5 Branches / Layers
    def draw_layers(d, S, c):
        for dy in [-34, 0, 34]:
            pts = [(128, 96 + dy), (192, 124 + dy), (128, 152 + dy), (64, 124 + dy), (128, 96 + dy)]
            d.line(pts, fill=c, width=9)

    # Spark / XAI Prism
    def draw_xai(d, S, c):
        d.line([(128, 56), (128, 200)], fill=c, width=9)
        d.line([(56, 128), (200, 128)], fill=c, width=9)
        d.line([(80, 80), (176, 176)], fill=c, width=8)
        d.line([(176, 80), (80, 176)], fill=c, width=8)
        d.ellipse([104, 104, 152, 152], fill=(16, 26, 46, 255), outline=c, width=9)

    # Shield (Privacy / Isolation)
    def draw_shield(d, S, c):
        pts = [(128, 56), (186, 80), (180, 144), (128, 200), (76, 144), (70, 80), (128, 56)]
        d.line(pts, fill=c, width=10)
        d.line([(100, 128), (120, 148), (158, 104)], fill=c, width=10)

    # Lock (Defense-in-Depth)
    def draw_lock(d, S, c):
        d.arc([88, 60, 168, 134], start=180, end=360, fill=c, width=10)
        d.line([(88, 96), (88, 118)], fill=c, width=10)
        d.line([(168, 96), (168, 118)], fill=c, width=10)
        d.rounded_rectangle([72, 114, 184, 194], radius=14, outline=c, width=10)
        d.ellipse([118, 142, 138, 162], fill=c)

    # FHIR Interop Nodes
    def draw_fhir(d, S, c):
        d.line([(84, 92), (172, 92)], fill=c, width=9)
        d.line([(84, 164), (172, 164)], fill=c, width=9)
        d.line([(84, 92), (172, 164)], fill=c, width=8)
        for cx, cy in [(84, 92), (172, 92), (84, 164), (172, 164)]:
            d.ellipse([cx - 18, cy - 18, cx + 18, cy + 18], fill=(16, 26, 46, 255), outline=c, width=9)

    # Document / PDF Dossier
    def draw_doc(d, S, c):
        d.rounded_rectangle([76, 58, 180, 198], radius=12, outline=c, width=10)
        d.line([(98, 98), (158, 98)], fill=c, width=9)
        d.line([(98, 128), (158, 128)], fill=c, width=9)
        d.line([(98, 158), (138, 158)], fill=c, width=9)

    # Alert Triangle (Clinical Boundary)
    def draw_alert(d, S, c):
        pts = [(128, 60), (194, 184), (62, 184), (128, 60)]
        d.line(pts, fill=c, width=10)
        d.line([(128, 102), (128, 144)], fill=c, width=10)
        d.ellipse([121, 158, 135, 172], fill=c)

    # Globe / Cohort
    def draw_cohort(d, S, c):
        d.ellipse([64, 64, 192, 192], outline=c, width=10)
        d.ellipse([96, 64, 160, 192], outline=c, width=8)
        d.line([(64, 128), (192, 128)], fill=c, width=8)

    # Checkmark Badge (Verified / PASS)
    def draw_check(d, S, c):
        d.line([(80, 130), (114, 164), (180, 92)], fill=c, width=13)

    # Human-in-the-Loop
    def draw_human(d, S, c):
        d.ellipse([104, 62, 152, 110], outline=c, width=10)
        d.arc([72, 118, 184, 210], start=180, end=360, fill=c, width=10)

    specs = [
        ("clock", HEX_CYAN, draw_clock),
        ("droplet", HEX_VIOLET_SOFT, draw_droplet),
        ("silos", HEX_CYAN, draw_silos),
        ("blackbox", HEX_VIOLET_SOFT, draw_blackbox),
        ("pulse", HEX_CYAN, draw_pulse),
        ("orbit", HEX_VIOLET_SOFT, draw_orbit),
        ("layers", HEX_EMERALD, draw_layers),
        ("xai", HEX_CYAN, draw_xai),
        ("shield", HEX_CYAN, draw_shield),
        ("lock", HEX_VIOLET_SOFT, draw_lock),
        ("fhir", HEX_EMERALD, draw_fhir),
        ("doc", HEX_CYAN, draw_doc),
        ("alert", HEX_AMBER, draw_alert),
        ("cohort", HEX_CYAN, draw_cohort),
        ("check", HEX_EMERALD, draw_check),
        ("human", HEX_EMERALD, draw_human),
    ]
    for name, col, fn in specs:
        render_icon(name, col, fn)
    return icons


def generate_all_assets(out_dir: str | Path) -> dict[str, Path]:
    out_path = Path(out_dir)
    out_path.mkdir(parents=True, exist_ok=True)
    assets: dict[str, Path] = {}
    assets.update(generate_backdrops(out_path))
    assets["s1_hero_twin"] = generate_s1_hero_visual(out_path)
    assets["s5_hardware_arch"] = generate_s5_hardware_diagram(out_path)
    assets["s6_dsp_gating"] = generate_s6_dsp_gating(out_path)
    assets["s7_bayesian_twin"] = generate_s7_bayesian_chart(out_path)
    assets["s12_benchmark_chart"] = generate_s12_benchmark_chart(out_path)
    assets["s13_calibration_plot"] = generate_s13_calibration_plot(out_path)
    for k, v in generate_icons(out_path).items():
        assets[f"icon_{k}"] = v
    return assets


if __name__ == "__main__":
    out = Path("/tmp/v10_deck_assets")
    res = generate_all_assets(out)
    print(f"Generated {len(res)} high-DPI assets in {out}")
