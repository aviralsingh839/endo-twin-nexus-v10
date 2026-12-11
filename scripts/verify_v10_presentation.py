#!/usr/bin/env python3
"""
Empirical Validator & Direct PPTX-to-PNG Visual Auditor for ENDO-TWIN NEXUS (V10.0).

Verifies:
  1. Slide count == 18 (PPTX & HTML)
  2. Substantive speaker notes present on every slide (1..18)
  3. Strict Hardware Constraint: ZERO occurrences of Arduino / Mega / ESP8266
  4. Clinical Honesty: non-medical-device disclaimer verified
  5. FreeType text-overflow & bounds check on every shape of every PPTX slide
  6. Renders all 18 slides directly from the saved .pptx XML to high-res PNG previews
     and two 3x3 contact sheets for visual inspection.
"""

from __future__ import annotations

import io
import json
import re
import sys
from pathlib import Path

import pptx
from pptx.enum.shapes import MSO_SHAPE_TYPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from PIL import Image, ImageDraw, ImageFont

REPO_ROOT = Path(__file__).resolve().parent.parent
PPTX_PATH = REPO_ROOT / "ENDO_TWIN_NEXUS_V10_Presentation.pptx"
HTML_PATH = REPO_ROOT / "ENDO_TWIN_NEXUS_V10_Presentation.html"
PREVIEW_DIR = Path("/tmp/v10_slide_previews")

FORBIDDEN_HW_PATTERN = re.compile(r"\b(arduino|mega|esp8266)\b", re.IGNORECASE)

# Map PPTX font families to real installed fonts on Linux for accurate FreeType metrics
FONT_MAP = {
    ("Space Grotesk", True): "/usr/share/fonts/inter/Inter.ttc",
    ("Space Grotesk", False): "/usr/share/fonts/inter/Inter.ttc",
    ("Inter", True): "/usr/share/fonts/inter/Inter.ttc",
    ("Inter", False): "/usr/share/fonts/inter/Inter.ttc",
    ("JetBrains Mono", True): "/usr/share/fonts/TTF/JetBrainsMonoNerdFont-Bold.ttf",
    ("JetBrains Mono", False): "/usr/share/fonts/TTF/JetBrainsMonoNerdFont-Regular.ttf",
}

_FONT_CACHE: dict[tuple[str, bool, int], ImageFont.FreeTypeFont] = {}


def get_font(family: str | None, bold: bool, pt_size: float, scale_px_per_in: float) -> ImageFont.FreeTypeFont:
    fam = family or "Inter"
    px = max(8, int(round(pt_size * scale_px_per_in / 72.0)))
    key = (fam, bool(bold), px)
    if key in _FONT_CACHE:
        return _FONT_CACHE[key]

    path = FONT_MAP.get((fam, bool(bold))) or "/usr/share/fonts/inter/Inter.ttc"
    if not Path(path).exists():
        path = "/usr/share/fonts/TTF/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/TTF/DejaVuSans.ttf"
    # Inter.ttc index 0 is Regular; Bold is index 2 or 3 depending on distro — check gracefully
    idx = 0
    if path.endswith("Inter.ttc") and bold:
        for cand in (3, 2, 1, 0):
            try:
                f = ImageFont.truetype(path, px, index=cand)
                if "bold" in (f.getname()[1] or "").lower() or "semi" in (f.getname()[1] or "").lower():
                    _FONT_CACHE[key] = f
                    return f
            except Exception:
                continue
    try:
        f = ImageFont.truetype(path, px, index=idx)
    except Exception:
        f = ImageFont.load_default()
    _FONT_CACHE[key] = f
    return f


def _extract_xml_fill(shape) -> tuple[tuple[int, int, int, int] | None, tuple[int, int, int, int] | None]:
    """Return (fill_rgba, grad_end_rgba) parsed directly from shape OpenXML."""
    spPr = shape.element.spPr
    if spPr is None:
        return None, None
    ns = {"a": "http://schemas.openxmlformats.org/drawingml/2006/main"}
    sf = spPr.find("a:solidFill", ns)
    if sf is not None:
        clr = sf.find("a:srgbClr", ns)
        if clr is not None:
            hx = clr.attrib.get("val", "161F30")
            al = clr.find("a:alpha", ns)
            a = int(round(int(al.attrib["val"]) / 100000.0 * 255)) if al is not None else 255
            return (int(hx[0:2], 16), int(hx[2:4], 16), int(hx[4:6], 16), a), None
    gf = spPr.find("a:gradFill", ns)
    if gf is not None:
        stops = gf.findall(".//a:gs", ns)
        if len(stops) >= 2:
            c1 = stops[0].find("a:srgbClr", ns)
            c2 = stops[-1].find("a:srgbClr", ns)
            if c1 is not None and c2 is not None:
                h1, h2 = c1.attrib["val"], c2.attrib["val"]
                return (
                    (int(h1[0:2], 16), int(h1[2:4], 16), int(h1[4:6], 16), 255),
                    (int(h2[0:2], 16), int(h2[2:4], 16), int(h2[4:6], 16), 255),
                )
    return None, None


def _extract_xml_border(shape) -> tuple[tuple[int, int, int, int] | None, int]:
    spPr = shape.element.spPr
    if spPr is None:
        return None, 0
    ns = {"a": "http://schemas.openxmlformats.org/drawingml/2006/main"}
    ln = spPr.find("a:ln", ns)
    if ln is None or ln.find("a:noFill", ns) is not None:
        return None, 0
    sf = ln.find("a:solidFill", ns)
    if sf is None:
        return None, 0
    clr = sf.find("a:srgbClr", ns)
    if clr is None:
        return None, 0
    hx = clr.attrib.get("val", "273756")
    al = clr.find("a:alpha", ns)
    a = int(round(int(al.attrib["val"]) / 100000.0 * 255)) if al is not None else 255
    w_emu = int(ln.attrib.get("w", "12700"))
    w_px = max(1, int(round(w_emu / 12700.0 * 1.4)))
    return (int(hx[0:2], 16), int(hx[2:4], 16), int(hx[4:6], 16), a), w_px


def _wrap_runs(paragraph, max_w_px: int, scale: float) -> list[list[tuple[str, ImageFont.FreeTypeFont, tuple[int, int, int]]]]:
    """Word-wrap a multi-run PowerPoint paragraph into visual lines using real FreeType widths."""
    tokens: list[tuple[str, ImageFont.FreeTypeFont, tuple[int, int, int]]] = []
    runs = list(paragraph.runs)
    if not runs and paragraph.text:
        # Paragraph-level formatting fallback
        f = get_font(paragraph.font.name, bool(paragraph.font.bold),
                     paragraph.font.size.pt if paragraph.font.size else 12.0, scale)
        rgb = (248, 250, 252)
        if paragraph.font.color and paragraph.font.color.type == 1 and paragraph.font.color.rgb:
            c = paragraph.font.color.rgb
            rgb = (c[0], c[1], c[2])
        for word in re.findall(r"\S+|\s+", paragraph.text):
            tokens.append((word, f, rgb))
    else:
        for r in runs:
            fam = r.font.name or paragraph.font.name or "Inter"
            bold = bool(r.font.bold if r.font.bold is not None else paragraph.font.bold)
            pt = r.font.size.pt if r.font.size else (paragraph.font.size.pt if paragraph.font.size else 12.0)
            f = get_font(fam, bold, pt, scale)
            rgb = (203, 213, 225)
            if r.font.color and r.font.color.type == 1 and r.font.color.rgb:
                c = r.font.color.rgb
                rgb = (c[0], c[1], c[2])
            elif paragraph.font.color and paragraph.font.color.type == 1 and paragraph.font.color.rgb:
                c = paragraph.font.color.rgb
                rgb = (c[0], c[1], c[2])
            for word in re.findall(r"\S+|\s+", r.text):
                tokens.append((word, f, rgb))

    lines: list[list[tuple[str, ImageFont.FreeTypeFont, tuple[int, int, int]]]] = []
    cur: list[tuple[str, ImageFont.FreeTypeFont, tuple[int, int, int]]] = []
    cur_w = 0.0
    for txt, f, rgb in tokens:
        w = f.getlength(txt)
        if cur and cur_w + w > max_w_px and txt.strip():
            lines.append(cur)
            cur = []
            cur_w = 0.0
            if not txt.strip():
                continue
        cur.append((txt, f, rgb))
        cur_w += w
    if cur:
        lines.append(cur)
    return lines or [[]]


def render_and_audit_slide(slide, slide_idx: int, prs_w_in: float, prs_h_in: float) -> tuple[Image.Image, list[str]]:
    """Render one slide directly from PPTX shapes and return (RGBA image, overflow_warnings)."""
    W_PX = 1600
    scale = W_PX / prs_w_in  # 120 px/inch
    H_PX = int(round(prs_h_in * scale))  # 900 px

    canvas = Image.new("RGBA", (W_PX, H_PX), (11, 15, 25, 255))
    warnings: list[str] = []

    for sh in slide.shapes:
        x0 = int(round((sh.left / 914400.0) * scale))
        y0 = int(round((sh.top / 914400.0) * scale))
        w = int(round((sh.width / 914400.0) * scale))
        h = int(round((sh.height / 914400.0) * scale))

        # Check out-of-bounds
        if x0 < -4 or y0 < -4 or x0 + w > W_PX + 6 or y0 + h > H_PX + 6:
            warnings.append(f"Slide {slide_idx:02d}: shape out of bounds ({x0},{y0},{w},{h})")

        if sh.shape_type == MSO_SHAPE_TYPE.PICTURE:
            try:
                pic = Image.open(io.BytesIO(sh.image.blob)).convert("RGBA")
                pic = pic.resize((max(1, w), max(1, h)), Image.Resampling.LANCZOS)
                canvas.alpha_composite(pic, (max(0, x0), max(0, y0)))
            except Exception as exc:
                warnings.append(f"Slide {slide_idx:02d}: picture decode error {exc}")
            continue

        # Draw shape fill / border on overlay for alpha compositing
        fill_rgba, grad_end = _extract_xml_fill(sh)
        border_rgba, border_w = _extract_xml_border(sh)
        if fill_rgba or border_rgba:
            ov = Image.new("RGBA", (W_PX, H_PX), (0, 0, 0, 0))
            d = ImageDraw.Draw(ov)
            sname = sh.name.lower()
            is_chevron = "chevron" in sname
            is_round = "rounded" in sname
            rad = 0
            if is_round:
                adj = sh.adjustments[0] if len(sh.adjustments) else 0.08
                rad = int(min(w, h) * min(0.5, adj))

            if is_chevron:
                pts = [(x0, y0), (x0 + int(w * 0.65), y0), (x0 + w, y0 + h // 2),
                       (x0 + int(w * 0.65), y0 + h), (x0, y0 + h), (x0 + int(w * 0.35), y0 + h // 2)]
                d.polygon(pts, fill=fill_rgba)
            elif grad_end is not None and fill_rgba is not None:
                # Smooth horizontal linear gradient bar
                for dx in range(max(1, w)):
                    t = dx / max(1, w - 1)
                    col = tuple(int(fill_rgba[c] * (1 - t) + grad_end[c] * t) for c in range(4))
                    d.line([(x0 + dx, y0), (x0 + dx, y0 + max(1, h))], fill=col)
            else:
                if rad > 0:
                    d.rounded_rectangle([x0, y0, x0 + w, y0 + h], radius=rad,
                                        fill=fill_rgba, outline=border_rgba, width=border_w)
                else:
                    d.rectangle([x0, y0, x0 + w, y0 + h], fill=fill_rgba, outline=border_rgba, width=border_w)
            canvas = Image.alpha_composite(canvas, ov)

        # Render text & check overflow
        if sh.has_text_frame and sh.text_frame.text.strip():
            tf = sh.text_frame
            ml = int((tf.margin_left or 0) / 914400.0 * scale)
            mr = int((tf.margin_right or 0) / 914400.0 * scale)
            mt = int((tf.margin_top or 0) / 914400.0 * scale)
            mb = int((tf.margin_bottom or 0) / 914400.0 * scale)
            avail_w = max(20, w - ml - mr)
            avail_h = max(10, h - mt - mb)

            rendered_blocks = []
            total_h = 0.0
            for p_idx, p in enumerate(tf.paragraphs):
                if p_idx > 0 and p.space_before:
                    total_h += p.space_before.pt * scale / 72.0
                lines = _wrap_runs(p, avail_w if tf.word_wrap is not False else 99999, scale)
                l_sp = p.line_spacing if isinstance(p.line_spacing, float) else 1.15
                for line in lines:
                    max_lh = max((f.size for _, f, _ in line), default=12) * l_sp
                    rendered_blocks.append((p.alignment, line, max_lh))
                    total_h += max_lh
                if p.space_after:
                    total_h += p.space_after.pt * scale / 72.0

            # Flag genuine overflow (> 8px beyond box height, ignoring tight single-line pills)
            if total_h > avail_h + 10 and len(rendered_blocks) > 1:
                snippet = tf.text.strip().replace("\n", " ")[:48]
                warnings.append(
                    f"Slide {slide_idx:02d}: text overflow ({total_h:.0f}px > {avail_h}px) in '{snippet}...'"
                )

            draw = ImageDraw.Draw(canvas)
            if tf.vertical_anchor == MSO_ANCHOR.MIDDLE:
                cy = y0 + mt + max(0, (avail_h - total_h) / 2.0)
            else:
                cy = y0 + mt

            for align, line, lh in rendered_blocks:
                line_w = sum(f.getlength(t) for t, f, _ in line)
                if align == PP_ALIGN.CENTER:
                    cx = x0 + ml + (avail_w - line_w) / 2.0
                elif align == PP_ALIGN.RIGHT:
                    cx = x0 + w - mr - line_w
                else:
                    cx = x0 + ml
                for txt, f, rgb in line:
                    draw.text((cx, cy), txt, font=f, fill=(*rgb, 255))
                    cx += f.getlength(txt)
                cy += lh

    return canvas.convert("RGB"), warnings


def make_contact_sheet(images: list[Image.Image], out_path: Path, cols: int = 3, rows: int = 3) -> None:
    tw, th = 640, 360
    pad = 16
    sheet = Image.new("RGB", (cols * tw + (cols + 1) * pad, rows * th + (rows + 1) * pad), (8, 11, 19))
    for i, img in enumerate(images):
        r, c = divmod(i, cols)
        thumb = img.resize((tw, th), Image.Resampling.LANCZOS)
        sheet.paste(thumb, (pad + c * (tw + pad), pad + r * (th + pad)))
    sheet.save(out_path, "PNG", optimize=True)


def main() -> int:
    errors: list[str] = []
    warnings: list[str] = []

    if not PPTX_PATH.exists():
        print(f"FAIL: Missing {PPTX_PATH}")
        return 1
    if not HTML_PATH.exists():
        print(f"FAIL: Missing {HTML_PATH}")
        return 1

    prs = pptx.Presentation(str(PPTX_PATH))
    n_slides = len(prs.slides)
    print(f"[CHECK 1] PPTX Slide Count: {n_slides} (expected 20)")
    if n_slides != 20:
        errors.append(f"Expected 20 slides, found {n_slides}")

    # Extract all PPTX text & speaker notes
    all_pptx_text: list[str] = []
    notes_lengths: list[int] = []
    for idx, slide in enumerate(prs.slides, start=1):
        for sh in slide.shapes:
            if sh.has_text_frame:
                all_pptx_text.append(sh.text_frame.text)
            if sh.has_table:
                for row in sh.table.rows:
                    for cell in row.cells:
                        all_pptx_text.append(cell.text)
        ntxt = slide.notes_slide.notes_text_frame.text.strip() if slide.has_notes_slide else ""
        notes_lengths.append(len(ntxt))
        all_pptx_text.append(ntxt)
        if len(ntxt) < 180:
            errors.append(f"Slide {idx:02d}: speaker notes too short ({len(ntxt)} chars)")

    print(f"[CHECK 2] Speaker Notes on All 20 Slides: min={min(notes_lengths)} chars, max={max(notes_lengths)} chars")

    # Strict hardware constraint audit (PPTX + HTML)
    joined_pptx = "\n".join(all_pptx_text)
    html_text = HTML_PATH.read_text(encoding="utf-8")
    hw_pptx_hits = FORBIDDEN_HW_PATTERN.findall(joined_pptx)
    hw_html_hits = FORBIDDEN_HW_PATTERN.findall(html_text)
    print(f"[CHECK 3] Strict Hardware Constraint (Zero Arduino/Mega/ESP8266): PPTX={len(hw_pptx_hits)}, HTML={len(hw_html_hits)}")
    if hw_pptx_hits:
        errors.append(f"Forbidden hardware terms found in PPTX: {hw_pptx_hits}")
    if hw_html_hits:
        errors.append(f"Forbidden hardware terms found in HTML: {hw_html_hits}")

    # Confirm required ESP32-S3 & JLCPCB/LCSC presence
    if "ESP32-S3" not in joined_pptx or "JLCPCB" not in joined_pptx:
        errors.append("Required ESP32-S3 or JLCPCB hardware terminology missing in PPTX")
    if "NOT a medical device" not in joined_pptx:
        errors.append("Clinical non-medical-device disclaimer missing in PPTX")

    # Confirm HTML slide count & speaker notes parity
    html_slide_count = len(re.findall(r'<section class="slide\b', html_text))
    print(f"[CHECK 4] HTML Slide Count: {html_slide_count} (expected 20)")
    if html_slide_count != 20:
        errors.append(f"Expected 20 slides in HTML deck, found {html_slide_count}")

    # Render all 20 slides from PPTX XML & audit text overflow
    PREVIEW_DIR.mkdir(parents=True, exist_ok=True)
    prs_w_in = prs.slide_width / 914400.0
    prs_h_in = prs.slide_height / 914400.0
    rendered_imgs: list[Image.Image] = []
    for idx, slide in enumerate(prs.slides, start=1):
        img, s_warn = render_and_audit_slide(slide, idx, prs_w_in, prs_h_in)
        img.save(PREVIEW_DIR / f"slide_{idx:02d}.png", "PNG", optimize=True)
        rendered_imgs.append(img)
        warnings.extend(s_warn)

    make_contact_sheet(rendered_imgs[:9], PREVIEW_DIR / "sheet_01_09.png")
    make_contact_sheet(rendered_imgs[9:18], PREVIEW_DIR / "sheet_10_18.png")
    make_contact_sheet(rendered_imgs[18:], PREVIEW_DIR / "sheet_19_20.png")
    print(f"[CHECK 5] Rendered 20 PPTX slide previews + 3 contact sheets in {PREVIEW_DIR}")
    print(f"[CHECK 6] Layout/Overflow Warnings: {len(warnings)}")
    for w in warnings:
        print("   WARN:", w)

    if errors:
        print("\nAUDIT FAILED:")
        for e in errors:
            print("   ERROR:", e)
        return 1

    print("\nALL HARD AUDITS PASSED (20/20 slides, 20/20 notes, 0 forbidden hardware terms).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
