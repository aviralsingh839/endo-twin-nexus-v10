#!/usr/bin/env python3
"""
ENDO-TWIN NEXUS (V10.0) — Publication-Grade 18-Slide Presentation Generator
==========================================================================
Generates:
  1. ENDO_TWIN_NEXUS_V10_Presentation.pptx  (16:9 widescreen, Dark Clinical Glassmorphism,
     high-DPI charts/schematics, geometric icons, and native speaker notes on all 18 slides)
  2. ENDO_TWIN_NEXUS_V10_Presentation.html  (Matching self-contained interactive glassmorphism
     keynote deck with View Transitions, keyboard navigation, overview grid, and speaker notes)
  3. Copies in exports/ directory if present.

Strict Hardware Constraint:
  Mentions ONLY the ESP32-S3 Wearable and Custom JLCPCB/LCSC PCB.
"""

from __future__ import annotations

import base64
import html as html_lib
import json
import os
import shutil
import sys
from pathlib import Path
from typing import Any

import pptx
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml import parse_xml
from pptx.oxml.ns import nsdecls
from pptx.util import Inches, Pt

# Ensure scripts/ is importable when invoked from repo root
SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from v10_deck_assets import generate_all_assets

# ==============================================================================
# DESIGN TOKENS — DARK CLINICAL GLASSMORPHISM
# ==============================================================================
HEX_BG = "0B0F19"
HEX_GLASS = "161F30"
HEX_GLASS_DEEP = "101828"
HEX_GLASS_ELEV = "1B263B"
HEX_BORDER = "273756"
HEX_CYAN = "00E5FF"
HEX_VIOLET = "7C4DFF"
HEX_VIOLET_SOFT = "A78BFA"
HEX_EMERALD = "00E676"
HEX_AMBER = "FFB300"
HEX_CORAL = "FF5252"
HEX_WHITE = "F8FAFC"
HEX_BODY = "CBD5E1"
HEX_MUTED = "8B9BB4"

C_BG = RGBColor(0x0B, 0x0F, 0x19)
C_GLASS = RGBColor(0x16, 0x1F, 0x30)
C_GLASS_DEEP = RGBColor(0x10, 0x18, 0x28)
C_GLASS_ELEV = RGBColor(0x1B, 0x26, 0x3B)
C_BORDER = RGBColor(0x27, 0x37, 0x56)
C_CYAN = RGBColor(0x00, 0xE5, 0xFF)
C_VIOLET = RGBColor(0x7C, 0x4D, 0xFF)
C_VIOLET_SOFT = RGBColor(0xA7, 0x8B, 0xFA)
C_EMERALD = RGBColor(0x00, 0xE6, 0x76)
C_AMBER = RGBColor(0xFF, 0xB3, 0x00)
C_CORAL = RGBColor(0xFF, 0x52, 0x52)
C_WHITE = RGBColor(0xF8, 0xFA, 0xFC)
C_BODY = RGBColor(0xCB, 0xD5, 0xE1)
C_MUTED = RGBColor(0x8B, 0x9B, 0xB4)
C_DARK = RGBColor(0x09, 0x0D, 0x16)

FONT_HEADING = "Space Grotesk"
FONT_BODY = "Inter"
FONT_MONO = "JetBrains Mono"

SLIDE_W = Inches(13.333)
SLIDE_H = Inches(7.5)
TOTAL_SLIDES = 20


# ==============================================================================
# OPENXML VISUAL HELPERS (GLASSMORPHISM ALPHA, GRADIENTS, BORDERS)
# ==============================================================================
def set_fill_alpha(shape, hex_color: str, alpha_pct: int = 86) -> None:
    """Apply translucent solid fill using OpenXML alpha (0-100) for glassmorphism."""
    alpha_val = max(0, min(100, alpha_pct)) * 1000
    spPr = shape.element.spPr
    for child in list(spPr):
        if child.tag.endswith(("solidFill", "gradFill", "noFill", "pattFill", "blipFill")):
            spPr.remove(child)
    fill_xml = (
        f'<a:solidFill {nsdecls("a")}>'
        f'  <a:srgbClr val="{hex_color.lstrip("#")}">'
        f'    <a:alpha val="{alpha_val}"/>'
        f'  </a:srgbClr>'
        f'</a:solidFill>'
    )
    spPr.insert(1, parse_xml(fill_xml))


def set_gradient_fill(shape, c1_hex: str, c2_hex: str, angle_deg: int = 0, alpha_pct: int = 100) -> None:
    """Apply smooth 2-stop linear gradient fill via OpenXML."""
    ang = int(angle_deg * 60000)
    alpha_tag = f'<a:alpha val="{alpha_pct * 1000}"/>' if alpha_pct < 100 else ""
    spPr = shape.element.spPr
    for child in list(spPr):
        if child.tag.endswith(("solidFill", "gradFill", "noFill")):
            spPr.remove(child)
    grad_xml = (
        f'<a:gradFill {nsdecls("a")} flip="none" rotWithShape="1">'
        f'  <a:gsLst>'
        f'    <a:gs pos="0"><a:srgbClr val="{c1_hex.lstrip("#")}">{alpha_tag}</a:srgbClr></a:gs>'
        f'    <a:gs pos="100000"><a:srgbClr val="{c2_hex.lstrip("#")}">{alpha_tag}</a:srgbClr></a:gs>'
        f'  </a:gsLst>'
        f'  <a:lin ang="{ang}" scaled="1"/>'
        f'</a:gradFill>'
    )
    spPr.insert(1, parse_xml(grad_xml))


def set_border_alpha(shape, hex_color: str, width_pt: float = 1.0, alpha_pct: int = 70) -> None:
    """Apply crisp translucent glass edge border."""
    shape.line.width = Pt(width_pt)
    ln = shape.line._get_or_add_ln()
    for child in list(ln):
        if child.tag.endswith(("solidFill", "gradFill", "noFill")):
            ln.remove(child)
    fill_xml = (
        f'<a:solidFill {nsdecls("a")}>'
        f'  <a:srgbClr val="{hex_color.lstrip("#")}">'
        f'    <a:alpha val="{alpha_pct * 1000}"/>'
        f'  </a:srgbClr>'
        f'</a:solidFill>'
    )
    ln.insert(0, parse_xml(fill_xml))


def set_no_border(shape) -> None:
    shape.line.fill.background()


def rgb_from_hex(h: str) -> RGBColor:
    h = h.lstrip("#")
    return RGBColor(int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))


# ==============================================================================
# SLIDE BUILDER PRIMITIVES
# ==============================================================================
class DeckBuilder:
    def __init__(self, assets: dict[str, Path]):
        self.prs = pptx.Presentation()
        self.prs.slide_width = SLIDE_W
        self.prs.slide_height = SLIDE_H
        self.assets = assets
        self.blank_layout = self.prs.slide_layouts[6]
        self.slide_records: list[dict[str, Any]] = []  # Mirror metadata for HTML deck

    def new_slide(self, bg_key: str = "bg_standard") -> Any:
        slide = self.prs.slides.add_slide(self.blank_layout)
        # Full-bleed ambient dark-clinical backdrop
        slide.shapes.add_picture(str(self.assets[bg_key]), 0, 0, width=SLIDE_W, height=SLIDE_H)
        return slide

    def add_notes(self, slide, notes_text: str) -> None:
        notes_slide = slide.notes_slide
        tf = notes_slide.notes_text_frame
        tf.text = notes_text.strip()

    def add_header(
        self,
        slide,
        slide_num: int,
        eyebrow: str,
        title: str,
        subtitle: str,
        accent_hex: str = HEX_CYAN,
        right_badge: tuple[str, str] | None = None,
    ) -> None:
        # Eyebrow pill
        pill_w = max(2.2, min(4.4, len(eyebrow) * 0.095 + 0.55))
        pill = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.65), Inches(0.32), Inches(pill_w), Inches(0.28))
        pill.adjustments[0] = 0.45
        set_fill_alpha(pill, HEX_GLASS_DEEP, 88)
        set_border_alpha(pill, accent_hex, 1.0, 75)
        tf = pill.text_frame
        tf.word_wrap = False
        tf.vertical_anchor = MSO_ANCHOR.MIDDLE
        tf.margin_left = Inches(0.12)
        tf.margin_right = Inches(0.10)
        tf.margin_top = Pt(0)
        tf.margin_bottom = Pt(0)
        p = tf.paragraphs[0]
        p.text = eyebrow.upper()
        p.font.name = FONT_MONO
        p.font.size = Pt(8.5)
        p.font.bold = True
        p.font.color.rgb = rgb_from_hex(accent_hex)

        # Slide title
        title_w = 9.4 if right_badge else 12.0
        tb = slide.shapes.add_textbox(Inches(0.65), Inches(0.64), Inches(title_w), Inches(0.46))
        tf_t = tb.text_frame
        tf_t.word_wrap = True
        tf_t.margin_left = tf_t.margin_top = tf_t.margin_right = tf_t.margin_bottom = 0
        pt = tf_t.paragraphs[0]
        pt.text = title
        pt.font.name = FONT_HEADING
        pt.font.size = Pt(24)
        pt.font.bold = True
        pt.font.color.rgb = C_WHITE

        # Subtitle
        sb = slide.shapes.add_textbox(Inches(0.65), Inches(1.10), Inches(title_w), Inches(0.30))
        tf_s = sb.text_frame
        tf_s.word_wrap = True
        tf_s.margin_left = tf_s.margin_top = tf_s.margin_right = tf_s.margin_bottom = 0
        ps = tf_s.paragraphs[0]
        ps.text = subtitle
        ps.font.name = FONT_BODY
        ps.font.size = Pt(11.5)
        ps.font.color.rgb = C_MUTED

        # Optional top-right KPI pill badge
        if right_badge:
            b_val, b_lbl = right_badge
            rc = self.add_glass_card(slide, 10.45, 0.34, 2.23, 0.96, accent_hex=HEX_EMERALD, alpha=88, top_bar=False)
            self.add_text(slide, 10.55, 0.42, 2.03, 0.44, b_val, size=20, bold=True, color=HEX_EMERALD,
                          font=FONT_MONO, align=PP_ALIGN.CENTER)
            self.add_text(slide, 10.55, 0.88, 2.03, 0.30, b_lbl, size=8.5, bold=True, color=HEX_BODY,
                          font=FONT_MONO, align=PP_ALIGN.CENTER)

        # Thin gradient header rule
        rule = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.65), Inches(1.46), Inches(12.03), Inches(0.025))
        set_gradient_fill(rule, accent_hex, HEX_VIOLET if accent_hex == HEX_CYAN else HEX_CYAN, angle_deg=0)
        set_no_border(rule)

        # Crisp footer
        self.add_footer(slide, slide_num)

    def add_footer(self, slide, slide_num: int) -> None:
        line = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.65), Inches(6.96), Inches(12.03), Inches(0.012))
        set_fill_alpha(line, HEX_BORDER, 75)
        set_no_border(line)

        self.add_text(
            slide, 0.65, 7.03, 4.6, 0.28,
            "ENDO-TWIN NEXUS (V10.0)  •  Digital Hormone Twin",
            size=8.5, color=HEX_MUTED, font=FONT_BODY,
        )
        self.add_text(
            slide, 4.85, 7.03, 5.2, 0.28,
            "Research & risk-screening prototype — NOT a medical device",
            size=8.5, color=HEX_MUTED, font=FONT_BODY, align=PP_ALIGN.CENTER,
        )
        self.add_text(
            slide, 11.40, 7.02, 1.28, 0.28,
            f"{slide_num:02d} / {TOTAL_SLIDES:02d}",
            size=9.5, bold=True, color=HEX_CYAN, font=FONT_MONO, align=PP_ALIGN.RIGHT,
        )

    def add_glass_card(
        self,
        slide,
        x: float,
        y: float,
        w: float,
        h: float,
        accent_hex: str | None = None,
        fill_hex: str = HEX_GLASS,
        alpha: int = 86,
        radius: float = 0.06,
        top_bar: bool = True,
        left_bar: bool = False,
        border_hex: str | None = None,
        border_alpha: int = 65,
    ):
        card = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
        card.adjustments[0] = radius
        set_fill_alpha(card, fill_hex, alpha)
        b_col = border_hex or (accent_hex if accent_hex else HEX_BORDER)
        set_border_alpha(card, b_col, 1.1 if accent_hex else 0.9, border_alpha if accent_hex else 55)

        if accent_hex and top_bar:
            bar = slide.shapes.add_shape(
                MSO_SHAPE.RECTANGLE, Inches(x + 0.14), Inches(y + 0.015), Inches(max(0.4, w - 0.28)), Inches(0.04)
            )
            set_fill_alpha(bar, accent_hex, 95)
            set_no_border(bar)

        if accent_hex and left_bar:
            bar = slide.shapes.add_shape(
                MSO_SHAPE.RECTANGLE, Inches(x + 0.02), Inches(y + 0.12), Inches(0.055), Inches(max(0.3, h - 0.24))
            )
            set_fill_alpha(bar, accent_hex, 95)
            set_no_border(bar)

        return card

    def add_pill(
        self,
        slide,
        x: float,
        y: float,
        w: float,
        h: float,
        text: str,
        color_hex: str = HEX_CYAN,
        bg_hex: str = HEX_GLASS_DEEP,
        size: float = 8.5,
        solid: bool = False,
    ):
        pill = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
        pill.adjustments[0] = 0.45
        if solid:
            set_fill_alpha(pill, color_hex, 95)
            set_no_border(pill)
            txt_col = C_DARK
        else:
            set_fill_alpha(pill, bg_hex, 90)
            set_border_alpha(pill, color_hex, 1.0, 80)
            txt_col = rgb_from_hex(color_hex)

        tf = pill.text_frame
        tf.word_wrap = False
        tf.vertical_anchor = MSO_ANCHOR.MIDDLE
        tf.margin_left = tf.margin_right = Inches(0.06)
        tf.margin_top = tf.margin_bottom = Pt(0)
        p = tf.paragraphs[0]
        p.alignment = PP_ALIGN.CENTER
        p.text = text
        p.font.name = FONT_MONO
        p.font.size = Pt(size)
        p.font.bold = True
        p.font.color.rgb = txt_col
        return pill

    def add_text(
        self,
        slide,
        x: float,
        y: float,
        w: float,
        h: float,
        text: str,
        size: float = 12.0,
        bold: bool = False,
        color: str = HEX_BODY,
        font: str = FONT_BODY,
        align=PP_ALIGN.LEFT,
        valign=MSO_ANCHOR.TOP,
        line_spacing: float = 1.18,
    ):
        tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
        tf = tb.text_frame
        tf.word_wrap = True
        tf.vertical_anchor = valign
        tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = Pt(1)
        lines = text.split("\n")
        for idx, line in enumerate(lines):
            p = tf.paragraphs[0] if idx == 0 else tf.add_paragraph()
            p.alignment = align
            p.line_spacing = line_spacing
            if idx > 0:
                p.space_before = Pt(3)
            run = p.add_run()
            run.text = line
            run.font.name = font
            run.font.size = Pt(size)
            run.font.bold = bold
            run.font.color.rgb = rgb_from_hex(color)
        return tb

    def add_bullets(
        self,
        slide,
        x: float,
        y: float,
        w: float,
        h: float,
        items: list[tuple[str, str]],
        bullet_color: str = HEX_CYAN,
        size: float = 11.2,
        space_after: float = 6.0,
        bullet_sym: str = "•",
    ):
        """Render clean scannable bold-lead bullets (Lead: concise body)."""
        tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
        tf = tb.text_frame
        tf.word_wrap = True
        tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = Pt(1)
        for idx, (lead, desc) in enumerate(items):
            p = tf.paragraphs[0] if idx == 0 else tf.add_paragraph()
            p.space_after = Pt(space_after)
            p.line_spacing = 1.16

            r_sym = p.add_run()
            r_sym.text = f"{bullet_sym} "
            r_sym.font.name = FONT_BODY
            r_sym.font.size = Pt(size)
            r_sym.font.bold = True
            r_sym.font.color.rgb = rgb_from_hex(bullet_color)

            if lead:
                r_lead = p.add_run()
                r_lead.text = f"{lead}: " if desc else lead
                r_lead.font.name = FONT_BODY
                r_lead.font.size = Pt(size)
                r_lead.font.bold = True
                r_lead.font.color.rgb = C_WHITE

            if desc:
                r_desc = p.add_run()
                r_desc.text = desc
                r_desc.font.name = FONT_BODY
                r_desc.font.size = Pt(size)
                r_desc.font.bold = False
                r_desc.font.color.rgb = C_BODY
        return tb

    def add_icon(self, slide, icon_key: str, x: float, y: float, size_in: float = 0.56):
        slide.shapes.add_picture(str(self.assets[f"icon_{icon_key}"]), Inches(x), Inches(y),
                                 width=Inches(size_in), height=Inches(size_in))


# ==============================================================================
# SLIDE DEFINITIONS (ALL 18 SLIDES + RICH SPEAKER NOTES)
# ==============================================================================

def build_slide_01(b: DeckBuilder):
    slide = b.new_slide("bg_hero")

    # Top-left version pill
    b.add_pill(slide, 0.72, 0.58, 3.35, 0.34, "V10.0  •  DIGITAL HORMONE TWIN", HEX_CYAN, HEX_GLASS_DEEP, size=9.5)

    # Main Title
    b.add_text(slide, 0.70, 1.08, 7.6, 0.90, "ENDO-TWIN NEXUS", size=42, bold=True, color=HEX_WHITE, font=FONT_HEADING)
    b.add_text(slide, 0.72, 1.88, 7.5, 0.50, "VERSION 10.0  •  MULTIMODAL CLINICAL AI", size=14, bold=True,
               color=HEX_CYAN, font=FONT_MONO)

    # Luminous gradient divider
    bar = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.72), Inches(2.44), Inches(6.2), Inches(0.05))
    set_gradient_fill(bar, HEX_CYAN, HEX_VIOLET, angle_deg=0)
    set_no_border(bar)

    # Subtitle
    b.add_text(
        slide, 0.72, 2.66, 7.45, 0.88,
        "Multimodal AI Digital Hormone Twin for Continuous\nEndocrine & Autonomic Risk Screening",
        size=18.5, bold=False, color=HEX_BODY, font=FONT_BODY, line_spacing=1.24,
    )

    # 4 Hero Highlight Glass Cards (2x2 compact grid)
    highlights = [
        ("Custom ESP32-S3 Wearable", "CRC-verified $CP3 biosensing + custom PCB", HEX_CYAN),
        ("Self-Learning Baselines", "Welford online N=1 + Bayesian calibration", HEX_VIOLET_SOFT),
        ("5 Isolated Screening Branches", "PCOS, Endo, T2D, POTS & Thyroid engines", HEX_EMERALD),
        ("Honest V10.0 Validation", "Leakage-free 5×5 CV & MAPIE uncertainty", HEX_CYAN),
    ]
    for i, (htitle, hsub, hcol) in enumerate(highlights):
        col = i % 2
        row = i // 2
        cx = 0.72 + col * 3.74
        cy = 3.84 + row * 1.18
        b.add_glass_card(slide, cx, cy, 3.54, 1.00, accent_hex=hcol, alpha=84, top_bar=False, left_bar=True)
        b.add_text(slide, cx + 0.22, cy + 0.16, 3.18, 0.32, htitle, size=12.5, bold=True, color=HEX_WHITE, font=FONT_HEADING)
        b.add_text(slide, cx + 0.22, cy + 0.50, 3.18, 0.40, hsub, size=10.0, color=HEX_BODY, font=FONT_BODY)

    # Right Hero Visualization — Digital Hormone Twin Circadian + PPG Ring
    b.add_glass_card(slide, 8.38, 0.64, 4.30, 5.42, accent_hex=HEX_CYAN, fill_hex=HEX_GLASS_DEEP, alpha=68,
                     radius=0.05, top_bar=True)
    slide.shapes.add_picture(str(b.assets["s1_hero_twin"]), Inches(8.50), Inches(0.84), width=Inches(4.06), height=Inches(4.06))
    b.add_pill(slide, 8.76, 5.06, 1.65, 0.34, "ROC-AUC 0.957", HEX_EMERALD, HEX_GLASS, size=9.0)
    b.add_pill(slide, 10.56, 5.06, 1.74, 0.34, "38 TEST SUITES", HEX_CYAN, HEX_GLASS, size=9.0)
    b.add_text(slide, 8.52, 5.54, 4.02, 0.36, "100% Local-First • Zero Mandatory Cloud",
               size=9.5, bold=True, color=HEX_MUTED, font=FONT_MONO, align=PP_ALIGN.CENTER)

    # Footer Disclaimer Ribbon
    b.add_glass_card(slide, 0.72, 6.46, 11.96, 0.58, accent_hex=HEX_AMBER, fill_hex=HEX_GLASS_DEEP, alpha=90,
                     radius=0.14, top_bar=False, left_bar=True)
    b.add_text(
        slide, 0.96, 6.57, 10.60, 0.36,
        "DISCLAIMER: Research & risk-screening prototype — NOT a medical device and NOT intended for clinical diagnosis.",
        size=10.5, bold=True, color=HEX_AMBER, font=FONT_BODY, valign=MSO_ANCHOR.MIDDLE,
    )
    b.add_text(slide, 11.55, 6.57, 0.95, 0.36, "01 / 18", size=10.0, bold=True, color=HEX_CYAN,
               font=FONT_MONO, align=PP_ALIGN.RIGHT, valign=MSO_ANCHOR.MIDDLE)

    b.add_notes(slide, (
        "Welcome everyone. Today I am presenting ENDO-TWIN NEXUS Version 10.0 — a Multimodal AI Digital Hormone Twin "
        "engineered for continuous endocrine and autonomic risk screening.\n\n"
        "Key highlights to set upfront:\n"
        "- End-to-end ownership from a custom ESP32-S3 wearable and JLCPCB/LCSC fabrication-ready PCB up to desktop, Android, and local web software.\n"
        "- Self-learning N=1 personal physiological baselines that adapt to each individual instead of relying only on blunt population cutoffs.\n"
        "- Five strictly isolated clinical risk-screening branches evaluated under a leakage-free 5x5 cross-validation protocol with MAPIE conformal uncertainty.\n\n"
        "Important boundary: ENDO-TWIN NEXUS is a research and risk-screening prototype — it is NOT a medical device and never replaces a licensed clinician."
    ))


def build_slide_02(b: DeckBuilder):
    slide = b.new_slide("bg_standard")
    b.add_header(
        slide, 2, "01 • THE CLINICAL PROBLEM",
        "Why Endocrine & Autonomic Disorders Are Missed",
        "Static single-point care fails dynamic, multi-system conditions that evolve across days and cycles.",
        accent_hex=HEX_CYAN,
    )

    cards = [
        ("01", "clock", "Multi-Year Diagnostic Delays", HEX_CYAN,
         "PCOS, Endometriosis, POTS, and subclinical Thyroid dysfunction often take years to recognize.",
         "Delayed intervention compounds metabolic, pain, and fertility burden."),
        ("02", "droplet", "Single-Point Lab Blindness", HEX_VIOLET_SOFT,
         "Static blood draws miss circadian HRV shifts, orthostatic HR spikes, and basal skin-temp trends.",
         "A 5-minute clinic snapshot hides 99.9% of physiological dynamics."),
        ("03", "silos", "Fragmented Care Silos", HEX_CYAN,
         "Reproductive, metabolic, autonomic, and thyroid symptoms overlap heavily yet are rarely tracked together.",
         "Patients bounce across specialists with disconnected histories."),
        ("04", "blackbox", "Opaque Black-Box AI", HEX_VIOLET_SOFT,
         "Existing wellness scores lack probability calibration, uncertainty bounds, and clinical explainability.",
         "Clinicians cannot trust uncalibrated scores with no abstain gate."),
    ]
    for i, (num, icon, title, col, line1, line2) in enumerate(cards):
        c_idx = i % 2
        r_idx = i // 2
        cx = 0.65 + c_idx * 6.16
        cy = 1.72 + r_idx * 2.58
        b.add_glass_card(slide, cx, cy, 5.87, 2.34, accent_hex=col, alpha=86, top_bar=True)
        b.add_icon(slide, icon, cx + 0.28, cy + 0.34, 0.64)
        b.add_pill(slide, cx + 5.02, cy + 0.24, 0.62, 0.30, num, col, HEX_GLASS_DEEP, size=9.5)
        b.add_text(slide, cx + 1.08, cy + 0.34, 3.85, 0.42, title, size=16, bold=True, color=HEX_WHITE, font=FONT_HEADING)
        b.add_text(slide, cx + 1.08, cy + 0.86, 4.52, 0.72, line1, size=12.0, color=HEX_BODY, line_spacing=1.22)
        b.add_text(slide, cx + 1.08, cy + 1.68, 4.52, 0.44, f"→  {line2}", size=10.5, bold=True, color=col)

    b.add_notes(slide, (
        "Endocrine and autonomic conditions share a structural blind spot in modern healthcare.\n\n"
        "First, diagnostic delays regularly span years — PCOS, endometriosis, POTS, and subclinical thyroid dysfunction "
        "frequently present with subtle, fluctuating symptoms dismissed as general stress or fatigue.\n"
        "Second, single-point blood tests cannot capture dynamic autonomic signals like overnight HRV suppression, "
        "postural tachycardia spikes, or biphasic basal skin temperature shifts.\n"
        "Third, care is siloed across OB-GYN, endocrinology, and cardiology even though insulin, thyroid, and autonomic axes interact tightly.\n"
        "Finally, consumer AI wellness scores rarely calibrate probabilities or quantify uncertainty — which is why we engineered ENDO-TWIN NEXUS around clinical honesty."
    ))


def build_slide_03(b: DeckBuilder):
    slide = b.new_slide("bg_standard")
    b.add_header(
        slide, 3, "02 • OUR SOLUTION",
        "A Closed-Loop Personal Digital Hormone Twin",
        "Continuous wearable physiology meets individualized baselines and transparent multi-disease screening.",
        accent_hex=HEX_CYAN,
    )

    # Top Closed-Loop Flow Strip
    steps = [("01 SENSE", HEX_CYAN), ("02 LEARN", HEX_VIOLET_SOFT), ("03 SCREEN", HEX_EMERALD), ("04 EXPLAIN", HEX_CYAN)]
    for idx, (stxt, scol) in enumerate(steps):
        sx = 0.65 + idx * 3.08
        b.add_pill(slide, sx, 1.66, 2.78, 0.34, stxt, scol, HEX_GLASS_DEEP, size=9.5)
        if idx < 3:
            b.add_text(slide, sx + 2.80, 1.65, 0.28, 0.34, "→", size=14, bold=True, color=HEX_MUTED,
                       align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE)

    pillars = [
        ("pulse", "Continuous ESP32-S3\nTelemetry", HEX_CYAN, "$CP3 • CRC-8",
         [
             ("Verified Streams", "CRC-checked $CP3 physiological packets."),
             ("Multi-Transport", "USB Serial, Wi-Fi TCP, or BLE GATT."),
             ("Zero Fabrication", "Strict hardware honesty when unplugged."),
         ]),
        ("orbit", "Self-Learning\nPersonal Baselines", HEX_VIOLET_SOFT, "N = 1 • μ ± σ",
         [
             ("Welford Online", "Updates personal mean and SD in O(1)."),
             ("Bayesian Priors", "Adapts population norms to your body."),
             ("Z-Score Shifts", "Detects subtle early physiological drift."),
         ]),
        ("layers", "5 Isolated Disease\nBranches", HEX_EMERALD, "5 BRANCHES",
         [
             ("Dedicated Engines", "PCOS, Endo, Type 2 Diabetes, POTS, Thyroid."),
             ("Domain Signals", "Tailored clinical, wearable & lab markers."),
             ("Zero Leakage", "IsolatedBranchStore per patient & branch."),
         ]),
        ("xai", "Explainable &\nHonest AI", HEX_CYAN, "XAI 2.0 • MAPIE",
         [
             ("SHAP + DiCE", "Transparent drivers & counterfactual recourse."),
             ("Neural ODE", "Simulates multi-week hormonal feedback."),
             ("Abstain Gates", "Conformal uncertainty flags low data."),
         ]),
    ]

    for i, (icon, title, col, tag, bullets) in enumerate(pillars):
        cx = 0.65 + i * 3.08
        cy = 2.16
        b.add_glass_card(slide, cx, cy, 2.84, 4.60, accent_hex=col, alpha=86, top_bar=True)
        b.add_icon(slide, icon, cx + 1.08, cy + 0.24, 0.68)
        b.add_text(slide, cx + 0.16, cy + 1.02, 2.52, 0.66, title, size=14.5, bold=True, color=HEX_WHITE,
                   font=FONT_HEADING, align=PP_ALIGN.CENTER, line_spacing=1.12)
        # Subtle internal divider
        div = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(cx + 0.32), Inches(cy + 1.76), Inches(2.20), Inches(0.015))
        set_fill_alpha(div, HEX_BORDER, 80)
        set_no_border(div)

        b.add_bullets(slide, cx + 0.18, cy + 1.92, 2.48, 2.05, bullets, bullet_color=col, size=10.3, space_after=7.0)
        b.add_pill(slide, cx + 0.42, cy + 4.08, 2.00, 0.34, tag, col, HEX_GLASS_DEEP, size=9.0)

    b.add_notes(slide, (
        "ENDO-TWIN NEXUS closes this gap with a four-pillar Personal Digital Hormone Twin loop: Sense, Learn, Screen, and Explain.\n\n"
        "Pillar 1: Our custom ESP32-S3 wearable streams CRC-verified $CP3 telemetry over USB Serial, Wi-Fi TCP, or BLE GATT.\n"
        "Pillar 2: Instead of judging everyone by a wide population range, Welford online statistics and Bayesian calibration learn each user's N=1 normal baseline.\n"
        "Pillar 3: Five isolated screening engines cover PCOS, Endometriosis, Type 2 Diabetes, POTS, and Thyroid without cross-branch contamination.\n"
        "Pillar 4: Every risk estimate is backed by SHAP attribution, DiCE counterfactual recourse, a hormonal Neural ODE, and MAPIE conformal abstain gates."
    ))


def build_slide_04(b: DeckBuilder):
    slide = b.new_slide("bg_standard")
    b.add_header(
        slide, 4, "03 • SYSTEM ARCHITECTURE",
        "End-to-End Multimodal Data Pipeline",
        "Five modular stages transform raw wearable biosignals into calibrated, interoperable clinical dossiers.",
        accent_hex=HEX_CYAN,
    )

    stages = [
        ("01", "Wearable\nHardware", HEX_CYAN,
         ["ESP32-S3 + Custom PCB", "$CP3 XOR CRC packets", "USB, Wi-Fi TCP, BLE GATT"],
         "EDGE SENSING"),
        ("02", "Signal\nProcessing", HEX_VIOLET_SOFT,
         ["SciPy-free streaming DSP", "PPG, HRV, GSR, IMU, Temp", "Strict SNR quality gating"],
         "CLEAN SIGNALS"),
        ("03", "Personal\nTwin", HEX_CYAN,
         ["PersonalAdaptiveModel", "BayesianCalibrator (N=1)", "60s capture & Z-scores"],
         "ADAPTIVE CORE"),
        ("04", "Multi-Disease\nAI Engine", HEX_VIOLET_SOFT,
         ["5 isolated risk engines", "SHAP, DiCE & Neural ODE", "MAPIE conformal abstain"],
         "XAI + CALIBRATED"),
        ("05", "Workstations\n& Interop", HEX_EMERALD,
         ["PySide6 Patient & Doctor", "Kotlin Android + Web", "PDF dossiers & FHIR R4"],
         "CLINICAL OUTPUT"),
    ]

    for i, (num, title, col, pts, tag) in enumerate(stages):
        sx = 0.65 + i * 2.46
        sy = 1.82
        sw = 2.18
        sh = 3.92
        b.add_glass_card(slide, sx, sy, sw, sh, accent_hex=col, alpha=86, top_bar=True)
        b.add_pill(slide, sx + 0.16, sy + 0.20, 0.56, 0.30, num, col, HEX_GLASS_DEEP, size=9.5, solid=True)
        b.add_text(slide, sx + 0.16, sy + 0.62, sw - 0.32, 0.68, title, size=15, bold=True, color=HEX_WHITE,
                   font=FONT_HEADING, line_spacing=1.10)

        div = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(sx + 0.16), Inches(sy + 1.38), Inches(sw - 0.32), Inches(0.015))
        set_fill_alpha(div, col, 45)
        set_no_border(div)

        b.add_bullets(slide, sx + 0.14, sy + 1.54, sw - 0.28, 1.72, [("", p) for p in pts],
                      bullet_color=col, size=10.3, space_after=8.0)
        b.add_pill(slide, sx + 0.16, sy + 3.40, sw - 0.32, 0.34, tag, col, HEX_GLASS_DEEP, size=8.0)

        # Connector chevron arrow between cards
        if i < 4:
            arr = slide.shapes.add_shape(MSO_SHAPE.CHEVRON, Inches(sx + sw + 0.05), Inches(sy + 1.78), Inches(0.18), Inches(0.32))
            set_fill_alpha(arr, HEX_CYAN if i % 2 == 0 else HEX_VIOLET_SOFT, 90)
            set_no_border(arr)

    # Bottom Cross-Cutting Governance Bus
    b.add_glass_card(slide, 0.65, 6.00, 12.03, 0.78, accent_hex=HEX_EMERALD, fill_hex=HEX_GLASS_DEEP, alpha=90,
                     radius=0.12, top_bar=False, left_bar=True)
    b.add_text(slide, 0.90, 6.09, 3.00, 0.26, "CROSS-CUTTING INVARIANTS", size=9.0, bold=True,
               color=HEX_EMERALD, font=FONT_MONO)
    b.add_text(
        slide, 0.90, 6.37, 11.60, 0.32,
        "Local-First SQLite Storage  •  Strict patient_id Isolation  •  First-Class ProvenanceLabel  •  RBAC & Immutable AuditLogger",
        size=11.0, bold=False, color=HEX_WHITE, font=FONT_BODY,
    )

    b.add_notes(slide, (
        "Here is the complete end-to-end architecture moving left to right across five decoupled stages.\n\n"
        "Stage 1 is our custom ESP32-S3 wearable and JLCPCB/LCSC PCB streaming XOR CRC-verified $CP3 packets over USB Serial, Wi-Fi TCP, or BLE GATT.\n"
        "Stage 2 runs lightweight, SciPy-free streaming DSP across PPG, HRV, GSR, IMU, and skin temperature with strict signal-quality gating.\n"
        "Stage 3 feeds clean physiological windows into PersonalAdaptiveModel and BayesianCalibrator to compute individualized Z-score deviations.\n"
        "Stage 4 evaluates five isolated disease-screening engines with multimodal fusion, SHAP, DiCE recourse, Neural ODE dynamics, and conformal abstain logic.\n"
        "Stage 5 surfaces everything across PySide6 Patient/Doctor workstations, Kotlin Android apps, a local Web Portal, PDF dossiers, and HL7 FHIR R4 bundles — "
        "all underpinned by strict patient_id isolation and local-first privacy."
    ))


def build_slide_05(b: DeckBuilder):
    slide = b.new_slide("bg_standard")
    b.add_header(
        slide, 5, "04 • CUSTOM HARDWARE & PCB",
        "ESP32-S3 Wearable & Fabrication-Ready PCB",
        "Purpose-built dual-mode biosensing wearable paired with a complete JLCPCB / LCSC manufacturing package.",
        accent_hex=HEX_CYAN,
    )

    # Left Panel (6.85" wide): ESP32-S3 Hardware Architecture Visual + Connectivity Summary
    b.add_glass_card(slide, 0.65, 1.68, 6.95, 5.10, accent_hex=HEX_CYAN, alpha=86, top_bar=True)
    b.add_text(slide, 0.88, 1.84, 4.80, 0.34, "ESP32-S3 Wearable (Primary Platform)", size=15.0, bold=True,
               color=HEX_WHITE, font=FONT_HEADING)
    b.add_pill(slide, 5.76, 1.84, 1.62, 0.30, "DUAL-MODE", HEX_CYAN, HEX_GLASS_DEEP, size=8.5)

    # High-DPI Hardware Architecture Diagram
    slide.shapes.add_picture(str(b.assets["s5_hardware_arch"]), Inches(0.82), Inches(2.26), width=Inches(6.60), height=Inches(4.36))

    # Right Panel (4.85" wide): PCB & Fabrication Readiness
    b.add_glass_card(slide, 7.82, 1.68, 4.86, 5.10, accent_hex=HEX_VIOLET_SOFT, alpha=86, top_bar=True)
    b.add_text(slide, 8.06, 1.84, 4.40, 0.34, "JLCPCB / LCSC Fabrication Assets", size=15.0, bold=True,
               color=HEX_WHITE, font=FONT_HEADING)
    b.add_text(slide, 8.06, 2.20, 4.40, 0.44,
               "Production-ready hardware collateral packaged for direct PCB fab & SMT assembly.",
               size=10.5, color=HEX_MUTED)

    fab_items = [
        ("PCB Gerbers", "ENDO_TWIN_NEXUS_PCB_GERBERS.zip", "2-layer verified layout & drill files", HEX_EMERALD),
        ("SMT BOM", "BOM_LCSC_JLCPCB.csv", "Matched LCSC part numbers & footprints", HEX_CYAN),
        ("Schematics & Netlist", "CIRCUIT_NETLIST.net", "Full power, ADC & I2C pull-up guide", HEX_VIOLET_SOFT),
        ("3D Wearable Enclosure", "ENCLOSURE_3D_PRINTING_SPECS.md", "Ergonomic wrist/strap housing tolerances", HEX_CYAN),
    ]
    for idx, (ftitle, fname, fdesc, fcol) in enumerate(fab_items):
        fy = 2.68 + idx * 0.90
        b.add_glass_card(slide, 8.04, fy, 4.42, 0.80, accent_hex=fcol, fill_hex=HEX_GLASS_DEEP, alpha=90,
                         radius=0.10, top_bar=False, left_bar=True)
        b.add_text(slide, 8.24, fy + 0.08, 2.40, 0.25, ftitle, size=11.5, bold=True, color=HEX_WHITE, font=FONT_HEADING)
        b.add_text(slide, 8.24, fy + 0.33, 4.08, 0.21, fname, size=8.6, bold=True, color=fcol, font=FONT_MONO)
        b.add_text(slide, 8.24, fy + 0.54, 4.08, 0.21, fdesc, size=9.2, color=HEX_BODY)

    # Bottom Right Summary Strip
    b.add_pill(slide, 8.04, 6.36, 4.42, 0.30, "USB SERIAL  •  WI-FI TCP ($CP3)  •  BLE GATT", HEX_EMERALD, HEX_GLASS_DEEP, size=8.0)

    b.add_notes(slide, (
        "Let's look closely at our custom hardware stack, built exclusively around the ESP32-S3 wearable core and our custom JLCPCB/LCSC PCB.\n\n"
        "On the left, four biosensing channels wire directly into the ESP32-S3:\n"
        "- Analog PPG on GPIO4 for heart rate and HRV pulse waves,\n"
        "- GSR/EDA on GPIO5 for sympathetic autonomic arousal,\n"
        "- DS18B20 skin thermometry on GPIO6 for basal temperature trends,\n"
        "- and an MPU6050 6-DoF IMU over I2C to detect posture changes and motion artifacts.\n\n"
        "The ESP32-S3 supports dual-mode connectivity: USB Serial and Wi-Fi TCP using our XOR CRC-verified $CP3 telemetry protocol, "
        "plus low-power BLE GATT wireless streaming directly to our Desktop and Android apps.\n\n"
        "On the right, our custom PCB is fabrication-ready with complete JLCPCB and LCSC assets — Schematics, Gerbers, matched BOM, Netlist, and 3D enclosure specifications."
    ))


def build_slide_06(b: DeckBuilder):
    slide = b.new_slide("bg_data")
    b.add_header(
        slide, 6, "05 • SIGNAL PROCESSING & INTEGRITY",
        "Real-Time Signal Processing & Hardware Honesty",
        "SciPy-free streaming DSP gates motion noise before inference — and never fabricates unplugged telemetry.",
        accent_hex=HEX_CYAN,
    )

    # Left Column (6.55" wide): 3 Structured Glass Cards
    # Card 1: Streaming DSP Suite
    b.add_glass_card(slide, 0.65, 1.68, 6.55, 1.56, accent_hex=HEX_CYAN, alpha=86, top_bar=False, left_bar=True)
    b.add_text(slide, 0.90, 1.80, 4.8, 0.32, "Streaming DSP Suite (SciPy-Free)", size=14.5, bold=True, color=HEX_WHITE, font=FONT_HEADING)
    b.add_bullets(slide, 0.90, 2.16, 6.10, 1.00, [
        ("Optical & Analog PPG", "Real-time filtering, peak detection, and RMSSD/SDNN HRV."),
        ("Autonomic & Motion", "GSR/EDA arousal, MPU6050 posture, and DS18B20 skin temp."),
    ], bullet_color=HEX_CYAN, size=11.0, space_after=5.0)

    # Card 2: Signal Quality Gating
    b.add_glass_card(slide, 0.65, 3.40, 6.55, 1.56, accent_hex=HEX_VIOLET_SOFT, alpha=86, top_bar=False, left_bar=True)
    b.add_text(slide, 0.90, 3.52, 5.8, 0.32, "Automated Signal Quality Gating", size=14.5, bold=True, color=HEX_WHITE, font=FONT_HEADING)
    b.add_bullets(slide, 0.90, 3.88, 6.10, 1.00, [
        ("SensorQualityControl", "Rejects motion artifacts, lead-off dropouts, and low-SNR windows."),
        ("RawAutoCalibrator", "Auto-calibrates raw ADC baselines before ML feature extraction."),
    ], bullet_color=HEX_VIOLET_SOFT, size=11.0, space_after=5.0)

    # Card 3: First-Class Provenance
    b.add_glass_card(slide, 0.65, 5.12, 6.55, 1.66, accent_hex=HEX_EMERALD, alpha=86, top_bar=False, left_bar=True)
    b.add_text(slide, 0.90, 5.24, 5.8, 0.32, "First-Class Data Provenance (ProvenanceLabel)", size=14.5, bold=True, color=HEX_WHITE, font=FONT_HEADING)
    b.add_text(slide, 0.90, 5.60, 6.10, 0.44,
               "Every reading carries an immutable origin tag verified by automated hardware-honesty tests.",
               size=10.8, color=HEX_BODY)
    # 4 Color-Coded Provenance Chips
    chips = [("LIVE SENSOR", HEX_EMERALD), ("MANUAL ENTRY", HEX_CYAN), ("OCR LAB", HEX_VIOLET_SOFT), ("EXPLICIT DEMO", HEX_AMBER)]
    for idx, (clbl, ccol) in enumerate(chips):
        b.add_pill(slide, 0.90 + idx * 1.54, 6.20, 1.44, 0.34, clbl, ccol, HEX_GLASS_DEEP, size=8.2)

    # Right Column (5.24" wide): Bold Hardware Honesty Callout + Live DSP Plot
    b.add_glass_card(slide, 7.44, 1.68, 5.24, 2.24, accent_hex=HEX_EMERALD, fill_hex=HEX_GLASS_DEEP, alpha=92,
                     top_bar=True, border_alpha=90)
    b.add_pill(slide, 7.66, 1.88, 2.85, 0.30, "NON-NEGOTIABLE INVARIANT", HEX_EMERALD, HEX_GLASS, size=8.5, solid=True)
    b.add_text(slide, 7.66, 2.28, 4.82, 0.38, "Hardware Honesty Invariant", size=17.0, bold=True, color=HEX_WHITE, font=FONT_HEADING)
    b.add_text(
        slide, 7.66, 2.72, 4.82, 1.06,
        "When the ESP32-S3 wearable is disconnected, the system NEVER fabricates or silently simulates sensor streams.\n\nDemo streams require explicit opt-in and visible DEMO provenance badges.",
        size=11.0, color=HEX_BODY, line_spacing=1.22,
    )

    # Live PPG Quality Gating Plot Card
    b.add_glass_card(slide, 7.44, 4.08, 5.24, 2.70, accent_hex=HEX_CYAN, fill_hex="121A2B", alpha=94, top_bar=False)
    slide.shapes.add_picture(str(b.assets["s6_dsp_gating"]), Inches(7.52), Inches(4.16), width=Inches(5.08), height=Inches(2.50))

    b.add_notes(slide, (
        "Wearable physiology is only as trustworthy as its signal processing and data integrity guarantees.\n\n"
        "On the left, our SciPy-free streaming DSP pipeline extracts HR, RMSSD/SDNN HRV, GSR sympathetic tone, MPU6050 posture, "
        "and skin temperature in real time. SensorQualityControl and RawAutoCalibrator automatically discard motion artifacts and low-SNR segments, "
        "as illustrated in the PPG waveform on the bottom right where a three-second motion burst is cleanly gated out before inference.\n\n"
        "Most importantly, look at our Hardware Honesty Invariant on the top right: when the ESP32-S3 wearable is unplugged, "
        "ENDO-TWIN NEXUS NEVER fabricates or silently simulates sensor data. Every single value carries a first-class ProvenanceLabel — "
        "live sensor, manual entry, OCR lab, or explicit demo — enforced continuously by automated tests."
    ))


def build_slide_07(b: DeckBuilder):
    slide = b.new_slide("bg_data")
    b.add_header(
        slide, 7, "06 • SELF-LEARNING DIGITAL TWIN",
        "Self-Learning Individualized Baselines",
        "Transitioning from wide population averages to sharp, self-relative N=1 physiological modeling.",
        accent_hex=HEX_VIOLET_SOFT,
    )

    # Top Row: 4 Progressive Stepper Cards
    steps = [
        ("01", "Welford Online Stats", "PersonalAdaptiveModel", HEX_CYAN,
         "Incrementally updates per-patient mean and SD in O(1) without unbounded raw buffers."),
        ("02", "60-Second Gated Capture", "Rested Anchor Window", HEX_VIOLET_SOFT,
         "Captures quality-verified resting physiology to anchor personal Z-score deviation alerts."),
        ("03", "Bayesian Calibration", "BayesianCalibrator", HEX_EMERALD,
         "Blends population priors with longitudinal personal readings for sharper risk shifts."),
        ("04", "Chrono-Metabolic Map", "Circadian Trajectories", HEX_CYAN,
         "Tracks multi-day circadian rhythms across HR, HRV, skin temperature, and autonomic tone."),
    ]
    for i, (num, title, sym, col, desc) in enumerate(steps):
        sx = 0.65 + i * 3.07
        sy = 1.68
        sw = 2.82
        sh = 2.34
        b.add_glass_card(slide, sx, sy, sw, sh, accent_hex=col, alpha=86, top_bar=True)
        b.add_pill(slide, sx + 0.16, sy + 0.18, 0.50, 0.28, num, col, HEX_GLASS_DEEP, size=9.0, solid=True)
        b.add_text(slide, sx + 0.74, sy + 0.19, sw - 0.88, 0.28, sym, size=8.3, bold=True, color=col, font=FONT_MONO)
        b.add_text(slide, sx + 0.16, sy + 0.58, sw - 0.32, 0.36, title, size=13.5, bold=True, color=HEX_WHITE, font=FONT_HEADING)
        b.add_text(slide, sx + 0.16, sy + 1.00, sw - 0.32, 1.22, desc, size=10.5, color=HEX_BODY, line_spacing=1.22)
        if i < 3:
            arr = slide.shapes.add_shape(MSO_SHAPE.CHEVRON, Inches(sx + sw + 0.04), Inches(sy + 1.02), Inches(0.16), Inches(0.28))
            set_fill_alpha(arr, col, 85)
            set_no_border(arr)

    # Bottom Wide Visual: Population Prior vs Personal Bayesian Baseline Chart
    b.add_glass_card(slide, 0.65, 4.20, 12.03, 2.60, accent_hex=HEX_CYAN, fill_hex="121A2B", alpha=95, top_bar=False)
    slide.shapes.add_picture(str(b.assets["s7_bayesian_twin"]), Inches(0.76), Inches(4.28), width=Inches(11.80), height=Inches(2.44))

    b.add_notes(slide, (
        "Why does an individualized baseline matter so much in endocrinology?\n\n"
        "Look at the distribution plot at the bottom: a resting heart rate of 73 bpm sits comfortably inside the broad population normal range of 60 to 100 bpm. "
        "Yet for an individual whose true resting baseline is 64 plus-or-minus 3.4 bpm, 73 bpm represents a +2.65 sigma physiological shift — "
        "an early warning of luteal autonomic stress, thyroid shift, or glycemic strain.\n\n"
        "Our four-step adaptation loop achieves this without massive raw storage: Welford online statistics update mean and variance in single-pass O(1) memory, "
        "anchored by a quality-gated 60-second resting capture, refined via Bayesian calibration from population prior to personal posterior, "
        "and extended into multi-day chrono-metabolic fingerprinting."
    ))


def build_slide_08(b: DeckBuilder):
    slide = b.new_slide("bg_standard")
    b.add_header(
        slide, 8, "07 • MULTI-DISEASE ARCHITECTURE",
        "Five Isolated Clinical Screening Branches",
        "Specialized domain engines model overlapping endocrine and autonomic disorders without cross-contamination.",
        accent_hex=HEX_EMERALD,
    )

    # Table Header Bar
    b.add_glass_card(slide, 0.65, 1.66, 12.03, 0.44, fill_hex=HEX_GLASS_DEEP, alpha=95, radius=0.14, top_bar=False,
                     border_hex=HEX_CYAN, border_alpha=55)
    b.add_text(slide, 0.90, 1.74, 2.75, 0.28, "DISEASE BRANCH", size=9.5, bold=True, color=HEX_CYAN, font=FONT_MONO)
    b.add_text(slide, 3.72, 1.74, 4.55, 0.28, "CLINICAL & WEARABLE SIGNALS", size=9.5, bold=True, color=HEX_CYAN, font=FONT_MONO)
    b.add_text(slide, 8.42, 1.74, 4.10, 0.28, "KEY RISK-SCREENING OUTPUTS", size=9.5, bold=True, color=HEX_CYAN, font=FONT_MONO)

    rows = [
        ("01", "PCOS & Reproductive", HEX_CYAN,
         "Rotterdam criteria, cycle regularity, hirsutism, BMI/WHR, labs & ultrasound",
         "Calibrated risk tier, phenotype & remission trajectory"),
        ("02", "Endometriosis", HEX_VIOLET_SOFT,
         "Pelvic pain mapping, flare patterns, cycle-linked autonomic stress",
         "rASRM risk staging, flare probability & DIE screening flags"),
        ("03", "Type 2 Diabetes", HEX_EMERALD,
         "Cardiometabolic vitals, WHR, fasting labs & dawn patterns",
         "Glycemic tier, HOMA-IR estimate & dawn phenomenon flag"),
        ("04", "POTS & Autonomic", HEX_CYAN,
         "Postural HR delta (MPU6050 + PPG), HRV suppression, GSR arousal",
         "Orthostatic screening index, autonomic buffer & presyncope risk"),
        ("05", "Thyroid & Metabolism", HEX_VIOLET_SOFT,
         "Basal skin temp trends, resting HR, fatigue & TSH/T3/T4 labs",
         "Functional metabolic tier, energy battery & conversion flags"),
    ]

    for i, (num, branch, col, signals, outputs) in enumerate(rows):
        ry = 2.20 + i * 0.78
        bg_hex = HEX_GLASS if i % 2 == 0 else HEX_GLASS_DEEP
        b.add_glass_card(slide, 0.65, ry, 12.03, 0.68, accent_hex=col, fill_hex=bg_hex, alpha=88,
                         radius=0.10, top_bar=False, left_bar=True, border_hex=HEX_BORDER, border_alpha=60)
        b.add_pill(slide, 0.86, ry + 0.19, 0.44, 0.30, num, col, HEX_GLASS_DEEP, size=8.5)
        b.add_text(slide, 1.40, ry + 0.17, 2.26, 0.36, branch, size=12.5, bold=True, color=HEX_WHITE,
                   font=FONT_HEADING, valign=MSO_ANCHOR.MIDDLE)
        b.add_text(slide, 3.72, ry + 0.12, 4.52, 0.46, signals, size=10.6, color=HEX_BODY, valign=MSO_ANCHOR.MIDDLE)
        b.add_text(slide, 8.42, ry + 0.12, 4.10, 0.46, f"→  {outputs}", size=10.6, bold=True, color=col,
                   valign=MSO_ANCHOR.MIDDLE)

    # Bottom Isolation Invariant Callout
    b.add_glass_card(slide, 0.65, 6.20, 12.03, 0.60, accent_hex=HEX_EMERALD, fill_hex=HEX_GLASS_DEEP, alpha=92,
                     radius=0.14, top_bar=False, left_bar=True)
    b.add_text(
        slide, 0.90, 6.32, 11.60, 0.36,
        "ARCHITECTURAL ISOLATION:  Every branch persists through IsolatedBranchStore — auditing or updating one branch never contaminates another.",
        size=10.8, bold=True, color=HEX_EMERALD, font=FONT_BODY, valign=MSO_ANCHOR.MIDDLE,
    )

    b.add_notes(slide, (
        "ENDO-TWIN NEXUS spans five interconnected endocrine and autonomic risk-screening branches.\n\n"
        "1. PCOS & Reproductive combines Rotterdam criteria, cycle irregularity, BMI/WHR, labs, and ultrasound to output calibrated risk tiers, phenotypes, and remission trajectories.\n"
        "2. Endometriosis maps pelvic pain, flares, and cycle-linked autonomic stress into rASRM risk staging and deep infiltrating endometriosis flags.\n"
        "3. Type 2 Diabetes fuses cardiometabolic vitals, waist-to-hip ratio, and fasting labs to estimate glycemic tiers, HOMA-IR, and dawn phenomenon risk.\n"
        "4. POTS & Autonomic pairs MPU6050 posture transitions with PPG heart-rate deltas, HRV suppression, and GSR arousal to flag orthostatic dysregulation.\n"
        "5. Thyroid & Metabolism tracks basal skin temperature, resting HR, fatigue, and TSH/T3/T4 panels.\n\n"
        "Crucially, IsolatedBranchStore enforces strict storage and model isolation across both patients and branches so updating one model can never corrupt another."
    ))


def build_slide_09(b: DeckBuilder):
    slide = b.new_slide("bg_standard")
    b.add_header(
        slide, 9, "08 • FLAGSHIP BRANCH DEEP-DIVE",
        "PCOS Multimodal Fusion & Ultrasound CV",
        "Progressive 3-tier escalation scales seamlessly from zero-lab wearable screening to full imaging workup.",
        accent_hex=HEX_CYAN,
    )

    # Top 3-Tier Progressive Escalation Graphic
    tiers = [
        ("TIER A", "Wearable + Symptoms", "15 features • Zero blood draws", "AUC 0.884", HEX_CYAN),
        ("TIER B", "+ Lab Biomarkers", "22 features • Hormonal & metabolic", "AUC 0.884", HEX_VIOLET_SOFT),
        ("TIER C", "+ Ultrasound Morphology", "25 features • Follicle CV & AFC", "AUC 0.957", HEX_EMERALD),
    ]
    for i, (tcode, tname, tdesc, tauc, tcol) in enumerate(tiers):
        tx = 0.65 + i * 4.10
        ty = 1.70
        tw = 3.82
        th = 1.56
        b.add_glass_card(slide, tx, ty, tw, th, accent_hex=tcol, fill_hex=HEX_GLASS_DEEP, alpha=90, top_bar=True)
        b.add_pill(slide, tx + 0.18, ty + 0.22, 1.05, 0.30, tcode, tcol, HEX_GLASS, size=9.0, solid=True)
        b.add_pill(slide, tx + 2.46, ty + 0.22, 1.18, 0.30, tauc, tcol, HEX_GLASS, size=9.0)
        b.add_text(slide, tx + 0.18, ty + 0.66, tw - 0.36, 0.36, tname, size=14.5, bold=True, color=HEX_WHITE, font=FONT_HEADING)
        b.add_text(slide, tx + 0.18, ty + 1.06, tw - 0.36, 0.32, tdesc, size=10.5, color=HEX_BODY)
        if i < 2:
            arr = slide.shapes.add_shape(MSO_SHAPE.CHEVRON, Inches(tx + tw + 0.06), Inches(ty + 0.62), Inches(0.18), Inches(0.32))
            set_fill_alpha(arr, tcol, 90)
            set_no_border(arr)

    # Bottom 3 Capability Cards
    caps = [
        ("Ultrasound Follicle CV", "UltrasoundFollicleAnalyzer", HEX_CYAN,
         [
             ("Automated Detection", "Identifies ovarian follicles directly from ultrasound scans."),
             ("Rotterdam Morphology", "Extracts follicle counts and morphological PCOM criteria."),
             ("Clinical Traceability", "Exports annotated overlays into doctor PDF dossiers."),
         ]),
        ("Cycle & Ovulation Forecasting", "Longitudinal & CycleForecaster", HEX_VIOLET_SOFT,
         [
             ("Phase Modeling", "Tracks follicular, ovulatory, and luteal transitions."),
             ("Survival Horizons", "Models irregular next-menses probability windows."),
             ("Wearable Fusion", "Combines skin temperature shifts with cycle history."),
         ]),
        ("Healing & Complication Tracking", "PCODComplicationsAndHealingEngine", HEX_EMERALD,
         [
             ("Complication Context", "Monitors glycemic, lipid, and cardiometabolic domains."),
             ("Remission Trajectory", "Quantifies longitudinal response to lifestyle changes."),
             ("Actionable Reviews", "Highlights measurable progress across clinic visits."),
         ]),
    ]
    for i, (ctitle, csym, ccol, cbullets) in enumerate(caps):
        cx = 0.65 + i * 4.10
        cy = 3.52
        cw = 3.82
        ch = 3.26
        b.add_glass_card(slide, cx, cy, cw, ch, accent_hex=ccol, alpha=86, top_bar=True)
        b.add_text(slide, cx + 0.22, cy + 0.22, cw - 0.44, 0.36, ctitle, size=15.0, bold=True, color=HEX_WHITE, font=FONT_HEADING)
        b.add_pill(slide, cx + 0.22, cy + 0.66, cw - 0.44, 0.30, csym, ccol, HEX_GLASS_DEEP, size=8.0)
        b.add_bullets(slide, cx + 0.22, cy + 1.12, cw - 0.44, 2.00, cbullets, bullet_color=ccol, size=10.8, space_after=8.0)

    b.add_notes(slide, (
        "PCOS is our flagship multimodal branch, designed around real-world clinical escalation.\n\n"
        "At the top, screening progresses seamlessly across three tiers: Tier A needs only wearable vitals and clinical symptoms — zero blood draws — "
        "yet already reaches 0.884 ROC-AUC. Tier B incorporates hormonal and metabolic labs, and Tier C fuses pelvic ultrasound morphology to reach 0.957 ROC-AUC.\n\n"
        "Beneath the classifier, three specialized AI modules enrich clinical utility: UltrasoundFollicleAnalyzer performs automated ovarian follicle detection; "
        "LongitudinalForecaster and CycleForecaster model menstrual phase transitions and next-menses survival horizons; "
        "and PCODComplicationsAndHealingEngine tracks cardiometabolic complications and remission trajectories over time."
    ))


def build_slide_10(b: DeckBuilder):
    slide = b.new_slide("bg_standard")
    b.add_header(
        slide, 10, "09 • EXPLAINABLE AI (XAI 2.0)",
        "Transparent Decisions, Recourse & Biological Simulation",
        "Moving beyond opaque risk scores to auditable feature attribution, actionable recourse, and hormone ODEs.",
        accent_hex=HEX_VIOLET_SOFT,
    )

    cards = [
        ("SHAP Feature Attribution", "XAIExplainer", HEX_CYAN,
         "Pinpoints exact symptoms, wearable vitals, or lab biomarkers driving an individual's risk estimate.",
         [("Cycle Irregularity", "+0.28", HEX_CORAL, 0.88), ("Follicle Count", "+0.22", HEX_AMBER, 0.72), ("Regular Exercise", "-0.11", HEX_EMERALD, 0.44)]),
        ("DiCE Counterfactual Recourse", "CounterfactualRecourseEngine", HEX_EMERALD,
         "Computes minimal, realistic lifestyle or clinical shifts that reliably move risk downward.",
         [("BMI  28.4 → 25.9", "-14% Risk", HEX_EMERALD, 0.78), ("HRV  +9 ms", "-8% Risk", HEX_CYAN, 0.56)]),
        ("Hormonal Neural ODE", "HormonalNeuralODE", HEX_VIOLET_SOFT,
         "Biology-informed simulation of LH, FSH, Estrogen, Progesterone, and insulin-androgen feedback across weeks.",
         [("LH / FSH Ratio", "2.6 → 1.7", HEX_VIOLET_SOFT, 0.74), ("Insulin-Androgen Loop", "28-Day ODE", HEX_CYAN, 0.68)]),
        ("Automated Lab Report OCR", "LabReportOCRParser", HEX_CYAN,
         "Extracts structured endocrine biomarkers directly from uploaded PDFs or images with clinical sanity checks.",
         [("AMH • LH • FSH • TSH", "Unit-Checked", HEX_CYAN, 0.84), ("Range Sanity Guard", "OCR_LAB Tag", HEX_EMERALD, 0.66)]),
    ]

    for i, (title, sym, col, desc, bars) in enumerate(cards):
        c_idx = i % 2
        r_idx = i // 2
        cx = 0.65 + c_idx * 6.16
        cy = 1.70 + r_idx * 2.58
        cw = 5.87
        ch = 2.36
        b.add_glass_card(slide, cx, cy, cw, ch, accent_hex=col, alpha=86, top_bar=True)
        b.add_text(slide, cx + 0.24, cy + 0.20, 3.25, 0.36, title, size=15.0, bold=True, color=HEX_WHITE, font=FONT_HEADING)
        b.add_pill(slide, cx + 3.55, cy + 0.20, 2.08, 0.28, sym, col, HEX_GLASS_DEEP, size=7.6)
        b.add_text(slide, cx + 0.24, cy + 0.64, cw - 0.48, 0.56, desc, size=11.0, color=HEX_BODY, line_spacing=1.20)

        # Crisp micro-visual telemetry rows inside each card
        base_y = cy + 1.28
        row_step = 0.32 if len(bars) == 3 else 0.44
        for j, (blbl, bval, bcol, ratio) in enumerate(bars):
            by = base_y + j * row_step
            b.add_text(slide, cx + 0.24, by, 1.95, 0.24, blbl, size=9.2, bold=True, color=HEX_BODY, font=FONT_MONO)
            # Track
            track = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(cx + 2.26), Inches(by + 0.05), Inches(2.22), Inches(0.14))
            track.adjustments[0] = 0.45
            set_fill_alpha(track, HEX_GLASS_DEEP, 92)
            set_no_border(track)
            # Active bar
            fill_b = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(cx + 2.26), Inches(by + 0.05), Inches(2.22 * ratio), Inches(0.14))
            fill_b.adjustments[0] = 0.45
            set_fill_alpha(fill_b, bcol, 92)
            set_no_border(fill_b)
            b.add_text(slide, cx + 4.56, by, 1.08, 0.24, bval, size=9.2, bold=True, color=bcol, font=FONT_MONO, align=PP_ALIGN.RIGHT)

    b.add_notes(slide, (
        "Clinicians and patients deserve far more than an unexplained probability score. ENDO-TWIN NEXUS implements XAI 2.0 across four integrated engines.\n\n"
        "First, XAIExplainer computes SHAP feature attributions showing exactly which symptoms, vitals, or lab values pushed an individual estimate up or down.\n"
        "Second, CounterfactualRecourseEngine uses DiCE-style counterfactuals to answer 'what minimal, realistic changes would lower my risk?'\n"
        "Third, HormonalNeuralODE provides biology-informed continuous-time simulation of LH, FSH, estrogen, progesterone, and insulin-androgen feedback loops over multi-week horizons.\n"
        "Fourth, LabReportOCRParser automates lab entry from uploaded reports while applying physiological sanity bounds and attaching an OCR_LAB provenance tag."
    ))


def build_slide_11(b: DeckBuilder):
    slide = b.new_slide("bg_data")
    b.add_header(
        slide, 11, "10 • CLINICAL VALIDATION PROTOCOL",
        "Honest ML Validation: Leakage-Free Protocol",
        "Strict real-patient cohort discipline with zero synthetic contamination and mandatory 4-gate clinical checks.",
        accent_hex=HEX_EMERALD,
    )

    # Top Row: 3 Big KPI Stat Cards
    kpis = [
        ("N = 541", "Real Clinical Patients", "177 PCOS+  •  364 PCOS−  •  32.7% prev.", HEX_CYAN),
        ("5 × 5 = 25", "Repeated Stratified CV Folds", "Zero data leakage across every split", HEX_VIOLET_SOFT),
        ("1,000×", "Bootstrap Resamples", "95% confidence intervals on every metric", HEX_EMERALD),
    ]
    for i, (val, lbl, sub, col) in enumerate(kpis):
        kx = 0.65 + i * 4.10
        ky = 1.68
        b.add_glass_card(slide, kx, ky, 3.82, 1.66, accent_hex=col, alpha=88, top_bar=True)
        b.add_text(slide, kx + 0.22, ky + 0.20, 3.38, 0.62, val, size=34, bold=True, color=col, font=FONT_MONO)
        b.add_text(slide, kx + 0.22, ky + 0.90, 3.38, 0.30, lbl, size=13.5, bold=True, color=HEX_WHITE, font=FONT_HEADING)
        b.add_text(slide, kx + 0.22, ky + 1.24, 3.38, 0.28, sub, size=9.8, color=HEX_BODY, font=FONT_MONO)

    # Bottom Left: Strictly Isolated Training-Fold Pipeline
    b.add_glass_card(slide, 0.65, 3.58, 6.12, 3.20, accent_hex=HEX_CYAN, alpha=86, top_bar=True)
    b.add_text(slide, 0.88, 3.74, 5.65, 0.36, "Zero-Leakage Pipeline Discipline", size=15.0, bold=True, color=HEX_WHITE, font=FONT_HEADING)
    b.add_bullets(slide, 0.88, 4.18, 5.65, 1.72, [
        ("Real Cohort Only", "Zero synthetic rows allowed inside evaluation splits."),
        ("Fold-Internal Fit", "Imputation, scaling, tuning & calibration fit strictly on train folds."),
        ("Calibrated Posteriors", "Nested sigmoid/isotonic probability calibration per fold."),
    ], bullet_color=HEX_CYAN, size=11.2, space_after=8.0)

    # Mini pipeline chips
    p_steps = ["Impute", "Scale", "Tune", "Calibrate", "OOF Eval"]
    for idx, ps in enumerate(p_steps):
        px = 0.88 + idx * 1.15
        b.add_pill(slide, px, 6.18, 1.04, 0.34, ps, HEX_EMERALD if idx == 4 else HEX_CYAN, HEX_GLASS_DEEP, size=8.2)

    # Bottom Right: 4-Gate PASS Verdict Checklist
    b.add_glass_card(slide, 7.00, 3.58, 5.68, 3.20, accent_hex=HEX_EMERALD, fill_hex=HEX_GLASS_DEEP, alpha=92, top_bar=True)
    b.add_text(slide, 7.24, 3.74, 3.70, 0.36, "Mandatory 4-Gate PASS Verdict", size=15.0, bold=True, color=HEX_WHITE, font=FONT_HEADING)
    b.add_pill(slide, 11.18, 3.74, 1.28, 0.30, "ALL 4 REQ", HEX_EMERALD, HEX_GLASS, size=8.5, solid=True)

    gates = [
        ("Gate 1 • Discrimination", "ROC-AUC  ≥  0.75"),
        ("Gate 2 • High-Spec Recall", "Sens @ 90% Spec  ≥  0.60"),
        ("Gate 3 • Calibration Error", "ECE  ≤  0.10"),
        ("Gate 4 • Lower CI Floor", "ROC-AUC 95% CI Low  >  0.70"),
    ]
    for idx, (glbl, gthr) in enumerate(gates):
        gy = 4.24 + idx * 0.59
        b.add_glass_card(slide, 7.24, gy, 5.20, 0.48, accent_hex=HEX_EMERALD, fill_hex=HEX_GLASS, alpha=88,
                         radius=0.14, top_bar=False, left_bar=True)
        b.add_text(slide, 7.42, gy + 0.10, 2.25, 0.28, f"✓  {glbl}", size=10.2, bold=True, color=HEX_WHITE, valign=MSO_ANCHOR.MIDDLE)
        b.add_text(slide, 9.66, gy + 0.10, 2.66, 0.28, gthr, size=9.8, bold=True, color=HEX_EMERALD,
                   font=FONT_MONO, align=PP_ALIGN.RIGHT, valign=MSO_ANCHOR.MIDDLE)

    b.add_notes(slide, (
        "In Version 10.0, we replaced optimistic single-split metrics with a strict, leakage-free clinical validation suite in honest_eval.py.\n\n"
        "Every benchmark runs on N = 541 real clinical patients — 177 PCOS positive and 364 negative, a 32.7% cohort prevalence — with zero synthetic contamination.\n"
        "We execute Repeated Stratified 5x5 Cross-Validation for 25 out-of-fold splits. All imputation, scaling, hyperparameter tuning, and sigmoid or isotonic calibration "
        "happen strictly inside each training fold, and we report 1,000-iteration bootstrap 95% confidence intervals on every metric.\n\n"
        "Raw accuracy alone is never accepted. A model only earns a PASS verdict if it clears all four clinical gates simultaneously: "
        "ROC-AUC at least 0.75, Sensitivity at 90% Specificity at least 0.60, Expected Calibration Error at most 0.10, and ROC-AUC lower 95% CI above 0.70."
    ))


def build_slide_12(b: DeckBuilder):
    slide = b.new_slide("bg_data")
    b.add_header(
        slide, 12, "11 • VERIFIED BENCHMARK RESULTS",
        "Tier A, Tier B & Tier C Clinical Performance",
        "Soft-voting calibrated ensembles pass all four clinical gates across every screening tier (N = 541, 5×5 CV).",
        accent_hex=HEX_EMERALD,
    )

    # Left Side (6.20" wide): Clean Benchmark Table + Key Takeaway Callout
    # Table Header
    b.add_glass_card(slide, 0.65, 1.70, 6.22, 0.44, fill_hex=HEX_GLASS_DEEP, alpha=95, radius=0.14, top_bar=False,
                     border_hex=HEX_CYAN, border_alpha=55)
    cols = [("TIER", 0.78, 1.38), ("ROC-AUC (95% CI)", 2.16, 1.56), ("PR-AUC", 3.74, 0.78),
            ("SENS@90", 4.54, 0.80), ("ECE", 5.36, 0.66), ("GATE", 6.04, 0.74)]
    for chdr, cx, cw in cols:
        b.add_text(slide, cx, 1.78, cw, 0.28, chdr, size=8.0, bold=True, color=HEX_CYAN, font=FONT_MONO,
                   align=PP_ALIGN.CENTER if cx > 2.0 else PP_ALIGN.LEFT)

    bench_rows = [
        ("Tier A", "Wearable + Sx (15)", "0.8842", "(0.871–0.898)", "0.7890", "0.6994", "0.0318", HEX_CYAN),
        ("Tier B", "+ Lab Panel (22)", "0.8844", "(0.870–0.898)", "0.7801", "0.6734", "0.0410", HEX_VIOLET_SOFT),
        ("Tier C", "+ Ultrasound (25)", "0.9569", "(0.949–0.965)", "0.9248", "0.8859", "0.0411", HEX_EMERALD),
    ]
    for i, (tname, tsub, auc, ci, pr, sens, ece, tcol) in enumerate(bench_rows):
        ry = 2.26 + i * 1.06
        b.add_glass_card(slide, 0.65, ry, 6.22, 0.94, accent_hex=tcol, fill_hex=HEX_GLASS, alpha=88,
                         radius=0.10, top_bar=False, left_bar=True)
        b.add_text(slide, 0.82, ry + 0.14, 1.38, 0.30, tname, size=13.0, bold=True, color=HEX_WHITE, font=FONT_HEADING)
        b.add_text(slide, 0.82, ry + 0.48, 1.44, 0.26, tsub, size=8.4, color=HEX_MUTED)
        b.add_text(slide, 2.16, ry + 0.15, 1.56, 0.30, auc, size=13.5, bold=True, color=tcol, font=FONT_MONO, align=PP_ALIGN.CENTER)
        b.add_text(slide, 2.16, ry + 0.48, 1.56, 0.24, ci, size=8.0, color=HEX_MUTED, font=FONT_MONO, align=PP_ALIGN.CENTER)
        b.add_text(slide, 3.74, ry + 0.28, 0.78, 0.32, pr, size=10.2, bold=True, color=HEX_BODY, font=FONT_MONO, align=PP_ALIGN.CENTER)
        b.add_text(slide, 4.54, ry + 0.28, 0.80, 0.32, sens, size=10.2, bold=True, color=HEX_BODY, font=FONT_MONO, align=PP_ALIGN.CENTER)
        b.add_text(slide, 5.36, ry + 0.28, 0.66, 0.32, ece, size=10.2, bold=True, color=HEX_EMERALD, font=FONT_MONO, align=PP_ALIGN.CENTER)
        b.add_pill(slide, 6.08, ry + 0.30, 0.66, 0.32, "PASS", HEX_EMERALD, HEX_GLASS_DEEP, size=8.5, solid=True)

    # Bottom-Left Key Takeaway Callout
    b.add_glass_card(slide, 0.65, 5.52, 6.22, 1.24, accent_hex=HEX_CYAN, fill_hex=HEX_GLASS_DEEP, alpha=92,
                     radius=0.10, top_bar=False, left_bar=True)
    b.add_text(slide, 0.90, 5.64, 5.75, 0.26, "KEY CLINICAL TAKEAWAY", size=9.0, bold=True, color=HEX_CYAN, font=FONT_MONO)
    b.add_text(
        slide, 0.90, 5.94, 5.75, 0.72,
        "Even Tier A (zero blood draws, zero ultrasound) achieves 0.8842 ROC-AUC with 0.0318 calibration error — enabling accessible early triage.",
        size=11.4, bold=True, color=HEX_WHITE, line_spacing=1.22,
    )

    # Right Side (5.60" wide): High-DPI Benchmark Grouped Bar Chart
    b.add_glass_card(slide, 7.06, 1.70, 5.62, 5.06, accent_hex=HEX_CYAN, fill_hex="121A2B", alpha=95, top_bar=True)
    b.add_text(slide, 7.26, 1.84, 5.20, 0.32, "Multi-Tier Performance & 95% Bootstrap CIs", size=13.5, bold=True,
               color=HEX_WHITE, font=FONT_HEADING)
    slide.shapes.add_picture(str(b.assets["s12_benchmark_chart"]), Inches(7.16), Inches(2.26), width=Inches(5.42), height=Inches(3.48))
    b.add_text(
        slide, 7.26, 5.90, 5.22, 0.70,
        "Brier Score: Tier A 0.1242 • Tier B 0.1273 • Tier C 0.0724\nNPV @ 10% Prevalence: Tier A 95.9% • Tier C 98.0%",
        size=9.5, bold=True, color=HEX_MUTED, font=FONT_MONO, align=PP_ALIGN.CENTER, line_spacing=1.35,
    )

    b.add_notes(slide, (
        "Here are our verified, out-of-fold benchmark results from honest_eval.json across all three screening tiers.\n\n"
        "Tier A uses just 15 wearable-feasible and symptom features — zero blood draws and zero ultrasound — yet achieves 0.8842 ROC-AUC "
        "(95% CI 0.871 to 0.898), 0.7890 PR-AUC, 69.9% sensitivity at 90% specificity, and an exceptionally tight 0.0318 Expected Calibration Error.\n"
        "Tier B adds 7 lab biomarkers (22 features total), sustaining 0.8844 ROC-AUC and passing all four clinical gates.\n"
        "Tier C adds ultrasound morphology (25 features total), jumping to 0.9569 ROC-AUC (95% CI 0.949 to 0.965), 0.9248 PR-AUC, "
        "88.6% sensitivity at 90% specificity, and 0.0411 ECE.\n\n"
        "The biggest takeaway: Tier A delivers high-precision screening accessibility before a patient ever reaches an imaging suite."
    ))


def build_slide_13(b: DeckBuilder):
    slide = b.new_slide("bg_data")
    b.add_header(
        slide, 13, "12 • UNCERTAINTY & CALIBRATION",
        "Knowing When to Trust — and When to Abstain",
        "Calibrated probabilities, conformal prediction sets, and automated insufficient-data abstention prevent overconfident errors.",
        accent_hex=HEX_EMERALD,
    )

    # Left: High-DPI Calibration & Conformal Abstain Plot
    b.add_glass_card(slide, 0.65, 1.68, 6.26, 5.10, accent_hex=HEX_EMERALD, fill_hex="121A2B", alpha=95, top_bar=True)
    slide.shapes.add_picture(str(b.assets["s13_calibration_plot"]), Inches(0.82), Inches(1.82), width=Inches(5.92), height=Inches(4.60))
    b.add_text(slide, 0.85, 6.46, 5.86, 0.24,
               "Sigmoid calibration fit strictly inside CV training folds (25/25 folds)",
               size=8.8, color=HEX_MUTED, font=FONT_MONO, align=PP_ALIGN.CENTER)

    # Right: 3 Crisp Stacked Mechanism Cards
    mechs = [
        ("01 • CALIBRATION", "Tight Probability Calibration", HEX_CYAN, "ECE = 0.0318",
         "Soft-voting ensembles hit ECE = 0.0318 (Tier A) and 0.0411 (Tier C), aligning predicted probabilities closely with true clinical risk."),
        ("02 • CONFORMAL SETS", "MAPIE Conformal Prediction", HEX_EMERALD, "ConformalClinicalClassifier",
         "Produces statistically valid prediction sets with finite-sample coverage guarantees — quantifying ambiguity on borderline cases."),
        ("03 • SAFETY GATE", "Insufficient-Data Abstain Gate", HEX_AMBER, "AUTO-ABSTAIN",
         "Automatically abstains and prompts for missing biomarkers or vitals whenever data completeness falls below safe screening thresholds."),
    ]
    for i, (eyeb, title, col, badge, desc) in enumerate(mechs):
        my = 1.68 + i * 1.76
        b.add_glass_card(slide, 7.14, my, 5.54, 1.58, accent_hex=col, alpha=88, top_bar=False, left_bar=True)
        b.add_text(slide, 7.38, my + 0.14, 2.30, 0.24, eyeb, size=8.5, bold=True, color=col, font=FONT_MONO)
        pw = 2.48 if len(badge) > 15 else 1.55
        b.add_pill(slide, 12.48 - pw, my + 0.12, pw, 0.28, badge, col, HEX_GLASS_DEEP, size=7.8)
        b.add_text(slide, 7.38, my + 0.44, 5.06, 0.34, title, size=14.5, bold=True, color=HEX_WHITE, font=FONT_HEADING)
        b.add_text(slide, 7.38, my + 0.82, 5.06, 0.66, desc, size=10.8, color=HEX_BODY, line_spacing=1.20)

    b.add_notes(slide, (
        "High discrimination means very little in healthcare if a model is poorly calibrated or blindly predicts on incomplete data.\n\n"
        "On the left, our reliability diagram shows how closely both Tier A (ECE 0.0318) and Tier C (ECE 0.0411) track the ideal diagonal — "
        "comfortably below our 0.10 clinical gate. That means when the twin outputs a 70% screening estimate, roughly 70% of comparable real patients are positive.\n\n"
        "Around the decision boundary, our ConformalClinicalClassifier powered by MAPIE wraps predictions in coverage-guaranteed sets. "
        "And whenever critical inputs are missing, our insufficient-data abstain gate refuses to guess — instead explicitly requesting the missing measurements."
    ))


def build_slide_14(b: DeckBuilder):
    slide = b.new_slide("bg_standard")
    b.add_header(
        slide, 14, "13 • MULTI-PLATFORM ECOSYSTEM",
        "Unified Software Across Desktop, Mobile & Web",
        "Five purpose-built interfaces serve patients, clinicians, and ML researchers from one shared local-first core.",
        accent_hex=HEX_CYAN,
    )

    platforms = [
        ("01", "Patient Workstation", "Python • PySide6 • pyqtgraph", HEX_CYAN,
         "5 isolated disease tabs, live ESP32-S3 telemetry graphs, AI upgrade cards, cycle tracker & personal twin."),
        ("02", "Doctor Workstation", "Python • PySide6", HEX_VIOLET_SOFT,
         "Multi-patient switcher, 10-Min Wear Diagnostic Hub, ultrasound follicle CV analyzer & PDF dossier export."),
        ("03", "Model Trainer Studio", "PySide6 • scikit-learn", HEX_EMERALD,
         "In-app real dataset validation, model training, calibration plots, gate audits & clinical simulator."),
        ("04", "Android Patient & Doctor Apps", "Kotlin • Jetpack Compose • Room", HEX_CYAN,
         "BLE GATT ESP32-S3 wearable recorder, Wi-Fi TCP bridge & 3-day longitudinal study sync."),
        ("05", "Patient Web Portal", "Local HTML / CSS / JS", HEX_VIOLET_SOFT,
         "Lightweight browser dashboard and interactive disease-branch patient education portal."),
    ]

    for i, (num, pname, stack, col, desc) in enumerate(platforms):
        py = 1.70 + i * 1.02
        b.add_glass_card(slide, 0.65, py, 12.03, 0.88, accent_hex=col, fill_hex=HEX_GLASS if i % 2 == 0 else HEX_GLASS_DEEP,
                         alpha=88, radius=0.10, top_bar=False, left_bar=True)
        b.add_pill(slide, 0.88, py + 0.28, 0.46, 0.32, num, col, HEX_GLASS_DEEP, size=9.0, solid=True)
        b.add_text(slide, 1.48, py + 0.14, 3.30, 0.32, pname, size=14.0, bold=True, color=HEX_WHITE, font=FONT_HEADING)
        b.add_pill(slide, 1.48, py + 0.49, 2.86, 0.26, stack, col, HEX_GLASS_DEEP, size=7.8)
        b.add_text(slide, 4.92, py + 0.16, 7.52, 0.56, desc, size=11.4, color=HEX_BODY,
                   valign=MSO_ANCHOR.MIDDLE, line_spacing=1.20)

    b.add_notes(slide, (
        "ENDO-TWIN NEXUS is a complete multi-platform ecosystem rather than a single notebook script.\n\n"
        "On desktop, PySide6 powers three dedicated workstations: the Patient Workstation with all five disease tabs and live ESP32-S3 pyqtgraph waveforms; "
        "the Doctor Workstation featuring a multi-patient switcher, our 10-Min Wear Diagnostic Hub, ultrasound follicle analysis, and PDF dossier export; "
        "and the Model Trainer Studio for in-app training, calibration inspection, and simulation.\n\n"
        "On mobile, our native Kotlin Jetpack Compose Android apps connect over BLE GATT to the ESP32-S3 wearable, bridge Wi-Fi TCP telemetry, "
        "and synchronize 3-day field studies locally via Room — complemented by a lightweight local HTML/CSS/JS Patient Web Portal."
    ))


def build_slide_15(b: DeckBuilder):
    slide = b.new_slide("bg_standard")
    b.add_header(
        slide, 15, "14 • PRIVACY, SECURITY & INTEROP",
        "Local-First Privacy, Security & HL7 FHIR R4",
        "Zero mandatory cloud dependency — combining strict patient isolation with standards-based EHR portability.",
        accent_hex=HEX_EMERALD,
    )

    # Top Sovereign Strip
    b.add_glass_card(slide, 0.65, 1.66, 12.03, 0.54, accent_hex=HEX_EMERALD, fill_hex=HEX_GLASS_DEEP, alpha=92,
                     radius=0.14, top_bar=False, left_bar=True)
    b.add_text(
        slide, 0.90, 1.77, 11.55, 0.32,
        "SOVEREIGN LOCAL-FIRST ARCHITECTURE  •  All personal telemetry, twin baselines & dossiers reside locally under user control",
        size=10.6, bold=True, color=HEX_EMERALD, font=FONT_MONO, valign=MSO_ANCHOR.MIDDLE,
    )

    cards = [
        ("shield", "Strict Patient Isolation", "patient_id Scoped", HEX_CYAN,
         "Every database query, personal baseline, and branch store is scoped strictly to a single patient_id — ensuring zero cross-patient leakage."),
        ("lock", "Defense-in-Depth Security", "RBAC + AuditLogger", HEX_VIOLET_SOFT,
         "Local-first SQLite hardened with AuthManager, cryptography-backed EncryptionManager, role-based access control, and immutable audit logs."),
        ("fhir", "HL7 FHIR R4 Export", "FHIRExporter", HEX_EMERALD,
         "Exports standards-compliant FHIR R4 Patient, Observation, and DiagnosticReport bundles ready for modern clinical EHR workflows."),
        ("doc", "Portable Clinical Dossiers", "SHA-Hashed PDF + QR", HEX_CYAN,
         "Generates tamper-evident SHA-hashed multi-page PDF clinical reports, publication-grade charts, and offline QR summary codes."),
    ]
    for i, (icon, title, pill, col, desc) in enumerate(cards):
        c_idx = i % 2
        r_idx = i // 2
        cx = 0.65 + c_idx * 6.16
        cy = 2.40 + r_idx * 2.24
        b.add_glass_card(slide, cx, cy, 5.87, 2.04, accent_hex=col, alpha=86, top_bar=True)
        b.add_icon(slide, icon, cx + 0.26, cy + 0.30, 0.60)
        b.add_text(slide, cx + 1.02, cy + 0.28, 3.10, 0.36, title, size=15.0, bold=True, color=HEX_WHITE, font=FONT_HEADING)
        b.add_pill(slide, cx + 4.18, cy + 0.28, 1.48, 0.28, pill, col, HEX_GLASS_DEEP, size=8.0)
        b.add_text(slide, cx + 1.02, cy + 0.78, 4.62, 1.08, desc, size=11.4, color=HEX_BODY, line_spacing=1.24)

    b.add_notes(slide, (
        "Reproductive and endocrine records are among the most sensitive health data a person owns. "
        "That is why ENDO-TWIN NEXUS is local-first by default with zero mandatory cloud upload.\n\n"
        "First, every SQLite query, personal twin baseline, and branch store is strictly scoped to a single patient_id — verified by dedicated multi-patient isolation tests.\n"
        "Second, defense-in-depth security layers AuthManager, cryptography-backed EncryptionManager, role-based access control, and an immutable AuditLogger.\n"
        "Third, when a patient chooses to share records with a physician, FHIRExporter packages structured HL7 FHIR R4 bundles for modern EHR workflows, "
        "alongside SHA-hashed PDF clinical dossiers and offline QR summary codes."
    ))


def build_slide_16(b: DeckBuilder):
    slide = b.new_slide("bg_data")
    b.add_header(
        slide, 16, "15 • ENGINEERING RIGOR",
        "Verified by 38 Automated Test Suites",
        "Continuous pytest verification locks down clinical honesty, patient isolation, packet CRC integrity, and UI flows.",
        accent_hex=HEX_EMERALD,
        right_badge=("38 SUITES", "PYTEST VERIFIED"),
    )

    # Header bar
    b.add_glass_card(slide, 0.65, 1.66, 12.03, 0.44, fill_hex=HEX_GLASS_DEEP, alpha=95, radius=0.14, top_bar=False,
                     border_hex=HEX_EMERALD, border_alpha=60)
    b.add_text(slide, 0.90, 1.74, 2.15, 0.28, "TEST DOMAIN", size=9.2, bold=True, color=HEX_EMERALD, font=FONT_MONO)
    b.add_text(slide, 3.16, 1.74, 4.95, 0.28, "REPRESENTATIVE PYTEST SUITES", size=9.2, bold=True, color=HEX_EMERALD, font=FONT_MONO)
    b.add_text(slide, 8.26, 1.74, 4.25, 0.28, "VERIFIED SYSTEM INVARIANTS", size=9.2, bold=True, color=HEX_EMERALD, font=FONT_MONO)

    suites = [
        ("ML & Honest Eval", HEX_CYAN,
         "test_honest_evaluation, test_disease_branches,\ntest_ai_model_upgrades_v95",
         "Leakage-free CV, 4-gate calibration, Neural ODE & DiCE"),
        ("Patient Isolation", HEX_VIOLET_SOFT,
         "test_multi_patient_isolation,\ntest_endo_twin_isolation, test_personal_twin",
         "Zero cross-patient data or baseline contamination"),
        ("Hardware Honesty", HEX_EMERALD,
         "test_hardware_honesty_and_auto_sync,\ntest_esp32s3_cp2_compatibility",
         "$CP3/$CP2 CRC integrity & zero fabricated readings"),
        ("Security & Interop", HEX_CYAN,
         "test_security, test_database,\ntest_fhir_exporter, test_i18n_translator",
         "RBAC, encryption, immutable audit logs & FHIR R4"),
        ("Desktop & Web UI", HEX_VIOLET_SOFT,
         "test_all_disease_tabs_verification,\ntest_doctor_workstation_and_10min_wear",
         "End-to-end UI rendering & 10-min wear workflow"),
    ]

    for i, (dom, col, files, inv) in enumerate(suites):
        ry = 2.22 + i * 0.90
        bg = HEX_GLASS if i % 2 == 0 else HEX_GLASS_DEEP
        b.add_glass_card(slide, 0.65, ry, 12.03, 0.78, accent_hex=col, fill_hex=bg, alpha=88,
                         radius=0.10, top_bar=False, left_bar=True, border_hex=HEX_BORDER, border_alpha=55)
        b.add_text(slide, 0.90, ry + 0.20, 2.15, 0.36, dom, size=12.8, bold=True, color=HEX_WHITE,
                   font=FONT_HEADING, valign=MSO_ANCHOR.MIDDLE)
        b.add_text(slide, 3.16, ry + 0.11, 4.95, 0.56, files, size=9.2, bold=True, color=col,
                   font=FONT_MONO, valign=MSO_ANCHOR.MIDDLE, line_spacing=1.24)
        b.add_text(slide, 8.26, ry + 0.14, 3.50, 0.50, inv, size=10.6, color=HEX_BODY, valign=MSO_ANCHOR.MIDDLE)
        b.add_pill(slide, 11.84, ry + 0.23, 0.68, 0.32, "PASS", HEX_EMERALD, HEX_GLASS_DEEP, size=8.5, solid=True)

    b.add_notes(slide, (
        "Clinical software demands engineering discipline that can be audited automatically.\n\n"
        "ENDO-TWIN NEXUS is protected by 38 automated pytest suites across five critical domains:\n"
        "- ML & Honest Eval verifies leakage-free cross-validation, calibration gates, Neural ODEs, and DiCE recourse.\n"
        "- Patient Isolation verifies zero cross-patient data or personal-baseline contamination.\n"
        "- Hardware Honesty verifies ESP32-S3 packet CRC integrity and guarantees zero fabricated telemetry when hardware is disconnected.\n"
        "- Security & Interop validates RBAC, encryption, audit logging, i18n, and HL7 FHIR R4 schemas.\n"
        "- Desktop & Web UI verifies all five disease tabs and the Doctor Workstation 10-minute wear diagnostic workflow."
    ))


def build_slide_17(b: DeckBuilder):
    slide = b.new_slide("bg_standard")
    b.add_header(
        slide, 17, "16 • CLINICAL HONESTY & ETHICS",
        "Responsible Boundaries & Known Limitations",
        "Scientific credibility means clearly stating what the system does — and what it must never claim.",
        accent_hex=HEX_AMBER,
    )

    # Top Governance Banner
    b.add_glass_card(slide, 0.65, 1.66, 12.03, 0.54, accent_hex=HEX_AMBER, fill_hex=HEX_GLASS_DEEP, alpha=92,
                     radius=0.14, top_bar=False, left_bar=True)
    b.add_text(
        slide, 0.90, 1.77, 11.55, 0.32,
        "SCIENTIFIC TRANSPARENCY COMMITMENT  •  Honest framing protects patients and accelerates clinical translation",
        size=10.4, bold=True, color=HEX_AMBER, font=FONT_MONO, valign=MSO_ANCHOR.MIDDLE,
    )

    boundaries = [
        ("alert", "Not a Medical Device", "RESEARCH PROTOTYPE", HEX_AMBER,
         "Outputs are strictly research risk-screening estimates designed to support — never replace — licensed clinicians or formal diagnosis."),
        ("cohort", "Cohort Generalizability", "EXTERNAL VALIDATION", HEX_CYAN,
         "Current benchmarks evaluate a 541-patient public cohort; prospective multi-center, multi-ethnic external validation is the essential next step."),
        ("pulse", "Wearable Sensor Constraints", "QUALITY-GATED DSP", HEX_VIOLET_SOFT,
         "Optical PPG and GSR remain sensitive to motion and peripheral perfusion; strict SNR gating and abstain logic mitigate false alarms."),
        ("human", "Human-in-the-Loop Design", "EXPLAINABLE TRIAGE", HEX_EMERALD,
         "Every alert surfaces probability calibration, conformal uncertainty bounds, SHAP drivers, and clear clinical follow-up recommendations."),
    ]
    for i, (icon, title, badge, col, desc) in enumerate(boundaries):
        c_idx = i % 2
        r_idx = i // 2
        cx = 0.65 + c_idx * 6.16
        cy = 2.40 + r_idx * 2.24
        b.add_glass_card(slide, cx, cy, 5.87, 2.04, accent_hex=col, alpha=86, top_bar=True)
        b.add_icon(slide, icon, cx + 0.26, cy + 0.30, 0.60)
        b.add_text(slide, cx + 1.00, cy + 0.26, 3.08, 0.38, title, size=14.0, bold=True, color=HEX_WHITE, font=FONT_HEADING)
        b.add_pill(slide, cx + 4.10, cy + 0.26, 1.58, 0.28, badge, col, HEX_GLASS_DEEP, size=7.2)
        b.add_text(slide, cx + 1.00, cy + 0.78, 4.64, 1.08, desc, size=11.4, color=HEX_BODY, line_spacing=1.24)

    b.add_notes(slide, (
        "Responsible medical AI is defined as much by its guardrails as by its AUC score.\n\n"
        "First, ENDO-TWIN NEXUS is explicitly NOT a medical device. Every screen, report, and PDF states that outputs are research screening estimates to assist clinicians.\n"
        "Second, we are transparent about dataset scope: our verified V10.0 benchmark runs on 541 real patients from a public clinical cohort, "
        "so prospective multi-center and multi-ethnic external validation is our top scientific priority.\n"
        "Third, PPG and GSR sensors inherently face motion and skin-perfusion artifacts, which is why SNR gating and abstain logic sit ahead of every prediction.\n"
        "Fourth, our human-in-the-loop design always presents uncertainty bounds and SHAP evidence rather than opaque binary verdicts."
    ))


def build_slide_18_cloud(b: DeckBuilder):
    slide = b.new_slide("bg_standard")
    b.add_header(
        slide, 18, "17 • LIVE CLOUD SYNC & REMOTE DOCTOR",
        "Cloud Sync, Remote Doctor Mode & Live Gemini AI",
        "Connecting home patients, far-away clinic doctors, and interactive Gemini guidance with strict isolation.",
        accent_hex=HEX_CYAN,
    )

    cards = [
        (0.65, HEX_CYAN, "RENDER CLOUD SYNC SERVER", "Zero-Dep Python + SQLite", [
            ("Salted Auth", "PBKDF2-SHA256 username/password + Bearer tokens."),
            ("Patient Isolation", "Patients read only their own twin; 403 on cross-access."),
            ("Server Compute", "5-branch screening using PC self-learned Z-scores."),
        ]),
        (4.75, HEX_EMERALD, "REMOTE DOCTOR WORKSTATION", "Zero-USB Cloud Mode", [
            ("Cloud Remote Start", "Open Cloud Remote mode with no local hardware."),
            ("Linked Patient Roster", "View Patient IDs, baselines & live mobile vitals."),
            ("PC Onboarding Tab 5", "Set login once during self-learned profile setup."),
        ]),
        (8.85, HEX_VIOLET_SOFT, "LIVE GEMINI SHOWCASE", "Vercel Serverless Proxy", [
            ("Secret-Safe API", "Serverless /api/chat proxy keeps API key off client."),
            ("Gemini 3.5 Flash-Lite", "Grounded in clinical honesty & Rotterdam 2023."),
            ("Offline Fallback", "Automatic in-browser 10K-QA TF-IDF ML twin."),
        ]),
    ]
    for cx, col, eyebrow, title, bullets in cards:
        b.add_glass_card(slide, cx, 1.85, 3.82, 4.72, accent_hex=col, alpha=88, top_bar=True)
        b.add_pill(slide, cx + 0.22, 2.05, 3.38, 0.34, eyebrow, col, HEX_GLASS_DEEP, size=8.6, solid=False)
        b.add_text(slide, cx + 0.22, 2.52, 3.38, 0.42, title, size=15.5, bold=True, color=HEX_WHITE, font=FONT_HEADING)
        b.add_bullets(slide, cx + 0.22, 3.05, 3.38, 3.30, bullets, bullet_color=col, size=11.0, space_after=10.0)

    b.add_notes(slide, (
        "In V10.0, ENDO-TWIN NEXUS bridges the real-world gap between a patient at home and a clinician in a distant clinic.\n\n"
        "First, our isolated zero-dependency Cloud Sync and Server-Compute backend runs live on Render. It uses salted PBKDF2-SHA256 "
        "authentication and strict patient isolation so a patient login can never inspect another patient's records. When a patient "
        "creates a self-learned profile on PC, Tab 5 registers their username, password, optional doctor link, and self-learned baseline.\n\n"
        "Second, the Doctor Workstation now supports Cloud Remote Mode with zero USB hardware attached, letting remote clinicians inspect "
        "linked Patient IDs, baselines, server-computed 5-branch screenings, and live mobile BLE vitals with 15-second auto-refresh.\n\n"
        "Third, our public Lavender showcase website deploys free on Vercel with a secret-safe /api/chat Gemini proxy and automatic offline TF-IDF fallback."
    ))


def build_slide_19_android_ble(b: DeckBuilder):
    slide = b.new_slide("bg_standard")
    b.add_header(
        slide, 19, "18 • ANDROID V10.0 & 40 HZ REAL-HR BLE",
        "Native Android V10.0 App & Real 40 Hz ESP32-S3 BLE",
        "Full desktop parity in Kotlin + Jetpack Compose with zero fake data and real optical beat detection.",
        accent_hex=HEX_VIOLET_SOFT,
    )

    # Left card: Android V10.0 Native App
    b.add_glass_card(slide, 0.65, 1.85, 5.86, 4.72, accent_hex=HEX_VIOLET_SOFT, alpha=88, top_bar=True)
    b.add_pill(slide, 0.88, 2.05, 3.20, 0.34, "KOTLIN • JETPACK COMPOSE", HEX_VIOLET_SOFT, HEX_GLASS_DEEP, size=8.8)
    b.add_text(slide, 0.88, 2.50, 5.40, 0.42, "ENDO-TWIN NEXUS Patient APK (V10.0)", size=16.5, bold=True, color=HEX_WHITE, font=FONT_HEADING)
    b.add_bullets(slide, 0.88, 3.04, 5.40, 3.35, [
        ("Lavender & Pastel UI", "Velvet Dark & Pastel Light modes across 5 clean tabs."),
        ("5 Branches + ODE Sim", "PCOS, Endo, Thyroid, Diabetes, POTS + SHAP + Room SQLite."),
        ("28-Day Cycle & FHIR", "Interactive phase wheel, symptom logs & HL7 FHIR R4 export."),
        ("Cloud & Gemini Chat", "Logs in with PC credentials; auto-uploads real BLE vitals."),
    ], bullet_color=HEX_VIOLET_SOFT, size=11.0, space_after=9.0)

    # Right card: 40 Hz Real-HR ESP32-S3 BLE
    b.add_glass_card(slide, 6.82, 1.85, 5.86, 4.72, accent_hex=HEX_EMERALD, alpha=88, top_bar=True)
    b.add_pill(slide, 7.05, 2.05, 3.30, 0.34, "ESP32-S3 • 40 HZ BLE GATT", HEX_EMERALD, HEX_GLASS_DEEP, size=8.8)
    b.add_text(slide, 7.05, 2.50, 5.40, 0.42, "Zero-Fake-Data Optical Telemetry", size=16.5, bold=True, color=HEX_WHITE, font=FONT_HEADING)
    b.add_bullets(slide, 7.05, 3.04, 5.40, 3.35, [
        ("29-Byte NexusPacket", "128-byte MTU negotiation streams 40 Hz PPG cleanly."),
        ("Real MAX30102 HR/RR", "On-chip DC blocker + peak detector (40-190 BPM)."),
        ("Finger-Off Zeroing", "Reports 0 / — immediately when finger lifts; zero fake BPM."),
        ("Non-Blocking DS18B20", "Async 1-Wire temp + 1 Hz env notify prevent BLE stalls."),
    ], bullet_color=HEX_EMERALD, size=11.0, space_after=9.0)

    b.add_notes(slide, (
        "On mobile, we upgraded the native Kotlin and Jetpack Compose Patient App to V10.0 with full desktop feature parity.\n\n"
        "Patients get a modern Velvet Lavender Dark and Pastel Light interface with all five endocrine branches, SHAP drivers, "
        "an interactive 28-day hormonal simulator, 28-day cycle wheel, symptom logger, HL7 FHIR R4 bundle export, live Gemini AI chat "
        "through our Vercel proxy, and Cloud Sync login using the exact credentials created on PC.\n\n"
        "Crucially, we enforce strict real-data-only honesty: all synthetic demo waveforms and dummy defaults were removed from the APK. "
        "Our ESP32-S3 BLE firmware negotiates a 128-byte MTU for 29-byte NexusPackets at 40 Hz, runs non-blocking DS18B20 temperature "
        "conversions, and computes real live Heart Rate and RR intervals from MAX30102 optical peaks — immediately clearing HR to dash when no finger is touching the sensor."
    ))


def build_slide_18(b: DeckBuilder):
    slide = b.new_slide("bg_closing")
    b.add_header(
        slide, 20, "19 • ROADMAP & CLINICAL IMPACT",
        "From Prototype to Preventive Endocrine Care",
        "A clear three-phase translational path from verified V10.0 platform to accessible community screening.",
        accent_hex=HEX_CYAN,
    )

    # Horizontal connecting progression track line behind phase cards
    track = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(1.80), Inches(2.04), Inches(9.70), Inches(0.05))
    set_gradient_fill(track, HEX_EMERALD, HEX_VIOLET, angle_deg=0)
    set_no_border(track)

    phases = [
        ("PHASE 1", "COMPLETE", HEX_EMERALD, "Verified V10.0 Foundation",
         [
             ("Hardware & 40 Hz BLE", "ESP32-S3 real-HR BLE + JLCPCB/LCSC PCB."),
             ("Honest AI Core", "5 isolated branches & 5×5 CV PASS."),
             ("Cloud + Mobile + Web", "Render Cloud Sync, Android V10 & Vercel Gemini."),
         ]),
        ("PHASE 2", "NEXT", HEX_CYAN, "Prospective Clinical Validation",
         [
             ("IRB Wearable Study", "Multi-center longitudinal ESP32-S3 trial."),
             ("External Calibration", "Multi-ethnic validation across all 5 branches."),
             ("Clinician UX Study", "Evaluate 10-Min Wear Hub triage impact."),
         ]),
        ("PHASE 3", "SCALE", HEX_VIOLET_SOFT, "Accessible Preventive Care",
         [
             ("Federated Updates", "Privacy-preserving cross-clinic learning."),
             ("Bidirectional FHIR", "Live EHR sync without vendor lock-in."),
             ("Open Hardware", "Low-cost deployment for underserved clinics."),
         ]),
    ]

    for i, (pnum, pstat, col, ptitle, bullets) in enumerate(phases):
        px = 0.65 + i * 4.10
        # Phase status node on timeline
        b.add_pill(slide, px + 0.86, 1.84, 2.10, 0.40, f"{pnum}  •  {pstat}", col, HEX_GLASS_DEEP, size=9.2, solid=(i == 0))

        # Phase glass card
        b.add_glass_card(slide, px, 2.42, 3.82, 2.86, accent_hex=col, alpha=88, top_bar=True)
        b.add_text(slide, px + 0.22, 2.62, 3.38, 0.38, ptitle, size=15.0, bold=True, color=HEX_WHITE, font=FONT_HEADING)
        b.add_bullets(slide, px + 0.22, 3.12, 3.38, 2.04, bullets, bullet_color=col, size=11.0, space_after=8.0)

    # Bottom Closing Keynote Call-to-Action Banner
    b.add_glass_card(slide, 0.65, 5.52, 12.03, 1.26, accent_hex=HEX_CYAN, fill_hex=HEX_GLASS_DEEP, alpha=92,
                     radius=0.10, top_bar=True)
    b.add_text(slide, 0.96, 5.68, 7.90, 0.44, "Thank You — Questions & Live Demo Ready",
               size=21.0, bold=True, color=HEX_WHITE, font=FONT_HEADING)
    b.add_text(
        slide, 0.96, 6.22, 8.10, 0.36,
        "Live Demo: 40 Hz ESP32-S3 BLE + Android V10.0 + Remote Doctor Cloud Sync",
        size=10.6, bold=True, color=HEX_CYAN, font=FONT_MONO,
    )
    b.add_pill(slide, 9.24, 5.76, 3.18, 0.36, "ENDO-TWIN NEXUS V10.0", HEX_EMERALD, HEX_GLASS, size=10.0, solid=True)
    b.add_text(slide, 9.24, 6.22, 3.18, 0.34, "Research & Screening Prototype",
               size=9.5, color=HEX_MUTED, font=FONT_MONO, align=PP_ALIGN.CENTER)

    b.add_notes(slide, (
        "To close, here is our three-phase translational roadmap from prototype to preventive endocrine care.\n\n"
        "Phase 1 is complete: our 40 Hz real-HR ESP32-S3 BLE wearable and JLCPCB/LCSC PCB package, five isolated screening branches, "
        "V10.0 leakage-free honest evaluation, Render Cloud Sync server, native Android V10.0 app, live Vercel Gemini showcase, and automated pytest suites.\n"
        "Phase 2 focuses on prospective, IRB-approved multi-center wearable validation and external cohort calibration across all five disease branches.\n"
        "Phase 3 scales preventive impact through federated privacy-preserving model updates, bidirectional HL7 FHIR R4 EHR synchronization, "
        "and low-cost open-hardware deployment for underserved clinics.\n\n"
        "Thank you for your attention. I am happy to take questions and launch our live demo with the ESP32-S3 wearable, Android V10.0 app, and Remote Doctor Cloud Workstation."
    ))


# ==============================================================================
# MATCHING STANDALONE INTERACTIVE HTML GLASSMORPHISM DECK BUILDER
# (Follows modern-web-guidance: <article> cards, in oklab gradients w/ fallback,
#  View Transitions API w/ fallback, prefers-reduced-motion, WCAG >= 4.5:1)
# ==============================================================================
def _img_b64(path: Path) -> str:
    return "data:image/png;base64," + base64.b64encode(path.read_bytes()).decode("ascii")


def build_interactive_html_deck(prs: pptx.Presentation, assets: dict[str, Path], out_html: Path) -> None:
    """Build a self-contained 18-slide Dark Clinical Glassmorphism interactive HTML keynote deck."""
    notes_list = []
    for slide in prs.slides:
        notes_list.append(slide.notes_slide.notes_text_frame.text.strip())

    img_hero = _img_b64(assets["s1_hero_twin"])
    img_hw = _img_b64(assets["s5_hardware_arch"])
    img_dsp = _img_b64(assets["s6_dsp_gating"])
    img_bayes = _img_b64(assets["s7_bayesian_twin"])
    img_bench = _img_b64(assets["s12_benchmark_chart"])
    img_cal = _img_b64(assets["s13_calibration_plot"])

    ic = {k.replace("icon_", ""): _img_b64(v) for k, v in assets.items() if k.startswith("icon_")}

    def slide_wrap(idx: int, eyebrow: str, title: str, subtitle: str, body_html: str, accent: str = "#00E5FF", right_badge: str = "") -> str:
        return f"""
        <section class="slide" data-slide="{idx}" aria-label="Slide {idx}: {html_lib.escape(title)}">
          <header class="slide-header">
            <div class="header-left">
              <span class="eyebrow" style="--accent:{accent}">{html_lib.escape(eyebrow)}</span>
              <h2>{html_lib.escape(title)}</h2>
              <p class="subtitle">{html_lib.escape(subtitle)}</p>
            </div>
            {right_badge}
          </header>
          <div class="header-rule" style="--accent:{accent}"></div>
          <div class="slide-content">{body_html}</div>
          <footer class="slide-footer">
            <span>ENDO-TWIN NEXUS (V10.0) • Digital Hormone Twin</span>
            <span>Research &amp; risk-screening prototype — NOT a medical device</span>
            <span class="mono cyan">{idx:02d} / {TOTAL_SLIDES:02d}</span>
          </footer>
        </section>"""

    slides_html: list[str] = []

    # Slide 1: Cover
    slides_html.append(f"""
    <section class="slide slide-hero active" data-slide="1" aria-label="Slide 1: ENDO-TWIN NEXUS (V10.0)">
      <div class="hero-grid">
        <div class="hero-left">
          <span class="eyebrow" style="--accent:#00E5FF">V10.0 • DIGITAL HORMONE TWIN</span>
          <h1 class="hero-title">ENDO-TWIN NEXUS</h1>
          <p class="mono cyan hero-ver">VERSION 10.0 • MULTIMODAL CLINICAL AI</p>
          <div class="hero-rule"></div>
          <p class="hero-sub">Multimodal AI Digital Hormone Twin for Continuous Endocrine &amp; Autonomic Risk Screening</p>
          <div class="hero-cards">
            <article class="glass-card left-accent" style="--accent:#00E5FF"><h3>Custom ESP32-S3 Wearable</h3><p>CRC-verified $CP3 biosensing + custom PCB</p></article>
            <article class="glass-card left-accent" style="--accent:#A78BFA"><h3>Self-Learning Baselines</h3><p>Welford online N=1 + Bayesian calibration</p></article>
            <article class="glass-card left-accent" style="--accent:#00E676"><h3>5 Isolated Screening Branches</h3><p>PCOS, Endo, T2D, POTS &amp; Thyroid engines</p></article>
            <article class="glass-card left-accent" style="--accent:#00E5FF"><h3>Honest V10.0 Validation</h3><p>Leakage-free 5×5 CV &amp; MAPIE uncertainty</p></article>
          </div>
        </div>
        <aside class="glass-card top-accent hero-visual-panel" style="--accent:#00E5FF">
          <img src="{img_hero}" alt="Digital Hormone Twin circadian and PPG biometric orbit diagram">
          <div class="hero-badges">
            <span class="pill" style="--accent:#00E676">ROC-AUC 0.957</span>
            <span class="pill" style="--accent:#00E5FF">38 TEST SUITES</span>
          </div>
          <p class="mono muted tiny-center">100% Local-First • Zero Mandatory Cloud</p>
        </aside>
      </div>
      <footer class="glass-card left-accent disclaimer-bar" style="--accent:#FFB300">
        <span><strong>DISCLAIMER:</strong> Research &amp; risk-screening prototype — NOT a medical device and NOT intended for clinical diagnosis.</span>
        <span class="mono cyan">01 / 18</span>
      </footer>
    </section>""")

    # Slide 2: Clinical Problem
    slides_html.append(slide_wrap(2, "01 • THE CLINICAL PROBLEM", "Why Endocrine & Autonomic Disorders Are Missed",
        "Static single-point care fails dynamic, multi-system conditions that evolve across days and cycles.", f"""
        <div class="grid-2x2">
          <article class="glass-card top-accent icon-card" style="--accent:#00E5FF"><img src="{ic['clock']}" alt="" class="ico"><div><div class="card-top"><h3>Multi-Year Diagnostic Delays</h3><span class="pill">01</span></div><p>PCOS, Endometriosis, POTS, and subclinical Thyroid dysfunction often take years to recognize.</p><p class="accent-note">▸ Delayed intervention compounds metabolic, pain, and fertility burden.</p></div></article>
          <article class="glass-card top-accent icon-card" style="--accent:#A78BFA"><img src="{ic['droplet']}" alt="" class="ico"><div><div class="card-top"><h3>Single-Point Lab Blindness</h3><span class="pill">02</span></div><p>Static blood draws miss circadian HRV shifts, orthostatic HR spikes, and basal skin-temp trends.</p><p class="accent-note">▸ A 5-minute clinic snapshot hides 99.9% of physiological dynamics.</p></div></article>
          <article class="glass-card top-accent icon-card" style="--accent:#00E5FF"><img src="{ic['silos']}" alt="" class="ico"><div><div class="card-top"><h3>Fragmented Care Silos</h3><span class="pill">03</span></div><p>Reproductive, metabolic, autonomic, and thyroid symptoms overlap heavily yet are rarely tracked together.</p><p class="accent-note">▸ Patients bounce across specialists with disconnected histories.</p></div></article>
          <article class="glass-card top-accent icon-card" style="--accent:#A78BFA"><img src="{ic['blackbox']}" alt="" class="ico"><div><div class="card-top"><h3>Opaque Black-Box AI</h3><span class="pill">04</span></div><p>Existing wellness scores lack probability calibration, uncertainty bounds, and clinical explainability.</p><p class="accent-note">▸ Clinicians cannot trust uncalibrated scores with no abstain gate.</p></div></article>
        </div>"""))

    # Slide 3: Solution
    slides_html.append(slide_wrap(3, "02 • OUR SOLUTION", "A Closed-Loop Personal Digital Hormone Twin",
        "Continuous wearable physiology meets individualized baselines and transparent multi-disease screening.", f"""
        <div class="flow-strip">
          <span class="pill" style="--accent:#00E5FF">01 SENSE</span><span class="arrow">→</span>
          <span class="pill" style="--accent:#A78BFA">02 LEARN</span><span class="arrow">→</span>
          <span class="pill" style="--accent:#00E676">03 SCREEN</span><span class="arrow">→</span>
          <span class="pill" style="--accent:#00E5FF">04 EXPLAIN</span>
        </div>
        <div class="grid-4">
          <article class="glass-card top-accent pillar" style="--accent:#00E5FF"><img src="{ic['pulse']}" alt="" class="ico-lg"><h3>Continuous ESP32-S3 Telemetry</h3><ul><li><strong>Verified Streams:</strong> CRC-checked $CP3 physiological packets.</li><li><strong>Multi-Transport:</strong> USB Serial, Wi-Fi TCP, or BLE GATT.</li><li><strong>Zero Fabrication:</strong> Strict hardware honesty when unplugged.</li></ul><span class="pill">$CP3 • CRC-8</span></article>
          <article class="glass-card top-accent pillar" style="--accent:#A78BFA"><img src="{ic['orbit']}" alt="" class="ico-lg"><h3>Self-Learning Personal Baselines</h3><ul><li><strong>Welford Online:</strong> Updates personal mean and SD in O(1).</li><li><strong>Bayesian Priors:</strong> Adapts population norms to your body.</li><li><strong>Z-Score Shifts:</strong> Detects subtle early physiological drift.</li></ul><span class="pill">N = 1 • μ ± σ</span></article>
          <article class="glass-card top-accent pillar" style="--accent:#00E676"><img src="{ic['layers']}" alt="" class="ico-lg"><h3>5 Isolated Disease Branches</h3><ul><li><strong>Dedicated Engines:</strong> PCOS, Endo, Type 2 Diabetes, POTS, Thyroid.</li><li><strong>Domain Signals:</strong> Tailored clinical, wearable &amp; lab markers.</li><li><strong>Zero Leakage:</strong> IsolatedBranchStore per patient &amp; branch.</li></ul><span class="pill">5 BRANCHES</span></article>
          <article class="glass-card top-accent pillar" style="--accent:#00E5FF"><img src="{ic['xai']}" alt="" class="ico-lg"><h3>Explainable &amp; Honest AI</h3><ul><li><strong>SHAP + DiCE:</strong> Transparent drivers &amp; counterfactual recourse.</li><li><strong>Neural ODE:</strong> Simulates multi-week hormonal feedback.</li><li><strong>Abstain Gates:</strong> Conformal uncertainty flags low data.</li></ul><span class="pill">XAI 2.0 • MAPIE</span></article>
        </div>"""))

    # Slide 4: Architecture
    slides_html.append(slide_wrap(4, "03 • SYSTEM ARCHITECTURE", "End-to-End Multimodal Data Pipeline",
        "Five modular stages transform raw wearable biosignals into calibrated, interoperable clinical dossiers.", """
        <div class="pipeline-5">
          <article class="glass-card top-accent stage" style="--accent:#00E5FF"><span class="pill solid">01</span><h3>Wearable Hardware</h3><ul><li>ESP32-S3 + Custom PCB</li><li>$CP3 XOR CRC packets</li><li>USB, Wi-Fi TCP, BLE GATT</li></ul><span class="pill">EDGE SENSING</span></article>
          <span class="pipe-arrow">▸</span>
          <article class="glass-card top-accent stage" style="--accent:#A78BFA"><span class="pill solid">02</span><h3>Signal Processing</h3><ul><li>SciPy-free streaming DSP</li><li>PPG, HRV, GSR, IMU, Temp</li><li>Strict SNR quality gating</li></ul><span class="pill">CLEAN SIGNALS</span></article>
          <span class="pipe-arrow">▸</span>
          <article class="glass-card top-accent stage" style="--accent:#00E5FF"><span class="pill solid">03</span><h3>Personal Twin</h3><ul><li>PersonalAdaptiveModel</li><li>BayesianCalibrator (N=1)</li><li>60s capture &amp; Z-scores</li></ul><span class="pill">ADAPTIVE CORE</span></article>
          <span class="pipe-arrow">▸</span>
          <article class="glass-card top-accent stage" style="--accent:#A78BFA"><span class="pill solid">04</span><h3>Multi-Disease AI</h3><ul><li>5 isolated risk engines</li><li>SHAP, DiCE &amp; Neural ODE</li><li>MAPIE conformal abstain</li></ul><span class="pill">XAI + CALIBRATED</span></article>
          <span class="pipe-arrow">▸</span>
          <article class="glass-card top-accent stage" style="--accent:#00E676"><span class="pill solid">05</span><h3>Workstations &amp; Interop</h3><ul><li>PySide6 Patient &amp; Doctor</li><li>Kotlin Android + Web</li><li>PDF dossiers &amp; FHIR R4</li></ul><span class="pill">CLINICAL OUTPUT</span></article>
        </div>
        <div class="glass-card left-accent bus-bar" style="--accent:#00E676">
          <span class="mono emerald">CROSS-CUTTING INVARIANTS</span>
          <p>Local-First SQLite Storage • Strict <code>patient_id</code> Isolation • First-Class <code>ProvenanceLabel</code> • RBAC &amp; Immutable <code>AuditLogger</code></p>
        </div>"""))

    # Slide 5: Hardware & PCB
    slides_html.append(slide_wrap(5, "04 • CUSTOM HARDWARE & PCB", "ESP32-S3 Wearable & Fabrication-Ready PCB",
        "Purpose-built dual-mode biosensing wearable paired with a complete JLCPCB / LCSC manufacturing package.", f"""
        <div class="split-60-40">
          <article class="glass-card top-accent" style="--accent:#00E5FF">
            <div class="card-top"><h3>ESP32-S3 Wearable (Primary Platform)</h3><span class="pill">DUAL-MODE</span></div>
            <img src="{img_hw}" alt="ESP32-S3 sensor pinout and dual-mode USB, Wi-Fi TCP, and BLE GATT architecture" class="fit-img">
          </article>
          <article class="glass-card top-accent" style="--accent:#A78BFA">
            <h3>JLCPCB / LCSC Fabrication Assets</h3>
            <p class="muted small">Production-ready hardware collateral packaged for direct PCB fab &amp; SMT assembly.</p>
            <div class="stack-sm">
              <div class="mini-item" style="--accent:#00E676"><strong>PCB Gerbers</strong><code>ENDO_TWIN_NEXUS_PCB_GERBERS.zip</code><span>2-layer verified layout &amp; drill files</span></div>
              <div class="mini-item" style="--accent:#00E5FF"><strong>SMT BOM</strong><code>BOM_LCSC_JLCPCB.csv</code><span>Matched LCSC part numbers &amp; footprints</span></div>
              <div class="mini-item" style="--accent:#A78BFA"><strong>Schematics &amp; Netlist</strong><code>CIRCUIT_NETLIST.net</code><span>Full power, ADC &amp; I2C pull-up guide</span></div>
              <div class="mini-item" style="--accent:#00E5FF"><strong>3D Wearable Enclosure</strong><code>ENCLOSURE_3D_PRINTING_SPECS.md</code><span>Ergonomic wrist/strap housing tolerances</span></div>
            </div>
            <span class="pill full-pill" style="--accent:#00E676">USB SERIAL • WI-FI TCP ($CP3) • BLE GATT</span>
          </article>
        </div>"""))

    # Slide 6: Signal Processing & Hardware Honesty
    slides_html.append(slide_wrap(6, "05 • SIGNAL PROCESSING & INTEGRITY", "Real-Time Signal Processing & Hardware Honesty",
        "SciPy-free streaming DSP gates motion noise before inference — and never fabricates unplugged telemetry.", f"""
        <div class="split-55-45">
          <div class="stack-md">
            <article class="glass-card left-accent" style="--accent:#00E5FF"><h3>Streaming DSP Suite (SciPy-Free)</h3><ul><li><strong>Optical &amp; Analog PPG:</strong> Real-time filtering, peak detection, and RMSSD/SDNN HRV.</li><li><strong>Autonomic &amp; Motion:</strong> GSR/EDA arousal, MPU6050 posture, and DS18B20 skin temp.</li></ul></article>
            <article class="glass-card left-accent" style="--accent:#A78BFA"><h3>Automated Signal Quality Gating</h3><ul><li><strong>SensorQualityControl:</strong> Rejects motion artifacts, lead-off dropouts, and low-SNR windows.</li><li><strong>RawAutoCalibrator:</strong> Auto-calibrates raw ADC baselines before feature extraction.</li></ul></article>
            <article class="glass-card left-accent" style="--accent:#00E676"><h3>First-Class Data Provenance</h3><p class="small">Every reading carries an immutable <code>ProvenanceLabel</code> verified by automated tests.</p><div class="chip-row"><span class="pill" style="--accent:#00E676">LIVE SENSOR</span><span class="pill" style="--accent:#00E5FF">MANUAL ENTRY</span><span class="pill" style="--accent:#A78BFA">OCR LAB</span><span class="pill" style="--accent:#FFB300">EXPLICIT DEMO</span></div></article>
          </div>
          <div class="stack-md">
            <article class="glass-card top-accent honesty-box" style="--accent:#00E676">
              <span class="pill solid" style="--accent:#00E676">NON-NEGOTIABLE INVARIANT</span>
              <h3>Hardware Honesty Invariant</h3>
              <p>When the ESP32-S3 wearable is disconnected, the system <strong>NEVER</strong> fabricates or silently simulates sensor streams. Demo streams require explicit opt-in and visible DEMO provenance badges.</p>
            </article>
            <div class="chart-frame"><img src="{img_dsp}" alt="Live PPG signal quality gating rejecting a motion artifact window" class="fit-img"></div>
          </div>
        </div>"""))

    # Slide 7: Self-Learning Baselines
    slides_html.append(slide_wrap(7, "06 • SELF-LEARNING DIGITAL TWIN", "Self-Learning Individualized Baselines",
        "Transitioning from wide population averages to sharp, self-relative N=1 physiological modeling.", f"""
        <div class="grid-4 compact">
          <article class="glass-card top-accent" style="--accent:#00E5FF"><div class="card-top"><span class="pill solid">01</span><code class="mono-sm">PersonalAdaptiveModel</code></div><h3>Welford Online Stats</h3><p>Incrementally updates per-patient mean &amp; SD in O(1) without unbounded raw buffers.</p></article>
          <article class="glass-card top-accent" style="--accent:#A78BFA"><div class="card-top"><span class="pill solid">02</span><code class="mono-sm">Rested Anchor</code></div><h3>60-Second Gated Capture</h3><p>Captures quality-verified resting physiology to anchor personal Z-score deviation alerts.</p></article>
          <article class="glass-card top-accent" style="--accent:#00E676"><div class="card-top"><span class="pill solid">03</span><code class="mono-sm">BayesianCalibrator</code></div><h3>Bayesian Calibration</h3><p>Blends population priors with longitudinal personal readings for sharper risk shifts.</p></article>
          <article class="glass-card top-accent" style="--accent:#00E5FF"><div class="card-top"><span class="pill solid">04</span><code class="mono-sm">Circadian Map</code></div><h3>Chrono-Metabolic Map</h3><p>Tracks multi-day circadian rhythms across HR, HRV, skin temp, and autonomic tone.</p></article>
        </div>
        <div class="chart-frame wide-chart"><img src="{img_bayes}" alt="Population prior versus sharp personal Bayesian baseline distribution" class="fit-img"></div>""", accent="#A78BFA"))

    # Slide 8: 5 Disease Branches
    slides_html.append(slide_wrap(8, "07 • MULTI-DISEASE ARCHITECTURE", "Five Isolated Clinical Screening Branches",
        "Specialized domain engines model overlapping endocrine and autonomic disorders without cross-contamination.", """
        <table class="clinical-table">
          <thead><tr><th>Disease Branch</th><th>Clinical &amp; Wearable Signals</th><th>Key Risk-Screening Outputs</th></tr></thead>
          <tbody>
            <tr style="--accent:#00E5FF"><td><span class="pill">01</span> <strong>PCOS &amp; Reproductive</strong></td><td>Rotterdam criteria, cycle regularity, hirsutism, BMI/WHR, labs &amp; ultrasound</td><td class="out-col">→ Calibrated risk tier, phenotype &amp; remission trajectory</td></tr>
            <tr style="--accent:#A78BFA"><td><span class="pill">02</span> <strong>Endometriosis</strong></td><td>Pelvic pain mapping, flare patterns, cycle-linked autonomic stress</td><td class="out-col">→ rASRM risk staging, flare probability &amp; DIE screening flags</td></tr>
            <tr style="--accent:#00E676"><td><span class="pill">03</span> <strong>Type 2 Diabetes</strong></td><td>Cardiometabolic vitals, WHR, fasting labs &amp; dawn patterns</td><td class="out-col">→ Glycemic tier, HOMA-IR estimate &amp; dawn phenomenon flag</td></tr>
            <tr style="--accent:#00E5FF"><td><span class="pill">04</span> <strong>POTS &amp; Autonomic</strong></td><td>Postural HR delta (MPU6050 + PPG), HRV suppression, GSR arousal</td><td class="out-col">→ Orthostatic screening index, autonomic buffer &amp; presyncope risk</td></tr>
            <tr style="--accent:#A78BFA"><td><span class="pill">05</span> <strong>Thyroid &amp; Metabolism</strong></td><td>Basal skin temp trends, resting HR, fatigue &amp; TSH/T3/T4 labs</td><td class="out-col">→ Functional metabolic tier, energy battery &amp; conversion flags</td></tr>
          </tbody>
        </table>
        <div class="glass-card left-accent bus-bar" style="--accent:#00E676">
          <p class="emerald"><strong>ARCHITECTURAL ISOLATION:</strong> Every branch persists through <code>IsolatedBranchStore</code> — auditing or updating one branch never contaminates another.</p>
        </div>""", accent="#00E676"))

    # Slide 9: PCOS Deep-Dive
    slides_html.append(slide_wrap(9, "08 • FLAGSHIP BRANCH DEEP-DIVE", "PCOS Multimodal Fusion & Ultrasound CV",
        "Progressive 3-tier escalation scales seamlessly from zero-lab wearable screening to full imaging workup.", """
        <div class="tier-row">
          <article class="glass-card top-accent" style="--accent:#00E5FF"><div class="card-top"><span class="pill solid">TIER A</span><span class="pill">AUC 0.884</span></div><h3>Wearable + Symptoms</h3><p>15 features • Zero blood draws</p></article>
          <span class="pipe-arrow">▸</span>
          <article class="glass-card top-accent" style="--accent:#A78BFA"><div class="card-top"><span class="pill solid">TIER B</span><span class="pill">AUC 0.884</span></div><h3>+ Lab Biomarkers</h3><p>22 features • Hormonal &amp; metabolic</p></article>
          <span class="pipe-arrow">▸</span>
          <article class="glass-card top-accent" style="--accent:#00E676"><div class="card-top"><span class="pill solid">TIER C</span><span class="pill">AUC 0.957</span></div><h3>+ Ultrasound Morphology</h3><p>25 features • Follicle CV &amp; AFC</p></article>
        </div>
        <div class="grid-3">
          <article class="glass-card top-accent" style="--accent:#00E5FF"><h3>Ultrasound Follicle CV</h3><span class="pill">UltrasoundFollicleAnalyzer</span><ul><li><strong>Automated Detection:</strong> Identifies ovarian follicles directly from ultrasound scans.</li><li><strong>Rotterdam Morphology:</strong> Extracts follicle counts and PCOM criteria.</li><li><strong>Clinical Traceability:</strong> Exports annotated overlays into PDF dossiers.</li></ul></article>
          <article class="glass-card top-accent" style="--accent:#A78BFA"><h3>Cycle &amp; Ovulation Forecasting</h3><span class="pill">Longitudinal &amp; CycleForecaster</span><ul><li><strong>Phase Modeling:</strong> Tracks follicular, ovulatory, and luteal transitions.</li><li><strong>Survival Horizons:</strong> Models irregular next-menses probability windows.</li><li><strong>Wearable Fusion:</strong> Combines basal skin temp shifts with cycle history.</li></ul></article>
          <article class="glass-card top-accent" style="--accent:#00E676"><h3>Healing &amp; Complication Tracking</h3><span class="pill">PCODComplicationsAndHealingEngine</span><ul><li><strong>Complication Context:</strong> Monitors glycemic, lipid, and cardiometabolic risk.</li><li><strong>Remission Trajectory:</strong> Tracks longitudinal response to lifestyle changes.</li><li><strong>Actionable Reviews:</strong> Highlights measurable progress across visits.</li></ul></article>
        </div>"""))

    # Slide 10: XAI 2.0
    slides_html.append(slide_wrap(10, "09 • EXPLAINABLE AI (XAI 2.0)", "Transparent Decisions, Recourse & Biological Simulation",
        "Moving beyond opaque risk scores to auditable feature attribution, actionable recourse, and hormone ODEs.", """
        <div class="grid-2x2">
          <article class="glass-card top-accent" style="--accent:#00E5FF"><div class="card-top"><h3>SHAP Feature Attribution</h3><span class="pill">XAIExplainer</span></div><p>Pinpoints exact symptoms, wearable vitals, or lab biomarkers driving an individual's risk estimate.</p><div class="micro-bars"><div class="mbar"><span>Cycle Irregularity</span><i style="width:88%;background:#FF5252"></i><b style="color:#FF5252">+0.28</b></div><div class="mbar"><span>Follicle Count</span><i style="width:72%;background:#FFB300"></i><b style="color:#FFB300">+0.22</b></div><div class="mbar"><span>Regular Exercise</span><i style="width:44%;background:#00E676"></i><b style="color:#00E676">-0.11</b></div></div></article>
          <article class="glass-card top-accent" style="--accent:#00E676"><div class="card-top"><h3>DiCE Counterfactual Recourse</h3><span class="pill">CounterfactualRecourseEngine</span></div><p>Computes minimal, realistic lifestyle or clinical shifts that reliably move risk downward.</p><div class="micro-bars"><div class="mbar"><span>BMI 28.4 → 25.9</span><i style="width:78%;background:#00E676"></i><b style="color:#00E676">-14% Risk</b></div><div class="mbar"><span>HRV +9 ms</span><i style="width:56%;background:#00E5FF"></i><b style="color:#00E5FF">-8% Risk</b></div></div></article>
          <article class="glass-card top-accent" style="--accent:#A78BFA"><div class="card-top"><h3>Hormonal Neural ODE</h3><span class="pill">HormonalNeuralODE</span></div><p>Biology-informed simulation of LH, FSH, Estrogen, Progesterone, and insulin-androgen feedback across weeks.</p><div class="micro-bars"><div class="mbar"><span>LH / FSH Ratio</span><i style="width:74%;background:#A78BFA"></i><b style="color:#A78BFA">2.6 → 1.7</b></div><div class="mbar"><span>Insulin-Androgen</span><i style="width:68%;background:#00E5FF"></i><b style="color:#00E5FF">28-Day ODE</b></div></div></article>
          <article class="glass-card top-accent" style="--accent:#00E5FF"><div class="card-top"><h3>Automated Lab Report OCR</h3><span class="pill">LabReportOCRParser</span></div><p>Extracts structured endocrine biomarkers directly from uploaded lab reports with clinical sanity checks.</p><div class="micro-bars"><div class="mbar"><span>AMH • LH • FSH • TSH</span><i style="width:84%;background:#00E5FF"></i><b style="color:#00E5FF">Unit-Checked</b></div><div class="mbar"><span>Range Sanity Guard</span><i style="width:66%;background:#00E676"></i><b style="color:#00E676">OCR_LAB Tag</b></div></div></article>
        </div>""", accent="#A78BFA"))

    # Slide 11: Honest ML Validation
    slides_html.append(slide_wrap(11, "10 • CLINICAL VALIDATION PROTOCOL", "Honest ML Validation: Leakage-Free Protocol",
        "Strict real-patient cohort discipline with zero synthetic contamination and mandatory 4-gate clinical checks.", """
        <div class="grid-3 kpi-row">
          <article class="glass-card top-accent kpi" style="--accent:#00E5FF"><div class="kpi-num">N = 541</div><h3>Real Clinical Patients</h3><p class="mono muted">177 PCOS+ • 364 PCOS− • 32.7% prev.</p></article>
          <article class="glass-card top-accent kpi" style="--accent:#A78BFA"><div class="kpi-num">5 × 5 = 25</div><h3>Repeated Stratified CV Folds</h3><p class="mono muted">Zero data leakage across every split</p></article>
          <article class="glass-card top-accent kpi" style="--accent:#00E676"><div class="kpi-num">1,000×</div><h3>Bootstrap Resamples</h3><p class="mono muted">95% confidence intervals on every metric</p></article>
        </div>
        <div class="split-50-50">
          <article class="glass-card top-accent" style="--accent:#00E5FF">
            <h3>Zero-Leakage Pipeline Discipline</h3>
            <ul><li><strong>Real Cohort Only:</strong> Zero synthetic rows allowed inside evaluation splits.</li><li><strong>Fold-Internal Fit:</strong> Imputation, scaling, tuning &amp; calibration occur strictly inside train folds.</li><li><strong>Calibrated Posteriors:</strong> Nested sigmoid/isotonic probability calibration per fold.</li></ul>
            <div class="chip-row"><span class="pill">Impute</span><span class="pill">Scale</span><span class="pill">Tune</span><span class="pill">Calibrate</span><span class="pill" style="--accent:#00E676">OOF Eval</span></div>
          </article>
          <article class="glass-card top-accent" style="--accent:#00E676">
            <div class="card-top"><h3>Mandatory 4-Gate PASS Verdict</h3><span class="pill solid">ALL 4 REQ</span></div>
            <div class="gate-list">
              <div class="gate-row"><span>✓ Gate 1 • Discrimination</span><code>ROC-AUC ≥ 0.75</code></div>
              <div class="gate-row"><span>✓ Gate 2 • High-Spec Recall</span><code>Sens @ 90% Spec ≥ 0.60</code></div>
              <div class="gate-row"><span>✓ Gate 3 • Calibration Error</span><code>ECE ≤ 0.10</code></div>
              <div class="gate-row"><span>✓ Gate 4 • Lower CI Floor</span><code>ROC-AUC 95% CI Low &gt; 0.70</code></div>
            </div>
          </article>
        </div>""", accent="#00E676"))

    # Slide 12: Verified Benchmarks
    slides_html.append(slide_wrap(12, "11 • VERIFIED BENCHMARK RESULTS", "Tier A, Tier B & Tier C Clinical Performance",
        "Soft-voting calibrated ensembles pass all four clinical gates across every screening tier (N = 541, 5×5 CV).", f"""
        <div class="split-52-48">
          <div class="stack-md">
            <table class="clinical-table bench-table">
              <thead><tr><th>Tier</th><th>ROC-AUC (95% CI)</th><th>PR-AUC</th><th>Sens@90</th><th>ECE</th><th>Gate</th></tr></thead>
              <tbody>
                <tr style="--accent:#00E5FF"><td><strong>Tier A</strong><br><small>Wearable+Sx (15)</small></td><td class="mono cyan"><strong>0.8842</strong><br><small>(0.871–0.898)</small></td><td class="mono">0.7890</td><td class="mono">0.6994</td><td class="mono emerald">0.0318</td><td><span class="pill solid" style="--accent:#00E676">PASS</span></td></tr>
                <tr style="--accent:#A78BFA"><td><strong>Tier B</strong><br><small>+ Labs (22)</small></td><td class="mono violet"><strong>0.8844</strong><br><small>(0.870–0.898)</small></td><td class="mono">0.7801</td><td class="mono">0.6734</td><td class="mono emerald">0.0410</td><td><span class="pill solid" style="--accent:#00E676">PASS</span></td></tr>
                <tr style="--accent:#00E676"><td><strong>Tier C</strong><br><small>+ Ultrasound (25)</small></td><td class="mono emerald"><strong>0.9569</strong><br><small>(0.949–0.965)</small></td><td class="mono">0.9248</td><td class="mono">0.8859</td><td class="mono emerald">0.0411</td><td><span class="pill solid" style="--accent:#00E676">PASS</span></td></tr>
              </tbody>
            </table>
            <article class="glass-card left-accent" style="--accent:#00E5FF">
              <span class="mono cyan small">KEY CLINICAL TAKEAWAY</span>
              <p><strong>Even Tier A (zero blood draws, zero ultrasound) achieves 0.8842 ROC-AUC with 0.0318 calibration error</strong> — enabling accessible early triage.</p>
            </article>
          </div>
          <article class="glass-card top-accent chart-panel" style="--accent:#00E5FF">
            <h3>Multi-Tier Performance &amp; 95% Bootstrap CIs</h3>
            <img src="{img_bench}" alt="Grouped bar chart comparing Tier A, Tier B, and Tier C ROC-AUC, PR-AUC, and sensitivity with 95% CI error bars" class="fit-img">
            <p class="mono muted tiny-center">Brier: Tier A 0.1242 • Tier B 0.1273 • Tier C 0.0724 &nbsp;|&nbsp; NPV@10% Prev: 95.9% → 98.0%</p>
          </article>
        </div>""", accent="#00E676"))

    # Slide 13: Uncertainty & Calibration
    slides_html.append(slide_wrap(13, "12 • UNCERTAINTY & CALIBRATION", "Knowing When to Trust — and When to Abstain",
        "Calibrated probabilities, conformal prediction sets, and automated insufficient-data abstention prevent overconfident errors.", f"""
        <div class="split-52-48">
          <div class="chart-frame"><img src="{img_cal}" alt="Sigmoid-calibrated reliability diagram and MAPIE conformal uncertainty envelope" class="fit-img"></div>
          <div class="stack-md">
            <article class="glass-card left-accent" style="--accent:#00E5FF"><div class="card-top"><span class="mono-sm">01 • CALIBRATION</span><span class="pill">ECE = 0.0318</span></div><h3>Tight Probability Calibration</h3><p>Soft-voting ensembles hit ECE = 0.0318 (Tier A) and 0.0411 (Tier C), aligning predicted probabilities closely with true clinical risk.</p></article>
            <article class="glass-card left-accent" style="--accent:#00E676"><div class="card-top"><span class="mono-sm">02 • CONFORMAL SETS</span><span class="pill">ConformalClinicalClassifier</span></div><h3>MAPIE Conformal Prediction</h3><p>Produces statistically valid prediction sets with finite-sample coverage guarantees — quantifying ambiguity on borderline cases.</p></article>
            <article class="glass-card left-accent" style="--accent:#FFB300"><div class="card-top"><span class="mono-sm">03 • SAFETY GATE</span><span class="pill">AUTO-ABSTAIN</span></div><h3>Insufficient-Data Abstain Gate</h3><p>Automatically abstains and prompts for missing inputs whenever data completeness is too low for safe screening.</p></article>
          </div>
        </div>""", accent="#00E676"))

    # Slide 14: Multi-Platform Ecosystem
    slides_html.append(slide_wrap(14, "13 • MULTI-PLATFORM ECOSYSTEM", "Unified Software Across Desktop, Mobile & Web",
        "Five purpose-built interfaces serve patients, clinicians, and ML researchers from one shared local-first core.", """
        <div class="stack-sm">
          <article class="glass-card left-accent plat-row" style="--accent:#00E5FF"><span class="pill solid">01</span><div class="plat-name"><h3>Patient Workstation</h3><span class="pill">Python • PySide6 • pyqtgraph</span></div><p>5 isolated disease tabs, live ESP32-S3 telemetry graphs, AI upgrade cards, cycle tracker &amp; personal twin.</p></article>
          <article class="glass-card left-accent plat-row" style="--accent:#A78BFA"><span class="pill solid">02</span><div class="plat-name"><h3>Doctor Workstation</h3><span class="pill">Python • PySide6</span></div><p>Multi-patient switcher, 10-Min Wear Diagnostic Hub, ultrasound follicle CV analyzer &amp; PDF dossier export.</p></article>
          <article class="glass-card left-accent plat-row" style="--accent:#00E676"><span class="pill solid">03</span><div class="plat-name"><h3>Model Trainer Studio</h3><span class="pill">PySide6 • scikit-learn</span></div><p>In-app real dataset validation, model training, calibration plots, gate audits &amp; clinical simulator.</p></article>
          <article class="glass-card left-accent plat-row" style="--accent:#00E5FF"><span class="pill solid">04</span><div class="plat-name"><h3>Android Patient &amp; Doctor Apps</h3><span class="pill">Kotlin • Jetpack Compose • Room</span></div><p>BLE GATT ESP32-S3 wearable recorder, Wi-Fi TCP bridge &amp; 3-day longitudinal study sync.</p></article>
          <article class="glass-card left-accent plat-row" style="--accent:#A78BFA"><span class="pill solid">05</span><div class="plat-name"><h3>Patient Web Portal</h3><span class="pill">Local HTML / CSS / JS</span></div><p>Lightweight browser dashboard and interactive disease-branch patient education portal.</p></article>
        </div>"""))

    # Slide 15: Privacy, Security & FHIR
    slides_html.append(slide_wrap(15, "14 • PRIVACY, SECURITY & INTEROP", "Local-First Privacy, Security & HL7 FHIR R4",
        "Zero mandatory cloud dependency — combining strict patient isolation with standards-based EHR portability.", f"""
        <div class="glass-card left-accent bus-bar" style="--accent:#00E676"><p class="mono emerald">SOVEREIGN LOCAL-FIRST ARCHITECTURE • All personal telemetry, baselines &amp; dossiers reside locally under user control</p></div>
        <div class="grid-2x2">
          <article class="glass-card top-accent icon-card" style="--accent:#00E5FF"><img src="{ic['shield']}" alt="" class="ico"><div><div class="card-top"><h3>Strict Patient Isolation</h3><span class="pill">patient_id Scoped</span></div><p>Every database query, personal baseline, and branch store scopes strictly to one <code>patient_id</code> — zero cross-patient leakage.</p></div></article>
          <article class="glass-card top-accent icon-card" style="--accent:#A78BFA"><img src="{ic['lock']}" alt="" class="ico"><div><div class="card-top"><h3>Defense-in-Depth Security</h3><span class="pill">RBAC + AuditLogger</span></div><p>Local SQLite with <code>AuthManager</code>, cryptography-backed <code>EncryptionManager</code>, RBAC, and immutable audit logs.</p></div></article>
          <article class="glass-card top-accent icon-card" style="--accent:#00E676"><img src="{ic['fhir']}" alt="" class="ico"><div><div class="card-top"><h3>HL7 FHIR R4 Export</h3><span class="pill">FHIRExporter</span></div><p>Exports structured FHIR R4 bundles ready for modern clinical EHR workflows.</p></div></article>
          <article class="glass-card top-accent icon-card" style="--accent:#00E5FF"><img src="{ic['doc']}" alt="" class="ico"><div><div class="card-top"><h3>Portable Clinical Dossiers</h3><span class="pill">SHA-Hashed PDF + QR</span></div><p>Generates SHA-hashed multi-page PDF reports, publication-grade charts, and offline QR summary codes.</p></div></article>
        </div>""", accent="#00E676"))

    # Slide 16: 38 Test Suites
    slides_html.append(slide_wrap(16, "15 • ENGINEERING RIGOR", "Verified by 38 Automated Test Suites",
        "Continuous pytest verification locks down clinical honesty, patient isolation, packet CRC integrity, and UI flows.", """
        <table class="clinical-table">
          <thead><tr><th>Test Domain</th><th>Representative pytest Suites</th><th>Verified System Invariants</th><th>Status</th></tr></thead>
          <tbody>
            <tr style="--accent:#00E5FF"><td><strong>ML &amp; Honest Eval</strong></td><td class="mono cyan small">test_honest_evaluation, test_disease_branches, test_ai_model_upgrades_v95</td><td>Leakage-free CV, 4-gate calibration, Neural ODE &amp; DiCE</td><td><span class="pill solid" style="--accent:#00E676">PASS</span></td></tr>
            <tr style="--accent:#A78BFA"><td><strong>Patient Isolation</strong></td><td class="mono violet small">test_multi_patient_isolation, test_endo_twin_isolation, test_personal_twin</td><td>Zero cross-patient data or baseline contamination</td><td><span class="pill solid" style="--accent:#00E676">PASS</span></td></tr>
            <tr style="--accent:#00E676"><td><strong>Hardware Honesty</strong></td><td class="mono emerald small">test_hardware_honesty_and_auto_sync, test_esp32s3_cp2_compatibility</td><td>$CP3/$CP2 CRC integrity &amp; zero fabricated readings</td><td><span class="pill solid" style="--accent:#00E676">PASS</span></td></tr>
            <tr style="--accent:#00E5FF"><td><strong>Security &amp; Interop</strong></td><td class="mono cyan small">test_security, test_database, test_fhir_exporter, test_i18n_translator</td><td>RBAC, encryption, immutable audit logs &amp; FHIR R4</td><td><span class="pill solid" style="--accent:#00E676">PASS</span></td></tr>
            <tr style="--accent:#A78BFA"><td><strong>Desktop &amp; Web UI</strong></td><td class="mono violet small">test_all_disease_tabs_verification, test_doctor_workstation_and_10min_wear</td><td>End-to-end UI rendering &amp; 10-min wear workflow</td><td><span class="pill solid" style="--accent:#00E676">PASS</span></td></tr>
          </tbody>
        </table>""", accent="#00E676", right_badge='<div class="header-kpi"><strong>38 SUITES</strong><span>PYTEST VERIFIED</span></div>'))

    # Slide 17: Clinical Honesty & Boundaries
    slides_html.append(slide_wrap(17, "16 • CLINICAL HONESTY & ETHICS", "Responsible Boundaries & Known Limitations",
        "Scientific credibility means clearly stating what the system does — and what it must never claim.", f"""
        <div class="glass-card left-accent bus-bar" style="--accent:#FFB300"><p class="mono amber">SCIENTIFIC TRANSPARENCY COMMITMENT • Honest framing protects patients and accelerates clinical translation</p></div>
        <div class="grid-2x2">
          <article class="glass-card top-accent icon-card" style="--accent:#FFB300"><img src="{ic['alert']}" alt="" class="ico"><div><div class="card-top"><h3>Not a Medical Device</h3><span class="pill">RESEARCH PROTOTYPE</span></div><p>Outputs are strictly research screening estimates supporting — never replacing — licensed clinicians.</p></div></article>
          <article class="glass-card top-accent icon-card" style="--accent:#00E5FF"><img src="{ic['cohort']}" alt="" class="ico"><div><div class="card-top"><h3>Cohort Generalizability</h3><span class="pill">EXTERNAL VALIDATION</span></div><p>Current benchmarks use 541 real patients; multi-center, multi-ethnic external validation is the next essential step.</p></div></article>
          <article class="glass-card top-accent icon-card" style="--accent:#A78BFA"><img src="{ic['pulse']}" alt="" class="ico"><div><div class="card-top"><h3>Wearable Sensor Constraints</h3><span class="pill">QUALITY-GATED DSP</span></div><p>PPG and GSR remain sensitive to motion and perfusion; SNR gating and abstain logic mitigate false alarms.</p></div></article>
          <article class="glass-card top-accent icon-card" style="--accent:#00E676"><img src="{ic['human']}" alt="" class="ico"><div><div class="card-top"><h3>Human-in-the-Loop Design</h3><span class="pill">EXPLAINABLE TRIAGE</span></div><p>Every alert surfaces calibration, conformal uncertainty bounds, SHAP drivers, and clear clinical follow-up steps.</p></div></article>
        </div>""", accent="#FFB300"))

    # Slide 18: Live Cloud Sync, Remote Doctor & Vercel Gemini AI
    slides_html.append(slide_wrap(18, "17 • LIVE CLOUD SYNC & REMOTE DOCTOR", "Cloud Sync, Remote Doctor Mode & Live Gemini AI",
        "Connecting home patients, far-away clinic doctors, and interactive Gemini guidance with strict isolation.", """
        <div class="grid-3">
          <article class="glass-card top-accent" style="--accent:#00E5FF"><span class="pill">RENDER CLOUD SYNC</span><h3>Zero-Dep Python + SQLite</h3><ul><li><strong>Salted Auth:</strong> PBKDF2-SHA256 username/password + Bearer tokens.</li><li><strong>Patient Isolation:</strong> Patients read only their own twin; 403 cross-access block.</li><li><strong>Server Compute:</strong> 5-branch screening using PC self-learned Z-scores.</li></ul></article>
          <article class="glass-card top-accent" style="--accent:#00E676"><span class="pill">REMOTE DOCTOR PC</span><h3>Zero-USB Cloud Mode</h3><ul><li><strong>Cloud Remote Start:</strong> Open Cloud Remote mode with no local hardware.</li><li><strong>Linked Patient Roster:</strong> Inspect Patient IDs, baselines &amp; live mobile vitals.</li><li><strong>PC Onboarding Tab 5:</strong> Set credentials once during self-learned setup.</li></ul></article>
          <article class="glass-card top-accent" style="--accent:#A78BFA"><span class="pill">LIVE GEMINI SHOWCASE</span><h3>Vercel Serverless Proxy</h3><ul><li><strong>Secret-Safe API:</strong> Serverless /api/chat keeps API keys off the client.</li><li><strong>Gemini 3.5 Flash-Lite:</strong> Grounded in clinical honesty &amp; Rotterdam 2023.</li><li><strong>Offline Fallback:</strong> Automatic in-browser 10K-QA TF-IDF ML twin.</li></ul></article>
        </div>""", accent="#00E5FF"))

    # Slide 19: Android V10.0 & 40 Hz Real-HR BLE
    slides_html.append(slide_wrap(19, "18 • ANDROID V10.0 & 40 HZ REAL-HR BLE", "Native Android V10.0 App & Real 40 Hz ESP32-S3 BLE",
        "Full desktop parity in Kotlin + Jetpack Compose with zero fake data and real optical beat detection.", """
        <div class="grid-2">
          <article class="glass-card top-accent" style="--accent:#A78BFA"><span class="pill">KOTLIN • JETPACK COMPOSE</span><h3>ENDO-TWIN NEXUS Patient APK (V10.0)</h3><ul><li><strong>Lavender &amp; Pastel UI:</strong> Velvet Dark &amp; Pastel Light modes across 5 clean tabs.</li><li><strong>5 Branches + ODE Sim:</strong> PCOS, Endo, Thyroid, Diabetes, POTS + SHAP + Room SQLite.</li><li><strong>28-Day Cycle &amp; FHIR:</strong> Interactive phase wheel, symptom logs &amp; HL7 FHIR R4 export.</li><li><strong>Cloud &amp; Gemini Chat:</strong> Logs in with PC credentials; auto-uploads real BLE vitals.</li></ul></article>
          <article class="glass-card top-accent" style="--accent:#00E676"><span class="pill">ESP32-S3 • 40 HZ BLE GATT</span><h3>Zero-Fake-Data Optical Telemetry</h3><ul><li><strong>29-Byte NexusPacket:</strong> 128-byte MTU negotiation streams 40 Hz PPG cleanly.</li><li><strong>Real MAX30102 HR/RR:</strong> On-chip DC blocker + peak detector (40–190 BPM).</li><li><strong>Finger-Off Zeroing:</strong> Reports 0 / — immediately when finger lifts; zero fake BPM.</li><li><strong>Non-Blocking DS18B20:</strong> Async 1-Wire temp + 1 Hz env notify prevent BLE stalls.</li></ul></article>
        </div>""", accent="#A78BFA"))

    # Slide 20: Roadmap & Closing
    slides_html.append(slide_wrap(20, "19 • ROADMAP & CLINICAL IMPACT", "From Prototype to Preventive Endocrine Care",
        "A clear three-phase translational path from verified V10.0 platform to accessible community screening.", """
        <div class="grid-3 roadmap-grid">
          <article class="glass-card top-accent" style="--accent:#00E676"><span class="pill solid">PHASE 1 • COMPLETE</span><h3>Verified V10.0 Foundation</h3><ul><li><strong>Hardware &amp; 40 Hz BLE:</strong> ESP32-S3 real-HR BLE + JLCPCB/LCSC PCB.</li><li><strong>Honest AI Core:</strong> 5 isolated branches &amp; 5×5 CV PASS.</li><li><strong>Cloud + Mobile + Web:</strong> Render Cloud Sync, Android V10 &amp; Vercel Gemini.</li></ul></article>
          <article class="glass-card top-accent" style="--accent:#00E5FF"><span class="pill">PHASE 2 • NEXT</span><h3>Prospective Clinical Validation</h3><ul><li><strong>IRB Wearable Study:</strong> Multi-center longitudinal ESP32-S3 trial.</li><li><strong>External Calibration:</strong> Multi-ethnic validation across all 5 branches.</li><li><strong>Clinician UX Study:</strong> Evaluate 10-Min Wear Hub triage impact.</li></ul></article>
          <article class="glass-card top-accent" style="--accent:#A78BFA"><span class="pill">PHASE 3 • SCALE</span><h3>Accessible Preventive Care</h3><ul><li><strong>Federated Updates:</strong> Privacy-preserving cross-clinic learning.</li><li><strong>Bidirectional FHIR:</strong> Live EHR sync without vendor lock-in.</li><li><strong>Open Hardware:</strong> Low-cost deployment for underserved clinics.</li></ul></article>
        </div>
        <div class="glass-card top-accent cta-banner" style="--accent:#00E5FF">
          <div>
            <h3>Thank You — Questions &amp; Live Demo Ready</h3>
            <p class="mono cyan">Live Demo: 40 Hz ESP32-S3 BLE + Android V10.0 + Remote Doctor Cloud Sync</p>
          </div>
          <div class="cta-right">
            <span class="pill solid" style="--accent:#00E676">ENDO-TWIN NEXUS V10.0</span>
            <span class="mono muted small">Research &amp; Screening Prototype</span>
          </div>
        </div>"""))

    notes_json = json.dumps(notes_list, ensure_ascii=False)

    full_html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>ENDO-TWIN NEXUS (V10.0) — 20-Slide Clinical AI Presentation</title>
<style>
  :root {{
    --bg: #0B0F19;
    --glass: rgba(22, 31, 48, 0.78);
    --glass-deep: rgba(16, 24, 40, 0.88);
    --border: rgba(39, 55, 86, 0.75);
    --cyan: #00E5FF;
    --violet: #7C4DFF;
    --violet-soft: #A78BFA;
    --emerald: #00E676;
    --amber: #FFB300;
    --white: #F8FAFC;
    --body: #CBD5E1;
    --muted: #8B9BB4;
    --in-oklab: ;
    --font-head: "Space Grotesk", "Inter", system-ui, -apple-system, sans-serif;
    --font-body: "Inter", system-ui, -apple-system, sans-serif;
    --font-mono: "JetBrains Mono", ui-monospace, SFMono-Regular, monospace;
  }}
  @supports (background: linear-gradient(in oklab, white, black)) {{
    :root {{ --in-oklab: in oklab; }}
  }}
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  html, body {{
    height: 100%; width: 100%; overflow: hidden;
    background: var(--bg); color: var(--body);
    font-family: var(--font-body);
    -webkit-font-smoothing: antialiased;
  }}
  body {{
    background-image:
      radial-gradient(circle at 86% 18%, rgba(0, 229, 255, 0.14), transparent 42%),
      radial-gradient(circle at 12% 86%, rgba(124, 77, 255, 0.16), transparent 46%),
      radial-gradient(rgba(148, 163, 184, 0.08) 1px, transparent 1px);
    background-size: 100% 100%, 100% 100%, 36px 36px;
    display: flex; align-items: center; justify-content: center;
  }}
  .deck-stage {{
    width: min(96vw, calc(96vh * 16 / 9));
    aspect-ratio: 16 / 9;
    position: relative;
    border-radius: 16px;
    overflow: hidden;
    box-shadow: 0 28px 90px rgba(0, 0, 0, 0.65), 0 0 0 1px rgba(0, 229, 255, 0.18);
    background: rgba(11, 15, 25, 0.85);
  }}
  .slide {{
    position: absolute; inset: 0;
    padding: 2.6% 4.2% 2.0%;
    display: none; flex-direction: column;
    view-transition-name: slide-canvas;
  }}
  .slide.active {{ display: flex; }}

  /* Directional View Transitions (progressive enhancement) */
  @keyframes slide-to-left {{ to {{ transform: translateX(-6%); opacity: 0; }} }}
  @keyframes slide-from-right {{ from {{ transform: translateX(6%); opacity: 0; }} }}
  @keyframes slide-to-right {{ to {{ transform: translateX(6%); opacity: 0; }} }}
  @keyframes slide-from-left {{ from {{ transform: translateX(-6%); opacity: 0; }} }}
  ::view-transition-group(slide-canvas) {{ animation-duration: 0.28s; animation-timing-function: cubic-bezier(0.22, 1, 0.36, 1); }}
  html:active-view-transition-type(forward)::view-transition-old(slide-canvas) {{ animation-name: slide-to-left; }}
  html:active-view-transition-type(forward)::view-transition-new(slide-canvas) {{ animation-name: slide-from-right; }}
  html:active-view-transition-type(backward)::view-transition-old(slide-canvas) {{ animation-name: slide-to-right; }}
  html:active-view-transition-type(backward)::view-transition-new(slide-canvas) {{ animation-name: slide-from-left; }}
  @media (prefers-reduced-motion: reduce) {{
    ::view-transition-group(slide-canvas) {{ animation: none !important; }}
  }}

  /* Header & Footer */
  .slide-header {{ display: flex; justify-content: space-between; align-items: flex-start; gap: 1rem; }}
  .slide-header h2 {{
    font-family: var(--font-head); font-size: clamp(1.2rem, 2.2vw, 2.05rem);
    color: var(--white); font-weight: 700; letter-spacing: -0.02em; margin-top: 0.3rem;
  }}
  .subtitle {{ color: var(--muted); font-size: clamp(0.74rem, 1.05vw, 0.96rem); margin-top: 0.22rem; }}
  .eyebrow {{
    display: inline-block; font-family: var(--font-mono); font-size: clamp(0.62rem, 0.78vw, 0.74rem);
    font-weight: 700; letter-spacing: 0.08em; color: var(--accent, var(--cyan));
    background: var(--glass-deep); border: 1px solid color-mix(in oklab, var(--accent, var(--cyan)) 60%, transparent);
    padding: 0.24rem 0.7rem; border-radius: 999px;
  }}
  .header-rule {{
    height: 2px; width: 100%; margin: 0.72rem 0 0.88rem;
    background: linear-gradient(90deg var(--in-oklab), var(--accent, var(--cyan)), var(--violet));
    border-radius: 2px;
  }}
  .header-kpi {{
    background: var(--glass-deep); border: 1px solid rgba(0, 230, 118, 0.55);
    border-radius: 12px; padding: 0.45rem 0.9rem; text-align: center;
  }}
  .header-kpi strong {{ display: block; font-family: var(--font-mono); font-size: clamp(1rem, 1.55vw, 1.4rem); color: var(--emerald); }}
  .header-kpi span {{ font-family: var(--font-mono); font-size: clamp(0.58rem, 0.72vw, 0.68rem); color: var(--body); }}
  .slide-content {{ flex: 1; display: flex; flex-direction: column; gap: 0.78rem; min-height: 0; }}
  .slide-footer {{
    margin-top: auto; padding-top: 0.55rem; border-top: 1px solid var(--border);
    display: flex; justify-content: space-between; align-items: center;
    font-size: clamp(0.62rem, 0.78vw, 0.74rem); color: var(--muted);
  }}

  /* Glass Cards */
  .glass-card {{
    background: var(--glass);
    backdrop-filter: blur(18px); -webkit-backdrop-filter: blur(18px);
    border: 1px solid color-mix(in oklab, var(--accent, #273756) 40%, #273756);
    border-radius: 12px; padding: 0.85rem 1.0rem;
    position: relative; overflow: hidden;
    box-shadow: 0 10px 28px rgba(0, 0, 0, 0.28);
  }}
  .glass-card.top-accent::before {{
    content: ""; position: absolute; top: 0; left: 0.8rem; right: 0.8rem; height: 3px;
    background: var(--accent, var(--cyan)); border-radius: 0 0 4px 4px;
  }}
  .glass-card.left-accent::before {{
    content: ""; position: absolute; top: 0.5rem; bottom: 0.5rem; left: 0; width: 4px;
    background: var(--accent, var(--cyan)); border-radius: 0 4px 4px 0;
  }}
  .glass-card h3 {{ font-family: var(--font-head); color: var(--white); font-size: clamp(0.84rem, 1.22vw, 1.12rem); margin-bottom: 0.35rem; }}
  .glass-card p, .glass-card li {{ font-size: clamp(0.68rem, 0.96vw, 0.88rem); line-height: 1.42; color: var(--body); }}
  .glass-card ul {{ list-style: none; display: flex; flex-direction: column; gap: 0.36rem; margin-top: 0.3rem; }}
  .glass-card li::before {{ content: "▸ "; color: var(--accent, var(--cyan)); font-weight: 700; }}
  .glass-card strong {{ color: var(--white); }}
  code {{ font-family: var(--font-mono); font-size: 0.88em; color: var(--cyan); }}
  .mono {{ font-family: var(--font-mono); }}
  .mono-sm {{ font-family: var(--font-mono); font-size: 0.72rem; color: var(--accent, var(--cyan)); font-weight: 700; }}
  .cyan {{ color: var(--cyan) !important; }} .violet {{ color: var(--violet-soft) !important; }}
  .emerald {{ color: var(--emerald) !important; }} .amber {{ color: var(--amber) !important; }} .muted {{ color: var(--muted) !important; }}
  .small {{ font-size: 0.78rem !important; }} .tiny-center {{ text-align: center; font-size: 0.72rem !important; margin-top: 0.35rem; }}

  .pill {{
    display: inline-flex; align-items: center; justify-content: center;
    font-family: var(--font-mono); font-size: clamp(0.58rem, 0.74vw, 0.70rem); font-weight: 700;
    padding: 0.18rem 0.56rem; border-radius: 999px; white-space: nowrap;
    color: var(--accent, var(--cyan)); background: var(--glass-deep);
    border: 1px solid color-mix(in oklab, var(--accent, var(--cyan)) 68%, transparent);
  }}
  .pill.solid {{ background: var(--accent, var(--cyan)); color: #090D16; border-color: transparent; }}
  .card-top {{ display: flex; justify-content: space-between; align-items: center; gap: 0.5rem; margin-bottom: 0.3rem; }}

  /* Hero Slide */
  .hero-grid {{ flex: 1; display: grid; grid-template-columns: 1.55fr 1fr; gap: 1.4rem; align-items: center; min-height: 0; }}
  .hero-title {{ font-family: var(--font-head); font-size: clamp(2.1rem, 3.8vw, 3.45rem); color: var(--white); font-weight: 800; letter-spacing: -0.03em; margin-top: 0.65rem; }}
  .hero-ver {{ font-size: clamp(0.78rem, 1.1vw, 1rem); font-weight: 700; margin-top: 0.25rem; }}
  .hero-rule {{ height: 4px; width: 68%; margin: 0.85rem 0; border-radius: 3px; background: linear-gradient(90deg var(--in-oklab), var(--cyan), var(--violet)); }}
  .hero-sub {{ font-size: clamp(0.95rem, 1.45vw, 1.32rem); color: var(--body); line-height: 1.35; margin-bottom: 1.1rem; }}
  .hero-cards {{ display: grid; grid-template-columns: 1fr 1fr; gap: 0.7rem; }}
  .hero-visual-panel {{ display: flex; flex-direction: column; align-items: center; justify-content: center; height: 96%; }}
  .hero-visual-panel img {{ width: 88%; max-height: 74%; object-fit: contain; }}
  .hero-badges {{ display: flex; gap: 0.6rem; margin-top: 0.5rem; }}
  .disclaimer-bar {{ display: flex; justify-content: space-between; align-items: center; padding: 0.55rem 1.0rem; color: var(--amber); font-size: clamp(0.68rem, 0.88vw, 0.82rem); }}
  .disclaimer-bar strong {{ color: var(--amber); }}

  /* Layout Grids */
  .grid-2x2 {{ flex: 1; display: grid; grid-template-columns: 1fr 1fr; grid-template-rows: 1fr 1fr; gap: 0.85rem; }}
  .grid-3 {{ flex: 1; display: grid; grid-template-columns: repeat(3, 1fr); gap: 0.85rem; }}
  .grid-4 {{ flex: 1; display: grid; grid-template-columns: repeat(4, 1fr); gap: 0.75rem; }}
  .grid-4.compact {{ flex: 0 0 auto; }}
  .split-60-40 {{ flex: 1; display: grid; grid-template-columns: 1.42fr 1fr; gap: 0.9rem; min-height: 0; }}
  .split-55-45 {{ flex: 1; display: grid; grid-template-columns: 1.24fr 1fr; gap: 0.9rem; min-height: 0; }}
  .split-52-48 {{ flex: 1; display: grid; grid-template-columns: 1.1fr 1fr; gap: 0.9rem; min-height: 0; }}
  .split-50-50 {{ flex: 1; display: grid; grid-template-columns: 1fr 1fr; gap: 0.9rem; min-height: 0; }}
  .stack-md {{ display: flex; flex-direction: column; gap: 0.72rem; min-height: 0; }}
  .stack-sm {{ display: flex; flex-direction: column; gap: 0.52rem; flex: 1; justify-content: center; }}

  /* Specialized Components */
  .icon-card {{ display: flex; gap: 0.85rem; align-items: flex-start; }}
  .ico {{ width: 46px; height: 46px; flex-shrink: 0; }}
  .ico-lg {{ width: 52px; height: 52px; margin: 0 auto 0.5rem; display: block; }}
  .accent-note {{ color: var(--accent) !important; font-weight: 600; margin-top: 0.45rem; font-size: 0.8rem !important; }}
  .flow-strip {{ display: flex; align-items: center; justify-content: space-between; gap: 0.5rem; }}
  .flow-strip .pill {{ flex: 1; padding: 0.34rem; }}
  .arrow, .pipe-arrow {{ color: var(--cyan); font-weight: 700; font-size: 1.15rem; align-self: center; }}
  .pillar {{ display: flex; flex-direction: column; }}
  .pillar h3 {{ text-align: center; }}
  .pillar .pill {{ margin-top: auto; align-self: center; }}
  .pipeline-5 {{ flex: 1; display: grid; grid-template-columns: 1fr auto 1fr auto 1fr auto 1fr auto 1fr; gap: 0.42rem; align-items: stretch; }}
  .stage {{ display: flex; flex-direction: column; gap: 0.35rem; }}
  .stage .pill:last-child {{ margin-top: auto; }}
  .bus-bar {{ padding: 0.55rem 0.95rem; display: flex; align-items: center; gap: 1rem; flex-wrap: wrap; }}
  .fit-img {{ width: 100%; height: 100%; object-fit: contain; border-radius: 8px; display: block; }}
  .chart-frame {{ background: #121A2B; border: 1px solid var(--border); border-radius: 12px; padding: 0.45rem; overflow: hidden; flex: 1; min-height: 0; display: flex; align-items: center; justify-content: center; }}
  .wide-chart {{ max-height: 49%; }}
  .chart-panel {{ display: flex; flex-direction: column; background: #121A2B; }}
  .chart-panel img {{ flex: 1; min-height: 0; }}
  .mini-item {{ background: var(--glass-deep); border-left: 3px solid var(--accent); border-radius: 8px; padding: 0.45rem 0.65rem; display: flex; flex-direction: column; gap: 0.1rem; }}
  .mini-item strong {{ font-size: 0.82rem; color: var(--white); }}
  .mini-item code {{ font-size: 0.72rem; color: var(--accent); }}
  .mini-item span {{ font-size: 0.73rem; color: var(--body); }}
  .full-pill {{ width: 100%; margin-top: 0.5rem; padding: 0.3rem; }}
  .chip-row {{ display: flex; flex-wrap: wrap; gap: 0.45rem; margin-top: 0.55rem; }}
  .honesty-box {{ background: rgba(11, 28, 26, 0.85); }}

  /* Clinical Tables */
  .clinical-table {{ width: 100%; border-collapse: separate; border-spacing: 0 0.44rem; }}
  .clinical-table thead th {{
    text-align: left; font-family: var(--font-mono); font-size: clamp(0.62rem, 0.76vw, 0.72rem);
    color: var(--cyan); padding: 0.45rem 0.7rem; background: var(--glass-deep);
    border-top: 1px solid rgba(0, 229, 255, 0.3); border-bottom: 1px solid rgba(0, 229, 255, 0.3);
  }}
  .clinical-table tbody tr {{ background: var(--glass); }}
  .clinical-table tbody td {{
    padding: 0.55rem 0.7rem; font-size: clamp(0.68rem, 0.88vw, 0.82rem); color: var(--body);
    border-top: 1px solid var(--border); border-bottom: 1px solid var(--border);
  }}
  .clinical-table tbody td:first-child {{ border-left: 4px solid var(--accent, var(--cyan)); border-radius: 8px 0 0 8px; }}
  .clinical-table tbody td:last-child {{ border-radius: 0 8px 8px 0; }}
  .out-col {{ color: var(--accent, var(--cyan)) !important; font-weight: 600; }}
  .bench-table td {{ padding: 0.62rem 0.52rem; }}
  .bench-table small {{ color: var(--muted); font-size: 0.68rem; }}

  .tier-row {{ display: grid; grid-template-columns: 1fr auto 1fr auto 1fr; gap: 0.5rem; align-items: stretch; }}
  .micro-bars {{ display: flex; flex-direction: column; gap: 0.38rem; margin-top: 0.55rem; }}
  .mbar {{ display: grid; grid-template-columns: 1.2fr 1.4fr 0.75fr; align-items: center; gap: 0.5rem; font-family: var(--font-mono); font-size: 0.72rem; }}
  .mbar i {{ display: block; height: 8px; border-radius: 99px; }}
  .mbar b {{ text-align: right; }}

  .kpi-row {{ flex: 0 0 auto; }}
  .kpi-num {{ font-family: var(--font-mono); font-size: clamp(1.4rem, 2.5vw, 2.3rem); font-weight: 800; color: var(--accent); }}
  .gate-list {{ display: flex; flex-direction: column; gap: 0.42rem; margin-top: 0.45rem; }}
  .gate-row {{ display: flex; justify-content: space-between; align-items: center; background: var(--glass-deep); border-left: 3px solid var(--emerald); padding: 0.42rem 0.65rem; border-radius: 7px; font-size: 0.82rem; color: var(--white); }}
  .gate-row code {{ color: var(--emerald); font-weight: 700; }}

  .plat-row {{ display: grid; grid-template-columns: auto 1.05fr 2fr; gap: 0.85rem; align-items: center; padding: 0.65rem 0.95rem; }}
  .plat-name {{ display: flex; flex-direction: column; gap: 0.2rem; }}
  .plat-name h3 {{ margin: 0; font-size: 0.96rem; }}
  .roadmap-grid {{ flex: 1; }}
  .cta-banner {{ display: flex; justify-content: space-between; align-items: center; gap: 1rem; background: var(--glass-deep); }}
  .cta-banner h3 {{ font-size: clamp(1.05rem, 1.55vw, 1.45rem); }}
  .cta-right {{ display: flex; flex-direction: column; align-items: center; gap: 0.3rem; }}

  /* Floating Presenter Controls & Speaker Notes Drawer */
  .controls {{
    position: fixed; bottom: 14px; right: 18px; z-index: 40;
    display: flex; gap: 0.4rem; background: rgba(11, 15, 25, 0.86);
    border: 1px solid var(--border); padding: 0.32rem 0.5rem; border-radius: 999px;
    backdrop-filter: blur(12px);
  }}
  .controls button {{
    background: transparent; border: 1px solid transparent; color: var(--body);
    font-family: var(--font-mono); font-size: 0.72rem; padding: 0.26rem 0.6rem;
    border-radius: 999px; cursor: pointer; transition: background 0.15s, color 0.15s;
  }}
  .controls button:hover, .controls button:focus-visible {{ background: rgba(0, 229, 255, 0.16); color: var(--cyan); outline: none; }}
  .notes-drawer {{
    position: fixed; left: 50%; bottom: 62px; transform: translateX(-50%);
    width: min(860px, 92vw); max-height: 36vh; overflow-y: auto; z-index: 50;
    background: rgba(11, 15, 25, 0.95); border: 1px solid rgba(0, 229, 255, 0.45);
    border-radius: 14px; padding: 1rem 1.25rem; box-shadow: 0 20px 60px rgba(0,0,0,0.7);
    backdrop-filter: blur(18px); display: none;
  }}
  .notes-drawer.open {{ display: block; }}
  .notes-drawer h4 {{ font-family: var(--font-mono); font-size: 0.78rem; color: var(--cyan); margin-bottom: 0.45rem; }}
  .notes-drawer p {{ font-size: 0.86rem; line-height: 1.55; color: var(--body); white-space: pre-line; }}

  @media print {{
    body {{ display: block; background: var(--bg); overflow: visible; }}
    .deck-stage {{ width: 100%; aspect-ratio: auto; box-shadow: none; overflow: visible; }}
    .slide {{ position: relative; display: flex !important; page-break-after: always; height: 100vh; }}
    .controls, .notes-drawer {{ display: none !important; }}
  }}
</style>
</head>
<body>
  <main class="deck-stage" id="deck">
    {''.join(slides_html)}
  </main>

  <aside class="notes-drawer" id="notesDrawer" aria-live="polite">
    <h4 id="notesTitle">SPEAKER NOTES — SLIDE 01 / 18</h4>
    <p id="notesBody"></p>
  </aside>

  <nav class="controls" aria-label="Presentation controls">
    <button id="prevBtn" title="Previous Slide (←)">← Prev</button>
    <button id="notesBtn" title="Toggle Speaker Notes (S)">Notes (S)</button>
    <button id="fsBtn" title="Toggle Fullscreen (F)">Fullscreen</button>
    <button id="nextBtn" title="Next Slide (→)">Next →</button>
  </nav>

<script>
  const NOTES = {notes_json};
  const slides = Array.from(document.querySelectorAll('.slide'));
  const notesDrawer = document.getElementById('notesDrawer');
  const notesTitle = document.getElementById('notesTitle');
  const notesBody = document.getElementById('notesBody');
  let current = 0;

  function updateNotes() {{
    const num = String(current + 1).padStart(2, '0');
    notesTitle.textContent = `SPEAKER NOTES — SLIDE ${{num}} / 18`;
    notesBody.textContent = NOTES[current] || '';
  }}

  function showSlide(target, direction) {{
    const nextIdx = Math.max(0, Math.min(slides.length - 1, target));
    if (nextIdx === current) return;
    const apply = () => {{
      slides[current].classList.remove('active');
      current = nextIdx;
      slides[current].classList.add('active');
      updateNotes();
    }};
    if (document.startViewTransition && direction) {{
      try {{
        document.startViewTransition({{ update: apply, types: [direction] }});
      }} catch (_) {{
        document.startViewTransition(apply);
      }}
    }} else {{
      apply();
    }}
  }}

  document.getElementById('prevBtn').addEventListener('click', () => showSlide(current - 1, 'backward'));
  document.getElementById('nextBtn').addEventListener('click', () => showSlide(current + 1, 'forward'));
  document.getElementById('notesBtn').addEventListener('click', () => notesDrawer.classList.toggle('open'));
  document.getElementById('fsBtn').addEventListener('click', () => {{
    if (!document.fullscreenElement) document.documentElement.requestFullscreen?.();
    else document.exitFullscreen?.();
  }});

  window.addEventListener('keydown', (e) => {{
    if (['ArrowRight', 'PageDown', ' '].includes(e.key)) {{ e.preventDefault(); showSlide(current + 1, 'forward'); }}
    else if (['ArrowLeft', 'PageUp'].includes(e.key)) {{ e.preventDefault(); showSlide(current - 1, 'backward'); }}
    else if (e.key === 'Home') showSlide(0, 'backward');
    else if (e.key === 'End') showSlide(slides.length - 1, 'forward');
    else if (e.key.toLowerCase() === 's') notesDrawer.classList.toggle('open');
    else if (e.key.toLowerCase() === 'f') document.getElementById('fsBtn').click();
    else if (e.key === 'Escape') notesDrawer.classList.remove('open');
  }});

  updateNotes();
</script>
</body>
</html>"""
    out_html.write_text(full_html, encoding="utf-8")


# ==============================================================================
# MAIN ENTRYPOINT
# ==============================================================================
def main() -> None:
    repo_root = SCRIPT_DIR.parent
    asset_dir = Path("/tmp/v10_deck_assets")
    print("=" * 78)
    print("  ENDO-TWIN NEXUS (V10.0) — 20-Slide Presentation Builder")
    print("=" * 78)
    print("[1/3] Generating high-DPI Dark Clinical Glassmorphism visual assets...")
    assets = generate_all_assets(asset_dir)
    print(f"      Generated {len(assets)} assets.")

    print("[2/3] Building 20-slide PowerPoint presentation (.pptx) with speaker notes...")
    builder = DeckBuilder(assets)
    slide_builders = [
        build_slide_01, build_slide_02, build_slide_03, build_slide_04,
        build_slide_05, build_slide_06, build_slide_07, build_slide_08,
        build_slide_09, build_slide_10, build_slide_11, build_slide_12,
        build_slide_13, build_slide_14, build_slide_15, build_slide_16,
        build_slide_17, build_slide_18_cloud, build_slide_19_android_ble, build_slide_18,
    ]
    for idx, fn in enumerate(slide_builders, start=1):
        fn(builder)
        print(f"      Slide {idx:02d}/{TOTAL_SLIDES} built.")

    pptx_path = repo_root / "ENDO_TWIN_NEXUS_V10_Presentation.pptx"
    builder.prs.save(str(pptx_path))
    print(f"      Saved PPTX: {pptx_path} ({pptx_path.stat().st_size:,} bytes)")

    print("[3/3] Building matching standalone interactive HTML keynote deck...")
    html_path = repo_root / "ENDO_TWIN_NEXUS_V10_Presentation.html"
    build_interactive_html_deck(builder.prs, assets, html_path)
    print(f"      Saved HTML: {html_path} ({html_path.stat().st_size:,} bytes)")

    exports_dir = repo_root / "exports"
    if exports_dir.is_dir():
        shutil.copy2(pptx_path, exports_dir / pptx_path.name)
        shutil.copy2(html_path, exports_dir / html_path.name)
        print(f"      Export copies synced to {exports_dir}/")

    print("=" * 78)
    print("  BUILD COMPLETE — Run scripts/verify_v10_presentation.py to audit & preview.")
    print("=" * 78)


if __name__ == "__main__":
    main()
