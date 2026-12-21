import os
import re
from collections import Counter
from pathlib import Path
from typing import Any

os.environ["HF_HUB_OFFLINE"] = "1"
os.environ["TRANSFORMERS_OFFLINE"] = "1"
os.environ["HF_HUB_DISABLE_TELEMETRY"] = "1"
os.environ["DO_NOT_TRACK"] = "1"

from docling.document_converter import DocumentConverter, PdfFormatOption
from docling.datamodel.base_models import InputFormat
from docling.datamodel.pipeline_options import PdfPipelineOptions, TableFormerMode , RapidOcrOptions
from docling_core.types.doc import (
    DocItemLabel, PictureItem, SectionHeaderItem, TableItem,
)



PROJECT_ROOT = Path(__file__).resolve().parents[1]
MODELS_DIR = PROJECT_ROOT / "models"

opts = PdfPipelineOptions(artifacts_path=MODELS_DIR)
opts.do_table_structure = True
opts.table_structure_options.mode = TableFormerMode.ACCURATE   # (7) needs the accurate model in /models
opts.table_structure_options.do_cell_matching = True           # use the PDF's own text, not OCR
opts.do_ocr = True                        
# only kicks in for scanned regions
opts.generate_picture_images = False
opts.do_ocr = True
opts.ocr_options = RapidOcrOptions(force_full_page_ocr=True)

converter = DocumentConverter(
    format_options={InputFormat.PDF: PdfFormatOption(pipeline_options=opts)}
)

SKIP_LABELS = {DocItemLabel.PAGE_HEADER, DocItemLabel.PAGE_FOOTER}

# (1) Real UIN format: IRDAN + 3 digits + 2 letters + 4 digits + V + 2 digits + 6 digits
UIN_PATTERN = re.compile(r"IRDAN\s?\d{3}\s?[A-Z]{2}\s?\d{4}\s?V\s?\d{2}\s?\d{6}")
SECTION_RE = re.compile(r"^\s*(\d{1,3}[A-Z]{0,2})\.\s+([A-Z][^\n]{2,200}?)\.\s*-")
NOISE_RE = re.compile(r"^(IndiaCode\s*)+$", re.I)


# ---------- helpers ----------
def _page(item) -> int | None:
    return item.prov[0].page_no if getattr(item, "prov", None) else None


def _repeated_noise(doc, min_ratio=0.3) -> set[str]:
    """(3) Detect watermarks/headers that repeat on many pages."""
    pages = max(len(doc.pages), 1)
    seen: dict[str, set[int]] = {}
    for item, _ in doc.iterate_items():
        t = getattr(item, "text", "").strip()
        p = _page(item)
        if t and p and len(t) < 60:
            seen.setdefault(t, set()).add(p)
    return {t for t, ps in seen.items() if len(ps) / pages >= min_ratio}


def _grid_rows(table: TableItem) -> tuple[list[list[str]], bool]:
    """Rows of unique cell texts + whether the first row is a header row."""
    rows, seen, has_header = [], set(), False
    for r_idx, grid_row in enumerate(table.data.grid):
        texts = []
        for cell in grid_row:
            key = (cell.start_row_offset_idx, cell.start_col_offset_idx)
            if key in seen:
                continue
            seen.add(key)
            txt = " ".join(cell.text.split())
            if txt:
                texts.append(txt)
            if r_idx == 0 and getattr(cell, "column_header", False):
                has_header = True
        if texts:
            rows.append(texts)
    return rows, has_header


def _inside_picture(item, doc) -> bool:
    """(2) True if this text node is a child of a picture (OCR junk)."""
    parent = item.parent.resolve(doc) if getattr(item, "parent", None) else None
    return isinstance(parent, PictureItem)


def _extract_policy_type(text: str) -> str | None:
    # (unchanged logic, shortened here – keep your original function)
    from_original = globals().get("_policy_type_impl")
    return from_original(text) if from_original else None


# ---------- main ----------
def documents_parser(file_path: str | Path) -> dict[str, Any]:   # typo fixed
    doc = converter.convert(str(file_path)).document
    noise = _repeated_noise(doc)

    elements: list[dict[str, Any]] = []
    footnotes: list[dict[str, Any]] = []
    section = None
    table_no = 0
    prev_table = None   # (page, ncols, table_id, next_row_idx, header)

    # (2) traverse_pictures=False: don't descend into pictures at all
    for item, _level in doc.iterate_items(traverse_pictures=False):
        label = getattr(item, "label", None)
        if label in SKIP_LABELS:
            continue

        page = _page(item)
        base = {"element_id": item.self_ref, "page_number": page}

        # (2) pictures: keep only a real caption
        if isinstance(item, PictureItem):
            cap = item.caption_text(doc=doc)
            if cap and cap.strip() not in noise:
                elements.append({**base, "element_type": "image",
                                 "content": cap.strip(), "section": section})
            continue

        # tables
        if isinstance(item, TableItem):
            rows, has_header = _grid_rows(item)
            if not rows:
                continue
            ncols = max(len(r) for r in rows)

            # (7) stitch tables that continue on the next page
            if (prev_table and page == prev_table[0] + 1
                    and ncols == prev_table[1] and not has_header):
                table_id, row_idx, header = prev_table[2], prev_table[3], prev_table[4]
            else:
                table_no += 1
                table_id, row_idx = f"table_{table_no}", 0
                header = rows[0] if has_header else None
                if has_header:
                    rows = rows[1:]

            for row in rows:
                if header and len(header) == len(row):
                    content = " | ".join(f"{h}: {v}" for h, v in zip(header, row))
                else:
                    content = " | ".join(row)
                elements.append({**base, "element_type": "table_row",
                                 "content": content, "section": section,
                                 "table_id": table_id, "row_index": row_idx})
                row_idx += 1
            prev_table = (page, ncols, table_id, row_idx, header)
            continue

        text = getattr(item, "text", "").strip()
        if not text or text in noise or NOISE_RE.match(text):
            continue

        # (4) footnotes kept separately so they never pollute clause text
        if label == DocItemLabel.FOOTNOTE:
            footnotes.append({**base, "element_type": "footnote",
                              "content": text, "section": section})
            continue

        # (8) headings: only trust short ones; derive legal sections by regex
        m = SECTION_RE.match(text)
        if m:
            section = f"{m.group(1)}. {m.group(2)}"
        elif isinstance(item, SectionHeaderItem) and len(text) < 120 \
                and not re.search(r"\b(SIZE|SYMBOL|BORDER|BACKGROUND)\b", text):
            section = text

        etype = "heading" if isinstance(item, SectionHeaderItem) else "text"
        elements.append({**base, "element_type": etype,
                         "content": text, "section": section})

    # (6) split fused legal sections: "...3. Necessity.-(1)... 4. Age limit.-(1)..."
    elements = _split_fused_sections(elements)

    full_text = "\n".join(e["content"] for e in elements)
    uin = UIN_PATTERN.search(full_text)

    return {
        "content": full_text,
        "elements": elements,
        "footnotes": footnotes,
        "uin": re.sub(r"\s", "", uin.group(0)) if uin else None,
        "policy_type": _extract_policy_type(full_text),
    }


_FUSED = re.compile(r"(?<=[\.\;\:\]\)]\s)(?=\d{1,3}[A-Z]{0,2}\.\s+[A-Z][^\n]{2,200}?\.\s*-\s*\()")

def _split_fused_sections(elements):
    out = []
    for e in elements:
        if e["element_type"] != "text":
            out.append(e); continue
        parts = _FUSED.split(e["content"])
        for p in parts:
            p = p.strip()
            if not p:
                continue
            m = SECTION_RE.match(p)
            out.append({**e, "content": p,
                        "section": f"{m.group(1)}. {m.group(2)}" if m else e["section"]})
    return out