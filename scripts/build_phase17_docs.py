"""Build publication-ready PDF and DOCX versions of paper/PHYTOQ_MANUSCRIPT.md
with full tables, embedded PNG figures, page numbering, and structural validation.
"""

from __future__ import annotations

import re
import struct
import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import (
    Image,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

ROOT = Path(__file__).resolve().parents[1]
PAPER_DIR = ROOT / "paper"
MD_PATH = PAPER_DIR / "PHYTOQ_MANUSCRIPT.md"
PDF_PATH = PAPER_DIR / "PHYTOQ_MANUSCRIPT.pdf"
DOCX_PATH = PAPER_DIR / "PHYTOQ_MANUSCRIPT.docx"


def _strip_md_inline(text: str) -> str:
    text = re.sub(r"`([^`]+)`", r"\1", text)
    text = re.sub(r"\*\*([^*]+)\*\*", r"\1", text)
    text = re.sub(r"\*([^*]+)\*", r"\1", text)
    text = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", text)
    return text.strip()


def _md_inline_to_rl(text: str) -> str:
    out = escape(text)
    out = re.sub(r"`([^`]+)`", r"<font face='Courier'>\1</font>", out)
    out = re.sub(r"\*\*([^*]+)\*\*", r"<b>\1</b>", out)
    out = re.sub(r"\*([^*]+)\*", r"<i>\1</i>", out)
    out = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", out)
    return out


def _png_dimensions_emu(png_bytes: bytes, max_width_in: float = 6.2) -> tuple[int, int]:
    w_px, h_px = struct.unpack(">II", png_bytes[16:24])
    aspect = h_px / max(1, w_px)
    w_emu = int(max_width_in * 914400)
    h_emu = int(w_emu * aspect)
    return w_emu, h_emu


def _draw_page_number(canvas, doc) -> None:
    canvas.saveState()
    canvas.setFont("Helvetica", 8)
    canvas.setFillColor(colors.HexColor("#555555"))
    canvas.drawRightString(doc.pagesize[0] - 0.9 * inch, 0.5 * inch, f"PhytoQ Manuscript | Page {doc.page}")
    canvas.restoreState()


def build_pdf(md_text: str) -> None:
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle("PhytoQTitle", parent=styles["Title"], fontSize=14.5, leading=18.5, spaceAfter=10)
    h1_style = ParagraphStyle("PhytoQH1", parent=styles["Heading1"], fontSize=12, leading=15.5, spaceBefore=12, spaceAfter=5)
    h2_style = ParagraphStyle("PhytoQH2", parent=styles["Heading2"], fontSize=10.5, leading=13.5, spaceBefore=8, spaceAfter=4)
    body_style = ParagraphStyle("PhytoQBody", parent=styles["BodyText"], fontSize=9.5, leading=13.5, spaceAfter=5)
    bullet_style = ParagraphStyle("PhytoQBullet", parent=body_style, leftIndent=14, firstLineIndent=-8, spaceAfter=3)
    caption_style = ParagraphStyle("PhytoQCaption", parent=styles["BodyText"], fontSize=8.5, leading=11.5, textColor=colors.HexColor("#333333"), spaceAfter=8)

    story = []
    lines = md_text.splitlines()
    i = 0
    while i < len(lines):
        stripped = lines[i].strip()
        if not stripped or stripped == "---" or stripped.startswith("```"):
            i += 1
            continue

        img_match = re.match(r"^!\[([^\]]*)\]\(([^)]+)\)", stripped)
        if img_match:
            alt_text, rel_path = img_match.groups()
            img_path = (PAPER_DIR / rel_path).resolve()
            if img_path.exists():
                story.append(Spacer(1, 4))
                img = Image(str(img_path))
                max_w = 6.3 * inch
                scale = min(1.0, max_w / float(img.drawWidth))
                img.drawWidth *= scale
                img.drawHeight *= scale
                story.append(img)
                if alt_text:
                    story.append(Paragraph(escape(alt_text), caption_style))
            i += 1
            continue

        if stripped.startswith("|") and i + 1 < len(lines) and lines[i + 1].strip().startswith("|"):
            table_rows: list[list[str]] = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                cells = [c.strip() for c in lines[i].strip().strip("|").split("|")]
                if not all(re.fullmatch(r":?-+:?", c) for c in cells):
                    table_rows.append([_strip_md_inline(c) for c in cells])
                i += 1
            if table_rows:
                col_count = max(len(r) for r in table_rows)
                norm_rows = [r + [""] * (col_count - len(r)) for r in table_rows]
                cell_style = ParagraphStyle("TblCell", parent=styles["BodyText"], fontSize=7.5, leading=9.5)
                rl_rows = [[Paragraph(escape(c), cell_style) for c in row] for row in norm_rows]
                col_w = (6.4 * inch) / col_count
                tbl = Table(rl_rows, colWidths=[col_w] * col_count, repeatRows=1)
                tbl.setStyle(
                    TableStyle([
                        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#EAECEF")),
                        ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#CCCCCC")),
                        ("VALIGN", (0, 0), (-1, -1), "TOP"),
                        ("TOPPADDING", (0, 0), (-1, -1), 3),
                        ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
                    ])
                )
                story.append(Spacer(1, 4))
                story.append(tbl)
                story.append(Spacer(1, 6))
            continue

        if stripped.startswith("# "):
            story.append(Paragraph(_md_inline_to_rl(stripped[2:]), title_style))
        elif stripped.startswith("## "):
            story.append(Paragraph(_md_inline_to_rl(stripped[3:]), h1_style))
        elif stripped.startswith("### "):
            story.append(Paragraph(_md_inline_to_rl(stripped[4:]), h2_style))
        elif stripped.startswith("- "):
            story.append(Paragraph("• " + _md_inline_to_rl(stripped[2:]), bullet_style))
        else:
            story.append(Paragraph(_md_inline_to_rl(stripped), body_style))
        i += 1

    doc = SimpleDocTemplate(
        str(PDF_PATH),
        pagesize=letter,
        leftMargin=0.9 * inch,
        rightMargin=0.9 * inch,
        topMargin=0.8 * inch,
        bottomMargin=0.8 * inch,
        title="PhytoQ Manuscript",
    )
    doc.build(story, onFirstPage=_draw_page_number, onLaterPages=_draw_page_number)


def _docx_paragraph(text: str, style_id: str | None = None) -> str:
    ppr = f'<w:pPr><w:pStyle w:val="{style_id}"/></w:pPr>' if style_id else ""
    return f'<w:p>{ppr}<w:r><w:t xml:space="preserve">{escape(text)}</w:t></w:r></w:p>'


def _docx_table(rows: list[list[str]]) -> str:
    tbl_pr = (
        '<w:tblPr><w:tblBorders>'
        '<w:top w:val="single" w:sz="4" w:space="0" w:color="CCCCCC"/>'
        '<w:left w:val="single" w:sz="4" w:space="0" w:color="CCCCCC"/>'
        '<w:bottom w:val="single" w:sz="4" w:space="0" w:color="CCCCCC"/>'
        '<w:right w:val="single" w:sz="4" w:space="0" w:color="CCCCCC"/>'
        '<w:insideH w:val="single" w:sz="4" w:space="0" w:color="CCCCCC"/>'
        '<w:insideV w:val="single" w:sz="4" w:space="0" w:color="CCCCCC"/>'
        '</w:tblBorders></w:tblPr>'
    )
    tr_xml = []
    for r_idx, row in enumerate(rows):
        tc_xml = []
        for cell in row:
            shd = '<w:shd w:val="clear" w:color="auto" w:fill="EAECEF"/>' if r_idx == 0 else ""
            b_tag = "<w:b/>" if r_idx == 0 else ""
            tc_xml.append(
                f'<w:tc><w:tcPr>{shd}</w:tcPr>'
                f'<w:p><w:r><w:rPr>{b_tag}<w:sz w:val="18"/></w:rPr>'
                f'<w:t xml:space="preserve">{escape(cell)}</w:t></w:r></w:p></w:tc>'
            )
        tr_xml.append(f"<w:tr>{''.join(tc_xml)}</w:tr>")
    return f"<w:tbl>{tbl_pr}{''.join(tr_xml)}</w:tbl>"


def _docx_image_paragraph(r_id: str, doc_pr_id: int, name: str, cx: int, cy: int) -> str:
    return (
        "<w:p><w:r><w:drawing>"
        '<wp:inline distT="0" distB="0" distL="0" distR="0" '
        'xmlns:wp="http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing">'
        f'<wp:extent cx="{cx}" cy="{cy}"/>'
        f'<wp:docPr id="{doc_pr_id}" name="{escape(name)}"/>'
        '<a:graphic xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main">'
        '<a:graphicData uri="http://schemas.openxmlformats.org/drawingml/2006/picture">'
        '<pic:pic xmlns:pic="http://schemas.openxmlformats.org/drawingml/2006/picture">'
        f'<pic:nvPicPr><pic:cNvPr id="{doc_pr_id}" name="{escape(name)}"/><pic:cNvPicPr/></pic:nvPicPr>'
        '<pic:blipFill>'
        f'<a:blip r:embed="{r_id}" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"/>'
        '<a:stretch><a:fillRect/></a:stretch></pic:blipFill>'
        '<pic:spPr><a:xfrm><a:off x="0" y="0"/>'
        f'<a:ext cx="{cx}" cy="{cy}"/></a:xfrm>'
        '<a:prstGeom prst="rect"><a:avLst/></a:prstGeom></pic:spPr>'
        "</pic:pic></a:graphicData></a:graphic>"
        "</wp:inline></w:drawing></w:r></w:p>"
    )


def build_docx(md_text: str) -> None:
    body_blocks: list[str] = []
    media_files: list[tuple[str, str, bytes]] = []  # (rId, media/filename, bytes)
    img_counter = 0

    lines = md_text.splitlines()
    i = 0
    while i < len(lines):
        line = lines[i].strip()
        if not line or line == "---" or line.startswith("```"):
            i += 1
            continue

        img_match = re.match(r"^!\[([^\]]*)\]\(([^)]+)\)", line)
        if img_match:
            alt_text, rel_path = img_match.groups()
            img_path = (PAPER_DIR / rel_path).resolve()
            if img_path.exists():
                img_counter += 1
                r_id = f"rIdImg{img_counter}"
                media_name = f"media/image{img_counter}.png"
                png_bytes = img_path.read_bytes()
                cx, cy = _png_dimensions_emu(png_bytes)
                media_files.append((r_id, media_name, png_bytes))
                body_blocks.append(_docx_image_paragraph(r_id, img_counter, img_path.name, cx, cy))
                if alt_text:
                    body_blocks.append(_docx_paragraph(alt_text))
            i += 1
            continue

        if line.startswith("|") and i + 1 < len(lines) and lines[i + 1].strip().startswith("|"):
            table_rows: list[list[str]] = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                cells = [c.strip() for c in lines[i].strip().strip("|").split("|")]
                if not all(re.fullmatch(r":?-+:?", c) for c in cells):
                    table_rows.append([_strip_md_inline(c) for c in cells])
                i += 1
            if table_rows:
                col_count = max(len(r) for r in table_rows)
                norm_rows = [r + [""] * (col_count - len(r)) for r in table_rows]
                body_blocks.append(_docx_table(norm_rows))
            continue

        if line.startswith("# "):
            body_blocks.append(_docx_paragraph(_strip_md_inline(line[2:]), "Title"))
        elif line.startswith("## "):
            body_blocks.append(_docx_paragraph(_strip_md_inline(line[3:]), "Heading1"))
        elif line.startswith("### "):
            body_blocks.append(_docx_paragraph(_strip_md_inline(line[4:]), "Heading2"))
        elif line.startswith("- "):
            body_blocks.append(_docx_paragraph("• " + _strip_md_inline(line[2:])))
        else:
            body_blocks.append(_docx_paragraph(_strip_md_inline(line)))
        i += 1

    document_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
        f"<w:body>{''.join(body_blocks)}<w:sectPr/></w:body>"
        "</w:document>"
    )

    content_types_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
        '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
        '<Default Extension="xml" ContentType="application/xml"/>'
        '<Default Extension="png" ContentType="image/png"/>'
        '<Override PartName="/word/document.xml" '
        'ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>'
        '<Override PartName="/word/styles.xml" '
        'ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.styles+xml"/>'
        "</Types>"
    )

    rels_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="rId1" '
        'Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" '
        'Target="word/document.xml"/>'
        "</Relationships>"
    )

    img_rels = "".join(
        f'<Relationship Id="{r_id}" '
        'Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/image" '
        f'Target="{media_name}"/>'
        for r_id, media_name, _ in media_files
    )
    word_rels_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="rId1" '
        'Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" '
        'Target="styles.xml"/>'
        f"{img_rels}"
        "</Relationships>"
    )

    styles_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<w:styles xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
        '<w:style w:type="paragraph" w:default="1" w:styleId="Normal"><w:name w:val="Normal"/></w:style>'
        '<w:style w:type="paragraph" w:styleId="Title"><w:name w:val="Title"/><w:rPr><w:b/><w:sz w:val="30"/></w:rPr></w:style>'
        '<w:style w:type="paragraph" w:styleId="Heading1"><w:name w:val="heading 1"/><w:rPr><w:b/><w:sz w:val="26"/></w:rPr></w:style>'
        '<w:style w:type="paragraph" w:styleId="Heading2"><w:name w:val="heading 2"/><w:rPr><w:b/><w:sz w:val="22"/></w:rPr></w:style>'
        "</w:styles>"
    )

    with zipfile.ZipFile(DOCX_PATH, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("[Content_Types].xml", content_types_xml)
        zf.writestr("_rels/.rels", rels_xml)
        zf.writestr("word/document.xml", document_xml)
        zf.writestr("word/styles.xml", styles_xml)
        zf.writestr("word/_rels/document.xml.rels", word_rels_xml)
        for _, media_name, png_bytes in media_files:
            zf.writestr(f"word/{media_name}", png_bytes)


def main() -> None:
    md_text = MD_PATH.read_text(encoding="utf-8")
    build_pdf(md_text)
    build_docx(md_text)

    pdf_raw = PDF_PATH.read_bytes()
    pdf_pages = len(re.findall(rb"/Type\s*/Page\b", pdf_raw))
    pdf_imgs = len(re.findall(rb"/Subtype\s*/Image\b", pdf_raw))
    print(f"PDF: {PDF_PATH} ({PDF_PATH.stat().st_size} bytes, pages={pdf_pages}, img_xobjects={pdf_imgs})")

    with zipfile.ZipFile(DOCX_PATH, "r") as zf:
        bad = zf.testzip()
        root = ET.fromstring(zf.read("word/document.xml"))
        ns = {"w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main"}
        paras = root.findall(".//w:p", ns)
        tbls = root.findall(".//w:tbl", ns)
        words = sum(len("".join(t.text or "" for t in p.findall(".//w:t", ns)).split()) for p in paras)
        media = [n for n in zf.namelist() if n.startswith("word/media/")]
        print(
            f"DOCX: {DOCX_PATH} ({DOCX_PATH.stat().st_size} bytes, bad={bad}, "
            f"paras={len(paras)}, tables={len(tbls)}, words={words}, media={len(media)})"
        )


if __name__ == "__main__":
    main()
