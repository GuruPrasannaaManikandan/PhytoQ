"""Publication-quality ReportLab PDF generator from PhytoQ Phase 4 Markdown reports."""

from __future__ import annotations

import html
import re
from pathlib import Path
from typing import List

from PIL import Image as PILImage
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import (
    HRFlowable,
    Image,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)


def _inline_markup(text: str) -> str:
    s = html.escape(text, quote=False)
    code_spans: List[str] = []

    def _hold_code(m: re.Match) -> str:
        idx = len(code_spans)
        code_spans.append(f'<font face="Courier" size="8.2">{m.group(1)}</font>')
        return f"\x00CODE{idx}\x00"

    s = re.sub(r"`([^`]+)`", _hold_code, s)
    s = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", r"<u>\1</u>", s)
    s = re.sub(r"\*\*([^*]+)\*\*", r"<b>\1</b>", s)
    s = re.sub(r"(?<!\*)\*([^*]+)\*(?!\*)", r"<i>\1</i>", s)
    for idx, tag in enumerate(code_spans):
        s = s.replace(f"\x00CODE{idx}\x00", tag)
    return s


def _add_page_chrome(canvas, doc) -> None:
    canvas.saveState()
    canvas.setFont("Helvetica", 8)
    canvas.setFillColor(colors.HexColor("#64748b"))
    canvas.drawString(16 * mm, 10 * mm, "PhytoQ Phase 4 Technical & Experimental Report | ETH Zurich SympAtique + Isolated Track B IoT")
    canvas.drawRightString(A4[0] - 16 * mm, 10 * mm, f"Page {doc.page}")
    canvas.restoreState()


def render_markdown_to_pdf(md_path: Path, pdf_path: Path, title: str, subtitle: str) -> Path:
    pdf_path.parent.mkdir(parents=True, exist_ok=True)
    doc = SimpleDocTemplate(
        str(pdf_path),
        pagesize=A4,
        leftMargin=16 * mm,
        rightMargin=16 * mm,
        topMargin=16 * mm,
        bottomMargin=16 * mm,
        title=title,
    )
    avail_w = A4[0] - 32 * mm

    base = getSampleStyleSheet()
    s_cover_t = ParagraphStyle("CoverTitle", parent=base["Heading1"], fontSize=16.5, leading=20, textColor=colors.HexColor("#0f172a"), spaceAfter=4)
    s_cover_s = ParagraphStyle("CoverSub", parent=base["Normal"], fontSize=9.8, leading=13, textColor=colors.HexColor("#0f766e"))
    s_h2 = ParagraphStyle("H2", parent=base["Heading2"], fontSize=12.5, leading=15, textColor=colors.HexColor("#0f172a"), spaceBefore=12, spaceAfter=5, keepWithNext=True)
    s_h3 = ParagraphStyle("H3", parent=base["Heading3"], fontSize=10.5, leading=13.5, textColor=colors.HexColor("#0f766e"), spaceBefore=8, spaceAfter=4, keepWithNext=True)
    s_body = ParagraphStyle("Body", parent=base["Normal"], fontSize=9.2, leading=13.2, textColor=colors.HexColor("#1e293b"), spaceAfter=5)
    s_bullet = ParagraphStyle("Bullet", parent=s_body, leftIndent=12, bulletIndent=4, spaceAfter=3)
    s_th = ParagraphStyle("TH", parent=base["Normal"], fontSize=7.4, leading=9.2, textColor=colors.HexColor("#0f172a"), fontName="Helvetica-Bold")
    s_td = ParagraphStyle("TD", parent=base["Normal"], fontSize=7.2, leading=9.0, textColor=colors.HexColor("#1e293b"))
    s_cap = ParagraphStyle("Cap", parent=base["Normal"], fontSize=8.0, leading=10.5, textColor=colors.HexColor("#475569"), alignment=1, spaceAfter=8)

    story: List[object] = []

    # Cover panel
    cover_tbl = Table(
        [[Paragraph(html.escape(title), s_cover_t)], [Paragraph(html.escape(subtitle), s_cover_s)]],
        colWidths=[avail_w],
    )
    cover_tbl.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#f0fdfa")),
        ("LINEBEFORE", (0, 0), (0, -1), 4, colors.HexColor("#0f766e")),
        ("LEFTPADDING", (0, 0), (-1, -1), 12),
        ("RIGHTPADDING", (0, 0), (-1, -1), 10),
        ("TOPPADDING", (0, 0), (-1, -1), 10),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 10),
    ]))
    story.append(cover_tbl)
    story.append(Spacer(1, 8))

    lines = md_path.read_text(encoding="utf-8").splitlines()
    table_buf: List[str] = []
    first_h1_skipped = False

    def flush_table() -> None:
        nonlocal table_buf
        if not table_buf:
            return
        raw_rows = [[c.strip() for c in r.strip().strip("|").split("|")] for r in table_buf]
        header = raw_rows[0]
        body = raw_rows[2:] if len(raw_rows) > 1 and all("-" in c for c in raw_rows[1]) else raw_rows[1:]
        ncols = len(header)
        col_w = [avail_w / ncols] * ncols
        data = [[Paragraph(_inline_markup(c), s_th) for c in header]]
        for r in body:
            padded = (r + [""] * ncols)[:ncols]
            data.append([Paragraph(_inline_markup(c), s_td) for c in padded])
        tbl = Table(data, colWidths=col_w, repeatRows=1)
        tbl.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#e2e8f0")),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f8fafc")]),
            ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#cbd5e1")),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("LEFTPADDING", (0, 0), (-1, -1), 4),
            ("RIGHTPADDING", (0, 0), (-1, -1), 4),
            ("TOPPADDING", (0, 0), (-1, -1), 3),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
        ]))
        story.append(tbl)
        story.append(Spacer(1, 6))
        table_buf = []

    for raw in lines:
        s = raw.rstrip()
        if s.startswith("|") and "|" in s[1:]:
            table_buf.append(s)
            continue
        flush_table()

        if not s.strip():
            continue
        if s.startswith("# ") and not first_h1_skipped:
            first_h1_skipped = True
            continue

        img_m = re.match(r"^!\[([^\]]*)\]\(([^)]+)\)", s.strip())
        if img_m:
            alt, rel = img_m.group(1), img_m.group(2)
            p = (md_path.parent / rel).resolve()
            if p.exists():
                with PILImage.open(p) as im:
                    iw, ih = im.size
                draw_w = min(avail_w, 174 * mm)
                draw_h = draw_w * (ih / max(iw, 1))
                max_h = 125 * mm
                if draw_h > max_h:
                    draw_h = max_h
                    draw_w = draw_h * (iw / max(ih, 1))
                story.append(Spacer(1, 4))
                story.append(Image(str(p), width=draw_w, height=draw_h))
                story.append(Paragraph(html.escape(alt), s_cap))
            continue

        if s.startswith("---"):
            story.append(HRFlowable(width="100%", thickness=0.6, color=colors.HexColor("#cbd5e1"), spaceBefore=4, spaceAfter=6))
        elif s.startswith("### "):
            story.append(Paragraph(_inline_markup(s[4:]), s_h3))
        elif s.startswith("## "):
            story.append(Paragraph(_inline_markup(s[3:]), s_h2))
        elif re.match(r"^\s*(?:[-*]|\d+\.)\s+", s):
            cleaned = re.sub(r"^\s*(?:[-*]|\d+\.)\s+", "", s)
            story.append(Paragraph(f"&bull; {_inline_markup(cleaned)}", s_bullet))
        else:
            story.append(Paragraph(_inline_markup(s), s_body))

    flush_table()
    doc.build(story, onFirstPage=_add_page_chrome, onLaterPages=_add_page_chrome)
    return pdf_path
