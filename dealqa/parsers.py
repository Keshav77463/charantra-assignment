"""Extract source-located blocks, including Word footers and local OCR."""
from __future__ import annotations

import contextlib
import csv
import io
import re
import sys
from pathlib import Path
from zipfile import ZipFile
import xml.etree.ElementTree as ET
from decimal import Decimal
from datetime import datetime, timedelta

from .types import Block

SUPPORTED = {".pdf", ".docx", ".xlsx", ".md", ".txt", ".csv"}
_ocr = None


def ocr_page(page) -> tuple[str, float]:
    global _ocr
    import numpy as np
    from rapidocr import RapidOCR
    with contextlib.redirect_stdout(sys.stderr):
        if _ocr is None:
            _ocr = RapidOCR(params={
                "Global.log_level": "critical",
                "EngineConfig.onnxruntime.intra_op_num_threads": 2,
                "EngineConfig.onnxruntime.inter_op_num_threads": 1,
            })
        pix = page.get_pixmap(matrix=__import__("fitz").Matrix(2, 2), alpha=False)
        image = np.frombuffer(pix.samples, dtype=np.uint8).reshape(pix.height, pix.width, pix.n)
        result = _ocr(image)
    texts = list(result.txts or [])
    scores = list(result.scores) if result.scores is not None else []
    if not texts or (scores and min(scores) < 0.25):
        raise ValueError("OCR could not reliably read the page")
    return "\n".join(texts), float(sum(scores) / len(scores)) if scores else 0.0


def parse_pdf(path: Path) -> tuple[list[Block], list[str]]:
    import fitz
    blocks, labels = [], []
    with fitz.open(path) as doc:
        if doc.is_encrypted:
            raise ValueError("Encrypted PDF cannot be inspected")
        for number, page in enumerate(doc, 1):
            text = page.get_text(sort=True).strip()
            method, confidence = "pdf", 1.0
            # Even text-bearing pages can have a restriction printed as an image.
            if len(text) < 40:
                text, confidence = ocr_page(page)
                method = "ocr"
                if confidence < 0.65:
                    raise ValueError("OCR confidence below review threshold")
            elif page.get_images():
                scanned, confidence = ocr_page(page)
                if confidence < 0.65:
                    raise ValueError("Image-bearing page needs OCR review")
                labels.append(scanned)
            labels.append(text)
            # Keep lines within a page and retain a verifiable page locator.
            for i, paragraph in enumerate(re.split(r"\n\s*\n", text), 1):
                if paragraph.strip():
                    blocks.append(Block(paragraph.strip(), f"page {number}", page=number,
                                        method=method, confidence=confidence))
    return blocks, labels


def parse_docx(path: Path) -> tuple[list[Block], list[str]]:
    from docx import Document
    from docx.table import Table
    from docx.text.paragraph import Paragraph
    doc = Document(path)
    with ZipFile(path) as archive:
        if any(name.startswith("word/media/") for name in archive.namelist()):
            raise ValueError("Word images require visual confidentiality review before indexing")
    blocks, labels, section = [], [], "Document"
    count = 0
    for node in doc.element.body:
        if node.tag.endswith("}p"):
            p = Paragraph(node, doc)
            text = p.text.strip()
            if not text:
                continue
            count += 1
            labels.append(text)
            style = p.style.name if p.style else ""
            if style.startswith("Heading") or re.match(r"^\d+\.\s+[A-Z]", text):
                section = text
            blocks.append(Block(text, f"{section}; paragraph {count}", section))
        elif node.tag.endswith("}tbl"):
            table = Table(node, doc)
            rows = [[c.text.strip().replace("\n", " ") for c in row.cells] for row in table.rows]
            if not rows:
                continue
            labels.extend(" | ".join(r) for r in rows)
            headers = rows[0]
            for ri, row in enumerate(rows[1:], 2):
                count += 1
                text = " | ".join(f"{headers[i]}: {v}" for i, v in enumerate(row) if v)
                blocks.append(Block(text, f"{section}; table row {ri}; paragraph {count}", section))
    # Inspect every header/footer XML part, including first/even-page variants.
    with ZipFile(path) as archive:
        ns = {"w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main"}
        for part in archive.namelist():
            if re.match(r"word/(?:header|footer)\d+\.xml$", part):
                root = ET.fromstring(archive.read(part))
                labels.extend("".join(p.itertext()) for p in root.findall(".//w:p", ns))
    return blocks, labels


def _column(number: int) -> str:
    result = ""
    while number:
        number, rem = divmod(number - 1, 26)
        result = chr(65 + rem) + result
    return result


def parse_xlsx(path: Path) -> tuple[list[Block], list[str]]:
    """Read OOXML directly; never execute formulas, macros or external links."""
    s = {"s": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}
    blocks, labels = [], []
    with ZipFile(path) as z:
        shared = []
        formats = {}
        style_formats = []
        if "xl/styles.xml" in z.namelist():
            styles = ET.fromstring(z.read("xl/styles.xml"))
            formats = {int(f.attrib["numFmtId"]): f.attrib.get("formatCode", "")
                       for f in styles.findall("s:numFmts/s:numFmt", s)}
            style_formats = [int(x.attrib.get("numFmtId", 0)) for x in styles.findall("s:cellXfs/s:xf", s)]
        if "xl/sharedStrings.xml" in z.namelist():
            shared = ["".join(x.itertext()) for x in ET.fromstring(z.read("xl/sharedStrings.xml")).findall("s:si", s)]
        book = ET.fromstring(z.read("xl/workbook.xml"))
        rels = ET.fromstring(z.read("xl/_rels/workbook.xml.rels"))
        targets = {x.attrib["Id"]: x.attrib["Target"] for x in rels}
        for sheet in book.findall("s:sheets/s:sheet", s):
            name = sheet.attrib["name"]
            rid = sheet.attrib["{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id"]
            target = targets[rid]
            part = target.lstrip("/") if target.startswith("/") else "xl/" + target
            root = ET.fromstring(z.read(part))
            for hf in root.findall("s:headerFooter/*", s):
                labels.append("".join(hf.itertext()))
            rows = []
            for row in root.findall("s:sheetData/s:row", s):
                cells = {}
                for c in row.findall("s:c", s):
                    address = c.attrib["r"]
                    v = c.find("s:v", s)
                    value = v.text if v is not None and v.text is not None else ""
                    if c.attrib.get("t") == "s":
                        value = shared[int(value)]
                    elif c.attrib.get("t") == "inlineStr":
                        value = "".join(c.find("s:is", s).itertext())
                    elif value and c.attrib.get("t", "n") == "n":
                        style = int(c.attrib.get("s", "0"))
                        fmt_id = style_formats[style] if style < len(style_formats) else 0
                        fmt = formats.get(fmt_id, "")
                        if fmt_id in {9, 10} or "%" in fmt:
                            value = f"{(Decimal(value) * 100).normalize():f}%"
                        elif fmt_id in range(14, 23):
                            value = (datetime(1899, 12, 30) + timedelta(days=float(value))).isoformat(sep=" ")
                    if c.find("s:f", s) is not None and not value:
                        value = "[formula has no cached result; unavailable]"
                    cells[re.sub(r"\d", "", address)] = (address, value)
                if cells:
                    rows.append(cells)
                    labels.append(" | ".join(v[1] for v in cells.values()))
            if not rows:
                continue
            headers = {col: value for col, (_, value) in rows[0].items()}
            for cells in rows[1:]:
                row_label = next(iter(cells.values()))[1]
                values = list(cells.values())
                text = f"Sheet {name}. " + " | ".join(
                    f"{headers.get(col, col)}: {value}" for col, (_, value) in cells.items())
                start, end = values[0][0], values[-1][0]
                blocks.append(Block(text, f"'{name}'!{start}:{end}", name, method="spreadsheet"))
    return blocks, labels


def parse_text(path: Path) -> tuple[list[Block], list[str]]:
    text = path.read_text(encoding="utf-8-sig")
    blocks, section = [], "Document"
    lines = text.splitlines()
    if path.suffix.lower() == ".csv":
        reader = csv.DictReader(io.StringIO(text))
        for number, row in enumerate(reader, 2):
            shared = next((v for k, v in row.items() if k and "shared" in k.lower()), "") or ""
            if shared.lower().strip() in {"no", "false", "0"}:
                continue  # A public index must not expose its restricted entries.
            value = " | ".join(f"{k}: {v}" for k, v in row.items())
            blocks.append(Block(value, f"line {number}", method="csv"))
        return blocks, [b.text for b in blocks]
    for number, line in enumerate(lines, 1):
        if not line.strip():
            continue
        if line.startswith("#"):
            section = line.lstrip("# ").strip()
        blocks.append(Block(line.strip(), f"{section}; line {number}", section))
    return blocks, lines


def parse(path: Path) -> tuple[list[Block], list[str]]:
    return {".pdf": parse_pdf, ".docx": parse_docx, ".xlsx": parse_xlsx}.get(path.suffix.lower(), parse_text)(path)
