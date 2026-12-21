"""Builds report.docx from the project files, real results and screenshots.

Run:  python report/build_report.py   (then report/export_pdf.ps1 makes report.pdf)
Figures are inserted only if the screenshot file exists; missing ones are listed as
"pending" so the document is always submittable and honest.
"""
import json
import os
import re

from docx import Document
from docx.enum.section import WD_ORIENT  # noqa: F401
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SHOTS = os.path.join(ROOT, "screenshots")
import sys  # noqa: E402
sys.path.insert(0, os.path.join(ROOT, "report"))
from content import CONTENT  # noqa: E402

doc = Document()
fig_no = [0]
pending = []

# ---------- styles ----------
st = doc.styles["Normal"]
st.font.name = "Calibri"
st.font.size = Pt(11)
st.element.rPr.rFonts.set(qn("w:eastAsia"), "Calibri")
for name, size in (("Heading 1", 16), ("Heading 2", 13), ("Heading 3", 11.5)):
    doc.styles[name].font.size = Pt(size)
    doc.styles[name].font.color.rgb = RGBColor(0x1F, 0x3A, 0x5F)
sec = doc.sections[0]
sec.left_margin = sec.right_margin = Cm(2.2)
sec.top_margin = sec.bottom_margin = Cm(2.0)
TEXT_WIDTH = sec.page_width - sec.left_margin - sec.right_margin


def field(paragraph, instr):
    """Insert a Word field (PAGE, TOC ...)."""
    run = paragraph.add_run()
    for tag, text in (("begin", None), (None, instr), ("separate", None), (None, ""), ("end", None)):
        if tag:
            el = OxmlElement("w:fldChar")
            el.set(qn("w:fldCharType"), tag)
        elif text is not None and text == instr:
            el = OxmlElement("w:instrText")
            el.set(qn("xml:space"), "preserve")
            el.text = instr
        else:
            el = OxmlElement("w:t")
            el.text = "Right-click and choose Update Field" if "TOC" in instr else ""
        run._r.append(el)


def shade(cell, color="F2F4F7"):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), color)
    tcPr.append(shd)


def para(text, bold=False, italic=False, size=None, align=None, space_after=6):
    p = doc.add_paragraph()
    add_inline(p, text, bold, italic, size)
    p.paragraph_format.space_after = Pt(space_after)
    if align:
        p.alignment = align
    return p


def add_inline(p, text, bold=False, italic=False, size=None):
    """Supports **bold** and `code` inline markup."""
    for part in re.split(r"(\*\*[^*]+\*\*|`[^`]+`)", text):
        if not part:
            continue
        if part.startswith("**"):
            r = p.add_run(part[2:-2])
            r.bold = True
        elif part.startswith("`"):
            r = p.add_run(part[1:-1])
            r.font.name = "Consolas"
            r.font.size = Pt(9.5)
        else:
            r = p.add_run(part)
            r.bold = bold
        r.italic = italic
        if size:
            r.font.size = Pt(size)


def bullets(items):
    for it in items:
        p = doc.add_paragraph(style="List Bullet")
        add_inline(p, it)
        p.paragraph_format.space_after = Pt(2)


def numbered(items):
    for it in items:
        p = doc.add_paragraph(style="List Number")
        add_inline(p, it)
        p.paragraph_format.space_after = Pt(2)


def table(rows, header=True, widths=None, size=9.5):
    t = doc.add_table(rows=len(rows), cols=len(rows[0]))
    t.style = "Table Grid"
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    for i, row in enumerate(rows):
        for j, val in enumerate(row):
            c = t.cell(i, j)
            c.text = ""
            add_inline(c.paragraphs[0], str(val), bold=(header and i == 0), size=size)
            if header and i == 0:
                shade(c, "DCE6F2")
            if widths:
                c.width = Cm(widths[j])
    doc.add_paragraph().paragraph_format.space_after = Pt(2)
    return t


def code(text, title=None, size=7.5):
    """Code as shaded paragraphs, one per line (fast for Word). Long lines wrap, so nothing is cut off."""
    if title:
        para(title, bold=True, size=9.5, space_after=2)
    for line in text.rstrip("\n").split("\n"):
        p = doc.add_paragraph()
        pf = p.paragraph_format
        pf.space_after = Pt(0)
        pf.space_before = Pt(0)
        pf.line_spacing = 1.0
        pf.left_indent = Cm(0.2)
        pPr = p._p.get_or_add_pPr()
        shd = OxmlElement("w:shd")
        shd.set(qn("w:val"), "clear")
        shd.set(qn("w:color"), "auto")
        shd.set(qn("w:fill"), "F2F4F7")
        pPr.append(shd)
        r = p.add_run(line.replace("\t", "    ") or " ")
        r.font.name = "Consolas"
        r._element.rPr.rFonts.set(qn("w:eastAsia"), "Consolas")
        r.font.size = Pt(size)
    doc.add_paragraph().paragraph_format.space_after = Pt(2)


def code_file(rel, title=None, size=7.5):
    path = os.path.join(ROOT, rel)
    code(open(path, encoding="utf-8").read(), title or f"File: {rel}", size)


def figure(name, caption, width_cm=16.0, max_h=None):
    path = os.path.join(SHOTS, name)
    if not os.path.exists(path):
        pending.append(name)
        p = para(f"[Screenshot pending: {name} — {caption}]", italic=True, size=9)
        p.runs[0].font.color.rgb = RGBColor(0xB0, 0x30, 0x30)
        return
    fig_no[0] += 1
    from PIL import Image
    w, h = Image.open(path).size
    ratio = h / w
    if ratio > 1.25:            # tall dashboards: up to 20 cm high
        width = Cm(min(width_cm, 20.0 / ratio))
    else:                       # normal screenshots: dark terminals max 9.8 cm high, light web pages 9 cm
        dark = sum(Image.open(path).convert("RGB").getpixel((w // 2, h // 2))) < 200
        width = Cm(min(width_cm, (max_h or (9.8 if dark else 9.0)) / ratio))
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.keep_with_next = True
    p.add_run().add_picture(path, width=min(width, TEXT_WIDTH))
    cp = doc.add_paragraph(style="Caption")
    cp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    cp.add_run(f"Figure {fig_no[0]}: ").bold = True
    cp.add_run(caption)


def figure_pair(a, cap_a, b, cap_b, width_cm=8.1):
    """Two tall screenshots side by side (used for the Grafana dashboards)."""
    tbl = doc.add_table(rows=1, cols=2)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    for cell, name, cap in ((tbl.cell(0, 0), a, cap_a), (tbl.cell(0, 1), b, cap_b)):
        path = os.path.join(SHOTS, name)
        if not os.path.exists(path):
            pending.append(name); cell.text = f"[missing {name}]"; continue
        fig_no[0] += 1
        p1 = cell.paragraphs[0]; p1.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p1.add_run().add_picture(path, width=Cm(width_cm))
        cp = cell.add_paragraph(style="Caption"); cp.alignment = WD_ALIGN_PARAGRAPH.CENTER
        cp.add_run(f"Figure {fig_no[0]}: ").bold = True
        cp.add_run(cap)
    doc.add_paragraph().paragraph_format.space_after = Pt(2)


def render(blocks):
    """Content blocks from content.json."""
    for b in blocks:
        kind = b[0]
        if kind == "h2":
            doc.add_heading(b[1], level=2)
        elif kind == "h3":
            doc.add_heading(b[1], level=3)
        elif kind == "p":
            para(b[1])
        elif kind == "ul":
            bullets(b[1])
        elif kind == "ol":
            numbered(b[1])
        elif kind == "table":
            table(b[1], widths=b[2] if len(b) > 2 else None)
        elif kind == "fig":
            figure(b[1], b[2], max_h=b[3] if len(b) > 3 else None)
        elif kind == "fig2":
            figure_pair(b[1], b[2], b[3], b[4])
        elif kind == "file":
            code_file(b[1], b[2] if len(b) > 2 else None)
        elif kind == "code":
            code(b[1], b[2] if len(b) > 2 else None)
        elif kind == "note":
            p = para(b[1], italic=True, size=10)
            p.runs[0].font.color.rgb = RGBColor(0x55, 0x55, 0x55)


# ---------- title page ----------
for _ in range(5):
    doc.add_paragraph()
para("COMSATS University Islamabad", bold=True, size=16, align=WD_ALIGN_PARAGRAPH.CENTER)
para("CSC418 — DevOps for Cloud Computing", size=13, align=WD_ALIGN_PARAGRAPH.CENTER, space_after=30)
para("Design and Implementation of an Automated, Scalable and Resilient "
     "Microservices-Based Application Deployment and Monitoring System",
     bold=True, size=20, align=WD_ALIGN_PARAGRAPH.CENTER, space_after=10)
para("Technical Report — Lab Final Project", italic=True, size=13, align=WD_ALIGN_PARAGRAPH.CENTER, space_after=60)
for line in ("Submitted by: Muhammad Talal Nasir", "Registration No: FA23-BSE-079",
             "Instructor: Dr. Muhammad Imran", "Date: " + CONTENT["date"]):
    para(line, size=13, align=WD_ALIGN_PARAGRAPH.CENTER, space_after=4)
doc.add_page_break()

# ---------- table of contents ----------
para("Table of Contents", bold=True, size=16)
field(doc.add_paragraph(), 'TOC \\o "1-2" \\h \\z \\u')
doc.add_page_break()

# ---------- footer page numbers ----------
fp = sec.footer.paragraphs[0]
fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
fp.add_run("Page ")
field(fp, "PAGE")
fp.add_run(" — FA23-BSE-079 · CSC418 Lab Final")
sec.different_first_page_header_footer = True

# ---------- body ----------
ONLY = os.getenv("ONLY_SECTIONS")
for i, section in enumerate(CONTENT["sections"], 1):
    if ONLY and str(i) not in ONLY.split(","):
        continue
    doc.add_heading(f"{i}. {section['title']}", level=1)
    render(section["blocks"])

out = os.getenv("OUT_DOCX") or os.path.join(ROOT, "report.docx")
doc.save(out)
print(f"saved {out}: {fig_no[0]} figures, {len(pending)} pending")
for n in pending:
    print("  pending:", n)
