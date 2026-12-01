# PDF and DOCX Validation Report (`docs/final_audit/PDF_DOCX_VALIDATION_REPORT.md`)

- **Build Script:** `scripts/build_phase17_docs.py`
- **PDF (`paper/PHYTOQ_MANUSCRIPT.pdf`):**
  - Size: `756,858` bytes
  - Page Count: `8` pages (with `PhytoQ Manuscript | Page X` footers)
  - Embedded Image XObjects: `9` (all `5` PNG figures + alpha SMasks)
  - Tables: Rendered via ReportLab `Table` with repeat header rows
- **DOCX (`paper/PHYTOQ_MANUSCRIPT.docx`):**
  - Size: `475,673` bytes
  - ZIP Integrity (`zipfile.testzip()`): `None` (clean)
  - Paragraphs (`w:p`): `174`
  - Words: `2,612`
  - OOXML Tables (`w:tbl`): `2`
  - Embedded Media (`word/media/`): `5` PNG figures (`image1.png`–`image5.png`)
