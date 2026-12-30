import docx
import pytest
from helpers import pdf_bytes

from app.rag.loader import readPages
from app.rag.splitter import splitPages


@pytest.mark.parametrize("name", ["a.txt", "a.md", "a.csv"])
def test_reads_text_files_as_page_one(tmp_path, name):
    path = tmp_path / name
    path.write_text("name,city\nZoë,Pune", encoding="utf-8")

    assert readPages(path) == [(1, "name,city\nZoë,Pune")]


@pytest.mark.parametrize("encoding", ["utf-8-sig", "cp1252"])
def test_reads_text_saved_by_other_programs(tmp_path, encoding):
    path = tmp_path / "a.csv"
    path.write_bytes("café".encode(encoding))

    assert readPages(path) == [(1, "café")]


def test_pdf_keeps_page_numbers_and_skips_blank_pages(tmp_path):
    path = tmp_path / "a.pdf"
    path.write_bytes(pdf_bytes("First page", "", "Third page"))

    assert readPages(path) == [(1, "First page"), (3, "Third page")]


def test_reads_docx_paragraphs_and_tables_in_order(tmp_path):
    path = tmp_path / "a.docx"
    document = docx.Document()
    document.add_paragraph("Before")
    table = document.add_table(rows=1, cols=2)
    table.cell(0, 0).text = "Leave"
    table.cell(0, 1).text = "20 days"
    document.add_paragraph("After")
    document.save(path)

    assert readPages(path) == [(1, "Before\nLeave | 20 days\nAfter")]


@pytest.mark.parametrize(("name", "content"), [("a.pdf", pdf_bytes("")), ("a.txt", b" \n ")])
def test_document_without_text_is_an_error(tmp_path, name, content):
    path = tmp_path / name
    path.write_bytes(content)

    with pytest.raises(ValueError, match="No readable text"):
        readPages(path)


def test_unsupported_file_type_is_an_error(tmp_path):
    path = tmp_path / "a.png"
    path.write_bytes(b"image")

    with pytest.raises(ValueError, match="Unsupported file type"):
        readPages(path)


def test_chunks_carry_their_document_source_and_page():
    chunks = splitPages([(1, "one"), (3, "three")], 7, "policy.pdf")

    assert [(c.page_content, c.metadata) for c in chunks] == [
        ("one", {"document_id": 7, "source": "policy.pdf", "page": 1}),
        ("three", {"document_id": 7, "source": "policy.pdf", "page": 3}),
    ]


def test_long_text_is_split_with_overlap_and_no_lost_words():
    words = [f"word{i}" for i in range(500)]

    texts = [c.page_content for c in splitPages([(1, " ".join(words))], 1, "a.txt")]

    assert len(texts) > 1
    assert all(len(text) <= 800 for text in texts)
    assert list(dict.fromkeys(" ".join(texts).split())) == words
    for previous, following in zip(texts, texts[1:]):
        assert following.split()[0] in previous.split()
