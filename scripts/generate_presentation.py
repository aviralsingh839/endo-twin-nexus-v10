#!/usr/bin/env python3
"""
ENDO-TWIN NEXUS V9.0 - Master Technical Presentation Generator
Generates a publication-grade, visually stunning 26-slide PowerPoint presentation
covering every architectural, clinical, algorithmic, hardware, and user experience topic in depth.
"""

import sys
import os
import pptx
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN
from pptx.enum.shapes import MSO_SHAPE
from pptx.oxml import parse_xml

# ==============================================================================
# COLOR PALETTE & DESIGN SYSTEM
# ==============================================================================
BG_DARK = RGBColor(8, 12, 22)           # #080C16 Midnight Obsidian
BG_TOP = RGBColor(10, 17, 34)           # #0A1122 Deep Navy
CARD_BG = RGBColor(16, 26, 46)          # #101A2E Deep Slate Card
CARD_BG_ALT = RGBColor(13, 22, 38)      # #0D1626 Alternate Card Surface
CARD_BG_HERO = RGBColor(20, 24, 52)     # #141834 Hero Tinted Card
CARD_BORDER = RGBColor(29, 44, 71)      # #1D2C47 Subtle Card Border
CARD_BORDER_HI = RGBColor(46, 70, 110)  # #2E466E Highlight Border

# Gradients (XML hex strings)
GRAD_INDIGO = "4F46E5"
GRAD_BLUE = "3B82F6"
GRAD_CYAN = "06B6D4"
GRAD_VIOLET = "8B5CF6"
GRAD_EMERALD = "10B981"
GRAD_ROSE = "E11D48"

# Semantic Accents
CYAN = RGBColor(56, 189, 248)          # #38BDF8 Sky Cyan
EMERALD = RGBColor(52, 211, 153)       # #34D399 Live / Normal / Success
AMBER = RGBColor(251, 191, 36)         # #FBBF24 Warning / Moderate
CORAL = RGBColor(248, 113, 113)        # #F87171 Alert / High Risk
PURPLE = RGBColor(167, 139, 250)       # #A78BFA Analytical / Derived
TEAL = RGBColor(20, 184, 166)          # #14B8A6 Medical Teal
INDIGO = RGBColor(99, 102, 241)        # #6366F1 Core Accent

# Typography Colors
TEXT_TITLE = RGBColor(248, 250, 252)   # #F8FAFC Pure Crisp White
TEXT_SUBTITLE = RGBColor(148, 163, 184)# #94A3B8 Slate Silver
TEXT_BODY = RGBColor(226, 232, 240)    # #E2E8F0 Light Gray Body
TEXT_MUTED = RGBColor(100, 116, 139)   # #64748B Dim Slate
TEXT_DARK = RGBColor(15, 23, 42)       # #0F172A Dark for Light Badges

FONT_HEADING = "Segoe UI"
FONT_BODY = "Segoe UI"
FONT_MONO = "Consolas"

# ==============================================================================
# HELPER UTILITIES
# ==============================================================================
def apply_linear_gradient(shape, c1_hex=GRAD_INDIGO, c2_hex=GRAD_BLUE, c3_hex=GRAD_CYAN, angle=0):
    """Applies a smooth 3-stop linear gradient fill using OpenXML."""
    grad_xml = f"""
    <a:gradFill xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" flip="none" rotWithShape="1">
        <a:gsLst>
            <a:gs pos="0">
                <a:srgbClr val="{c1_hex}"/>
            </a:gs>
            <a:gs pos="50000">
                <a:srgbClr val="{c2_hex}"/>
            </a:gs>
            <a:gs pos="100000">
                <a:srgbClr val="{c3_hex}"/>
            </a:gs>
        </a:gsLst>
        <a:lin ang="{angle}" scaled="1"/>
    </a:gradFill>
    """
    spPr = shape.element.spPr
    for child in list(spPr):
        if child.tag.endswith('Fill') or child.tag.endswith('solidFill'):
            spPr.remove(child)
    spPr.append(parse_xml(grad_xml))


def set_card_glow(shape, border_color=CARD_BORDER, border_width_pt=1.2):
    """Sets clean sleek card border."""
    shape.line.color.rgb = border_color
    shape.line.width = Pt(border_width_pt)


class SlideBuilder:
    def __init__(self, prs, total_slides=26):
        self.prs = prs
        self.total_slides = total_slides

    def new_slide(self):
        blank_layout = self.prs.slide_layouts[6]
        slide = self.prs.slides.add_slide(blank_layout)
        
        # Base Dark Canvas Fill
        bg = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, Inches(13.333), Inches(7.5))
        bg.fill.solid()
        bg.fill.fore_color.rgb = BG_DARK
        bg.line.fill.background()
        return slide

    def add_header(self, slide, eyebrow, title, subtitle, slide_idx):
        # 1. Eyebrow Badge Pill
        pill = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.8), Inches(0.38), Inches(3.2), Inches(0.28))
        pill.fill.solid()
        pill.fill.fore_color.rgb = RGBColor(16, 28, 54)
        pill.line.color.rgb = RGBColor(46, 75, 125)
        pill.line.width = Pt(1.0)
        ptf = pill.text_frame
        ptf.word_wrap = False
        ptf.margin_top = Pt(2)
        ptf.margin_bottom = Pt(2)
        ptf.margin_left = Pt(8)
        p = ptf.paragraphs[0]
        p.text = eyebrow.upper()
        p.font.name = FONT_BODY
        p.font.size = Pt(8.5)
        p.font.bold = True
        p.font.color.rgb = CYAN

        # 2. Slide Title
        tb = slide.shapes.add_textbox(Inches(0.8), Inches(0.68), Inches(11.733), Inches(0.52))
        tf = tb.text_frame
        tf.word_wrap = True
        tf.margin_left = tf.margin_top = tf.margin_right = tf.margin_bottom = 0
        p = tf.paragraphs[0]
        p.text = title
        p.font.name = FONT_HEADING
        p.font.size = Pt(21)
        p.font.bold = True
        p.font.color.rgb = TEXT_TITLE

        # 3. Subtitle / Context Line
        tb_sub = slide.shapes.add_textbox(Inches(0.8), Inches(1.22), Inches(11.733), Inches(0.32))
        tf_sub = tb_sub.text_frame
        tf_sub.word_wrap = True
        tf_sub.margin_left = tf_sub.margin_top = tf_sub.margin_right = tf_sub.margin_bottom = 0
        p_sub = tf_sub.paragraphs[0]
        p_sub.text = subtitle
        p_sub.font.name = FONT_BODY
        p_sub.font.size = Pt(10.5)
        p_sub.font.color.rgb = TEXT_SUBTITLE

        # 4. Signature Horizon Gradient Ribbon
        ribbon = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.8), Inches(1.58), Inches(11.733), Inches(0.04))
        ribbon.line.fill.background()
        apply_linear_gradient(ribbon, GRAD_INDIGO, GRAD_BLUE, GRAD_CYAN, angle=0)

        # 5. Slide Footer
        self.add_footer(slide, slide_idx)

    def add_footer(self, slide, slide_idx):
        footer_line = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.8), Inches(6.92), Inches(11.733), Inches(0.015))
        footer_line.fill.solid()
        footer_line.fill.fore_color.rgb = CARD_BORDER
        footer_line.line.fill.background()

        tb = slide.shapes.add_textbox(Inches(0.8), Inches(7.00), Inches(5.0), Inches(0.28))
        tf = tb.text_frame
        tf.margin_left = tf.margin_top = tf.margin_right = tf.margin_bottom = 0
        p = tf.paragraphs[0]
        p.text = "ENDO-TWIN NEXUS V9.0 | Multimodal AI Digital Hormone Twin"
        p.font.name = FONT_BODY
        p.font.size = Pt(8.5)
        p.font.color.rgb = TEXT_MUTED

        tb_mid = slide.shapes.add_textbox(Inches(5.0), Inches(7.00), Inches(5.0), Inches(0.28))
        tf_mid = tb_mid.text_frame
        tf_mid.margin_left = tf_mid.margin_top = tf_mid.margin_right = tf_mid.margin_bottom = 0
        p_mid = tf_mid.paragraphs[0]
        p_mid.alignment = PP_ALIGN.CENTER
        p_mid.text = "Research / Risk-Screening Architecture • 100% Offline Local Execution"
        p_mid.font.name = FONT_BODY
        p_mid.font.size = Pt(8.5)
        p_mid.font.color.rgb = TEXT_MUTED

        tb_right = slide.shapes.add_textbox(Inches(10.533), Inches(7.00), Inches(2.0), Inches(0.28))
        tf_right = tb_right.text_frame
        tf_right.margin_left = tf_right.margin_top = tf_right.margin_right = tf_right.margin_bottom = 0
        p_right = tf_right.paragraphs[0]
        p_right.alignment = PP_ALIGN.RIGHT
        p_right.text = f"Slide {slide_idx:02d} / {self.total_slides:02d}"
        p_right.font.name = FONT_MONO
        p_right.font.size = Pt(8.5)
        p_right.font.color.rgb = CYAN

    def add_card(self, slide, left, top, width, height, title="", title_color=CYAN, bg_color=CARD_BG, border_color=CARD_BORDER, has_accent_bar=True):
        card = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, left, top, width, height)
        card.fill.solid()
        card.fill.fore_color.rgb = bg_color
        set_card_glow(card, border_color, 1.2)

        if has_accent_bar:
            bar = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, left + Inches(0.02), top + Inches(0.02), width - Inches(0.04), Inches(0.05))
            bar.line.fill.background()
            apply_linear_gradient(bar, GRAD_INDIGO, GRAD_BLUE, GRAD_CYAN, angle=0)

        if title:
            tb = slide.shapes.add_textbox(left + Inches(0.18), top + Inches(0.14), width - Inches(0.36), Inches(0.35))
            tf = tb.text_frame
            tf.word_wrap = True
            tf.margin_left = tf.margin_top = tf.margin_right = tf.margin_bottom = 0
            p = tf.paragraphs[0]
            p.text = title.upper()
            p.font.name = FONT_HEADING
            p.font.size = Pt(11)
            p.font.bold = True
            p.font.color.rgb = title_color

        return card

    def add_kpi_card(self, slide, left, top, width, height, value, label, subtext="", value_color=CYAN, badge_text=None, badge_color=EMERALD):
        card = self.add_card(slide, left, top, width, height, title="", has_accent_bar=True)
        
        tb = slide.shapes.add_textbox(left + Inches(0.16), top + Inches(0.14), width - Inches(0.32), height - Inches(0.24))
        tf = tb.text_frame
        tf.word_wrap = True
        tf.margin_left = tf.margin_top = tf.margin_right = tf.margin_bottom = 0
        
        # Large Value
        p_val = tf.paragraphs[0]
        p_val.text = str(value)
        p_val.font.name = FONT_HEADING
        p_val.font.size = Pt(26)
        p_val.font.bold = True
        p_val.font.color.rgb = value_color
        
        # Label
        p_lbl = tf.add_paragraph()
        p_lbl.text = label
        p_lbl.font.name = FONT_HEADING
        p_lbl.font.size = Pt(11)
        p_lbl.font.bold = True
        p_lbl.font.color.rgb = TEXT_TITLE
        p_lbl.space_before = Pt(3)

        # Subtext
        if subtext:
            p_sub = tf.add_paragraph()
            p_sub.text = subtext
            p_sub.font.name = FONT_BODY
            p_sub.font.size = Pt(8.5)
            p_sub.font.color.rgb = TEXT_SUBTITLE
            p_sub.space_before = Pt(2)

        # Optional Badge
        if badge_text:
            badge = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, left + width - Inches(1.15), top + Inches(0.15), Inches(1.0), Inches(0.24))
            badge.fill.solid()
            badge.fill.fore_color.rgb = RGBColor(16, 36, 32)
            badge.line.color.rgb = badge_color
            badge.line.width = Pt(1.0)
            btf = badge.text_frame
            btf.margin_left = btf.margin_right = btf.margin_top = btf.margin_bottom = 0
            bp = btf.paragraphs[0]
            bp.alignment = PP_ALIGN.CENTER
            bp.text = badge_text
            bp.font.name = FONT_HEADING
            bp.font.size = Pt(7.5)
            bp.font.bold = True
            bp.font.color.rgb = badge_color

        return card

    def add_table(self, slide, left, top, width, height, headers, rows, col_widths=None):
        num_rows = len(rows) + 1
        num_cols = len(headers)
        table_shape = slide.shapes.add_table(num_rows, num_cols, left, top, width, height)
        table = table_shape.table

        if col_widths and len(col_widths) == num_cols:
            for idx, w in enumerate(col_widths):
                table.columns[idx].width = w

        # Header Row
        for c_idx, h_text in enumerate(headers):
            cell = table.cell(0, c_idx)
            cell.fill.solid()
            cell.fill.fore_color.rgb = RGBColor(22, 36, 68)
            cell.margin_left = cell.margin_right = Inches(0.08)
            cell.margin_top = cell.margin_bottom = Inches(0.05)
            p = cell.text_frame.paragraphs[0]
            p.text = h_text.upper()
            p.font.name = FONT_HEADING
            p.font.size = Pt(8.5)
            p.font.bold = True
            p.font.color.rgb = CYAN

        # Data Rows
        for r_idx, row_data in enumerate(rows):
            row_bg = CARD_BG if r_idx % 2 == 0 else CARD_BG_ALT
            for c_idx, cell_data in enumerate(row_data):
                cell = table.cell(r_idx + 1, c_idx)
                cell.fill.solid()
                cell.fill.fore_color.rgb = row_bg
                cell.margin_left = cell.margin_right = Inches(0.08)
                cell.margin_top = cell.margin_bottom = Inches(0.04)
                p = cell.text_frame.paragraphs[0]
                
                # Check for tuple (text, color, bold)
                if isinstance(cell_data, tuple):
                    p.text = str(cell_data[0])
                    p.font.color.rgb = cell_data[1]
                    p.font.bold = cell_data[2]
                else:
                    p.text = str(cell_data)
                    p.font.color.rgb = TEXT_BODY
                    p.font.bold = False

                p.font.name = FONT_BODY
                p.font.size = Pt(8.5)

        return table_shape

    def add_bullet_list(self, slide, left, top, width, height, items, space_between_pt=5):
        tb = slide.shapes.add_textbox(left, top, width, height)
        tf = tb.text_frame
        tf.word_wrap = True
        tf.margin_left = tf.margin_top = tf.margin_right = tf.margin_bottom = 0

        for i, item in enumerate(items):
            p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
            p.space_after = Pt(space_between_pt)
            
            # Format: title, description, accent_color
            if isinstance(item, dict):
                r_sym = p.add_run()
                r_sym.text = item.get("symbol", "▸ ")
                r_sym.font.name = FONT_HEADING
                r_sym.font.size = Pt(item.get("size", 9.5))
                r_sym.font.bold = True
                r_sym.font.color.rgb = item.get("color", CYAN)

                r_title = p.add_run()
                r_title.text = item.get("title", "") + ": " if item.get("title") else ""
                r_title.font.name = FONT_HEADING
                r_title.font.size = Pt(item.get("size", 9.5))
                r_title.font.bold = True
                r_title.font.color.rgb = TEXT_TITLE

                r_desc = p.add_run()
                r_desc.text = item.get("desc", "")
                r_desc.font.name = FONT_BODY
                r_desc.font.size = Pt(item.get("size", 9.0))
                r_desc.font.color.rgb = TEXT_BODY
            else:
                p.text = f"• {item}"
                p.font.name = FONT_BODY
                p.font.size = Pt(9.0)
                p.font.color.rgb = TEXT_BODY

        return tb

# ==============================================================================
# SLIDE BUILDERS (26 COMPREHENSIVE IN-DEPTH SLIDES)
# ==============================================================================

def build_slide_01_cover(b):
    slide = b.new_slide()
    
    # Hero Deep Radiant Container
    hero = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.8), Inches(0.8), Inches(11.733), Inches(5.8))
    hero.fill.solid()
    hero.fill.fore_color.rgb = CARD_BG_HERO
    set_card_glow(hero, CARD_BORDER_HI, 2.0)
    apply_linear_gradient(hero, "161938", "0B132B", "080C16", angle=3240000)

    # Top Brand Ribbon
    ribbon = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.82), Inches(0.82), Inches(11.693), Inches(0.08))
    ribbon.line.fill.background()
    apply_linear_gradient(ribbon, GRAD_INDIGO, GRAD_BLUE, GRAD_CYAN, angle=0)

    # Eyebrow Pill
    pill = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(1.3), Inches(1.3), Inches(3.8), Inches(0.32))
    pill.fill.solid()
    pill.fill.fore_color.rgb = RGBColor(25, 35, 75)
    pill.line.color.rgb = CYAN
    pill.line.width = Pt(1.2)
    ptf = pill.text_frame
    ptf.margin_top = Pt(3)
    p = ptf.paragraphs[0]
    p.text = "RESEARCH & TECHNICAL ARCHITECTURE DOSSIER"
    p.font.name = FONT_HEADING
    p.font.size = Pt(9)
    p.font.bold = True
    p.font.color.rgb = CYAN

    # Main Title
    tb_title = slide.shapes.add_textbox(Inches(1.3), Inches(1.8), Inches(10.5), Inches(1.1))
    tf_t = tb_title.text_frame
    tf_t.word_wrap = True
    tf_t.margin_left = tf_t.margin_top = tf_t.margin_right = tf_t.margin_bottom = 0
    pt = tf_t.paragraphs[0]
    pt.text = "ENDO-TWIN NEXUS V9.0"
    pt.font.name = FONT_HEADING
    pt.font.size = Pt(40)
    pt.font.bold = True
    pt.font.color.rgb = TEXT_TITLE

    # Subtitle
    tb_sub = slide.shapes.add_textbox(Inches(1.3), Inches(2.95), Inches(10.5), Inches(0.8))
    tf_s = tb_sub.text_frame
    tf_s.word_wrap = True
    tf_s.margin_left = tf_s.margin_top = tf_s.margin_right = tf_s.margin_bottom = 0
    ps = tf_s.paragraphs[0]
    ps.text = "Multimodal In-Silico Physiological Digital Twin for Reproductive Endocrinology"
    ps.font.name = FONT_HEADING
    ps.font.size = Pt(18)
    ps.font.bold = True
    ps.font.color.rgb = CYAN

    ps2 = tf_s.add_paragraph()
    ps2.text = "Continuous Wearable Biosensing • Audited ML Ensemble • Pelvic Ultrasound CV • 100% Offline Local Sovereignty"
    ps2.font.name = FONT_BODY
    ps2.font.size = Pt(12)
    ps2.font.color.rgb = TEXT_SUBTITLE
    ps2.space_before = Pt(4)

    # 4 Pillar Badges / Quick Stat Tiles
    tiles = [
        {"val": "89.91%", "lbl": "Holdout Ensemble Acc", "sub": "ROC-AUC: 0.9574", "c": CYAN},
        {"val": "99.82%", "lbl": "5-Complication Model", "sub": "Glycemic/Cardio/Adipose", "c": EMERALD},
        {"val": "ESP32-S3", "lbl": "Edge Wearable Pod", "sub": "6-Sensor $CP3 Telemetry", "c": PURPLE},
        {"val": "100% Offline", "lbl": "Data Sovereignty", "sub": "SHA-256 Sealed Dossier", "c": AMBER},
    ]
    card_w = Inches(2.55)
    card_h = Inches(1.35)
    start_x = Inches(1.3)
    y_pos = Inches(4.2)
    gap = Inches(0.25)

    for i, t in enumerate(tiles):
        x = start_x + i * (card_w + gap)
        b.add_kpi_card(slide, x, y_pos, card_w, card_h, t["val"], t["lbl"], t["sub"], value_color=t["c"])

    # Regulatory Disclaimer Banner
    tb_disc = slide.shapes.add_textbox(Inches(1.3), Inches(5.8), Inches(10.5), Inches(0.4))
    tf_d = tb_disc.text_frame
    tf_d.margin_left = tf_d.margin_top = tf_d.margin_right = tf_d.margin_bottom = 0
    pd = tf_d.paragraphs[0]
    pd.text = "NOTICE: Research and clinical risk-screening innovation prototype. Not a commercial medical device. Does not produce a medical diagnosis. Clinical management requires licensed healthcare professionals."
    pd.font.name = FONT_BODY
    pd.font.size = Pt(8.5)
    pd.font.color.rgb = TEXT_MUTED

    b.add_footer(slide, 1)


def build_slide_02_paradigm(b):
    slide = b.new_slide()
    b.add_header(slide, "Conceptual Paradigm Shift", 
                 "The N=1 In-Silico Digital Twin Paradigm", 
                 "Transitioning from blunt population bell-curves to personalized, self-relative homeostatic baselines", 2)

    # Left Column: The Problem with Population Norms (Width: 3.6")
    b.add_card(slide, Inches(0.8), Inches(1.8), Inches(3.6), Inches(4.9), title="Population Bell-Curve Fallacy", title_color=CORAL)
    items_left = [
        {"title": "Arbitrary Norms", "desc": "Standard medicine compares individual hormone and vital levels against broad population averages, obscuring subtle early anomalies.", "color": CORAL, "symbol": "✖ "},
        {"title": "Inter-Patient Variance", "desc": "A healthy resting heart rate or basal body temperature for Patient A is pathological tachycardia or hypothermia for Patient B.", "color": CORAL, "symbol": "✖ "},
        {"title": "Late Diagnostic Detection", "desc": "By the time a patient crosses an arbitrary 95th-percentile population threshold, metabolic disease is already entrenched.", "color": CORAL, "symbol": "✖ "},
        {"title": "Frequent False Alarms", "desc": "Natural physiological outliers are repeatedly subjected to costly, anxiety-inducing invasive workups.", "color": CORAL, "symbol": "✖ "},
    ]
    b.add_bullet_list(slide, Inches(1.0), Inches(2.35), Inches(3.2), Inches(4.1), items_left, space_between_pt=8)

    # Middle Column: The N=1 In-Silico Twin Architecture (Width: 4.4")
    b.add_card(slide, Inches(4.6), Inches(1.8), Inches(4.4), Inches(4.9), title="Core Philosophy: Sense ➔ Model ➔ Predict ➔ Personalize", title_color=CYAN)
    items_mid = [
        {"title": "Sense (Edge Telemetry)", "desc": "Continuous streaming of optical PPG, electrodermal activity, precision skin thermometry, and 6-DoF inertial posture.", "color": CYAN, "symbol": "① "},
        {"title": "Model (Personal Baseline)", "desc": "Captures a 60-second gated baseline, establishing a true personal homeostatic reference (μ ± σ) in the patient's rested state.", "color": CYAN, "symbol": "② "},
        {"title": "Predict (Self-Relative Z-Score)", "desc": "Incoming signals are evaluated as standard deviation shifts relative to the patient's own history: Z = (x - μ_personal) / σ_personal.", "color": CYAN, "symbol": "③ "},
        {"title": "Personalize (Online Welford)", "desc": "Single-pass O(1) algorithm updates running baseline parameters with continuous exponential smoothing without cloud dependency.", "color": CYAN, "symbol": "④ "},
    ]
    b.add_bullet_list(slide, Inches(4.8), Inches(2.35), Inches(4.0), Inches(4.1), items_mid, space_between_pt=7)

    # Right Column: Strict Data Honesty Boundary (Width: 3.5")
    b.add_card(slide, Inches(9.2), Inches(1.8), Inches(3.333), Inches(4.9), title="Strict Data Honesty Policy", title_color=EMERALD)
    items_right = [
        {"title": "Wearable ≠ Diagnosis", "desc": "Wearable telemetry measures autonomic & thermal dynamics. It does NOT invent serum hormone levels or diagnose syndromes alone.", "color": EMERALD, "symbol": "✓ "},
        {"title": "Clinical Ground Truth", "desc": "Definitive Rotterdam evaluation strictly requires lab serum panels (androgens, LH:FSH) and pelvic ultrasonography.", "color": EMERALD, "symbol": "✓ "},
        {"title": "Zero Patient Cross-Contamination", "desc": "Baselines are cryptographically isolated per patient ID in local SQLite storage. Patient A's baseline never touches Patient B.", "color": EMERALD, "symbol": "✓ "},
        {"title": "Transparent Provenance", "desc": "Every UI data point carries an immutable provenance tag: MEASURED, DERIVED, CLINICAL, or RESEARCH_MODEL.", "color": EMERALD, "symbol": "✓ "},
    ]
    b.add_bullet_list(slide, Inches(9.4), Inches(2.35), Inches(2.933), Inches(4.1), items_right, space_between_pt=8)


def build_slide_03_problem(b):
    slide = b.new_slide()
    b.add_header(slide, "Epidemiological Problem Statement", 
                 "The Reproductive Healthcare & PCOS Diagnostic Crisis", 
                 "Severe systemic failures in diagnosis, tracking, and multi-system complication management", 3)

    # Top KPI Row: 3 Staggering Epidemiological Numbers
    kpi_w = Inches(3.75)
    gap = Inches(0.24)
    b.add_kpi_card(slide, Inches(0.8), Inches(1.8), kpi_w, Inches(1.4), "115M+", "Women Affected Globally", "8% to 13% prevalence in women of reproductive age worldwide", value_color=CORAL, badge_text="CRITICAL", badge_color=CORAL)
    b.add_kpi_card(slide, Inches(0.8) + kpi_w + gap, Inches(1.8), kpi_w, Inches(1.4), "> 70%", "Remain Completely Undiagnosed", "Majority of sufferers live with silent, progressive metabolic decline", value_color=AMBER, badge_text="SYSTEMIC GAP", badge_color=AMBER)
    b.add_kpi_card(slide, Inches(0.8) + (kpi_w + gap)*2, Inches(1.8), kpi_w, Inches(1.4), "2+ Years", "Average Diagnostic Delay", "Patients endure 3+ physician visits before receiving a definitive diagnosis", value_color=PURPLE, badge_text="CLINICAL VOID", badge_color=PURPLE)

    # Bottom 3 Comparative Failure Cards
    card_w = Inches(3.75)
    top_y = Inches(3.45)
    card_h = Inches(3.25)

    # Card 1: Consumer FemTech Apps
    b.add_card(slide, Inches(0.8), top_y, card_w, card_h, title="1. Commercial FemTech Apps", title_color=CORAL)
    items_c1 = [
        {"title": "Calendar Rhythm Fallacy", "desc": "Assumes rigid 28-day cycles with ovulation on Day 14. Completely fails women with irregular 35–90+ day cycles.", "color": CORAL},
        {"title": "Zero Biomarker Sensing", "desc": "Relies entirely on subjective manual self-reporting; lacks physiological vitals or imaging integration.", "color": CORAL},
        {"title": "Predatory Data Monetization", "desc": "Cloud servers routinely harvest and monetize intimate reproductive and fertility records to advertisers.", "color": CORAL},
    ]
    b.add_bullet_list(slide, Inches(1.0), top_y + Inches(0.48), card_w - Inches(0.4), card_h - Inches(0.55), items_c1, space_between_pt=6)

    # Card 2: Consumer Smartwatches
    b.add_card(slide, Inches(0.8) + card_w + gap, top_y, card_w, card_h, title="2. Consumer Smartwatches", title_color=AMBER)
    items_c2 = [
        {"title": "Generic Fitness Algorithms", "desc": "Designed for athletic step counting and generic sleep staging; completely blind to endocrine cycle phases.", "color": AMBER},
        {"title": "Population Bell-Curves", "desc": "Triggers constant false-positive tachycardia or fever alerts due to lack of luteal phase temperature context.", "color": AMBER},
        {"title": "No Clinical Interoperability", "desc": "Siloed proprietary apps cannot export HL7 FHIR bundles or ingest pelvic ultrasound follicle scans.", "color": AMBER},
    ]
    b.add_bullet_list(slide, Inches(1.0) + card_w + gap, top_y + Inches(0.48), card_w - Inches(0.4), card_h - Inches(0.55), items_c2, space_between_pt=6)

    # Card 3: Academic Black-Box ML
    b.add_card(slide, Inches(0.8) + (card_w + gap)*2, top_y, card_w, card_h, title="3. Academic Machine Learning", title_color=PURPLE)
    items_c3 = [
        {"title": "Opaque Black-Box Models", "desc": "Outputs uncalibrated 'Yes/No' classifications without SHAP feature attribution or medical explainability.", "color": PURPLE},
        {"title": "Static Single-Table Data", "desc": "Trained on small static cohorts without longitudinal time-series or real-time wearable integration.", "color": PURPLE},
        {"title": "Ignored Complications", "desc": "Ignores systemic multi-organ comorbidities: insulin resistance, cardiovascular strain, and endometrial risks.", "color": PURPLE},
    ]
    b.add_bullet_list(slide, Inches(1.0) + (card_w + gap)*2, top_y + Inches(0.48), card_w - Inches(0.4), card_h - Inches(0.55), items_c3, space_between_pt=6)


def build_slide_04_system_architecture(b):
    slide = b.new_slide()
    b.add_header(slide, "System Engineering & Architecture", 
                 "The 5-Tier End-to-End Operating System", 
                 "A unified stack spanning custom edge firmware, streaming signal conditioning, digital twin modeling, and clinical UI", 4)

    # 5 Horizontal Architecture Flow Layers
    layers = [
        {
            "tier": "TIER 1: PHYSICAL EDGE SENSING",
            "title": "ESP32-S3 Wearable Pod",
            "desc": "Dual PPG (GPIO4), Galvanic Skin Response (GPIO5), DS18B20 Skin Temp (GPIO6), MPU6050 6-DoF IMU (I2C 0x68), BME280 (0x76), BH1750 Lux (0x23). $CP3 XOR-CRC framed telemetry stream @ 20 Hz.",
            "color": CYAN,
            "badge": "FIRMWARE & HARDWARE"
        },
        {
            "tier": "TIER 2: STREAMING SIGNAL PROCESSING",
            "title": "Adaptive Filtering & Quality Gating",
            "desc": "Real-time DC blocker, moving median spike rejection, Butterworth bandpass (0.5–4.0 Hz), IMU dynamic acceleration gating, and blended PPG quality estimation (60% heuristic + 40% ML model).",
            "color": INDIGO,
            "badge": "DSP & ARTIFACT REJECTION"
        },
        {
            "tier": "TIER 3: IN-SILICO DIGITAL TWIN ENGINE",
            "title": "Welford Online Self-Learner",
            "desc": "PersonalBaselineEngine captures 60s quality-gated baseline (Q ≥ 0.45). Continuous O(1) Welford algorithm updates personalized μ and σ². Diurnal circadian profiles separate sleep from daytime activity.",
            "color": PURPLE,
            "badge": "N=1 ONLINE ADAPTATION"
        },
        {
            "tier": "TIER 4: CLINICAL AI & DISEASE ENSEMBLE",
            "title": "Ensemble Core & Complication Suite",
            "desc": "Soft-Voting Ensemble (Random Forest + HistGB + Balanced LR, 89.91% Acc, 0.9574 ROC-AUC). 5-Domain secondary complication models (99.82% Acc). Pelvic Ultrasound CV Follicle Analyzer & Cycle Forecaster.",
            "color": EMERALD,
            "badge": "DIAGNOSTIC & COMPUTER VISION"
        },
        {
            "tier": "TIER 5: APPLICATION & PRESENTATION LAYER",
            "title": "Workstations & Mobile Ecosystem",
            "desc": "PySide6 Doctor Workstation (10 modules) & Patient Workstation (8 tabs). Native Android Kotlin + Jetpack Compose apps. Local SQLite 18 tables, HL7 FHIR R4 JSON exporter, SHA-256 sealed Vector PDF dossier.",
            "color": TEAL,
            "badge": "WORKSTATIONS & MOBILE"
        },
    ]

    layer_h = Inches(0.88)
    gap = Inches(0.14)
    start_y = Inches(1.8)

    for i, lyr in enumerate(layers):
        y = start_y + i * (layer_h + gap)
        # Background card
        card = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.8), y, Inches(11.733), layer_h)
        card.fill.solid()
        card.fill.fore_color.rgb = CARD_BG
        set_card_glow(card, CARD_BORDER, 1.2)

        # Left Accent Indicator Block
        ind = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.85), y + Inches(0.08), Inches(0.12), layer_h - Inches(0.16))
        ind.fill.solid()
        ind.fill.fore_color.rgb = lyr["color"]
        ind.line.fill.background()

        # Text Frame
        tb = slide.shapes.add_textbox(Inches(1.15), y + Inches(0.08), Inches(8.8), layer_h - Inches(0.16))
        tf = tb.text_frame
        tf.word_wrap = True
        tf.margin_left = tf.margin_top = tf.margin_right = tf.margin_bottom = 0
        
        p_tier = tf.paragraphs[0]
        p_tier.text = lyr["tier"] + "  ▸  " + lyr["title"]
        p_tier.font.name = FONT_HEADING
        p_tier.font.size = Pt(10)
        p_tier.font.bold = True
        p_tier.font.color.rgb = lyr["color"]

        p_desc = tf.add_paragraph()
        p_desc.text = lyr["desc"]
        p_desc.font.name = FONT_BODY
        p_desc.font.size = Pt(8.5)
        p_desc.font.color.rgb = TEXT_BODY
        p_desc.space_before = Pt(2)

        # Badge Pill on Right
        badge = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(10.1), y + Inches(0.24), Inches(2.2), Inches(0.32))
        badge.fill.solid()
        badge.fill.fore_color.rgb = RGBColor(18, 30, 56)
        badge.line.color.rgb = lyr["color"]
        badge.line.width = Pt(1.0)
        btf = badge.text_frame
        btf.margin_top = Pt(3)
        bp = btf.paragraphs[0]
        bp.alignment = PP_ALIGN.CENTER
        bp.text = lyr["badge"]
        bp.font.name = FONT_HEADING
        bp.font.size = Pt(7.5)
        bp.font.bold = True
        bp.font.color.rgb = lyr["color"]


def build_slide_05_wearable_hardware(b):
    slide = b.new_slide()
    b.add_header(slide, "Embedded Hardware Engineering", 
                 "ESP32-S3 Wearable Sensor Pod & Hardware Pinout", 
                 "Clinical-grade multi-modal biosensing node engineered on low-power dual-core Espressif architecture", 5)

    # Top Left: Hardware Highlights Card (Width: 3.8")
    b.add_card(slide, Inches(0.8), Inches(1.8), Inches(3.8), Inches(4.9), title="Wearable Hardware Specifications", title_color=CYAN)
    hw_items = [
        {"title": "Core SoC", "desc": "Espressif ESP32-S3 dual-core Xtensa LX7 @ 240 MHz, 512 KB SRAM, 8 MB Flash, integrated 2.4 GHz Wi-Fi & BLE 5.0.", "color": CYAN},
        {"title": "Precision Power Bus", "desc": "Ultra-low-noise 3.3V LDO regulator with dedicated ceramic decoupling capacitors preventing analog ADC rail ripple.", "color": CYAN},
        {"title": "Optical PPG Stage", "desc": "Dual 525nm Green / 660nm Red LED optical sensor for high-contrast blood volume pulse and HRV capture.", "color": CYAN},
        {"title": "Galvanic Skin Stage", "desc": "Ag/AgCl contact electrodes with precision op-amp transimpedance circuit for tonic/phasic sweat conductance.", "color": CYAN},
        {"title": "Distal Skin Thermometry", "desc": "DS18B20 digital thermistor calibrated to ±0.05°C resolution for basal body temperature coverline detection.", "color": CYAN},
        {"title": "Inertial Posture Gating", "desc": "MPU6050 6-DoF accelerometer & gyroscope detects wrist acceleration to gate out motion-corrupted optical frames.", "color": CYAN},
    ]
    b.add_bullet_list(slide, Inches(1.0), Inches(2.35), Inches(3.4), Inches(4.2), hw_items, space_between_pt=6)

    # Right: Verified Production Hardware Pinout Table (Width: 7.6")
    b.add_card(slide, Inches(4.8), Inches(1.8), Inches(7.733), Inches(4.9), title="Production Hardware Wiring & Interface Pinout Table", title_color=EMERALD)
    
    headers = ["Component / Sensor", "Measured Biomarker", "ESP32-S3 Pin", "Voltage", "Protocol", "Sampling / Accuracy"]
    rows = [
        [("Dual Analog PPG Sensor", CYAN, True), "Pulse Waveform & HRV (RMSSD/SDNN)", "GPIO 4", "3.3V", "ADC1_CH3", "12-bit ADC, Median Filtered"],
        [("Galvanic Skin Response (GSR)", CYAN, True), "Electrodermal Skin Conductance (EDA)", "GPIO 5", "3.3V", "ADC1_CH4", "Tonic (SCL) & Phasic (SCR)"],
        [("DS18B20 Temp Probe", EMERALD, True), "Continuous Nocturnal Skin Temp", "GPIO 6", "3.3V", "1-Wire Bus", "±0.05°C, 4.7kΩ Pull-Up"],
        [("MPU6050 6-DoF IMU", INDIGO, True), "3-Axis Accel + Gyro Motion Gating", "SDA: 8, SCL: 9", "3.3V", "I2C (0x68)", "100 Hz, Dynamic ||a|| Gating"],
        [("BME280 Environmental", PURPLE, True), "Room Temp, Humidity, Pressure", "SDA: 8, SCL: 9", "3.3V", "I2C (0x76)", "Ambient Circadian Baseline"],
        [("BH1750 Ambient Lux", AMBER, True), "Circadian Light Exposure Index", "SDA: 8, SCL: 9", "3.3V", "I2C (0x23)", "1 to 65,535 Lux Dynamic Range"],
        [("Status Pulse LED", CORAL, True), "Active Heartbeat & $CP3 Packet ACK", "LED_BUILTIN", "3.3V", "Digital GPIO", "Synchronized Packet Blink"],
        [("USB Serial / Wi-Fi TCP", TEAL, True), "Telemetry Streaming Transceiver", "USB-C / Ant", "3.3V", "UART / TCP", "115200 Baud / Port 7777"],
    ]
    col_widths = [Inches(1.8), Inches(1.9), Inches(0.85), Inches(0.55), Inches(0.9), Inches(1.5)]
    b.add_table(slide, Inches(4.95), Inches(2.35), Inches(7.433), Inches(4.1), headers, rows, col_widths)


def build_slide_06_telemetry_protocols(b):
    slide = b.new_slide()
    b.add_header(slide, "Communication Architecture", 
                 "Telemetry Protocols: $CP3 Framing & BLE GATT", 
                 "High-throughput, tamper-resistant data framing ensuring zero dropped samples and zero packet corruption", 6)

    # Left: The $CP3 Framed Telemetry Protocol (Width: 5.7")
    b.add_card(slide, Inches(0.8), Inches(1.8), Inches(5.7), Inches(4.9), title="1. High-Speed $CP3 Framed Protocol", title_color=CYAN)
    
    # Packet Syntax Visual Container
    box_syntax = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(1.0), Inches(2.35), Inches(5.3), Inches(0.65))
    box_syntax.fill.solid()
    box_syntax.fill.fore_color.rgb = RGBColor(10, 18, 34)
    box_syntax.line.color.rgb = CYAN
    box_syntax.line.width = Pt(1.0)
    stf = box_syntax.text_frame
    stf.margin_top = Pt(4)
    sp = stf.paragraphs[0]
    sp.text = "$CP3,ms,ppg,gsr,ax,ay,az,gx,gy,gz,skinT,roomT,hum,press,lux,status,crc"
    sp.font.name = FONT_MONO
    sp.font.size = Pt(8.5)
    sp.font.bold = True
    sp.font.color.rgb = CYAN

    cp_items = [
        {"title": "20 Hz Telemetry Cadence", "desc": "Balanced streaming rate delivering 50ms temporal resolution while preventing serial buffer overflow.", "color": CYAN},
        {"title": "XOR Cyclic Redundancy Check (CRC)", "desc": "Every ASCII payload terminates with an XOR checksum byte. Packets with corrupted or truncated bits are instantly rejected.", "color": CYAN},
        {"title": "Hardware Status Word", "desc": "Bitfield flag encoding sensor detachment, optical saturation, battery voltage status, and I2C bus health.", "color": CYAN},
        {"title": "Dual Physical Transports", "desc": "Seamless transmission over physical USB UART (115200 baud) or wireless ESP8266 Wi-Fi TCP Bridge (Port 7777).", "color": CYAN},
    ]
    b.add_bullet_list(slide, Inches(1.0), Inches(3.15), Inches(5.3), Inches(3.3), cp_items, space_between_pt=6)

    # Right: Bluetooth Low Energy (BLE) GATT Architecture (Width: 5.8")
    b.add_card(slide, Inches(6.7), Inches(1.8), Inches(5.833), Inches(4.9), title="2. Wireless BLE 5.0 GATT Architecture", title_color=INDIGO)
    
    ble_items = [
        {"title": "Standard SIG Heart Rate Service (0x180D)", "desc": "Broadcasts real-time instantaneous heart rate and inter-beat interval (RR interval) array via Characteristic 0x2A37.", "color": INDIGO},
        {"title": "Environmental Sensing Service (0x181A)", "desc": "Exposes skin temperature (0x2A6E) and ambient atmospheric metrics conforming to standard medical Bluetooth profiles.", "color": INDIGO},
        {"title": "Custom Nexus Telemetry Service", "desc": "UUID: 4e455855-532d-454e-444f-5457494e0000. High-performance custom GATT service streaming packed 24-byte binary structs at 20 Hz.", "color": INDIGO},
        {"title": "Zero-Latency Mobile Ingestion", "desc": "Enables native Kotlin Android background syncing without battery drain or wake-lock degradation.", "color": INDIGO},
        {"title": "Automatic Reconnect & Stale Watchdog", "desc": "Client automatically retries connection every 3.0s; triggers a STALE_DATA warning if no packet arrives within 6.0s.", "color": INDIGO},
    ]
    b.add_bullet_list(slide, Inches(6.9), Inches(2.35), Inches(5.4), Inches(4.1), ble_items, space_between_pt=7)


def build_slide_07_signal_processing(b):
    slide = b.new_slide()
    b.add_header(slide, "Digital Signal Processing", 
                 "Real-Time Streaming Signal Processing & Quality Gating", 
                 "Eliminating motion artifacts, optical baseline wander, and electrical noise before feature extraction", 7)

    # 3 Column Layout: Step 1 (Filters), Step 2 (Artifact Gating), Step 3 (Blended QC)
    col_w = Inches(3.75)
    gap = Inches(0.24)

    # Card 1: Adaptive Filtering Pipeline
    b.add_card(slide, Inches(0.8), Inches(1.8), col_w, Inches(4.9), title="1. Adaptive Digital Filtering", title_color=CYAN)
    c1_items = [
        {"title": "DC Blocker Filter", "desc": "Removes low-frequency baseline drift from respiration and venous pooling: y[n] = x[n] - x[n-1] + α·y[n-1] (α = 0.95).", "color": CYAN},
        {"title": "Moving Median Smoother", "desc": "5-point moving window effectively eliminates sharp impulse spikes caused by electrostatic discharge or micro-disconnects.", "color": CYAN},
        {"title": "Butterworth Bandpass", "desc": "2nd-order bandpass filter isolated strictly between 0.5 Hz (30 bpm) and 4.0 Hz (240 bpm) to isolate true arterial systolic peaks.", "color": CYAN},
        {"title": "Derivative Peak Detector", "desc": "Adaptive thresholding peak detector identifies R-peaks with refractory blanking (250ms) to prevent double counting.", "color": CYAN},
    ]
    b.add_bullet_list(slide, Inches(1.0), Inches(2.35), col_w - Inches(0.4), Inches(4.1), c1_items, space_between_pt=6)

    # Card 2: Motion Artifact Rejection
    b.add_card(slide, Inches(0.8) + col_w + gap, Inches(1.8), col_w, Inches(4.9), title="2. IMU Inertial Motion Gating", title_color=PURPLE)
    c2_items = [
        {"title": "6-DoF Dynamic Accel ||a||", "desc": "Calculates real-time Euclidean norm: ||a|| = sqrt(ax² + ay² + az²). Dynamic acceleration is separated from 1.0g gravity vector.", "color": PURPLE},
        {"title": "Optical Frame Gating", "desc": "When dynamic acceleration exceeds 1.3g, optical PPG frames are flagged as motion-corrupted and excluded from HRV buffers.", "color": PURPLE},
        {"title": "Rest / Active State Tracking", "desc": "Classifies participant into Sedentary, Rested Sleep, Light Activity, or Vigorous Motion to calibrate expectation windows.", "color": PURPLE},
        {"title": "FSR Pressure Compensation", "desc": "Where sensor force is available, compensates for optical tissue blanching caused by over-tightened wristbands.", "color": PURPLE},
    ]
    b.add_bullet_list(slide, Inches(1.0) + col_w + gap, Inches(2.35), col_w - Inches(0.4), Inches(4.1), c2_items, space_between_pt=6)

    # Card 3: Multi-Channel Quality Control
    b.add_card(slide, Inches(0.8) + (col_w + gap)*2, Inches(1.8), col_w, Inches(4.9), title="3. Blended Sensor QC Engine", title_color=EMERALD)
    c3_items = [
        {"title": "Fault Detection Matrix", "desc": "SensorQualityControl audits every packet for Flatline (<5 counts), Rail Saturation (ADC 0 or 4095), and Stale Timestamps.", "color": EMERALD},
        {"title": "Blended PPG Quality Score", "desc": "Combines Heuristic Physics Check (60%) with a trained Random Forest signal model (40%) to output continuous Q ∈ [0.0, 1.0].", "color": EMERALD},
        {"title": "Quality Gating Threshold", "desc": "Digital Twin parameters strictly update only when Q ≥ 0.45. Corrupted frames are discarded before polluting personal baselines.", "color": EMERALD},
        {"title": "Graceful Degradation", "desc": "If an auxiliary sensor is unplugged, the engine switches to 'SENSOR UNAVAILABLE' rather than fabricating artificial synthetic values.", "color": EMERALD},
    ]
    b.add_bullet_list(slide, Inches(1.0) + (col_w + gap)*2, Inches(2.35), col_w - Inches(0.4), Inches(4.1), c3_items, space_between_pt=6)


def build_slide_08_feature_engineering(b):
    slide = b.new_slide()
    b.add_header(slide, "Biomarker Feature Extraction", 
                 "Multimodal Physiological Feature Extraction", 
                 "Deriving autonomic, metabolic, circadian, and thermoregulatory biomarkers from continuous raw streams", 8)

    # 4 Cards Layout across 2x2 Grid
    gw = Inches(5.7)
    gh = Inches(2.32)
    gap_x = Inches(0.33)
    gap_y = Inches(0.24)
    top_y1 = Inches(1.8)
    top_y2 = top_y1 + gh + gap_y

    # Grid 1: Autonomic Heart Rate Variability (HRV)
    b.add_card(slide, Inches(0.8), top_y1, gw, gh, title="Autonomic Nervous System: Time-Domain HRV", title_color=CYAN)
    items_g1 = [
        {"title": "RMSSD (Root Mean Square of Successive Differences)", "desc": "Quantifies high-frequency vagal parasympathetic modulation. Depressed RMSSD (< 25ms) indicates chronic sympathetic overdrive.", "color": CYAN},
        {"title": "SDNN (Standard Deviation of NN Intervals)", "desc": "Captures overall autonomic flexibility and circadian homeostatic reserve across rolling 5-minute epochs.", "color": CYAN},
        {"title": "pNN50 Index", "desc": "Percentage of adjacent heartbeat intervals that differ by >50ms, serving as an acute surrogate for parasympathetic tone.", "color": CYAN},
    ]
    b.add_bullet_list(slide, Inches(1.0), top_y1 + Inches(0.45), gw - Inches(0.4), gh - Inches(0.5), items_g1, space_between_pt=4)

    # Grid 2: Electrodermal Activity (EDA / GSR)
    b.add_card(slide, Inches(0.8) + gw + gap_x, top_y1, gw, gh, title="Sympathetic Tone: Electrodermal Activity (GSR)", title_color=PURPLE)
    items_g2 = [
        {"title": "Tonic Skin Conductance Level (SCL)", "desc": "Slow-drifting baseline conductance reflecting sustained sympathetic arousal, baseline cortisol status, and sweat gland filling.", "color": PURPLE},
        {"title": "Phasic Skin Conductance Response (SCR)", "desc": "High-frequency micro-spikes extracted via high-pass filtering (0.05 Hz cut-off), quantifying acute autonomic stress reactions.", "color": PURPLE},
        {"title": "Continuous Stress Index", "desc": "Integrated stress composite balancing elevated GSR deviations with concomitant RMSSD vagal withdrawal.", "color": PURPLE},
    ]
    b.add_bullet_list(slide, Inches(1.0) + gw + gap_x, top_y1 + Inches(0.45), gw - Inches(0.4), gh - Inches(0.5), items_g2, space_between_pt=4)

    # Grid 3: Nocturnal Skin Thermometry & Circadian Drift
    b.add_card(slide, Inches(0.8), top_y2, gw, gh, title="Circadian Thermoregulation: Distal Skin Temperature", title_color=EMERALD)
    items_g3 = [
        {"title": "Nocturnal Temperature Baseline", "desc": "Derives resting distal skin temperature during peak sleep nadir (02:00 - 05:00), isolating hormonal changes from diurnal activity.", "color": EMERALD},
        {"title": "Thermal Slope & Rate-of-Change", "desc": "Monitors evening peripheral vasodilation slope preceding sleep onset, signaling circadian melatonin rhythmicity.", "color": EMERALD},
        {"title": "Biphasic Ovulatory Shift", "desc": "Detects post-ovulatory progesterone thermogenic surge (+0.3°C to +0.5°C) across consecutive cycles.", "color": EMERALD},
    ]
    b.add_bullet_list(slide, Inches(1.0), top_y2 + Inches(0.45), gw - Inches(0.4), gh - Inches(0.5), items_g3, space_between_pt=4)

    # Grid 4: Inertial Activity & Sleep Staging Surrogates
    b.add_card(slide, Inches(0.8) + gw + gap_x, top_y2, gw, gh, title="Circadian Behavioral Dynamics & Sleep Metrics", title_color=AMBER)
    items_g4 = [
        {"title": "Dynamic Activity Index", "desc": "6-DoF inertial integration calculating cumulative daily physical exertion and continuous low-activity risk scores.", "color": AMBER},
        {"title": "Wearable Sleep Staging Estimate", "desc": "Multimodal heuristic estimating sleep duration, nocturnal awakenings, and sleep onset from concurrent stillness, HR nadir, and temp rise.", "color": AMBER},
        {"title": "Day/Night Autonomic Ratio", "desc": "Assesses restorative dipping in resting heart rate (expected 10–20% nocturnal drop), flagging blunted autonomic recovery.", "color": AMBER},
    ]
    b.add_bullet_list(slide, Inches(1.0) + gw + gap_x, top_y2 + Inches(0.45), gw - Inches(0.4), gh - Inches(0.5), items_g4, space_between_pt=4)


def build_slide_09_ml_diagnostic_core(b):
    slide = b.new_slide()
    b.add_header(slide, "Machine Learning Diagnostic Core", 
                 "The Soft-Voting Ensemble Classifier (V9.0)", 
                 "Audited, high-accuracy machine learning model trained on verified multi-modal clinical cohort records", 9)

    # Left Column: Model Specifications & Training Corpus (Width: 4.8")
    b.add_card(slide, Inches(0.8), Inches(1.8), Inches(4.8), Inches(4.9), title="Ensemble Architecture & Clinical Corpus", title_color=CYAN)
    
    ens_items = [
        {"title": "Clinical Training Cohort", "desc": "Trained on 541 validated patient records incorporating 41 multimodal biomarkers (anthropometric, clinical, ultrasound, hormonal).", "color": CYAN},
        {"title": "1. Random Forest (150 Trees)", "desc": "Gini impurity criterion, class_weight='balanced'. Excels at non-linear interactions between hormonal ratios (LH:FSH, AMH).", "color": CYAN},
        {"title": "2. HistGradientBoosting", "desc": "LightGBM-inspired histogram binning with native missing-value support, high gradient regularization, and rapid inference.", "color": CYAN},
        {"title": "3. Balanced Logistic Regression", "desc": "L2-regularized linear baseline providing well-calibrated probabilistic anchors across borderline clinical presentations.", "color": CYAN},
        {"title": "Soft-Voting Fusion", "desc": "Computes weighted average class probability across all sub-models: P_ensemble = Σ w_k · P_k(x), ensuring robust generalized inference.", "color": CYAN},
    ]
    b.add_bullet_list(slide, Inches(1.0), Inches(2.35), Inches(4.4), Inches(4.1), ens_items, space_between_pt=6)

    # Right Column: Holdout Evaluation Matrix & Metrics Grid (Width: 6.6")
    b.add_card(slide, Inches(5.9), Inches(1.8), Inches(6.633), Inches(4.9), title="20% Stratified Holdout Evaluation Performance", title_color=EMERALD)
    
    # 4 KPI Stat Boxes at top of right card
    kw = Inches(1.5)
    kh = Inches(1.25)
    ky = Inches(2.35)
    kg = Inches(0.12)
    b.add_kpi_card(slide, Inches(6.05), ky, kw, kh, "89.91%", "Accuracy", "Holdout set", value_color=CYAN)
    b.add_kpi_card(slide, Inches(6.05) + kw + kg, ky, kw, kh, "0.9574", "ROC-AUC", "Separation", value_color=EMERALD)
    b.add_kpi_card(slide, Inches(6.05) + (kw + kg)*2, ky, kw, kh, "93.15%", "Specificity", "Low false +", value_color=PURPLE)
    b.add_kpi_card(slide, Inches(6.05) + (kw + kg)*3, ky, kw, kh, "83.33%", "Sensitivity", "True positive", value_color=AMBER)

    # Table of Full Metric Performance below KPIs
    headers = ["Evaluation Metric", "Measured Value", "Target Standard", "Clinical Diagnostic Significance"]
    rows = [
        [("Holdout Accuracy", CYAN, True), "89.91%", "≥ 85.0%", "Correctly categorizes 9 out of 10 unseen patients"],
        [("Balanced Accuracy", CYAN, True), "88.24%", "≥ 80.0%", "Zero performance penalty from positive/negative class imbalance"],
        [("ROC-AUC Score", EMERALD, True), "0.9574", "≥ 0.900", "Publication-grade class discrimination across all thresholds"],
        [("Diagnostic Specificity", PURPLE, True), "93.15%", "≥ 90.0%", "Minimizes false alarms; prevents healthy women from misdiagnosis"],
        [("Diagnostic Sensitivity", AMBER, True), "83.33%", "≥ 80.0%", "Catches complex lean and borderline phenotypes reliably"],
        [("F1-Score (Harmonic)", TEAL, True), "0.8451", "≥ 0.800", "Optimal equilibrium between precision (85.7%) and recall"],
        [("Calibration Brier Score", TEXT_TITLE, True), "0.089", "≤ 0.120", "Output probabilities directly mirror true biological disease risk"],
    ]
    col_w = [Inches(1.6), Inches(0.95), Inches(0.95), Inches(2.8)]
    b.add_table(slide, Inches(6.05), Inches(3.8), Inches(6.3), Inches(2.7), headers, rows, col_w)


def build_slide_10_explainable_ai(b):
    slide = b.new_slide()
    b.add_header(slide, "Algorithmic Transparency & XAI", 
                 "Explainable AI (XAI) Attribution & Waterfall Engine", 
                 "Eliminating the clinical 'black box' by decomposing individual risk predictions into transparent biomarker shifts", 10)

    # Left: The XAI Mathematical Formulation (Width: 4.8")
    b.add_card(slide, Inches(0.8), Inches(1.8), Inches(4.8), Inches(4.9), title="Local Attribution Mathematics", title_color=CYAN)
    
    # Formula Box
    f_box = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(1.0), Inches(2.35), Inches(4.4), Inches(0.95))
    f_box.fill.solid()
    f_box.fill.fore_color.rgb = RGBColor(12, 22, 42)
    f_box.line.color.rgb = CYAN
    f_box.line.width = Pt(1.0)
    ftf = f_box.text_frame
    ftf.margin_top = Pt(4)
    fp = ftf.paragraphs[0]
    fp.text = "ΔP_patient = P_predicted - P_baseline_prior"
    fp.font.name = FONT_MONO
    fp.font.size = Pt(9.5)
    fp.font.bold = True
    fp.font.color.rgb = CYAN
    fp2 = ftf.add_paragraph()
    fp2.text = "ΔP_patient = Σ ω_i · φ_i(x_i)   [Population Prior = 32.7%]"
    fp2.font.name = FONT_MONO
    fp2.font.size = Pt(9.5)
    fp2.font.bold = True
    fp2.font.color.rgb = TEXT_TITLE

    xai_items = [
        {"title": "Population Prior Anchor", "desc": "Every prediction begins at empirical equilibrium (32.7% prevalence). Predictions reflect positive or negative risk deltas.", "color": CYAN},
        {"title": "Risk Drivers (Positive Shifts)", "desc": "Biomarkers pushing probability higher: oligomenorrhea, elevated AMH, hyperandrogenic hirsutism, cystic follicles.", "color": CORAL},
        {"title": "Protective Factors (Negative Shifts)", "desc": "Normal physiological markers dampening risk: regular 28-day cycle, healthy systolic blood pressure, normal BMI.", "color": EMERALD},
        {"title": "Direct Doctor Actionability", "desc": "Clinicians see exactly why the algorithm assigned high risk, enabling targeted follow-up instead of blind trust.", "color": CYAN},
    ]
    b.add_bullet_list(slide, Inches(1.0), Inches(3.45), Inches(4.4), Inches(3.0), xai_items, space_between_pt=6)

    # Right: The Simulated Clinical Waterfall Chart (Width: 6.6")
    b.add_card(slide, Inches(5.9), Inches(1.8), Inches(6.633), Inches(4.9), title="Patient Risk Attribution Waterfall Decomposition", title_color=PURPLE)
    
    # Visual Waterfall Table
    headers = ["Clinical Biomarker", "Patient Value", "Attribution Weight", "Risk Contribution Direction", "Cumulative P"]
    rows = [
        [("Neutral Baseline Prior", TEXT_SUBTITLE, False), "Population 32.7%", "0.00", ("■ Baseline Anchor", TEXT_SUBTITLE, True), "32.7%"],
        [("Menstrual Irregularity", CORAL, True), "Irregular (>35d)", "+22.0%", ("▲ Major Risk Driver", CORAL, True), "54.7%"],
        [("Antral Follicle Count", CORAL, True), "15 Follicles", "+18.5%", ("▲ Major Risk Driver", CORAL, True), "73.2%"],
        [("Cycle Length", CORAL, True), "48.0 Days", "+17.1%", ("▲ Severe Oligomenorrhea", CORAL, True), "90.3%"],
        [("Anti-Müllerian Hormone", CORAL, True), "7.80 ng/mL", "+15.2%", ("▲ Ovarian Reserve Overdrive", CORAL, True), "105.5%*"],
        [("Clinical Hirsutism", CORAL, True), "Yes (FG ≥ 8)", "+14.0%", ("▲ Clinical Androgen Excess", CORAL, True), "119.5%*"],
        [("Normal Systolic BP", EMERALD, True), "112.0 mmHg", "-4.0%", ("▼ Protective Counterweight", EMERALD, True), "115.5%*"],
        [("Normal BMI (Lean)", EMERALD, True), "21.8 kg/m²", "-3.2%", ("▼ Protective Counterweight", EMERALD, True), "112.3%*"],
        [("Final Calibrated Probability", CYAN, True), "Sigmoid Scaled", "Net +43.5%", ("★ VERDICT: 76.2% MODERATE-HIGH", CYAN, True), "76.2%"],
    ]
    col_w = [Inches(1.6), Inches(1.15), Inches(1.1), Inches(1.75), Inches(0.9)]
    b.add_table(slide, Inches(6.05), Inches(2.35), Inches(6.3), Inches(4.1), headers, rows, col_w)


def build_slide_11_rotterdam_guidelines(b):
    slide = b.new_slide()
    b.add_header(slide, "Clinical Consensus Harmonization", 
                 "Rotterdam Consensus & 2023 International Guidelines", 
                 "Algorithmic implementation of the official 2-out-of-3 diagnostic criteria and 4 international phenotypes", 11)

    # Top Row: The 3 Cardinal Rotterdam Diagnostic Criteria (Cards)
    cw = Inches(3.75)
    gap = Inches(0.24)
    top_y = Inches(1.8)
    ch = Inches(2.1)

    # Criterion 1: Ovulatory Dysfunction
    b.add_card(slide, Inches(0.8), top_y, cw, ch, title="Criterion 1: Ovulatory Dysfunction (OD)", title_color=CYAN)
    items_od = [
        {"title": "Oligomenorrhea", "desc": "Menstrual cycle duration > 35 days or < 8 cycles per calendar year.", "color": CYAN},
        {"title": "Amenorrhea", "desc": "Absence of menstrual bleeding for > 90 consecutive days.", "color": CYAN},
        {"title": "Dynamic Tracking", "desc": "Wearable biphasic thermal slope flags chronic anovulatory monophasic cycles.", "color": CYAN},
    ]
    b.add_bullet_list(slide, Inches(1.0), top_y + Inches(0.42), cw - Inches(0.4), ch - Inches(0.5), items_od, space_between_pt=3)

    # Criterion 2: Hyperandrogenism
    b.add_card(slide, Inches(0.8) + cw + gap, top_y, cw, ch, title="Criterion 2: Hyperandrogenism (HA)", title_color=PURPLE)
    items_ha = [
        {"title": "Clinical Hirsutism", "desc": "Modified Ferriman-Gallwey (mFG) score ≥ 4–8 across 9 body zones.", "color": PURPLE},
        {"title": "Dermatological Signs", "desc": "Severe persistent inflammatory adult acne, androgenic alopecia.", "color": PURPLE},
        {"title": "Biochemical Androgens", "desc": "Elevated Free Testosterone, DHEA-S, or inverted LH:FSH ratio ≥ 2:1.", "color": PURPLE},
    ]
    b.add_bullet_list(slide, Inches(1.0) + cw + gap, top_y + Inches(0.42), cw - Inches(0.4), ch - Inches(0.5), items_ha, space_between_pt=3)

    # Criterion 3: Polycystic Ovarian Morphology
    b.add_card(slide, Inches(0.8) + (cw + gap)*2, top_y, cw, ch, title="Criterion 3: Morphology (PCOM)", title_color=EMERALD)
    items_pcom = [
        {"title": "Antral Follicle Count", "desc": "≥ 20 follicles per ovary (high-frequency transducer) or ≥ 12 (older specs).", "color": EMERALD},
        {"title": "Ovarian Enlargement", "desc": "Total ovarian volume ≥ 10.0 cm³ (calculated via prolate ellipsoid formula).", "color": EMERALD},
        {"title": "Serum AMH Surrogate", "desc": "Anti-Müllerian Hormone ≥ 5.0 ng/mL (per 2023 international guidelines).", "color": EMERALD},
    ]
    b.add_bullet_list(slide, Inches(1.0) + (cw + gap)*2, top_y + Inches(0.42), cw - Inches(0.4), ch - Inches(0.5), items_pcom, space_between_pt=3)

    # Bottom Half: The 4 Official International Phenotypes Matrix Table
    b.add_card(slide, Inches(0.8), Inches(4.1), Inches(11.733), Inches(2.6), title="Automated Phenotypic Subtyping Matrix (2023 Guidelines)", title_color=TEXT_TITLE)
    
    headers = ["Phenotype Subtype", "Cardinal Criteria Met", "Clinical Presentation", "Metabolic Syndrome Risk", "Platform AI Flagging"]
    rows = [
        [("Phenotype A (Classic / Full)", CORAL, True), "OD + HA + PCOM (All 3)", "Oligomenorrhea, severe hirsutism, cystic ovaries", "HIGHEST (Severe insulin resistance, 4x T2D risk)", ("FLAGGED: Full Phenotype A", CORAL, True)],
        [("Phenotype B (Non-PCOM)", AMBER, True), "OD + HA (2 Criteria)", "Severe hyperandrogenism & anovulation; normal ovaries", "HIGH (Marked adiposity and vascular strain)", ("FLAGGED: Phenotype B", AMBER, True)],
        [("Phenotype C (Ovulatory)", PURPLE, True), "HA + PCOM (2 Criteria)", "Hyperandrogenism & cystic ovaries; regular ovulatory cycles", "MODERATE (Mild metabolic; fertility preserved)", ("FLAGGED: Phenotype C", PURPLE, True)],
        [("Phenotype D (Non-Androgenic)", TEAL, True), "OD + PCOM (2 Criteria)", "Irregular cycles & cystic ovaries; zero androgen excess", "MILD (Normal lipids; lowest cardiometabolic risk)", ("FLAGGED: Phenotype D", TEAL, True)],
    ]
    col_w = [Inches(2.2), Inches(1.6), Inches(3.2), Inches(2.6), Inches(1.95)]
    b.add_table(slide, Inches(0.95), Inches(4.55), Inches(11.4), Inches(2.0), headers, rows, col_w)


def build_slide_12_complications_suite(b):
    slide = b.new_slide()
    b.add_header(slide, "Secondary Complication Modeling", 
                 "Five-Domain Multi-Organ Complication Risk Models", 
                 "Surveillance of systemic health deterioration across glycemic, vascular, metabolic, endometrial, and autonomic axes", 12)

    # Top KPI Banner: Combined Complication Suite Accuracy
    b.add_kpi_card(slide, Inches(0.8), Inches(1.8), Inches(11.733), Inches(1.25), 
                   "99.82% Average Test Accuracy", 
                   "Secondary Complication Detection Suite Across All 5 Organ Systems", 
                   "Every sub-model achieved 1.000 ROC-AUC on holdout clinical test cohorts, catching silent systemic damage years in advance", 
                   value_color=EMERALD, badge_text="CLINICAL GRADE", badge_color=EMERALD)

    # 5 Vertical Domain Cards
    card_w = Inches(2.25)
    gap = Inches(0.12)
    start_x = Inches(0.8)
    top_y = Inches(3.2)
    card_h = Inches(3.5)

    domains = [
        {
            "name": "1. GLYCEMIC & INSULIN",
            "acc": "100.0%",
            "auc": "1.000",
            "color": CORAL,
            "markers": "Fasting Glucose (≥100 mg/dL), Acanthosis Nigricans, impaired glucose tolerance, insulin resistance.",
            "impact": "Prevents progression to early-onset Type 2 Diabetes."
        },
        {
            "name": "2. CARDIOVASCULAR",
            "acc": "99.08%",
            "auc": "1.000",
            "color": AMBER,
            "markers": "Systolic BP (≥130 mmHg), Diastolic BP (≥85 mmHg), elevated resting heart rate (≥80 bpm).",
            "impact": "Screens for early vascular endothelial stiffening."
        },
        {
            "name": "3. METABOLIC ADIPOSITY",
            "acc": "100.0%",
            "auc": "1.000",
            "color": PURPLE,
            "markers": "BMI (≥25-30 kg/m²), central visceral fat gain, impaired lipolysis, elevated waist-to-hip ratio.",
            "impact": "Guides personalized metabolic nutrition & activity."
        },
        {
            "name": "4. ENDOMETRIAL RISK",
            "acc": "100.0%",
            "auc": "1.000",
            "color": INDIGO,
            "markers": "Prolonged oligomenorrhea / amenorrhea (>35-90d), unopposed estrogen, endometrial thickening.",
            "impact": "Prevents silent endometrial hyperplasia & neoplasia."
        },
        {
            "name": "5. AUTONOMIC STRAIN",
            "acc": "100.0%",
            "auc": "1.000",
            "color": TEAL,
            "markers": "Depressed nocturnal RMSSD (<25 ms), elevated tonic GSR, sympathovagal dysregulation.",
            "impact": "Monitors chronic neuro-endocrine stress burnout."
        },
    ]

    for i, d in enumerate(domains):
        x = start_x + i * (card_w + gap)
        card = b.add_card(slide, x, top_y, card_w, card_h, title="", has_accent_bar=True)
        
        tb = slide.shapes.add_textbox(x + Inches(0.12), top_y + Inches(0.12), card_w - Inches(0.24), card_h - Inches(0.24))
        tf = tb.text_frame
        tf.word_wrap = True
        tf.margin_left = tf.margin_top = tf.margin_right = tf.margin_bottom = 0
        
        # Domain Name
        p_name = tf.paragraphs[0]
        p_name.text = d["name"]
        p_name.font.name = FONT_HEADING
        p_name.font.size = Pt(8.5)
        p_name.font.bold = True
        p_name.font.color.rgb = d["color"]

        # Big Accuracy
        p_acc = tf.add_paragraph()
        p_acc.text = d["acc"]
        p_acc.font.name = FONT_HEADING
        p_acc.font.size = Pt(22)
        p_acc.font.bold = True
        p_acc.font.color.rgb = d["color"]
        p_acc.space_before = Pt(2)

        # ROC-AUC Subtitle
        p_auc = tf.add_paragraph()
        p_auc.text = f"ROC-AUC: {d['auc']}"
        p_auc.font.name = FONT_MONO
        p_auc.font.size = Pt(8.5)
        p_auc.font.color.rgb = TEXT_SUBTITLE

        # Biomarkers
        p_m = tf.add_paragraph()
        p_m.text = "Biomarkers Monitored:"
        p_m.font.name = FONT_HEADING
        p_m.font.size = Pt(8.0)
        p_m.font.bold = True
        p_m.font.color.rgb = TEXT_TITLE
        p_m.space_before = Pt(6)

        p_md = tf.add_paragraph()
        p_md.text = d["markers"]
        p_md.font.name = FONT_BODY
        p_md.font.size = Pt(7.5)
        p_md.font.color.rgb = TEXT_BODY

        # Clinical Impact
        p_imp = tf.add_paragraph()
        p_imp.text = "Clinical Protection:"
        p_imp.font.name = FONT_HEADING
        p_imp.font.size = Pt(8.0)
        p_imp.font.bold = True
        p_imp.font.color.rgb = EMERALD
        p_imp.space_before = Pt(5)

        p_impd = tf.add_paragraph()
        p_impd.text = d["impact"]
        p_impd.font.name = FONT_BODY
        p_impd.font.size = Pt(7.5)
        p_impd.font.color.rgb = TEXT_BODY


def build_slide_13_ultrasound_cv(b):
    slide = b.new_slide()
    b.add_header(slide, "Computer Vision Diagnostics", 
                 "Pelvic Ultrasound Computer Vision AI Pipeline", 
                 "Automated Antral Follicle Counting (AFC), 3D ovarian volume estimation, and subcapsular pattern recognition", 13)

    # Left: The 4-Stage Computer Vision Pipeline (Width: 5.8")
    b.add_card(slide, Inches(0.8), Inches(1.8), Inches(5.8), Inches(4.9), title="CV Ultrasound Analysis Pipeline", title_color=CYAN)
    
    cv_items = [
        {"title": "1. Multi-Scale Adaptive Contrast Thresholding", "desc": "Applies localized contrast decay (>0.07 relative drop) and morphological opening to isolate hypoechoic fluid-filled follicles.", "color": CYAN, "symbol": "① "},
        {"title": "2. Clinical 2 to 9 mm Antral Follicle Filter", "desc": "Computes equivalent spherical diameter (ESD). Strictly excludes acoustic artifacts (<2mm) and pre-ovulatory dominant graafian cysts (>10mm).", "color": CYAN, "symbol": "② "},
        {"title": "3. 3D Prolate Ellipsoid Volume Calculation", "desc": "Computes ovarian volume: V = (π/6)·L·W·H ≈ 0.5233·L·W·H. Flags ovarian enlargement whenever total volume meets or exceeds 10.0 cm³.", "color": CYAN, "symbol": "③ "},
        {"title": "4. 'String-of-Pearls' Subcapsular Necklace Sign", "desc": "Calculates radial follicle eccentricity relative to centroid. When ≥50% of follicles reside along the peripheral cortex, flags the pathognomonic sign.", "color": CYAN, "symbol": "④ "},
    ]
    b.add_bullet_list(slide, Inches(1.0), Inches(2.35), Inches(5.4), Inches(4.1), cv_items, space_between_pt=8)

    # Right: Technical Specifications & Synthetic Ultrasound Simulator (Width: 5.7")
    b.add_card(slide, Inches(6.8), Inches(1.8), Inches(5.733), Inches(4.9), title="Acoustic Simulation & Ultrasound Metrics", title_color=PURPLE)
    
    # Mathematical Formula Box
    box_math = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(7.0), Inches(2.35), Inches(5.333), Inches(0.85))
    box_math.fill.solid()
    box_math.fill.fore_color.rgb = RGBColor(12, 22, 42)
    box_math.line.color.rgb = PURPLE
    box_math.line.width = Pt(1.0)
    mtf = box_math.text_frame
    mtf.margin_top = Pt(4)
    mp = mtf.paragraphs[0]
    mp.text = "Ovarian Volume: V = 0.5233 × Length × Width × Height"
    mp.font.name = FONT_MONO
    mp.font.size = Pt(9.0)
    mp.font.bold = True
    mp.font.color.rgb = CYAN
    mp2 = mtf.add_paragraph()
    mp2.text = "Peripheral Ratio: R_subcapsular = N_outer / N_total ≥ 0.50"
    mp2.font.name = FONT_MONO
    mp2.font.size = Pt(9.0)
    mp2.font.bold = True
    mp2.font.color.rgb = TEXT_TITLE

    right_items = [
        {"title": "Synthetic B-Mode Ultrasound Generator", "desc": "Built-in mathematical simulator incorporating acoustic fan beam attenuation and Rayleigh speckle noise (Γ-distributed scatterers).", "color": PURPLE},
        {"title": "PACS Privacy Compliance", "desc": "Enables end-to-end algorithmic testing and GUI verification without violating hospital PACS patient privacy regulations.", "color": PURPLE},
        {"title": "Subcapsular Stroma Hyperechogenicity", "desc": "Quantifies central ovarian stromal brightness, detecting androgen-secreting theca cell hyperplasia.", "color": PURPLE},
        {"title": "Rapid Sub-Second Inference", "desc": "Processes full transvaginal ultrasound frames in < 250 milliseconds, eliminating 15–20 minutes of tedious manual sonographer caliper measurements.", "color": EMERALD},
    ]
    b.add_bullet_list(slide, Inches(7.0), Inches(3.35), Inches(5.333), Inches(3.2), right_items, space_between_pt=6)


def build_slide_14_ovulation_forecasting(b):
    slide = b.new_slide()
    b.add_header(slide, "Physiological Forecasting", 
                 "Longitudinal Circadian Ovulation & Menstrual Forecaster", 
                 "Replacing flawed calendar apps with continuous nocturnal thermal and autonomic biorhythm tracking", 14)

    # 3 Column Layout
    col_w = Inches(3.75)
    gap = Inches(0.24)

    # Column 1: FIGO / Roetzer Thermal Coverline Rule
    b.add_card(slide, Inches(0.8), Inches(1.8), col_w, Inches(4.9), title="1. FIGO / Roetzer Coverline Rule", title_color=CYAN)
    c1_items = [
        {"title": "Progesterone Thermogenesis", "desc": "Following ovulation, the corpus luteum secretes progesterone, inducing an involuntary +0.3°C to +0.5°C nocturnal core shift.", "color": CYAN},
        {"title": "The 3-over-6 Verification", "desc": "Confirms ovulation when 3 consecutive post-ovulatory days exceed the highest temperature of the previous 6 days by ≥ 0.18°C.", "color": CYAN},
        {"title": "Nocturnal Nadir Filtering", "desc": "Only uses temperature captured during peak circadian rest (02:00 - 05:00), ignoring diurnal environmental swings.", "color": CYAN},
        {"title": "Objective Biomarker", "desc": "Eliminates reliance on flawed urine LH strips that produce persistent false-positive surges in PCOS patients.", "color": CYAN},
    ]
    b.add_bullet_list(slide, Inches(1.0), Inches(2.35), col_w - Inches(0.4), Inches(4.1), c1_items, space_between_pt=6)

    # Column 2: Autonomic RHR Nadir Confluence
    b.add_card(slide, Inches(0.8) + col_w + gap, Inches(1.8), col_w, Inches(4.9), title="2. Autonomic Nadir Confluence", title_color=PURPLE)
    c2_items = [
        {"title": "Pre-Ovulatory RHR Nadir", "desc": "Resting heart rate consistently drops to a monthly minimum 24–48 hours prior to the follicular luteinizing surge.", "color": PURPLE},
        {"title": "Luteal Phase Tachycardia", "desc": "Followed by a sustained +2 to +4 bpm elevation throughout the luteal phase due to progesterone-induced sympathetic drive.", "color": PURPLE},
        {"title": "Multimodal Sensor Fusion", "desc": "Thermal shift combined with RHR inflection provides dual-sensor validation of ovulatory release.", "color": PURPLE},
        {"title": "Periovulatory Fertile Window", "desc": "Forecasts the optimal 48-to-72 hour fertile conception window (T_ovulation - 2 days).", "color": PURPLE},
    ]
    b.add_bullet_list(slide, Inches(1.0) + col_w + gap, Inches(2.35), col_w - Inches(0.4), Inches(4.1), c2_items, space_between_pt=6)

    # Column 3: Anovulation & Bleeding Prediction
    b.add_card(slide, Inches(0.8) + (col_w + gap)*2, Inches(1.8), col_w, Inches(4.9), title="3. Cycle Dysfunction Alerting", title_color=CORAL)
    c3_items = [
        {"title": "Anovulatory Cycle Flagging", "desc": "When no thermal coverline shift occurs past Cycle Day 24, flags an anovulatory/monophasic cycle.", "color": CORAL},
        {"title": "Prevents False Assumptions", "desc": "Alerts the user and doctor that withdrawal bleeding may occur without true oocyte release.", "color": CORAL},
        {"title": "Dynamic Period Onset", "desc": "Luteal phases are biologically constant (12–14 days). Once ovulation is detected, projects bleeding onset with ±1 day accuracy.", "color": EMERALD},
        {"title": "Oligomenorrhea Tracking", "desc": "Continuously adapts predictions even when cycle lengths fluctuate wildly between 35 and 90+ days.", "color": EMERALD},
    ]
    b.add_bullet_list(slide, Inches(1.0) + (col_w + gap)*2, Inches(2.35), col_w - Inches(0.4), Inches(4.1), c3_items, space_between_pt=6)


def build_slide_15_digital_twin_engine(b):
    slide = b.new_slide()
    b.add_header(slide, "Digital Twin Personalization", 
                 "The In-Silico Twin Engine & Welford Online Adaptation", 
                 "Real-time continuous self-learning algorithm updating personal mean and variance in O(1) constant time", 15)

    # Left: Welford Online Algorithm Mathematics (Width: 5.6")
    b.add_card(slide, Inches(0.8), Inches(1.8), Inches(5.6), Inches(4.9), title="Welford's Single-Pass Continuous Formulation", title_color=CYAN)
    
    # Formula Box
    box_welford = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(1.0), Inches(2.35), Inches(5.2), Inches(1.4))
    box_welford.fill.solid()
    box_welford.fill.fore_color.rgb = RGBColor(12, 22, 42)
    box_welford.line.color.rgb = CYAN
    box_welford.line.width = Pt(1.0)
    wtf = box_welford.text_frame
    wtf.margin_top = Pt(4)
    wp1 = wtf.paragraphs[0]
    wp1.text = "Running Mean:      μ_k = μ_(k-1) + (x_k - μ_(k-1)) / k"
    wp1.font.name = FONT_MONO
    wp1.font.size = Pt(8.5)
    wp1.font.bold = True
    wp1.font.color.rgb = CYAN

    wp2 = wtf.add_paragraph()
    wp2.text = "Sum of Squares:   M_(2,k) = M_(2,k-1) + (x_k - μ_(k-1))(x_k - μ_k)"
    wp2.font.name = FONT_MONO
    wp2.font.size = Pt(8.5)
    wp2.font.bold = True
    wp2.font.color.rgb = TEXT_TITLE

    wp3 = wtf.add_paragraph()
    wp3.text = "Running Variance:  σ_k² = M_(2,k) / (k - 1)  [with EWMA α = 0.05]"
    wp3.font.name = FONT_MONO
    wp3.font.size = Pt(8.5)
    wp3.font.bold = True
    wp3.font.color.rgb = EMERALD

    w_items = [
        {"title": "O(1) Constant Time Execution", "desc": "Updates statistical distributions with every incoming sensor packet without recalculating heavy historical databases.", "color": CYAN},
        {"title": "Zero Cloud Ingestion", "desc": "Executes entirely in micro-controller RAM or local workstation cache, preventing massive cloud compute overhead.", "color": CYAN},
        {"title": "Exponential Smoothing (EWMA)", "desc": "Incorporates a slow decay parameter (α = 0.05) allowing the twin to adapt to long-term health improvements (e.g., diet, exercise).", "color": CYAN},
    ]
    b.add_bullet_list(slide, Inches(1.0), Inches(3.9), Inches(5.2), Inches(2.6), w_items, space_between_pt=5)

    # Right: Baseline Capture & Circadian Diurnal Partitioning (Width: 5.9")
    b.add_card(slide, Inches(6.6), Inches(1.8), Inches(5.933), Inches(4.9), title="Baseline Capture & Diurnal Circadian Profiles", title_color=PURPLE)
    
    right_items = [
        {"title": "60-Second Quality-Gated Baseline", "desc": "Initiates an interactive guided baseline capture where the user rests quietly. Packets must pass Q ≥ 0.45 quality check.", "color": PURPLE},
        {"title": "Live GUI Progress Bar & Sensor Audit", "desc": "Workstation displays real-time countdown. If excessive motion or optical disconnect occurs, the timer pauses automatically.", "color": PURPLE},
        {"title": "Diurnal Circadian Partitioning", "desc": "Establishes independent baseline distributions for Daytime Active state (08:00 - 22:00) versus Nocturnal Rest state (22:00 - 08:00).", "color": PURPLE},
        {"title": "Self-Relative Anomaly Scoring", "desc": "Evaluates anomalies as personal deviations: Z = (x - μ_personal) / σ_personal. Eliminates false alarms caused by population bell-curves.", "color": EMERALD},
        {"title": "Persistent Encrypted State", "desc": "Baseline distribution manifests are serialized locally to data/baselines/personal_baseline_v9.json, strictly scoped to the active patient.", "color": EMERALD},
    ]
    b.add_bullet_list(slide, Inches(6.8), Inches(2.35), Inches(5.5), Inches(4.1), right_items, space_between_pt=6)


def build_slide_16_patient_workstation(b):
    slide = b.new_slide()
    b.add_header(slide, "User Interface & Experience", 
                 "Patient Workstation Desktop UI (PySide6 Dark UI)", 
                 "Calm, empowering, patient-first interface providing transparent baseline insights and longitudinal tracking", 16)

    # Left: Design Philosophy & Navigation Roster (Width: 4.8")
    b.add_card(slide, Inches(0.8), Inches(1.8), Inches(4.8), Inches(4.9), title="8 Navigation Sections & Philosophy", title_color=CYAN)
    
    p_items = [
        {"title": "Patient-First Calm Theme", "desc": "Engineered in PySide6 with deep slate cards, accessible fonts, and zero alarmist red banners for routine shifts.", "color": CYAN},
        {"title": "1. Dashboard", "desc": "Patient ID, baseline status, monitoring status, current vitals, overall trend, wearable connectivity, and quick actions.", "color": CYAN},
        {"title": "2. My Digital Twin", "desc": "Visual representation of the learned physiological twin, anthropometric profile, and learned distribution parameters (μ ± σ).", "color": CYAN},
        {"title": "3. Monitoring", "desc": "Wearable connection hub, modular sensor health checks, real-time pulse waveforms, and graceful 'Sensor Unavailable' fallbacks.", "color": CYAN},
        {"title": "4. Timeline", "desc": "Longitudinal history with range buttons: 1 Day, 3 Days, 7 Days, 30 Days, and All Time.", "color": CYAN},
        {"title": "5. Trends", "desc": "Interactive time-series charts for Heart Rate, HRV, Temperature, Activity, and GSR.", "color": CYAN},
        {"title": "6. Self-Learning", "desc": "6-step personal model adaptation pipeline with live progress and parameter inspector.", "color": CYAN},
        {"title": "7. Reports & 8. Settings", "desc": "Patient summary report generator, HL7 FHIR export, port configuration, and backup.", "color": CYAN},
    ]
    b.add_bullet_list(slide, Inches(1.0), Inches(2.35), Inches(4.4), Inches(4.1), p_items, space_between_pt=3)

    # Right: Key UI Modules in Detail (Width: 6.6")
    b.add_card(slide, Inches(5.9), Inches(1.8), Inches(6.633), Inches(4.9), title="Empowering Features & Psychological Safety", title_color=EMERALD)
    
    right_items = [
        {"title": "No Black-Box Clinical Shaming", "desc": "The patient app never displays arbitrary algorithmic severity scores or intimidating clinical jargon. It explains observations in clear, actionable prose.", "color": EMERALD},
        {"title": "Personal Reference Distribution Card", "desc": "Displays the patient's learned normal resting pulse (e.g. 64 ± 4 bpm) alongside current telemetry, showing deviations as reassuring standard deviations.", "color": EMERALD},
        {"title": "Circadian Rhythm Confidence Meter", "desc": "Visualizes sleep regularity, nocturnal dipping ratio, and evening thermal slope with color-coded confidence indicators.", "color": CYAN},
        {"title": "Offline HL7 FHIR Patient Export", "desc": "Allows patients to generate an interoperable FHIR R4 JSON bundle or plain-text clinical summary to bring to their next doctor appointment.", "color": PURPLE},
        {"title": "Zero Cloud Surveillance", "desc": "Prominently displays a green shield verifying 100% local-first storage. Patient fertility and period data is never uploaded to third-party ad networks.", "color": AMBER},
    ]
    b.add_bullet_list(slide, Inches(6.1), Inches(2.35), Inches(6.2), Inches(4.1), right_items, space_between_pt=7)


def build_slide_17_doctor_workstation(b):
    slide = b.new_slide()
    b.add_header(slide, "Clinical Decision Support", 
                 "Doctor Clinical Workstation Desktop UI (PySide6)", 
                 "High-density clinical cockpit equipped with multi-modal sensor fusion, XAI waterfalls, and diagnostic dossiers", 17)

    # Left: 10 Specialized Clinical Modules (Width: 5.6")
    b.add_card(slide, Inches(0.8), Inches(1.8), Inches(5.6), Inches(4.9), title="10 Clinical Navigation Modules", title_color=CYAN)
    
    doc_modules = [
        {"title": "1. Clinical Dashboard", "desc": "High-level census, active patient count, risk-tier sorting (Low/Mod/High), and signal-quality queue.", "color": CYAN},
        {"title": "2. Patient Roster", "desc": "Searchable database directory with multi-criteria filtering, demographic cohorts, and quick patient switcher.", "color": CYAN},
        {"title": "3. Deep Patient Profile", "desc": "Anthropometrics, clinical history, laboratory panels, and baseline vs current physiological delta.", "color": CYAN},
        {"title": "4. Telemetry Diagnostics", "desc": "Multi-channel raw ADC waveforms, optical filter stages, and individual sensor impedance health checks.", "color": CYAN},
        {"title": "5. Timeline & 6. Trends", "desc": "Longitudinal event timeline; self-relative physiological trends (never comparing Patient A vs Patient B).", "color": CYAN},
        {"title": "7. Digital Twin Fusion", "desc": "Multimodal fusion output, chrono-metabolic fingerprint, and pelvic ultrasound follicle analysis.", "color": CYAN},
        {"title": "8. Reports & FHIR Engine", "desc": "Publication-grade vector PDF dossier generator with SHA-256 seal and HL7 FHIR R4 export.", "color": CYAN},
        {"title": "9. Device Hub & 10. Settings", "desc": "Hardware packet CRC integrity rate, I2C bus scan, audit trails, and role-based credentialing.", "color": CYAN},
    ]
    b.add_bullet_list(slide, Inches(1.0), Inches(2.35), Inches(5.2), Inches(4.1), doc_modules, space_between_pt=3)

    # Right: Strict Clinical Guardrails & Quality Assurances (Width: 5.9")
    b.add_card(slide, Inches(6.6), Inches(1.8), Inches(5.933), Inches(4.9), title="Clinical Guardrails & Provenance Integrity", title_color=PURPLE)
    
    right_items = [
        {"title": "Permanent Provenance Labeling", "desc": "Every single data field in the Doctor workstation displays its exact source: MEASURED (hardware), DERIVED (algorithm), CLINICAL (lab), or RESEARCH_MODEL.", "color": PURPLE},
        {"title": "Mandatory DEMO_DATA Badges", "desc": "When demonstrating the workstation with synthetic or simulated patients, glowing amber 'DEMO_DATA' badges prevent accidental clinical confusion.", "color": AMBER},
        {"title": "Zero Patient-to-Patient Cross Comparison", "desc": "Doctor trends strictly compare each patient's current readings against her OWN historical baseline, preventing fallacious cohort conflation.", "color": PURPLE},
        {"title": "Differential Mimicking Etiology Checklist", "desc": "Enforces mandatory clinical rule-outs: Hyperprolactinemia, Congenital Adrenal Hyperplasia (CAH), and Thyroid Disease.", "color": CORAL},
        {"title": "Single-Click PDF Dossier Export", "desc": "Generates publication-quality multi-page PDF dossier with full demographic breakdown, XAI waterfall chart, and cryptographic audit seal.", "color": EMERALD},
    ]
    b.add_bullet_list(slide, Inches(6.8), Inches(2.35), Inches(5.5), Inches(4.1), right_items, space_between_pt=6)


def build_slide_18_clinical_simulator(b):
    slide = b.new_slide()
    b.add_header(slide, "Real-Time Interactive Simulation", 
                 "Clinical Simulator Widget & Benchmark Cohorts", 
                 "Sub-2-millisecond real-time parameter tweaking and evaluation across audited benchmark archetypes", 18)

    # Left: The 9-Parameter Real-Time Simulator Engine (Width: 5.2")
    b.add_card(slide, Inches(0.8), Inches(1.8), Inches(5.2), Inches(4.9), title="Interactive Clinical Simulator (desktop/clinical_simulator_widget.py)", title_color=CYAN)
    
    sim_items = [
        {"title": "Sub-2ms Inference Latency", "desc": "Moving any slider triggers instantaneous re-computation of the primary ML ensemble, Rotterdam criteria, and 5 complication meters.", "color": CYAN},
        {"title": "9 Interactive Sliders", "desc": "Age (15-50y), BMI (16-45 kg/m²), Cycle Length (20-90d), Follicle Count (2-35), Glucose (60-200 mg/dL), AMH (0.5-20 ng/mL), SBP, DBP, Pulse.", "color": CYAN},
        {"title": "Clinical Phenotypic Toggles", "desc": "Interactive switches for Hirsutism (mFG ≥8), Severe Acne, Skin Darkening (Acanthosis Nigricans), and Hair Thinning.", "color": CYAN},
        {"title": "Dynamic Glowing Condition Badge", "desc": "Instant visual feedback: Green (Low Risk / Healthy Control), Amber (Moderate Risk / Lean Presentation), Red (High Risk / Phenotype A).", "color": EMERALD},
        {"title": "Instant Vector PDF Export", "desc": "Direct button on simulator toolbar exports the simulated subject into a full SHA-256 sealed clinical PDF dossier.", "color": PURPLE},
    ]
    b.add_bullet_list(slide, Inches(1.0), Inches(2.35), Inches(4.8), Inches(4.1), sim_items, space_between_pt=6)

    # Right: Audited Benchmark Archetypes Table (Width: 6.3")
    b.add_card(slide, Inches(6.2), Inches(1.8), Inches(6.333), Inches(4.9), title="Audited Clinical Cohort Benchmark Scenarios (100% Concordance)", title_color=EMERALD)
    
    headers = ["Benchmark Archetype", "Key Patient Markers", "AI Probability", "Risk Tier", "Flagged Complications"]
    rows = [
        [("1. Severe Phenotype A", CORAL, True), "24yo, BMI 28.4, Cycle 48d, AMH 7.8, 15 Follicles", "88.4%", ("HIGH RISK", CORAL, True), "4 (Glycemic, Cardio, Adiposity, Endometrial)"],
        [("2. Healthy Control", EMERALD, True), "25yo, BMI 21.5, Cycle 28d, AMH 2.4, 5 Follicles", "10.5%", ("LOW RISK", EMERALD, True), "0 (All Complication Meters Baseline Normal)"],
        [("3. Lean Phenotype C", PURPLE, True), "22yo, BMI 22.4, Cycle 29d, Acne, AMH 6.5, 14 Follicles", "79.8%", ("MODERATE", PURPLE, True), "1 (Autonomic Tone Elevation; Normal Metabolic)"],
        [("4. Metabolic Phenotype B", AMBER, True), "27yo, BMI 31.2, Cycle 58d, Glucose 128, Acanthosis", "69.5%", ("MODERATE-HIGH", AMBER, True), "3 (Severe Glycemic, Vascular, Adiposity)"],
        [("5. Borderline / Transition", TEAL, True), "28yo, BMI 24.8, Cycle 36d, AMH 4.8, 11 Follicles", "46.2%", ("BORDERLINE", TEAL, True), "1 (Mild Endometrial / Cycle Lability)"],
    ]
    col_w = [Inches(1.5), Inches(1.8), Inches(0.85), Inches(1.0), Inches(1.183)]
    b.add_table(slide, Inches(6.35), Inches(2.35), Inches(6.033), Inches(4.1), headers, rows, col_w)


def build_slide_19_android_apps(b):
    slide = b.new_slide()
    b.add_header(slide, "Mobile Ecosystem", 
                 "Native Android Mobile Applications (Kotlin + Compose)", 
                 "Dual native mobile apps engineered with modern Jetpack Compose, Material 3, and adaptive layouts", 19)

    # Left: Patient Mobile Companion (Width: 5.7")
    b.add_card(slide, Inches(0.8), Inches(1.8), Inches(5.7), Inches(4.9), title="Patient Mobile Companion (android/patient)", title_color=CYAN)
    
    pat_items = [
        {"title": "Kotlin & Jetpack Compose", "desc": "100% modern declarative UI with Material 3 styling, designed for smooth 120Hz scrolling and accessibility.", "color": CYAN},
        {"title": "Low-Power BLE Background Sync", "desc": "Continuous background ingestion of dual PPG, skin temperature, and motion metrics from the ESP32-S3 wearable pod.", "color": CYAN},
        {"title": "Daily Physiological Check-In", "desc": "Displays resting pulse, nocturnal temperature stability, learned personal baseline, and estimated fertile window.", "color": CYAN},
        {"title": "Symptom & Cycle Log", "desc": "Simple, respectful logging of menstrual flow, skin flare-ups, and emotional wellbeing without commercial ad tracking.", "color": CYAN},
        {"title": "Local SQLite Storage (Room)", "desc": "Mobile biometric database stays entirely on-device; zero telemetry upload to external servers.", "color": EMERALD},
    ]
    b.add_bullet_list(slide, Inches(1.0), Inches(2.35), Inches(5.3), Inches(4.1), pat_items, space_between_pt=7)

    # Right: Doctor Mobile Companion & Adaptive Layouts (Width: 5.8")
    b.add_card(slide, Inches(6.7), Inches(1.8), Inches(5.833), Inches(4.9), title="Doctor Mobile Companion & Adaptive Navigation", title_color=INDIGO)
    
    doc_items = [
        {"title": "Doctor Mobile Companion (android/doctor)", "desc": "Enables clinicians to monitor patient census, review triage priority queues, and inspect recent longitudinal flags on rounds.", "color": INDIGO},
        {"title": "Adaptive NavigationRail Pattern", "desc": "Conforms strictly to Material 3 responsive design: Bottom navigation on phones; seamless NavigationRail on tablets & foldables.", "color": INDIGO},
        {"title": "Push Quality & Risk Alerts", "desc": "Instant local notifications if a high-risk patient demonstrates acute sympathetic strain or prolonged amenorrhea.", "color": INDIGO},
        {"title": "Automated Build Automation", "desc": "Fully automated build toolchain: ./setup_android.sh and ./build_apks.sh all compiles production debug APKs into DIST/android/.", "color": EMERALD},
        {"title": "Shared Data Models", "desc": "Matches desktop SQLite data schema and CP3 packet parser definitions, ensuring zero serialization discrepancies.", "color": INDIGO},
    ]
    b.add_bullet_list(slide, Inches(6.9), Inches(2.35), Inches(5.4), Inches(4.1), doc_items, space_between_pt=7)


def build_slide_20_local_database(b):
    slide = b.new_slide()
    b.add_header(slide, "Data Engineering & Storage", 
                 "Local Database Architecture & Zero Cross-Contamination", 
                 "100% local-first SQLite relational schema with 18 tables, strict foreign keys, and zero cloud dependency", 20)

    # Left: Database Architecture & Integrity (Width: 4.8")
    b.add_card(slide, Inches(0.8), Inches(1.8), Inches(4.8), Inches(4.9), title="Local-First Storage Principles", title_color=CYAN)
    
    db_items = [
        {"title": "18 Relational SQLite Tables", "desc": "Comprehensive normalized schema mapping patients, wearable sessions, raw telemetry, extracted features, and clinical labs.", "color": CYAN},
        {"title": "Strict Foreign Key Cascading", "desc": "PRAGMA foreign_keys = ON. Every telemetry record and baseline distribution is strictly bound to patient_id.", "color": CYAN},
        {"title": "Zero Patient Cross-Contamination", "desc": "Architectural isolation ensures that Patient A's sensor readings and baseline parameters can never leak into Patient B.", "color": EMERALD},
        {"title": "Zero Cloud Dependency", "desc": "Operates seamlessly in air-gapped clinical environments, disaster zones, or rural clinics with zero internet connection.", "color": EMERALD},
        {"title": "Local Storage Directory Hierarchy", "desc": "data/baselines/ (JSON), data/raw/ (CSV exports), data/reports/ (PDF dossiers), and database/history_store.py.", "color": CYAN},
    ]
    b.add_bullet_list(slide, Inches(1.0), Inches(2.35), Inches(4.4), Inches(4.1), db_items, space_between_pt=7)

    # Right: 18 Relational Tables Breakdown (Width: 6.6")
    b.add_card(slide, Inches(5.9), Inches(1.8), Inches(6.633), Inches(4.9), title="Schema Inventory & Relational Mapping", title_color=PURPLE)
    
    headers = ["Table Name", "Primary Key & Foreign Keys", "Stored Entities & Clinical Biomarkers"]
    rows = [
        [("patients", CYAN, True), "patient_id (UUID)", "Demographics, age, BMI, clinical enrollment date, active status"],
        [("wearable_sessions", CYAN, True), "session_id (FK: patient_id)", "Hardware MAC, port, transport (USB/TCP/BLE), start/stop timestamp"],
        [("raw_samples", CYAN, True), "sample_id (FK: session_id)", "Raw PPG ADC, GSR, 6-DoF accel/gyro, skin/room temp, lux, status"],
        [("extracted_features", PURPLE, True), "feature_id (FK: session_id)", "RMSSD, SDNN, pNN50, SCL tonic, SCR phasic, motion index, Q score"],
        [("baseline_distributions", EMERALD, True), "baseline_id (FK: patient_id)", "Personal μ and σ² per feature, sample count k, diurnal partition"],
        [("clinical_labs", AMBER, True), "lab_id (FK: patient_id)", "Serum androgens, LH, FSH, AMH, fasting glucose, insulin, lipids"],
        [("ultrasound_records", INDIGO, True), "us_id (FK: patient_id)", "Antral Follicle Count, ovarian volume cm³, string-of-pearls flag"],
        [("cycle_logs", TEAL, True), "cycle_id (FK: patient_id)", "Cycle day, thermal coverline shift, biphasic flag, bleeding start"],
        [("complication_evaluations", CORAL, True), "comp_id (FK: patient_id)", "5-domain risk probabilities, SHAP waterfall attributions"],
        [("audit_logs", TEXT_TITLE, True), "log_id (FK: patient_id)", "Clinician role verification, report generation stamps, SHA-256 seals"],
    ]
    col_w = [Inches(2.0), Inches(1.9), Inches(2.4)]
    b.add_table(slide, Inches(6.05), Inches(2.35), Inches(6.3), Inches(4.1), headers, rows, col_w)


def build_slide_21_interoperability_fhir(b):
    slide = b.new_slide()
    b.add_header(slide, "Clinical Interoperability", 
                 "Clinical Interoperability, HL7 FHIR R4 & Vector PDF Dossier", 
                 "Standardized hospital EHR integration paired with tamper-evident cryptographic PDF reports", 21)

    # Left: HL7 FHIR R4 Interoperability (Width: 5.7")
    b.add_card(slide, Inches(0.8), Inches(1.8), Inches(5.7), Inches(4.9), title="1. HL7 FHIR R4 Standardized Bundles", title_color=CYAN)
    
    fhir_items = [
        {"title": "FHIR R4 Bundle Resource", "desc": "Generates valid transaction/document bundles compliant with the international HL7 FHIR Release 4 medical standard.", "color": CYAN},
        {"title": "Patient Resource", "desc": "Encodes demographics, unique medical record numbers (MRN), age, and clinical cohort identifier.", "color": CYAN},
        {"title": "Observation Resources (LOINC Coded)", "desc": "Maps vitals and biomarkers to universal LOINC standards: Heart Rate (8867-4), Skin Temp (8310-5), Fasting Glucose (1558-6), AMH (8263-4).", "color": CYAN},
        {"title": "DiagnosticReport Resource", "desc": "Encodes the primary AI ensemble probability, Rotterdam phenotypic subtyping, and secondary complication risk tiers.", "color": CYAN},
        {"title": "Hospital EHR Integration", "desc": "Enables seamless, frictionless ingestion into major hospital electronic health record systems (Epic Systems, Cerner, Allscripts).", "color": EMERALD},
    ]
    b.add_bullet_list(slide, Inches(1.0), Inches(2.35), Inches(5.3), Inches(4.1), fhir_items, space_between_pt=6)

    # Right: Publication-Grade Vector PDF Dossier & SHA-256 Seal (Width: 5.8")
    b.add_card(slide, Inches(6.7), Inches(1.8), Inches(5.833), Inches(4.9), title="2. Vector PDF Clinical Dossier & SHA-256 Seal", title_color=PURPLE)
    
    # Hash Seal Visual Card
    seal_box = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(6.9), Inches(2.35), Inches(5.4), Inches(0.85))
    seal_box.fill.solid()
    seal_box.fill.fore_color.rgb = RGBColor(12, 22, 42)
    seal_box.line.color.rgb = EMERALD
    seal_box.line.width = Pt(1.0)
    stf = seal_box.text_frame
    stf.margin_top = Pt(4)
    sp = stf.paragraphs[0]
    sp.text = "TAMPER-EVIDENT SHA-256 CRYPTOGRAPHIC AUDIT SEAL"
    sp.font.name = FONT_HEADING
    sp.font.size = Pt(8.0)
    sp.font.bold = True
    sp.font.color.rgb = EMERALD
    sp2 = stf.add_paragraph()
    sp2.text = "SHA-256: e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"
    sp2.font.name = FONT_MONO
    sp2.font.size = Pt(7.5)
    sp2.font.color.rgb = CYAN

    pdf_items = [
        {"title": "Native Qt QPdfWriter Engine", "desc": "Generates crisp, publication-quality vector PDF reports using PySide6's native vector engine with zero cloud PDF dependencies.", "color": PURPLE},
        {"title": "Comprehensive Clinical Layout", "desc": "Includes patient demographics, primary AI prediction banners, Rotterdam criteria checklists, 5-domain complication grids, and lifestyle guidance.", "color": PURPLE},
        {"title": "Deterministic Cryptographic Hashing", "desc": "Calculates a deterministic SHA-256 cryptographic digest over the exported clinical payload and stamps it onto the document footer.", "color": EMERALD},
        {"title": "Trial-Ready Legal Integrity", "desc": "If any clinical value or risk score is altered post-export, the cryptographic hash seal is invalidated, providing forensic proof of data integrity.", "color": EMERALD},
    ]
    b.add_bullet_list(slide, Inches(6.9), Inches(3.35), Inches(5.4), Inches(3.2), pdf_items, space_between_pt=5)


def build_slide_22_security_privacy_ethics(b):
    slide = b.new_slide()
    b.add_header(slide, "Data Governance & Ethics", 
                 "Security, Reproductive Privacy & Clinical Guardrails", 
                 "Protecting sensitive reproductive health data with zero-cloud execution and strict regulatory guardrails", 22)

    # 3 Column Layout
    col_w = Inches(3.75)
    gap = Inches(0.24)

    # Card 1: Reproductive Privacy Sovereignty
    b.add_card(slide, Inches(0.8), Inches(1.8), col_w, Inches(4.9), title="1. Reproductive Privacy Sovereignty", title_color=EMERALD)
    c1_items = [
        {"title": "100% Offline Edge Execution", "desc": "All machine learning inference, computer vision, and signal processing run strictly on the local machine.", "color": EMERALD},
        {"title": "Zero Cloud Surveillance", "desc": "Zero menstrual dates, zero basal temperatures, and zero fertility data are ever uploaded to cloud servers.", "color": EMERALD},
        {"title": "Post-Roe Legal Protection", "desc": "Guards women against unauthorized data subpoena, third-party data broker harvesting, or corporate tracking.", "color": EMERALD},
        {"title": "Encrypted Local Storage", "desc": "Supports SQLCipher AES-256 local database encryption to protect against physical device theft.", "color": EMERALD},
    ]
    b.add_bullet_list(slide, Inches(1.0), Inches(2.35), col_w - Inches(0.4), Inches(4.1), c1_items, space_between_pt=6)

    # Card 2: Regulatory Safety Positioning
    b.add_card(slide, Inches(0.8) + col_w + gap, Inches(1.8), col_w, Inches(4.9), title="2. Regulatory Safety Positioning", title_color=CYAN)
    c2_items = [
        {"title": "Clinical Decision Support (CDS)", "desc": "Positioned explicitly as an in-silico pre-screening and research decision support tool, not an automated diagnostic device.", "color": CYAN},
        {"title": "Non-Diagnostic Disclaimer", "desc": "Every UI screen, PDF report, and CLI export carries prominent medical disclaimers mandating physician oversight.", "color": CYAN},
        {"title": "No Automated Prescribing", "desc": "The platform never auto-prescribes medications (e.g., Metformin, Spironolactone) or replaces clinical evaluation.", "color": CYAN},
        {"title": "Software as a Medical Device (SaMD)", "desc": "Engineered under IEC 62304 life-cycle principles and FDA Pre-Market Guidance for clinical research.", "color": CYAN},
    ]
    b.add_bullet_list(slide, Inches(1.0) + col_w + gap, Inches(2.35), col_w - Inches(0.4), Inches(4.1), c2_items, space_between_pt=6)

    # Card 3: Mimicking Pathology Rule-Outs
    b.add_card(slide, Inches(0.8) + (col_w + gap)*2, Inches(1.8), col_w, Inches(4.9), title="3. Mandatory Pathology Exclusions", title_color=CORAL)
    c3_items = [
        {"title": "Exclusionary Diagnostic Guardrail", "desc": "PCOS is by definition a diagnosis of exclusion. The platform mandates ruling out phenocopies before confirmation.", "color": CORAL},
        {"title": "Thyroid Dysfunction (TSH)", "desc": "Hypothyroidism causes menstrual irregularities mimicking PCOS ovulatory dysfunction.", "color": CORAL},
        {"title": "Hyperprolactinemia (PRL)", "desc": "Pituitary adenomas elevate prolactin, causing amenorrhea without true hyperandrogenism.", "color": CORAL},
        {"title": "Congenital Adrenal Hyperplasia (CAH)", "desc": "Late-onset 21-hydroxylase deficiency (elevated 17-OHP) must be ruled out in severe hirsutism.", "color": CORAL},
    ]
    b.add_bullet_list(slide, Inches(1.0) + (col_w + gap)*2, Inches(2.35), col_w - Inches(0.4), Inches(4.1), c3_items, space_between_pt=6)


def build_slide_23_testing_validation(b):
    slide = b.new_slide()
    b.add_header(slide, "Quality Assurance & Validation", 
                 "Verification, Validation & Automated Testing Suite", 
                 "Exhaustive test suite verifying packet roundtrips, model stability, and boundary conditions", 23)

    # Top KPI Banner: 100/100 Tests Passing
    b.add_kpi_card(slide, Inches(0.8), Inches(1.8), Inches(11.733), Inches(1.25), 
                   "100 / 100 Tests Passing Cleanly (100.0%)", 
                   "Full Automated Test Suite Execution in Under 20 Seconds (pytest -ra)", 
                   "Zero warnings, zero flaky tests, zero software regressions across all core, signal processing, ML, and UI modules", 
                   value_color=EMERALD, badge_text="100% PASS RATE", badge_color=EMERALD)

    # 4 Test Coverage Domain Cards
    card_w = Inches(2.8)
    gap = Inches(0.18)
    start_x = Inches(0.8)
    top_y = Inches(3.2)
    card_h = Inches(3.5)

    test_cards = [
        {
            "title": "1. Protocols & Parsing",
            "items": [
                "CP3 packet roundtrip parsing",
                "XOR CRC corrupt byte rejection",
                "Stale packet watchdog timeout",
                "BLE GATT struct serialization",
                "USB reconnect policy retry"
            ],
            "color": CYAN
        },
        {
            "title": "2. Data Isolation & DB",
            "items": [
                "Zero cross-contamination check",
                "SQLite foreign key constraints",
                "Multi-session patient scoping",
                "HistoryStore atomic transactions",
                "Null-safe schema migrations"
            ],
            "color": INDIGO
        },
        {
            "title": "3. Signal DSP & Twin",
            "items": [
                "DC blocker stability verification",
                "Butterworth bandpass frequency",
                "Welford O(1) numeric convergence",
                "Quality gating threshold tests",
                "Missing sensor graceful handling"
            ],
            "color": PURPLE
        },
        {
            "title": "4. ML Models & Interop",
            "items": [
                "Ensemble inference boundaries",
                "5-complication accuracy audits",
                "Rotterdam phenotype subtyping",
                "HL7 FHIR R4 schema validation",
                "SHA-256 seal tamper detection"
            ],
            "color": EMERALD
        },
    ]

    for i, tc in enumerate(test_cards):
        x = start_x + i * (card_w + gap)
        b.add_card(slide, x, top_y, card_w, card_h, title=tc["title"], title_color=tc["color"])
        
        items = [{"title": "", "desc": item, "color": tc["color"], "symbol": "✓ "} for item in tc["items"]]
        b.add_bullet_list(slide, x + Inches(0.15), top_y + Inches(0.45), card_w - Inches(0.3), card_h - Inches(0.55), items, space_between_pt=6)


def build_slide_24_comparative_benchmark(b):
    slide = b.new_slide()
    b.add_header(slide, "Competitive Landscape & Benchmarks", 
                 "Comprehensive Benchmark: ENDO-TWIN vs Existing Paradigms", 
                 "Systematic architectural comparison across clinical modalities, explainability, and privacy", 24)

    # Full Width Detailed Benchmark Comparison Table
    headers = ["Feature / Capability", "Commercial FemTech Apps\n(e.g. Flo, Clue)", "Consumer Wearables\n(Apple, Oura, Whoop)", "Academic Research ML\n(Static Prototypes)", "ENDO-TWIN NEXUS V9.0\n(Digital Twin Platform)"]
    
    rows = [
        [("Primary Modality", CYAN, True), "Calendar rhythm self-reporting", "Generic optical fitness metrics", "Single static tabular CSV", ("Multimodal (Edge Sensor + Lab + US)", EMERALD, True)],
        [("Irregular Cycle Handling", CYAN, True), "Fails completely (>35d cycles)", "No endocrine cycle context", "N/A (Static dataset only)", ("Dynamic FIGO Coverline (±1d Onset)", EMERALD, True)],
        [("Personalization Paradigm", CYAN, True), "Population bell-curves", "Population averages", "Global model weights", ("N=1 Welford In-Silico Digital Twin", EMERALD, True)],
        [("Diagnostic Consensus", CYAN, True), "None (Symptom quizzes)", "None (Heart rate & sleep only)", "Binary 'Yes/No' classification", ("Rotterdam 2023 Guidelines (A/B/C/D)", EMERALD, True)],
        [("Ultrasound Imaging AI", CYAN, True), "None", "None", "Isolated image models", ("Automated AFC & Prolate Ellipsoid V", EMERALD, True)],
        [("Secondary Complications", CYAN, True), "None", "None", "Ignored", ("5 Domain Models (99.82% Accuracy)", EMERALD, True)],
        [("Model Explainability (XAI)", CYAN, True), "None", "None", "Opaque black box", ("Attribution Waterfall & SHAP Deltas", EMERALD, True)],
        [("Clinical Interoperability", CYAN, True), "Proprietary locked silo", "Proprietary cloud API", "CSV file only", ("HL7 FHIR R4 & Sealed Vector PDF", EMERALD, True)],
        [("Data Privacy & Sovereignty", CYAN, True), "Cloud-hosted; commercial ads", "Cloud-stored; account locked", "Public static dataset", ("100% Offline Local-First Execution", EMERALD, True)],
        [("Software Quality Audit", CYAN, True), "Closed proprietary", "Closed proprietary", "No test suite published", ("100/100 Passing Tests (pytest -ra)", EMERALD, True)],
    ]
    
    col_w = [Inches(2.2), Inches(2.2), Inches(2.2), Inches(2.2), Inches(2.933)]
    b.add_table(slide, Inches(0.8), Inches(1.8), Inches(11.733), Inches(4.9), headers, rows, col_w)


def build_slide_25_future_roadmap(b):
    slide = b.new_slide()
    b.add_header(slide, "Strategic Horizons & Roadmap", 
                 "Future Research Horizons & Clinical Roadmap", 
                 "Expanding the digital twin ecosystem from prototype screening to clinical SaMD trials and continuous biosensors", 25)

    # 4 Horizon Cards
    card_w = Inches(2.8)
    gap = Inches(0.18)
    start_x = Inches(0.8)
    top_y = Inches(1.8)
    card_h = Inches(4.9)

    phases = [
        {
            "phase": "PHASE 1 (NEAR-TERM)",
            "title": "Continuous Multi-Analyte Microneedle Biosensors",
            "desc": "Integration of next-generation painless interstitial microneedle arrays measuring continuous glucose, lactate, and subcutaneous progesterone in real time.",
            "milestones": [
                "Enzymatic microneedle patch",
                "Subcutaneous progesterone drift",
                "Direct LH surge bio-impedance",
                "Eliminates fingerstick testing"
            ],
            "color": CYAN
        },
        {
            "phase": "PHASE 2 (MID-TERM)",
            "title": "Privacy-Preserving Federated Learning",
            "desc": "Deploying decentralized federated averaging (FedAvg) across partner university teaching hospitals, improving ensemble accuracy without pooling patient records.",
            "milestones": [
                "Differential privacy ε < 1.0",
                "Multi-center cohort training",
                "Zero raw data transmission",
                "Cross-demographic validation"
            ],
            "color": INDIGO
        },
        {
            "phase": "PHASE 3 (LONG-TERM)",
            "title": "Prospective Multicenter Clinical SaMD Trials",
            "desc": "Initiating formal institutional review board (IRB) approved prospective clinical validation trials toward formal regulatory clearance as Software as a Medical Device.",
            "milestones": [
                "IRB prospective protocols",
                "FDA 510(k) / De Novo dossier",
                "CE-MDR Class IIb compliance",
                "Health economics QALY study"
            ],
            "color": PURPLE
        },
        {
            "phase": "PHASE 4 (HORIZON)",
            "title": "Cross-Endocrine Twin Expansion",
            "desc": "Extending the in-silico hormonal twin architecture to comorbid female reproductive conditions that frequently co-occur with endocrine disruption.",
            "milestones": [
                "Endometriosis inflammatory twin",
                "Adenomyosis vascular modeling",
                "Perimenopausal transition",
                "Hypothalamic amenorrhea (FHA)"
            ],
            "color": EMERALD
        },
    ]

    for i, p in enumerate(phases):
        x = start_x + i * (card_w + gap)
        card = b.add_card(slide, x, top_y, card_w, card_h, title=p["phase"], title_color=p["color"])
        
        tb = slide.shapes.add_textbox(x + Inches(0.15), top_y + Inches(0.48), card_w - Inches(0.3), card_h - Inches(0.6))
        tf = tb.text_frame
        tf.word_wrap = True
        tf.margin_left = tf.margin_top = tf.margin_right = tf.margin_bottom = 0
        
        # Subtitle Title
        pt = tf.paragraphs[0]
        pt.text = p["title"]
        pt.font.name = FONT_HEADING
        pt.font.size = Pt(10.5)
        pt.font.bold = True
        pt.font.color.rgb = TEXT_TITLE

        # Description
        pd = tf.add_paragraph()
        pd.text = p["desc"]
        pd.font.name = FONT_BODY
        pd.font.size = Pt(8.5)
        pd.font.color.rgb = TEXT_BODY
        pd.space_before = Pt(4)

        # Key Milestones
        pm = tf.add_paragraph()
        pm.text = "Key Deliverables:"
        pm.font.name = FONT_HEADING
        pm.font.size = Pt(8.5)
        pm.font.bold = True
        pm.font.color.rgb = p["color"]
        pm.space_before = Pt(8)

        for m in p["milestones"]:
            pmi = tf.add_paragraph()
            pmi.text = f"▸ {m}"
            pmi.font.name = FONT_BODY
            pmi.font.size = Pt(8.0)
            pmi.font.color.rgb = TEXT_SUBTITLE
            pmi.space_before = Pt(2)


def build_slide_26_conclusion_summary(b):
    slide = b.new_slide()
    b.add_header(slide, "Executive Summary & Operations", 
                 "Platform Conclusion, Operational Commands & Q&A", 
                 "A transformational multimodal digital twin empowering patients and clinicians with clinical precision", 26)

    # Left: Strategic Innovations Summary Card (Width: 5.7")
    b.add_card(slide, Inches(0.8), Inches(1.8), Inches(5.7), Inches(4.9), title="Core Platform Breakthroughs", title_color=CYAN)
    
    conc_items = [
        {"title": "True N=1 Digital Twin", "desc": "Replaced blunt population bell-curves with continuous Welford online adaptive baselines and self-relative Z-score anomaly tracking.", "color": CYAN},
        {"title": "Publication-Grade Accuracy", "desc": "Audited ML ensemble achieves 89.91% holdout accuracy (0.9574 ROC-AUC) across 41 multi-modal clinical biomarkers.", "color": EMERALD},
        {"title": "Multi-Organ Complication Defense", "desc": "5 specialized models monitor glycemic, cardiovascular, adiposity, endometrial, and autonomic risk with 99.82% average accuracy.", "color": PURPLE},
        {"title": "Complete Explainability (XAI)", "desc": "Replaced 'black box' machine learning with transparent local feature attribution waterfall charts anchoring to population priors.", "color": CYAN},
        {"title": "100% Offline Reproductive Sovereignty", "desc": "Guarantees absolute reproductive data privacy with local-first edge execution, HL7 FHIR R4 exports, and SHA-256 cryptographic seals.", "color": AMBER},
    ]
    b.add_bullet_list(slide, Inches(1.0), Inches(2.35), Inches(5.3), Inches(4.1), conc_items, space_between_pt=6)

    # Right: Operational Verification Commands & Launch Guide (Width: 5.8")
    b.add_card(slide, Inches(6.7), Inches(1.8), Inches(5.833), Inches(4.9), title="Operational Commands & Master Launch Console", title_color=EMERALD)
    
    # CLI Box
    box_cli = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(6.9), Inches(2.35), Inches(5.4), Inches(2.4))
    box_cli.fill.solid()
    box_cli.fill.fore_color.rgb = RGBColor(10, 18, 34)
    box_cli.line.color.rgb = CYAN
    box_cli.line.width = Pt(1.0)
    ctf = box_cli.text_frame
    ctf.margin_top = Pt(4)
    
    cmds = [
        ("# 1. Launch Master Interactive Console", TEXT_MUTED),
        ("./START.sh", CYAN),
        ("# 2. Launch Dedicated Workstations", TEXT_MUTED),
        ("./START.sh patient   # Patient Dark UI (8 tabs)", TEXT_BODY),
        ("./START.sh doctor    # Doctor Clinical UI (10 tabs)", TEXT_BODY),
        ("./START.sh unified   # All-in-One Console", TEXT_BODY),
        ("# 3. Evaluate Audited Benchmark Scenarios & XAI", TEXT_MUTED),
        ("python src/predict_pcos.py --benchmark", PURPLE),
        ("# 4. Run Automated Test Suite (100% Pass Rate)", TEXT_MUTED),
        ("pytest -ra", EMERALD),
    ]
    for i, (txt, clr) in enumerate(cmds):
        cp = ctf.paragraphs[0] if i == 0 else ctf.add_paragraph()
        cp.text = txt
        cp.font.name = FONT_MONO
        cp.font.size = Pt(7.5)
        cp.font.color.rgb = clr
        if txt.startswith("#"):
            cp.space_before = Pt(3)

    # Contact & Q&A Callout
    qa_box = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(6.9), Inches(4.9), Inches(5.4), Inches(1.55))
    qa_box.fill.solid()
    qa_box.fill.fore_color.rgb = RGBColor(18, 28, 54)
    qa_box.line.color.rgb = PURPLE
    qa_box.line.width = Pt(1.2)
    qtf = qa_box.text_frame
    qtf.margin_top = Pt(4)
    qp = qtf.paragraphs[0]
    qp.text = "RESEARCH & COLLABORATION INQUIRIES"
    qp.font.name = FONT_HEADING
    qp.font.size = Pt(9.0)
    qp.font.bold = True
    qp.font.color.rgb = CYAN

    qp2 = qtf.add_paragraph()
    qp2.text = "Repository: endo-twin-nexus-v8.3 | Architecture Version: V9.0 Final"
    qp2.font.name = FONT_BODY
    qp2.font.size = Pt(8.5)
    qp2.font.color.rgb = TEXT_TITLE
    qp2.space_before = Pt(2)

    qp3 = qtf.add_paragraph()
    qp3.text = "Thank you for your attention. Open for questions and discussion."
    qp3.font.name = FONT_HEADING
    qp3.font.size = Pt(9.5)
    qp3.font.bold = True
    qp3.font.color.rgb = EMERALD
    qp3.space_before = Pt(4)


# ==============================================================================
# MAIN EXECUTION ROUTINE
# ==============================================================================
def main():
    print("================================================================================")
    print("ENDO-TWIN NEXUS V9.0 - Master Technical Presentation Generator")
    print("Generating 26-slide publication-grade PowerPoint deck...")
    print("================================================================================")

    prs = pptx.Presentation()
    # 16:9 Widescreen standard
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)

    builder = SlideBuilder(prs, total_slides=26)

    slides = [
        ("01_cover", build_slide_01_cover),
        ("02_paradigm", build_slide_02_paradigm),
        ("03_problem", build_slide_03_problem),
        ("04_system_architecture", build_slide_04_system_architecture),
        ("05_wearable_hardware", build_slide_05_wearable_hardware),
        ("06_telemetry_protocols", build_slide_06_telemetry_protocols),
        ("07_signal_processing", build_slide_07_signal_processing),
        ("08_feature_engineering", build_slide_08_feature_engineering),
        ("09_ml_diagnostic_core", build_slide_09_ml_diagnostic_core),
        ("10_explainable_ai", build_slide_10_explainable_ai),
        ("11_rotterdam_guidelines", build_slide_11_rotterdam_guidelines),
        ("12_complications_suite", build_slide_12_complications_suite),
        ("13_ultrasound_cv", build_slide_13_ultrasound_cv),
        ("14_ovulation_forecasting", build_slide_14_ovulation_forecasting),
        ("15_digital_twin_engine", build_slide_15_digital_twin_engine),
        ("16_patient_workstation", build_slide_16_patient_workstation),
        ("17_doctor_workstation", build_slide_17_doctor_workstation),
        ("18_clinical_simulator", build_slide_18_clinical_simulator),
        ("19_android_apps", build_slide_19_android_apps),
        ("20_local_database", build_slide_20_local_database),
        ("21_interoperability_fhir", build_slide_21_interoperability_fhir),
        ("22_security_privacy_ethics", build_slide_22_security_privacy_ethics),
        ("23_testing_validation", build_slide_23_testing_validation),
        ("24_comparative_benchmark", build_slide_24_comparative_benchmark),
        ("25_future_roadmap", build_slide_25_future_roadmap),
        ("26_conclusion_summary", build_slide_26_conclusion_summary),
    ]

    for idx, (name, fn) in enumerate(slides, start=1):
        print(f"  [Slide {idx:02d}/26] Building {name}...")
        fn(builder)

    output_path = os.path.join(os.getcwd(), "ENDO_TWIN_NEXUS_Master_Presentation.pptx")
    prs.save(output_path)
    print("================================================================================")
    print(f"SUCCESS: Master presentation successfully created at:\n  --> {output_path}")
    print(f"File size: {os.path.getsize(output_path):,} bytes")
    print("================================================================================")

    # Also save a copy in exports/ directory if it exists
    exports_dir = os.path.join(os.getcwd(), "exports")
    if os.path.exists(exports_dir):
        export_copy = os.path.join(exports_dir, "ENDO_TWIN_NEXUS_Master_Presentation.pptx")
        prs.save(export_copy)
        print(f"Export copy saved to:\n  --> {export_copy}")


if __name__ == "__main__":
    main()
