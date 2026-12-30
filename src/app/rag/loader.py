from pathlib import Path

import docx
from docx.table import Table
from pypdf import PdfReader


def readPdf(path):
    return [(number, page.extract_text() or "") for number, page in enumerate(PdfReader(path).pages, 1)]


def readDocx(path):
    lines = []
    for block in docx.Document(str(path)).iter_inner_content():
        if isinstance(block, Table):
            lines.extend(" | ".join(cell.text for cell in row.cells) for row in block.rows)
        else:
            lines.append(block.text)
    return [(1, "\n".join(lines))]


def readText(path):
    data = path.read_bytes()
    try:
        text = data.decode("utf-8-sig")
    except UnicodeDecodeError:
        text = data.decode("cp1252", errors="replace")  # older Windows programs
    return [(1, text)]


READERS = {
    ".pdf": readPdf,
    ".docx": readDocx,
    ".txt": readText,
    ".md": readText,
    ".csv": readText,
}


def readPages(path):
    """Return a document's text as (page number, text) pairs, without blank pages.

    Only PDFs have real pages. Every other file type is one page, number 1.
    """
    path = Path(path)
    reader = READERS.get(path.suffix.lower())
    if reader is None:
        raise ValueError(f"Unsupported file type: {path.suffix}")

    pages = [(number, text) for number, text in reader(path) if text.strip()]
    if not pages:
        raise ValueError(f"No readable text in {path.name}")
    return pages
