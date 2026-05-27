from __future__ import annotations

from pathlib import Path
from xml.etree import ElementTree as ET
from zipfile import ZipFile


WORD_NAMESPACE = {"w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main"}


def extract_docx_paragraphs(path: Path) -> list[str]:
    with ZipFile(path) as archive:
        document_xml = archive.read("word/document.xml")

    root = ET.fromstring(document_xml)
    paragraphs: list[str] = []

    for paragraph in root.findall(".//w:p", WORD_NAMESPACE):
        text = "".join(node.text or "" for node in paragraph.findall(".//w:t", WORD_NAMESPACE)).strip()
        if text:
            paragraphs.append(normalize_text(text))

    return paragraphs


def extract_docx_tables(path: Path) -> list[list[list[str]]]:
    with ZipFile(path) as archive:
        document_xml = archive.read("word/document.xml")

    root = ET.fromstring(document_xml)
    tables: list[list[list[str]]] = []

    for table in root.findall(".//w:tbl", WORD_NAMESPACE):
        rows: list[list[str]] = []
        for row in table.findall("./w:tr", WORD_NAMESPACE):
            cells: list[str] = []
            for cell in row.findall("./w:tc", WORD_NAMESPACE):
                fragments = [
                    node.text or ""
                    for node in cell.findall(".//w:t", WORD_NAMESPACE)
                ]
                cell_text = normalize_text("".join(fragments))
                cells.append(cell_text)
            if any(cells):
                rows.append(cells)
        if rows:
            tables.append(rows)

    return tables


def extract_docx_blocks(path: Path) -> list[dict]:
    with ZipFile(path) as archive:
        document_xml = archive.read("word/document.xml")

    root = ET.fromstring(document_xml)
    body = root.find("w:body", WORD_NAMESPACE)
    if body is None:
        return []

    blocks: list[dict] = []
    for child in list(body):
        tag = child.tag.rsplit("}", 1)[-1]
        if tag == "p":
            text = "".join(node.text or "" for node in child.findall(".//w:t", WORD_NAMESPACE)).strip()
            if text:
                blocks.append({"type": "paragraph", "text": normalize_text(text)})
        elif tag == "tbl":
            rows: list[list[str]] = []
            for row in child.findall("./w:tr", WORD_NAMESPACE):
                cells: list[str] = []
                for cell in row.findall("./w:tc", WORD_NAMESPACE):
                    fragments = [
                        node.text or ""
                        for node in cell.findall(".//w:t", WORD_NAMESPACE)
                    ]
                    cells.append(normalize_text("".join(fragments)))
                if any(cells):
                    rows.append(cells)
            if rows:
                blocks.append({"type": "table", "rows": rows})

    return blocks


def normalize_text(text: str) -> str:
    return " ".join(text.replace("\u3000", " ").split())
