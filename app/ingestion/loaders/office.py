import logfire
from docx import Document
from pptx import Presentation


def _extract_docx_text(file_path: str) -> str:
    doc = Document(file_path)
    parts = [p.text.strip() for p in doc.paragraphs if p.text.strip()]

    for table in doc.tables:
        for row in table.rows:
            row_text = " | ".join(
                cell.text.strip() for cell in row.cells if cell.text.strip()
            )
            if row_text:
                parts.append(row_text)

    return "\n".join(parts)


def _extract_shape_lines(shape) -> list[str]:
    lines = []
    if shape.has_text_frame:
        text = shape.text_frame.text.strip()
        if text:
            lines.append(text)
    elif shape.has_table:
        for row in shape.table.rows:
            row_text = " | ".join(
                cell.text.strip() for cell in row.cells if cell.text.strip()
            )
            if row_text:
                lines.append(row_text)
    elif hasattr(shape, "shapes"):
        for sub_shape in shape.shapes:
            lines.extend(_extract_shape_lines(sub_shape))
    return lines


def _extract_pptx_text(file_path: str) -> str:
    prs = Presentation(file_path)
    parts = []

    for slide_idx, slide in enumerate(prs.slides, start=1):
        slide_lines = []
        for shape in slide.shapes:
            slide_lines.extend(_extract_shape_lines(shape))

        if slide.has_notes_slide and slide.notes_slide.notes_text_frame:
            notes = slide.notes_slide.notes_text_frame.text.strip()
            if notes:
                slide_lines.append(f"[Notes]: {notes}")

        if slide_lines:
            parts.append(f"--- Slide {slide_idx} ---\n" + "\n".join(slide_lines))

    return "\n\n".join(parts)


def parse_office(file_path: str) -> str:
    """
    Parses Office documents (.docx, .pptx) locally using python-docx and python-pptx.
    """
    with logfire.span("📄 Office Document Parsing", filename=file_path):
        try:
            ext = file_path.lower().rsplit(".", 1)[-1]
            if ext == "docx":
                full_text = _extract_docx_text(file_path)
            elif ext == "pptx":
                full_text = _extract_pptx_text(file_path)
            else:
                raise ValueError(f"Unsupported Office extension: .{ext}")

            if not full_text.strip():
                logfire.warning(f"⚠️ No text extracted from {file_path}")
            else:
                logfire.info(f"✅ Successfully parsed {len(full_text)} characters")

            return full_text
        except Exception as e:
            logfire.error(f"❌ Office Parse Failed: {e}")
            raise e