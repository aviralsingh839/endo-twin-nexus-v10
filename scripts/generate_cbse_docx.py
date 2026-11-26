"""Converts CBSE Exhibition Markdown documents into publication-ready .docx files.

Generates native Word (.docx) documents compatible with ONLYOFFICE, LibreOffice,
and Microsoft Word, styled with textbook-quality typography, formatted tables,
and clean framed equation callout boxes.
"""
from pathlib import Path
import re
import docx
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import qn, nsdecls

ROOT = Path(__file__).resolve().parent.parent
CBSE_DIR = ROOT / "docs" / "cbse_exhibition_2026_2027"

def set_cell_background(cell, color_hex: str):
    """Set background color of a table cell."""
    tcPr = cell._tc.get_or_add_tcPr()
    shd = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{color_hex}"/>')
    tcPr.append(shd)

def set_cell_margins(cell, top=100, bottom=100, left=150, right=150):
    """Set inner cell padding in dxa (1 pt = 20 dxa)."""
    tcPr = cell._tc.get_or_add_tcPr()
    tcMar = parse_xml(
        f'<w:tcMar {nsdecls("w")}>'
        f'<w:top w:w="{top}" w:type="dxa"/>'
        f'<w:bottom w:w="{bottom}" w:type="dxa"/>'
        f'<w:left w:w="{left}" w:type="dxa"/>'
        f'<w:right w:w="{right}" w:type="dxa"/>'
        f'</w:tcMar>'
    )
    tcPr.append(tcMar)

def markdown_to_docx(md_path: Path, docx_path: Path):
    doc = docx.Document()

    # Set page margins (0.8 inch)
    for section in doc.sections:
        section.top_margin = Inches(0.8)
        section.bottom_margin = Inches(0.8)
        section.left_margin = Inches(0.8)
        section.right_margin = Inches(0.8)

    # Set normal style font
    normal_style = doc.styles['Normal']
    normal_font = normal_style.font
    normal_font.name = 'Calibri'
    normal_font.size = Pt(11)
    normal_font.color.rgb = RGBColor(30, 41, 59)  # Slate-800

    lines = md_path.read_text(encoding="utf-8").splitlines()
    in_code_block = False
    code_lines = []
    in_table = False
    table_lines = []

    def flush_code_block():
        nonlocal code_lines
        if not code_lines:
            return
        code_text = "\n".join(code_lines)
        # Check if it's an equation box
        is_equation = "EQUATION" in code_text or "┌──" in code_text or "μ" in code_text or "σ" in code_text

        # Create a 1x1 table for styled callout box
        tbl = doc.add_table(rows=1, cols=1)
        tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
        cell = tbl.cell(0, 0)
        cell.width = Inches(6.8)

        if is_equation:
            set_cell_background(cell, "F0F9FF")  # Light cyan/blue
            border_color = "0284C7"
        else:
            set_cell_background(cell, "F8FAFC")  # Light slate
            border_color = "CBD5E1"

        # Set borders for cell
        tcPr = cell._tc.get_or_add_tcPr()
        borders = parse_xml(
            f'<w:tcBorders {nsdecls("w")}>'
            f'<w:top w:val="single" w:sz="6" w:space="0" w:color="{border_color}"/>'
            f'<w:left w:val="single" w:sz="18" w:space="0" w:color="{border_color}"/>'
            f'<w:bottom w:val="single" w:sz="6" w:space="0" w:color="{border_color}"/>'
            f'<w:right w:val="single" w:sz="6" w:space="0" w:color="{border_color}"/>'
            f'</w:tcBorders>'
        )
        tcPr.append(borders)
        set_cell_margins(cell, top=140, bottom=140, left=200, right=200)

        p = cell.paragraphs[0]
        p.paragraph_format.space_before = Pt(2)
        p.paragraph_format.space_after = Pt(2)
        p.paragraph_format.line_spacing = 1.15
        run = p.add_run(code_text)
        run.font.name = 'Consolas'
        run.font.size = Pt(9.5)
        if is_equation:
            run.font.color.rgb = RGBColor(12, 74, 110)  # Deep cyan
            run.bold = True
        else:
            run.font.color.rgb = RGBColor(51, 65, 85)

        # Add empty spacer
        sp = doc.add_paragraph()
        sp.paragraph_format.space_before = Pt(0)
        sp.paragraph_format.space_after = Pt(4)
        code_lines = []

    def flush_table():
        nonlocal table_lines
        if not table_lines:
            return
        # Parse table rows
        rows_data = []
        for tl in table_lines:
            if tl.strip().startswith("|-") or tl.strip().startswith("| :"):
                continue
            cols = [c.strip() for c in tl.strip().strip("|").split("|")]
            if cols:
                rows_data.append(cols)

        if len(rows_data) >= 1:
            num_cols = max(len(r) for r in rows_data)
            tbl = doc.add_table(rows=len(rows_data), cols=num_cols)
            tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
            tbl.autofit = True

            for r_idx, row in enumerate(rows_data):
                is_header = (r_idx == 0)
                for c_idx, val in enumerate(row):
                    if c_idx < num_cols:
                        cell = tbl.cell(r_idx, c_idx)
                        set_cell_margins(cell, top=120, bottom=120, left=140, right=140)
                        p = cell.paragraphs[0]
                        p.paragraph_format.space_before = Pt(1)
                        p.paragraph_format.space_after = Pt(1)

                        clean_val = val.replace("**", "").replace("`", "")
                        run = p.add_run(clean_val)
                        if is_header:
                            set_cell_background(cell, "1E3A8A")  # Navy blue header
                            run.font.bold = True
                            run.font.color.rgb = RGBColor(255, 255, 255)
                            run.font.size = Pt(10)
                        else:
                            if r_idx % 2 == 1:
                                set_cell_background(cell, "FFFFFF")
                            else:
                                set_cell_background(cell, "F8FAFC")
                            run.font.size = Pt(9.5)

            # Table bottom space
            sp = doc.add_paragraph()
            sp.paragraph_format.space_before = Pt(2)
            sp.paragraph_format.space_after = Pt(6)

        table_lines = []

    def format_inline_runs(paragraph, text_content):
        """Format bold, italic, code spans in markdown text."""
        # Split by bold `**`
        parts = re.split(r'(\*\*[^*]+\*\*|`[^`]+`)', text_content)
        for part in parts:
            if part.startswith("**") and part.endswith("**"):
                r = paragraph.add_run(part[2:-2])
                r.bold = True
            elif part.startswith("`") and part.endswith("`"):
                r = paragraph.add_run(part[1:-1])
                r.font.name = "Consolas"
                r.font.size = Pt(10)
                r.font.color.rgb = RGBColor(15, 76, 129)
            else:
                paragraph.add_run(part)

    for line in lines:
        stripped = line.strip()

        # Handle code blocks
        if stripped.startswith("```"):
            if in_code_block:
                in_code_block = False
                flush_code_block()
            else:
                if in_table:
                    in_table = False
                    flush_table()
                in_code_block = True
            continue

        if in_code_block:
            code_lines.append(line)
            continue

        # Handle tables
        if stripped.startswith("|") and stripped.endswith("|"):
            in_table = True
            table_lines.append(line)
            continue
        elif in_table:
            in_table = False
            flush_table()

        # Skip horizontal dividers
        if stripped in ["---", "***", "___"]:
            p = doc.add_paragraph()
            p.paragraph_format.space_before = Pt(4)
            p.paragraph_format.space_after = Pt(4)
            p_border = parse_xml(
                f'<w:pBdr {nsdecls("w")}>'
                f'<w:bottom w:val="single" w:sz="6" w:space="1" w:color="CBD5E1"/>'
                f'</w:pBdr>'
            )
            p._p.get_or_add_pPr().append(p_border)
            continue

        # Headings
        if stripped.startswith("# "):
            p = doc.add_paragraph()
            p.paragraph_format.space_before = Pt(16)
            p.paragraph_format.space_after = Pt(6)
            r = p.add_run(stripped[2:])
            r.bold = True
            r.font.size = Pt(20)
            r.font.color.rgb = RGBColor(15, 23, 42)  # Navy
        elif stripped.startswith("## "):
            p = doc.add_paragraph()
            p.paragraph_format.space_before = Pt(14)
            p.paragraph_format.space_after = Pt(5)
            r = p.add_run(stripped[3:])
            r.bold = True
            r.font.size = Pt(15)
            r.font.color.rgb = RGBColor(30, 58, 138)  # Deep Blue
        elif stripped.startswith("### "):
            p = doc.add_paragraph()
            p.paragraph_format.space_before = Pt(11)
            p.paragraph_format.space_after = Pt(4)
            r = p.add_run(stripped[4:])
            r.bold = True
            r.font.size = Pt(13)
            r.font.color.rgb = RGBColor(15, 76, 129)  # Classic Blue
        elif stripped.startswith("#### "):
            p = doc.add_paragraph()
            p.paragraph_format.space_before = Pt(8)
            p.paragraph_format.space_after = Pt(3)
            r = p.add_run(stripped[5:])
            r.bold = True
            r.font.size = Pt(11.5)
            r.font.color.rgb = RGBColor(51, 65, 85)
        # Bullet list items
        elif stripped.startswith("* ") or stripped.startswith("- "):
            p = doc.add_paragraph(style='List Bullet')
            p.paragraph_format.space_before = Pt(1.5)
            p.paragraph_format.space_after = Pt(1.5)
            format_inline_runs(p, stripped[2:])
        # Numbered list items
        elif re.match(r'^\d+\.\s', stripped):
            match = re.match(r'^(\d+\.\s)(.*)', stripped)
            p = doc.add_paragraph()
            p.paragraph_format.left_indent = Inches(0.25)
            p.paragraph_format.space_before = Pt(2)
            p.paragraph_format.space_after = Pt(2)
            num_run = p.add_run(match.group(1))
            num_run.bold = True
            format_inline_runs(p, match.group(2))
        # Blockquote
        elif stripped.startswith("> "):
            p = doc.add_paragraph()
            p.paragraph_format.left_indent = Inches(0.4)
            p.paragraph_format.space_before = Pt(3)
            p.paragraph_format.space_after = Pt(3)
            p_border = parse_xml(
                f'<w:pBdr {nsdecls("w")}>'
                f'<w:left w:val="single" w:sz="18" w:space="8" w:color="0284C7"/>'
                f'</w:pBdr>'
            )
            p._p.get_or_add_pPr().append(p_border)
            r = p.add_run(stripped[2:])
            r.font.italic = True
            r.font.color.rgb = RGBColor(71, 85, 105)
        elif stripped:
            p = doc.add_paragraph()
            p.paragraph_format.space_before = Pt(2)
            p.paragraph_format.space_after = Pt(3)
            p.paragraph_format.line_spacing = 1.15
            format_inline_runs(p, stripped)

    if in_table:
        flush_table()
    if in_code_block:
        flush_code_block()

    doc.save(str(docx_path))
    print(f"✓ Generated {docx_path.name}")


def main():
    print("=== GENERATING PROFESSIONAL DOCX DOCUMENTS FOR ONLYOFFICE ===")
    for md_file in sorted(CBSE_DIR.glob("*.md")):
        docx_file = CBSE_DIR / (md_file.stem + ".docx")
        markdown_to_docx(md_file, docx_file)
    print("\nAll DOCX files generated successfully!")

if __name__ == "__main__":
    main()
