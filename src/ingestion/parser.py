import re
import hashlib
from dataclasses import dataclass
from typing import List, Optional, Tuple
from pathlib import Path


@dataclass
class Chunk:
    chunk_id: str
    content: str
    metadata: dict


def parse_script_file(file_path: str | Path) -> List[Chunk]:
    text = Path(file_path).read_text(encoding="utf-8")
    return parse_script_text(text, source=Path(file_path).stem)


def parse_script_text(text: str, source: str = "unknown") -> List[Chunk]:
    class_name = _extract_class_name(text)
    boundaries = _find_subsection_boundaries(text)

    if not boundaries:
        return [_make_chunk(text, class_name, None, None, None, None, source)]

    chunks = []
    for sec_num, sec_title, sub_num, sub_title, start, end in boundaries:
        raw_content = text[start:end].strip()
        if len(raw_content) < 40:
            continue

        # Prefix each chunk with its location so the LLM has explicit context
        header_lines = [f"[{class_name}]"]
        if sec_num and sec_title:
            header_lines.append(f"Section {sec_num}: {sec_title}")
        if sub_num and sub_title:
            header_lines.append(f"Subsection {sub_num}: {sub_title}")

        content = "\n".join(header_lines) + "\n\n" + raw_content

        chunks.append(Chunk(
            chunk_id=_chunk_id(class_name, sub_num or ""),
            content=content,
            metadata={
                "class_name": class_name,
                "source": source,
                "section_number": sec_num,
                "section_title": sec_title,
                "subsection_number": sub_num,
                "subsection_title": sub_title,
            },
        ))

    return chunks


def _extract_class_name(text: str) -> str:
    for line in text.split("\n"):
        line = line.strip()
        if line:
            return line
    return "Unknown Class"


def _find_subsection_boundaries(text: str) -> List[Tuple]:
    """Return list of (sec_num, sec_title, sub_num, sub_title, start, end) tuples."""
    section_re = re.compile(
        r"^Section\s+(\d+)\s*[-–]\s*(.+)$", re.MULTILINE | re.IGNORECASE
    )
    subsection_re = re.compile(r"^(\d+\.\d+)\s+(.+)$", re.MULTILINE)

    # Gather all anchor points: ('section'|'sub', pos, num, title)
    anchors: List[Tuple] = []
    for m in section_re.finditer(text):
        anchors.append(("section", m.start(), m.group(1), m.group(2).strip()))
    for m in subsection_re.finditer(text):
        anchors.append(("sub", m.start(), m.group(1), m.group(2).strip()))
    anchors.sort(key=lambda x: x[1])

    # Walk through anchors to assign section context to each subsection
    current_sec_num: Optional[str] = None
    current_sec_title: Optional[str] = None
    sub_anchors: List[Tuple] = []  # (sec_num, sec_title, sub_num, sub_title, pos)

    for kind, pos, num, title in anchors:
        if kind == "section":
            current_sec_num = num
            current_sec_title = title
        else:
            sub_anchors.append((current_sec_num, current_sec_title, num, title, pos))

    boundaries = []
    for i, (sn, st, sub_n, sub_t, start) in enumerate(sub_anchors):
        end = sub_anchors[i + 1][4] if i + 1 < len(sub_anchors) else len(text)
        boundaries.append((sn, st, sub_n, sub_t, start, end))

    return boundaries


def _chunk_id(class_name: str, sub_num: str) -> str:
    raw = f"{class_name}|{sub_num}"
    return hashlib.md5(raw.encode()).hexdigest()[:16]


def _make_chunk(
    content: str,
    class_name: str,
    sec_num, sec_title, sub_num, sub_title,
    source: str,
) -> Chunk:
    return Chunk(
        chunk_id=_chunk_id(class_name, sub_num or "full"),
        content=content,
        metadata={
            "class_name": class_name,
            "source": source,
            "section_number": sec_num,
            "section_title": sec_title,
            "subsection_number": sub_num,
            "subsection_title": sub_title,
        },
    )
