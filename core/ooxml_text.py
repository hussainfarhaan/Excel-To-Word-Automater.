from __future__ import annotations

from dataclasses import dataclass
from io import BytesIO
from pathlib import Path
import re
import zipfile
from xml.etree import ElementTree as ET


TEXT_TAGS = {
    "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}t",
    "{http://schemas.openxmlformats.org/drawingml/2006/main}t",
}

WORD_TEXT_PART_RE = re.compile(
    r"^word/(document|header\d+|footer\d+|footnotes|endnotes|comments)\.xml$"
)


@dataclass
class TextNode:
    element: ET.Element
    start: int
    end: int


def extract_docx_text(source: str | Path | bytes) -> str:
    text_parts: list[str] = []
    with _open_zip(source) as archive:
        for name in archive.namelist():
            if not WORD_TEXT_PART_RE.match(name):
                continue
            try:
                root = ET.fromstring(archive.read(name))
            except ET.ParseError:
                continue
            text = _text_from_root(root)
            if text:
                text_parts.append(text)
    return "\n".join(text_parts)


def replace_docx_text(source: str | Path | bytes, replacements: dict[str, str]) -> bytes:
    """Replace text across Word XML text nodes, including split runs and headers/footers."""
    replacements = {
        old: new
        for old, new in sorted(replacements.items(), key=lambda item: len(item[0]), reverse=True)
        if old
    }
    output = BytesIO()
    with _open_zip(source) as archive:
        with zipfile.ZipFile(output, "w", zipfile.ZIP_DEFLATED) as target:
            for item in archive.infolist():
                data = archive.read(item.filename)
                if WORD_TEXT_PART_RE.match(item.filename):
                    data = _replace_xml_part(data, replacements)
                target.writestr(item, data)
    return output.getvalue()


def count_docx_replacements(source: str | Path | bytes, replacements: dict[str, str]) -> int:
    total = 0
    with _open_zip(source) as archive:
        for name in archive.namelist():
            if not WORD_TEXT_PART_RE.match(name):
                continue
            try:
                root = ET.fromstring(archive.read(name))
            except ET.ParseError:
                continue
            full_text = "".join(
                element.text or "" for element in root.iter() if element.tag in TEXT_TAGS
            )
            for old in replacements:
                if old:
                    total += full_text.count(old)
    return total


def _replace_xml_part(data: bytes, replacements: dict[str, str]) -> bytes:
    try:
        ET.register_namespace("w", "http://schemas.openxmlformats.org/wordprocessingml/2006/main")
        ET.register_namespace("a", "http://schemas.openxmlformats.org/drawingml/2006/main")
        ET.register_namespace("r", "http://schemas.openxmlformats.org/officeDocument/2006/relationships")
        ET.register_namespace("wp", "http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing")
        root = ET.fromstring(data)
    except ET.ParseError:
        return data

    nodes = _collect_text_nodes(root)
    if not nodes:
        return data

    changed = False
    for old, new in replacements.items():
        if _replace_in_nodes(nodes, old, new):
            changed = True

    if not changed:
        return data
    return ET.tostring(root, encoding="utf-8", xml_declaration=True)


def _collect_text_nodes(root: ET.Element) -> list[TextNode]:
    nodes: list[TextNode] = []
    cursor = 0
    for element in root.iter():
        if element.tag not in TEXT_TAGS:
            continue
        text = element.text or ""
        start = cursor
        cursor += len(text)
        nodes.append(TextNode(element=element, start=start, end=cursor))
    return nodes


def _replace_in_nodes(nodes: list[TextNode], old: str, new: str) -> bool:
    changed = False
    while True:
        full_text = "".join(node.element.text or "" for node in nodes)
        start = full_text.find(old)
        if start < 0:
            return changed

        end = start + len(old)
        start_node_index = _node_index_at(nodes, start)
        end_node_index = _node_index_at(nodes, end - 1)
        if start_node_index is None or end_node_index is None:
            return changed

        start_node = nodes[start_node_index]
        end_node = nodes[end_node_index]
        start_text = start_node.element.text or ""
        end_text = end_node.element.text or ""
        prefix = start_text[: start - start_node.start]
        suffix = end_text[end - end_node.start :]

        start_node.element.text = prefix + new + suffix
        for index in range(start_node_index + 1, end_node_index + 1):
            nodes[index].element.text = ""

        _recalculate_spans(nodes)
        changed = True


def _node_index_at(nodes: list[TextNode], offset: int) -> int | None:
    for index, node in enumerate(nodes):
        if node.start <= offset < node.end:
            return index
    return None


def _recalculate_spans(nodes: list[TextNode]) -> None:
    cursor = 0
    for node in nodes:
        text = node.element.text or ""
        node.start = cursor
        cursor += len(text)
        node.end = cursor


def _text_from_root(root: ET.Element) -> str:
    chunks = []
    for element in root.iter():
        if element.tag in TEXT_TAGS and element.text:
            chunks.append(element.text)
    return "".join(chunks)


def _open_zip(source: str | Path | bytes):
    if isinstance(source, bytes):
        return zipfile.ZipFile(BytesIO(source))
    return zipfile.ZipFile(source)
