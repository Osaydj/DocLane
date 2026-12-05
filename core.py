"""DocLane processing helpers: OCR, conversion and readability checks.

UI-free so it can be tested without Streamlit.
"""
from __future__ import annotations

import io
import shutil
import subprocess
import tempfile
import zipfile
from pathlib import Path

import fitz  # PyMuPDF
from pypdf import PdfReader

from rc_fields import batch_fields_csv_bytes, batch_fields_json_bytes, extract_rc_fields

MIN_PAGE_TEXT = 20
GOOD_PAGE_TEXT = 60

LANGUAGE_NAMES = {
    "eng": "English", "spa": "Spanish", "fra": "French", "deu": "German",
    "por": "Portuguese", "ita": "Italian", "nld": "Dutch", "pol": "Polish",
    "rus": "Russian", "ukr": "Ukrainian", "ara": "Arabic", "hin": "Hindi",
    "urd": "Urdu", "chi_sim": "Chinese (Simplified)", "chi_tra": "Chinese (Traditional)",
    "jpn": "Japanese", "kor": "Korean", "vie": "Vietnamese", "tur": "Turkish",
}


# ---------------------------------------------------------------- environment

def check_dependencies() -> dict[str, bool]:
    return {
        "OCRmyPDF": shutil.which("ocrmypdf") is not None,
        "Tesseract OCR": shutil.which("tesseract") is not None,
        "Ghostscript": shutil.which("gs") is not None,
    }


def available_languages() -> list[str]:
    """Tesseract language codes installed on this machine (eng first)."""
    try:
        out = subprocess.run(["tesseract", "--list-langs"], capture_output=True, text=True, timeout=20)
        codes = [line.strip() for line in out.stdout.splitlines()[1:] if line.strip() and line.strip() != "osd"]
    except Exception:
        codes = []
    if not codes:
        codes = ["eng"]
    known = [c for c in LANGUAGE_NAMES if c in codes]
    others = sorted(c for c in codes if c not in LANGUAGE_NAMES)
    return known + others


def language_label(code: str) -> str:
    return LANGUAGE_NAMES.get(code, code)


# ---------------------------------------------------------------- text helpers

def meaningful_chars(text: str) -> int:
    return sum(1 for char in text if char.isalnum())


def extract_text(pdf_path: str) -> str:
    reader = PdfReader(pdf_path)
    pages: list[str] = []
    for page_number, page in enumerate(reader.pages, start=1):
        text = page.extract_text() or ""
        pages.append(f"--- PAGE {page_number} ---\n{text.strip()}")
    return "\n\n".join(pages).strip()


def analyze_pdf_bytes(pdf_bytes: bytes) -> dict:
    document = fitz.open(stream=pdf_bytes, filetype="pdf")
    try:
        pages: list[dict] = []
        for index in range(document.page_count):
            page = document.load_page(index)
            text = page.get_text("text") or ""
            pages.append({
                "page": index + 1,
                "text_chars": meaningful_chars(text),
                "rotation": int(page.rotation or 0),
                "images": len(page.get_images(full=True)),
            })
        return {
            "page_count": document.page_count,
            "pages": pages,
            "text_chars": sum(page["text_chars"] for page in pages),
        }
    finally:
        document.close()


def has_searchable_text(pdf_path: str, minimum_chars: int = 80) -> bool:
    try:
        return meaningful_chars(extract_text(pdf_path)) >= minimum_chars
    except Exception:
        return False


# ---------------------------------------------------------------- OCR

def run_ocr(input_pdf: str, output_pdf: str, languages: list[str] | None = None,
            deskew: bool = True, rotate: bool = True, force: bool = False) -> None:
    languages = languages or ["eng"]
    command = ["ocrmypdf", "--force-ocr" if force else "--skip-text"]
    if deskew:
        command.append("--deskew")
    if rotate:
        command.append("--rotate-pages")
    command += ["--language", "+".join(languages), "--output-type", "pdf", input_pdf, output_pdf]
    completed = subprocess.run(command, capture_output=True, text=True, shell=False)
    if completed.returncode != 0:
        error_text = completed.stderr.strip() or completed.stdout.strip()
        raise RuntimeError(error_text[-1500:] or "OCRmyPDF failed.")
    if not Path(output_pdf).exists():
        raise RuntimeError("OCR finished but no output PDF was created.")


def tesseract_image(image_bytes: bytes, languages: list[str] | None = None,
                    as_pdf: bool = False, psm: int | None = None) -> bytes | str:
    """Run Tesseract on one image. Returns text, or searchable-PDF bytes when as_pdf."""
    languages = languages or ["eng"]
    with tempfile.TemporaryDirectory() as tmp:
        src = Path(tmp) / "input.png"
        src.write_bytes(_to_png(image_bytes))
        base = Path(tmp) / "out"
        command = ["tesseract", str(src), str(base), "-l", "+".join(languages)]
        if psm is not None:
            command += ["--psm", str(psm)]
        command.append("pdf" if as_pdf else "txt")
        completed = subprocess.run(command, capture_output=True, text=True, shell=False)
        if completed.returncode != 0:
            raise RuntimeError(completed.stderr.strip()[-1500:] or "Tesseract failed.")
        if as_pdf:
            return (base.with_suffix(".pdf")).read_bytes()
        return (base.with_suffix(".txt")).read_text(encoding="utf-8", errors="replace").strip()


def _signature_png(image_bytes: bytes) -> bytes:
    """PNG for stamping that keeps transparency, so signatures sit cleanly on the page."""
    from PIL import Image, ImageOps

    with Image.open(io.BytesIO(image_bytes)) as image:
        image = ImageOps.exif_transpose(image)
        has_alpha = image.mode in ("RGBA", "LA") or (image.mode == "P" and "transparency" in image.info)
        image = image.convert("RGBA" if has_alpha else "RGB")
        buffer = io.BytesIO()
        image.save(buffer, format="PNG")
        return buffer.getvalue()


def _to_png(image_bytes: bytes) -> bytes:
    from PIL import Image, ImageOps

    with Image.open(io.BytesIO(image_bytes)) as image:
        image = ImageOps.exif_transpose(image)
        if image.mode not in ("RGB", "L"):
            image = image.convert("RGB")
        buffer = io.BytesIO()
        image.save(buffer, format="PNG")
        return buffer.getvalue()


def images_to_text(files: list[tuple[str, bytes]], languages: list[str]) -> list[dict]:
    results = []
    for name, data in files:
        try:
            text = tesseract_image(data, languages)
            results.append({"ok": True, "name": name, "text": text})
        except Exception as exc:
            results.append({"ok": False, "name": name, "error": str(exc)})
    return results


def images_to_searchable_pdf(files: list[tuple[str, bytes]], languages: list[str]) -> bytes:
    """One searchable PDF page per image, in upload order."""
    combined = fitz.open()
    try:
        for _name, data in files:
            page_pdf = tesseract_image(data, languages, as_pdf=True)
            with fitz.open(stream=page_pdf, filetype="pdf") as single:
                combined.insert_pdf(single)
        return combined.tobytes(garbage=3, deflate=True)
    finally:
        combined.close()


# ---------------------------------------------------------------- readability

def build_readability_diagnostics(source: dict, output: dict, ocr_used: bool) -> dict:
    source_pages = source.get("pages", [])
    output_pages = output.get("pages", [])
    page_count = max(source.get("page_count", 0), output.get("page_count", 0))
    report: list[dict] = []
    review_pages = 0

    for index in range(page_count):
        before = source_pages[index] if index < len(source_pages) else None
        after = output_pages[index] if index < len(output_pages) else None
        before_chars = before.get("text_chars", 0) if before else 0
        after_chars = after.get("text_chars", 0) if after else 0
        rotation = before.get("rotation", 0) if before else 0
        if after is None:
            status = "Missing after OCR"
            review_pages += 1
        elif after_chars < MIN_PAGE_TEXT:
            status = "Review before automation"
            review_pages += 1
        elif before_chars < MIN_PAGE_TEXT <= after_chars:
            status = "Made readable"
        elif after_chars >= before_chars + 40 and before_chars < GOOD_PAGE_TEXT:
            status = "Text layer improved"
        elif before_chars >= GOOD_PAGE_TEXT:
            status = "Already readable"
        else:
            status = "Readable"
        report.append({"Page": index + 1, "Original text": before_chars, "Readable text": after_chars,
                       "Rotation": f"{rotation}°", "Status": status})

    page_preserved = source.get("page_count", 0) == output.get("page_count", 0)
    readable_pages = sum(1 for page in output_pages if page.get("text_chars", 0) >= MIN_PAGE_TEXT)
    coverage = readable_pages / max(output.get("page_count", 0), 1)
    score = max(0, min(20 + (30 if page_preserved else 0) + round(50 * coverage), 100))
    if score >= 95:
        label = "Excellent"
    elif score >= 80:
        label = "Good"
    elif score >= 60:
        label = "Review suggested"
    else:
        label = "Needs attention"

    signals: list[dict] = []
    source_total = source.get("text_chars", 0)
    output_total = output.get("text_chars", 0)
    source_image_pages = sum(1 for page in source_pages if page.get("images", 0) > 0)
    rotated_pages = [page["page"] for page in source_pages if page.get("rotation", 0) % 360 != 0]
    low_output_pages = [page["page"] for page in output_pages if page.get("text_chars", 0) < MIN_PAGE_TEXT]

    if not page_preserved:
        signals.append({"title": "Page count changed",
                        "detail": f"Original: {source.get('page_count', 0)} · Output: {output.get('page_count', 0)}"})
    if source_total < 80:
        signals.append({"title": "Image-based input" if source_image_pages else "Very little text",
                        "detail": "The original had almost no searchable text" + (" and contained page images." if source_image_pages else ".")})
    if rotated_pages:
        shown = ", ".join(str(page) for page in rotated_pages[:5])
        signals.append({"title": "Rotation detected", "detail": f"Pages {shown}{'…' if len(rotated_pages) > 5 else ''} were rotated."})
    if low_output_pages:
        shown = ", ".join(str(page) for page in low_output_pages[:5])
        signals.append({"title": "Review these pages", "detail": f"Pages {shown}{'…' if len(low_output_pages) > 5 else ''} still have very little readable text."})
    elif ocr_used and output_total > source_total:
        signals.append({"title": "Readable text added", "detail": f"From {source_total:,} to {output_total:,} characters."})
    elif not ocr_used:
        signals.append({"title": "OCR not needed", "detail": "This PDF already had enough searchable text."})

    automation_ready = score >= 80 and output_total >= 80 and review_pages == 0
    return {"score": score, "label": label, "signals": signals, "page_report": report,
            "review_pages": review_pages, "page_preserved": page_preserved, "coverage": coverage,
            "source_text_chars": source_total, "output_text_chars": output_total,
            "automation_ready": automation_ready}


def process_pdf_bytes(pdf_bytes: bytes, filename: str, languages: list[str] | None = None,
                      deskew: bool = True, rotate: bool = True, force: bool = False) -> dict:
    """Make one PDF searchable (OCR only when needed unless force)."""
    with tempfile.TemporaryDirectory() as tmp:
        tmpdir = Path(tmp)
        safe_name = Path(filename).name or "document.pdf"
        source = tmpdir / safe_name
        output = tmpdir / f"{Path(safe_name).stem}_SEARCHABLE.pdf"
        source.write_bytes(pdf_bytes)
        source_analysis = analyze_pdf_bytes(pdf_bytes)

        if not force and has_searchable_text(str(source)):
            output.write_bytes(pdf_bytes)
            ocr_used = False
        else:
            run_ocr(str(source), str(output), languages=languages, deskew=deskew, rotate=rotate, force=force)
            ocr_used = True

        output_bytes = output.read_bytes()
        output_analysis = analyze_pdf_bytes(output_bytes)
        output_text = extract_text(str(output))
        return {
            "source_filename": safe_name,
            "source_pdf_bytes": pdf_bytes,
            "source_size": len(pdf_bytes),
            "source_pages": source_analysis["page_count"],
            "filename": output.name,
            "pdf_bytes": output_bytes,
            "output_size": len(output_bytes),
            "output_pages": output_analysis["page_count"],
            "text": output_text,
            "ocr_used": ocr_used,
            "diagnostics": build_readability_diagnostics(source_analysis, output_analysis, ocr_used),
            "fields": extract_rc_fields(output_text),
        }


# ---------------------------------------------------------------- rendering

def render_pdf_page_png(pdf_bytes: bytes, page_number: int, scale: float = 1.5) -> bytes:
    document = fitz.open(stream=pdf_bytes, filetype="pdf")
    try:
        if document.page_count < 1:
            raise ValueError("PDF has no pages.")
        index = max(0, min(page_number - 1, document.page_count - 1))
        pixmap = document.load_page(index).get_pixmap(matrix=fitz.Matrix(scale, scale), alpha=False)
        return pixmap.tobytes("png")
    finally:
        document.close()


def pdf_page_count(pdf_bytes: bytes) -> int:
    with fitz.open(stream=pdf_bytes, filetype="pdf") as document:
        return document.page_count


def crop_image(png_bytes: bytes, box: tuple[float, float, float, float]) -> bytes:
    """box = (left, top, right, bottom) as fractions 0..1."""
    from PIL import Image

    with Image.open(io.BytesIO(png_bytes)) as image:
        width, height = image.size
        left, top, right, bottom = box
        area = (int(left * width), int(top * height), max(int(right * width), int(left * width) + 1),
                max(int(bottom * height), int(top * height) + 1))
        buffer = io.BytesIO()
        image.crop(area).save(buffer, format="PNG")
        return buffer.getvalue()


def draw_box(png_bytes: bytes, box: tuple[float, float, float, float], color: str = "#2F5BFF") -> bytes:
    from PIL import Image, ImageDraw

    with Image.open(io.BytesIO(png_bytes)) as image:
        image = image.convert("RGB")
        width, height = image.size
        overlay = Image.new("RGBA", image.size, (0, 0, 0, 0))
        draw = ImageDraw.Draw(overlay)
        left, top, right, bottom = box
        rect = (int(left * width), int(top * height), int(right * width), int(bottom * height))
        draw.rectangle((0, 0, width, height), fill=(17, 24, 39, 70))
        draw.rectangle(rect, fill=(0, 0, 0, 0))
        combined = Image.alpha_composite(image.convert("RGBA"), overlay)
        shade = ImageDraw.Draw(combined)
        # punch the selected area back to original brightness
        combined.paste(image.crop(rect), rect[:2])
        shade.rectangle(rect, outline=color, width=max(3, width // 300))
        buffer = io.BytesIO()
        combined.convert("RGB").save(buffer, format="PNG")
        return buffer.getvalue()


# ---------------------------------------------------------------- conversions

def docx_text_chars(docx_bytes: bytes) -> int:
    from docx import Document

    document = Document(io.BytesIO(docx_bytes))
    text = "".join(p.text for p in document.paragraphs)
    for table in document.tables:
        for row in table.rows:
            text += "".join(cell.text for cell in row.cells)
    return meaningful_chars(text)


def pdf_to_word(pdf_bytes: bytes, keep_layout: bool = True, scanned: bool = False) -> bytes:
    """Convert a searchable PDF to .docx.

    Digital PDFs with keep_layout use pdf2docx. Scanned PDFs (OCR text is an invisible
    layer that pdf2docx skips) are rebuilt from the text, with tables as Word tables.
    Any result without real text falls back to the rebuilt version.
    """
    if keep_layout and not scanned:
        try:
            from pdf2docx import Converter

            with tempfile.TemporaryDirectory() as tmp:
                src = Path(tmp) / "in.pdf"
                dst = Path(tmp) / "out.docx"
                src.write_bytes(pdf_bytes)
                converter = Converter(str(src))
                try:
                    converter.convert(str(dst))
                finally:
                    converter.close()
                if dst.exists() and dst.stat().st_size > 0:
                    data = dst.read_bytes()
                    if docx_text_chars(data) >= 20:
                        return data
        except Exception:
            pass  # fall through to the rebuilt version
    return _pdf_to_word_text_flow(pdf_bytes, with_tables=keep_layout)


def _inside(block_rect, table_rect) -> bool:
    x0, y0, x1, y1 = block_rect
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    tx0, ty0, tx1, ty1 = table_rect
    return tx0 - 2 <= cx <= tx1 + 2 and ty0 - 2 <= cy <= ty1 + 2


def _pdf_to_word_text_flow(pdf_bytes: bytes, with_tables: bool = True) -> bytes:
    from docx import Document
    from docx.shared import Pt

    document = Document()
    style = document.styles["Normal"]
    style.font.name = "Calibri"
    style.font.size = Pt(11)
    with fitz.open(stream=pdf_bytes, filetype="pdf") as pdf:
        for index, page in enumerate(pdf):
            if index:
                document.add_page_break()
            tables = []
            if with_tables:
                try:
                    found = page.find_tables(strategy="lines")
                    tables = [t for t in found.tables if t.row_count >= 2 and t.col_count >= 2]
                except Exception:
                    tables = []
            items = []  # (y, x, kind, payload)
            for table in tables:
                rows = [[("" if c is None else " ".join(str(c).split())) for c in row] for row in table.extract()]
                rows = [r for r in rows if any(r)]
                if rows:
                    items.append((table.bbox[1], table.bbox[0], "table", rows))
            table_rects = [t.bbox for t in tables]
            for block in page.get_text("blocks"):
                if len(block) > 6 and block[6] != 0:
                    continue  # image block
                text = " ".join((block[4] or "").split())
                if text and not any(_inside(block[:4], rect) for rect in table_rects):
                    items.append((block[1], block[0], "text", text))
            items.sort(key=lambda item: (round(item[0], 1), item[1]))
            if not items:
                document.add_paragraph(f"[Page {index + 1} has no readable text]")
            for _y, _x, kind, payload in items:
                if kind == "text":
                    document.add_paragraph(payload)
                    continue
                columns = max(len(r) for r in payload)
                table = document.add_table(rows=0, cols=columns)
                table.style = "Table Grid"
                for r_index, row in enumerate(payload):
                    cells = table.add_row().cells
                    for c_index in range(columns):
                        cells[c_index].text = row[c_index] if c_index < len(row) else ""
                        if r_index == 0:
                            for run in cells[c_index].paragraphs[0].runs:
                                run.font.bold = True
                document.add_paragraph("")
    buffer = io.BytesIO()
    document.save(buffer)
    return buffer.getvalue()


def find_tables(pdf_bytes: bytes) -> list[dict]:
    """Tables found on each page as {'page', 'rows'}; tries ruled lines, then text alignment."""
    found: list[dict] = []
    with fitz.open(stream=pdf_bytes, filetype="pdf") as pdf:
        for index, page in enumerate(pdf):
            tables = []
            for strategy in ("lines", "text"):
                try:
                    result = page.find_tables(strategy=strategy)
                    tables = [t for t in result.tables if t.row_count >= 2 and t.col_count >= 2]
                except Exception:
                    tables = []
                if tables:
                    break
            for table in tables:
                rows = [[("" if cell is None else str(cell).strip()) for cell in row] for row in table.extract()]
                rows = [row for row in rows if any(row)]
                if rows:
                    found.append({"page": index + 1, "rows": rows})
    return found


def tables_to_xlsx(tables: list[dict], fallback_text: str = "") -> bytes:
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill
    from openpyxl.utils import get_column_letter

    workbook = Workbook()
    workbook.remove(workbook.active)
    header_fill = PatternFill("solid", fgColor="EEF2FF")
    for number, table in enumerate(tables, start=1):
        sheet = workbook.create_sheet(f"P{table['page']} Table {number}"[:31])
        for row in table["rows"]:
            sheet.append(row)
        for cell in sheet[1]:
            cell.font = Font(bold=True)
            cell.fill = header_fill
        for column in range(1, (max(len(r) for r in table["rows"]) if table["rows"] else 0) + 1):
            width = max((len(str(r[column - 1])) for r in table["rows"] if len(r) >= column), default=8)
            sheet.column_dimensions[get_column_letter(column)].width = min(max(width + 2, 8), 60)
        sheet.freeze_panes = "A2"
    if not tables:
        sheet = workbook.create_sheet("Text")
        sheet.append(["No tables were detected. Page text is listed below, one line per row."])
        sheet["A1"].font = Font(bold=True)
        for line in fallback_text.splitlines():
            if line.strip():
                sheet.append([line.strip()])
        sheet.column_dimensions["A"].width = 100
    buffer = io.BytesIO()
    workbook.save(buffer)
    return buffer.getvalue()


def tables_to_csv_zip(tables: list[dict]) -> bytes:
    import csv

    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as archive:
        for number, table in enumerate(tables, start=1):
            text = io.StringIO()
            csv.writer(text).writerows(table["rows"])
            archive.writestr(f"page{table['page']}_table{number}.csv", text.getvalue())
    return buffer.getvalue()


# ---------------------------------------------------------------- batch

def build_batch_zip(results: list[dict]) -> bytes:
    buffer = io.BytesIO()
    successful = [item for item in results if item.get("ok")]
    with zipfile.ZipFile(buffer, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        lines = ["DocLane: searchable PDF batch", "=" * 30,
                 f"Completed files: {len(successful)}", f"Failed files: {len(results) - len(successful)}", ""]
        used: set[str] = set()
        for item in results:
            if item.get("ok"):
                result = item["result"]
                diagnostics = result.get("diagnostics", {})
                name = result["filename"]
                stem, suffix = Path(name).stem, Path(name).suffix
                unique, counter = name, 2
                while unique.lower() in used:
                    unique = f"{stem}_{counter}{suffix}"
                    counter += 1
                used.add(unique.lower())
                archive.writestr(unique, result["pdf_bytes"])
                archive.writestr(f"text/{Path(item['source_name']).stem}.txt", result.get("text", ""))
                lines.append(f"OK | {item['source_name']} | {'OCR applied' if result['ocr_used'] else 'already readable'} | "
                             f"score {diagnostics.get('score', 0)}/100 | "
                             f"{'ready for automation' if diagnostics.get('automation_ready') else 'review first'}")
            else:
                lines.append(f"FAIL | {item['source_name']} | {item.get('error', 'Unknown error')}")
        archive.writestr("DocLane_Batch_Report.txt", "\n".join(lines))
        if successful:
            archive.writestr("rc_fields/RC_Detected_Fields.csv", batch_fields_csv_bytes(results))
            archive.writestr("rc_fields/RC_Detected_Fields.json", batch_fields_json_bytes(results))
    return buffer.getvalue()


def human_size(byte_count: int) -> str:
    mb = byte_count / (1024 * 1024)
    return f"{mb:.1f} MB" if mb >= 1 else f"{byte_count / 1024:.1f} KB"


# ---------------------------------------------------------------- organize & secure (round two)

def parse_page_ranges(text: str, page_count: int) -> list[list[int]]:
    """'1-3, 5, 8-' -> [[0,1,2],[4],[7..n-1]] (0-based). Raises ValueError on bad input."""
    groups: list[list[int]] = []
    for part in (text or "").replace(";", ",").split(","):
        part = part.strip()
        if not part:
            continue
        try:
            if "-" in part:
                start_text, end_text = (p.strip() for p in part.split("-", 1))
                start = int(start_text) if start_text else 1
                end = int(end_text) if end_text else page_count
            else:
                start = end = int(part)
        except ValueError:
            raise ValueError(f"'{part}' is not a page number or range. Use something like 1-3, 5.") from None
        if start < 1 or end > page_count or start > end:
            raise ValueError(f"'{part}' is outside pages 1 to {page_count}.")
        groups.append(list(range(start - 1, end)))
    if not groups:
        raise ValueError("Enter at least one page or range, like 1-3, 5.")
    return groups


def merge_pdfs(files: list[tuple[str, bytes]]) -> bytes:
    merged = fitz.open()
    try:
        for _name, data in files:
            with fitz.open(stream=data, filetype="pdf") as source:
                if source.needs_pass:
                    raise ValueError(f"{_name} is password-protected. Unlock it first.")
                merged.insert_pdf(source)
        return merged.tobytes(garbage=3, deflate=True)
    finally:
        merged.close()


def extract_pages(pdf_bytes: bytes, pages: list[int]) -> bytes:
    with fitz.open(stream=pdf_bytes, filetype="pdf") as source:
        out = fitz.open()
        try:
            for index in pages:
                out.insert_pdf(source, from_page=index, to_page=index)
            return out.tobytes(garbage=3, deflate=True)
        finally:
            out.close()


def split_pdf(pdf_bytes: bytes, groups: list[list[int]], base_name: str) -> list[tuple[str, bytes]]:
    parts = []
    for group in groups:
        label = f"p{group[0] + 1}" if len(group) == 1 else f"p{group[0] + 1}-{group[-1] + 1}"
        parts.append((f"{base_name}_{label}.pdf", extract_pages(pdf_bytes, group)))
    return parts


def zip_files(files: list[tuple[str, bytes]]) -> bytes:
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as archive:
        for name, data in files:
            archive.writestr(name, data)
    return buffer.getvalue()


def reorganize(pdf_bytes: bytes, plan: list[dict]) -> bytes:
    """plan: [{'page': 0-based source index, 'rotate': 0|90|180|270}] in output order."""
    if not plan:
        raise ValueError("Keep at least one page.")
    with fitz.open(stream=pdf_bytes, filetype="pdf") as source:
        out = fitz.open()
        try:
            for item in plan:
                out.insert_pdf(source, from_page=item["page"], to_page=item["page"])
                page = out[-1]
                page.set_rotation((page.rotation + int(item.get("rotate", 0))) % 360)
            return out.tobytes(garbage=3, deflate=True)
        finally:
            out.close()


def _visible_to_unrotated(page, rect):
    """A rect in the page's visible (rotated, cropbox-origin) space -> unrotated mediabox space."""
    r = fitz.Rect(rect) * page.derotation_matrix
    r.normalize()
    cb = page.cropbox
    return fitz.Rect(r.x0 + cb.x0, r.y0 + cb.y0, r.x1 + cb.x0, r.y1 + cb.y0)


def crop_pdf(pdf_bytes: bytes, margins: tuple[float, float, float, float], pages: list[int] | None = None) -> bytes:
    """margins = (left, top, right, bottom) fractions of the visible page to remove."""
    left, top, right, bottom = margins
    if left + right >= 0.95 or top + bottom >= 0.95:
        raise ValueError("Those margins would remove almost the whole page.")
    with fitz.open(stream=pdf_bytes, filetype="pdf") as document:
        targets = pages if pages is not None else range(document.page_count)
        for index in targets:
            page = document[index]
            visible = page.rect
            keep = fitz.Rect(visible.x0 + visible.width * left, visible.y0 + visible.height * top,
                             visible.x1 - visible.width * right, visible.y1 - visible.height * bottom)
            new_box = _visible_to_unrotated(page, keep) & page.mediabox
            page.set_cropbox(new_box)
        return document.tobytes(garbage=3, deflate=True)


def compress_pdf(pdf_bytes: bytes, strength: str = "Balanced") -> tuple[bytes, str]:
    """Returns (bytes, method). Never returns a bigger file than the original."""
    setting = {"Light": "/printer", "Balanced": "/ebook", "Smallest": "/screen"}.get(strength, "/ebook")
    candidates: list[tuple[bytes, str]] = []
    if shutil.which("gs"):
        with tempfile.TemporaryDirectory() as tmp:
            src, dst = Path(tmp) / "in.pdf", Path(tmp) / "out.pdf"
            src.write_bytes(pdf_bytes)
            command = ["gs", "-sDEVICE=pdfwrite", "-dCompatibilityLevel=1.6", f"-dPDFSETTINGS={setting}",
                       "-dNOPAUSE", "-dQUIET", "-dBATCH", "-dSAFER", f"-sOutputFile={dst}", str(src)]
            completed = subprocess.run(command, capture_output=True, text=True, timeout=600)
            if completed.returncode == 0 and dst.exists() and dst.stat().st_size > 0:
                candidates.append((dst.read_bytes(), "images resampled"))
    try:
        with fitz.open(stream=pdf_bytes, filetype="pdf") as document:
            candidates.append((document.tobytes(garbage=4, deflate=True, clean=True), "structure cleaned"))
    except Exception:
        pass
    best, method = pdf_bytes, "already as small as it gets"
    for data, how in candidates:
        if len(data) < len(best):
            best, method = data, how
    return best, method


def is_encrypted(pdf_bytes: bytes) -> bool:
    with fitz.open(stream=pdf_bytes, filetype="pdf") as document:
        return bool(document.needs_pass or document.is_encrypted)


def protect_pdf(pdf_bytes: bytes, password: str, allow_print: bool = True, allow_copy: bool = False) -> bytes:
    if len(password) < 4:
        raise ValueError("Use a password with at least 4 characters.")
    with fitz.open(stream=pdf_bytes, filetype="pdf") as document:
        if document.needs_pass:
            raise ValueError("This PDF already has a password. Remove it first.")
        permissions = int(fitz.PDF_PERM_ACCESSIBILITY)
        if allow_print:
            permissions |= int(fitz.PDF_PERM_PRINT) | int(fitz.PDF_PERM_PRINT_HQ)
        if allow_copy:
            permissions |= int(fitz.PDF_PERM_COPY)
        return document.tobytes(encryption=fitz.PDF_ENCRYPT_AES_256, user_pw=password,
                                owner_pw=password + "_owner", permissions=permissions, garbage=3, deflate=True)


def unlock_pdf(pdf_bytes: bytes, password: str) -> bytes:
    with fitz.open(stream=pdf_bytes, filetype="pdf") as document:
        if document.needs_pass:
            if not document.authenticate(password):
                raise ValueError("That password is not correct.")
        elif not document.is_encrypted:
            raise ValueError("This PDF is not password-protected.")
        return document.tobytes(encryption=fitz.PDF_ENCRYPT_NONE, garbage=3, deflate=True)


def _hex_to_rgb(color: str) -> tuple[float, float, float]:
    color = color.lstrip("#")
    return tuple(int(color[i:i + 2], 16) / 255 for i in (0, 2, 4))


def stamp_rect(page, x: float, y: float, width: float, height_ratio: float):
    """Visible-space rect from fractions (x, y = top-left, width = share of page width)."""
    visible = page.rect
    w = visible.width * width
    h = w * height_ratio
    x0 = visible.x0 + visible.width * x
    y0 = visible.y0 + visible.height * y
    return fitz.Rect(x0, y0, min(x0 + w, visible.x1), min(y0 + h, visible.y1))


def add_stamp(pdf_bytes: bytes, page_index: int, kind: str, x: float, y: float, width: float,
              text: str = "", image_bytes: bytes | None = None, color: str = "#1F2937",
              all_pages: bool = False) -> bytes:
    """kind: 'image' (signature picture), 'signature' (typed), 'text', 'stamp' (boxed)."""
    with fitz.open(stream=pdf_bytes, filetype="pdf") as document:
        if document.needs_pass:
            raise ValueError("This PDF is password-protected. Unlock it first.")
        targets = range(document.page_count) if all_pages else [page_index]
        rgb = _hex_to_rgb(color)
        for index in targets:
            page = document[index]
            if kind == "image":
                if not image_bytes:
                    raise ValueError("Upload a signature image first.")
                png = _signature_png(image_bytes)
                from PIL import Image

                with Image.open(io.BytesIO(png)) as im:
                    ratio = im.height / max(im.width, 1)
                visible = stamp_rect(page, x, y, width, ratio)
                page.insert_image(_visible_to_unrotated(page, visible), stream=png, rotate=page.rotation, keep_proportion=True)
                continue
            if not text.strip():
                raise ValueError("Type the text to add first.")
            if kind == "signature":
                fontname, ratio = "tiit", 0.28
            elif kind == "stamp":
                fontname, ratio = "hebo", 0.32
            else:
                fontname, ratio = "helv", 0.12 * max(1, text.count("\n") + 1)
            visible = stamp_rect(page, x, y, width, ratio)
            target = _visible_to_unrotated(page, visible)
            fontsize = max(6.0, min(visible.height * (0.42 if kind == "stamp" else 0.7), 72.0))
            if kind == "text":
                fontsize = max(6.0, min(visible.height / max(1, text.count("\n") + 1) * 0.75, 48.0))
            if kind == "stamp":
                page.draw_rect(target, color=rgb, width=2.2, overlay=True)
            for _ in range(12):  # shrink until the text fits the box
                inset = target + (4, 2, -4, -2) if kind == "stamp" else target
                left = page.insert_textbox(inset, text, fontname=fontname, fontsize=fontsize, color=rgb,
                                           align=1 if kind == "stamp" else 0, rotate=page.rotation)
                if left >= 0:
                    break
                fontsize *= 0.85
        return document.tobytes(garbage=3, deflate=True)


# ---------------------------------------------------------------- fill & sign

_WIDGET_KINDS = {
    "Text": "text", "CheckBox": "checkbox", "RadioButton": "radio", "ComboBox": "choice",
    "ListBox": "choice", "Signature": "signature", "Button": "button",
}


def _pretty_field_name(name: str) -> str:
    import re

    tail = name.split(".")[-1]
    tail = re.sub(r"\[\d+\]$", "", tail)
    tail = re.sub(r"([a-z])([A-Z])", r"\1 \2", tail).replace("_", " ").strip()
    return tail[:1].upper() + tail[1:] if tail else name


def list_form_fields(pdf_bytes: bytes) -> list[dict]:
    """Fillable fields, one entry per field name (radio groups merged), in page order."""
    fields: dict[str, dict] = {}
    with fitz.open(stream=pdf_bytes, filetype="pdf") as document:
        if document.needs_pass:
            raise ValueError("This PDF is password-protected. Unlock it first.")
        for page in document:
            for widget in page.widgets() or []:
                kind = _WIDGET_KINDS.get(widget.field_type_string, "other")
                if kind in ("button", "other"):
                    continue
                name = widget.field_name or f"field_{len(fields) + 1}"
                rect = widget.rect
                pw, ph = page.rect.width or 1, page.rect.height or 1
                entry = fields.get(name)
                if entry is None:
                    label = (widget.field_label or "").strip() or _pretty_field_name(name)
                    entry = {
                        "name": name, "label": label, "kind": kind, "page": page.number,
                        "value": widget.field_value, "options": [], "multiline": False,
                        "box": (rect.x0 / pw, rect.y0 / ph, rect.x1 / pw, rect.y1 / ph),
                        "read_only": bool(widget.field_flags & 1),
                    }
                    fields[name] = entry
                if kind == "text":
                    entry["multiline"] = bool(widget.field_flags & 4096)
                elif kind == "choice":
                    entry["options"] = [o if isinstance(o, str) else o[-1] for o in (widget.choice_values or [])]
                elif kind == "radio":
                    state = widget.on_state()
                    if state and state not in entry["options"]:
                        entry["options"].append(state)
                    if widget.field_value and widget.field_value not in ("Off", False):
                        entry["value"] = widget.field_value
                elif kind == "checkbox":
                    entry["value"] = widget.field_value not in (None, "", "Off", False)
    return list(fields.values())


def _pdf_name(state: str) -> str:
    return "/" + "".join(ch if ch.isalnum() or ch in "-_." else "#%02X" % ord(ch) for ch in str(state))


def _set_radio_kid(document, widget, value) -> None:
    """Select or clear one radio button by writing /AS on the kid and /V on the group."""
    state = widget.on_state()
    chosen = bool(value) and state == value
    document.xref_set_key(widget.xref, "AS", _pdf_name(state) if chosen else "/Off")
    kind, parent = document.xref_get_key(widget.xref, "Parent")
    target = int(parent.split()[0]) if kind == "xref" else widget.xref
    if chosen:
        document.xref_set_key(target, "V", _pdf_name(state))
    elif not value:
        document.xref_set_key(target, "V", "/Off")


def fill_form(pdf_bytes: bytes, values: dict, flatten: bool = True) -> tuple[bytes, bool]:
    """Fill fields by name. Returns (pdf, flattened)."""
    with fitz.open(stream=pdf_bytes, filetype="pdf") as document:
        if document.needs_pass:
            raise ValueError("This PDF is password-protected. Unlock it first.")
        for page in document:
            for widget in page.widgets() or []:
                name = widget.field_name
                if name not in values:
                    continue
                kind = _WIDGET_KINDS.get(widget.field_type_string, "other")
                value = values[name]
                if kind == "text":
                    widget.field_value = "" if value is None else str(value)
                elif kind == "choice":
                    widget.field_value = "" if value is None else str(value)
                elif kind == "checkbox":
                    widget.field_value = widget.on_state() if value else "Off"
                elif kind == "radio":
                    _set_radio_kid(document, widget, value)
                    continue
                else:
                    continue
                widget.update()
        flattened = False
        if flatten and hasattr(document, "bake"):
            document.bake(annots=True, widgets=True)
            flattened = True
        return document.tobytes(garbage=3, deflate=True), flattened


def add_text_items(pdf_bytes: bytes, items: list[dict]) -> bytes:
    """Type plain text onto pages: items of {page (0-based), x, y (fractions, top-left), text, size}."""
    with fitz.open(stream=pdf_bytes, filetype="pdf") as document:
        for item in items:
            text = str(item.get("text") or "").strip()
            if not text or not (0 <= item["page"] < document.page_count):
                continue
            page = document[item["page"]]
            visible = page.rect
            size = float(item.get("size") or 11)
            point = fitz.Point(visible.x0 + visible.width * item["x"],
                               visible.y0 + visible.height * item["y"] + size)
            point = point * page.derotation_matrix
            page.insert_text(point, text, fontname="helv", fontsize=size, color=(0.05, 0.08, 0.2),
                             rotate=page.rotation)
        return document.tobytes(garbage=3, deflate=True)


# ---------------------------------------------------------------- redact

def _luhn_ok(digits: str) -> bool:
    total, flip = 0, False
    for ch in reversed(digits):
        n = int(ch)
        if flip:
            n = n * 2 - 9 if n > 4 else n * 2
        total += n
        flip = not flip
    return total % 10 == 0


SENSITIVE_KINDS = ["Bank account #", "Routing #", "SSN", "EIN / Tax ID", "Card #", "Email", "Phone"]


def find_sensitive(pdf_bytes: bytes, kinds: list[str] | None = None) -> list[dict]:
    """Find likely sensitive values in the text layer. Returns [{page, kind, text}]."""
    import re

    kinds = kinds or SENSITIVE_KINDS
    patterns = {
        "Bank account #": re.compile(r"(?i)\b(?:bank\s+)?(?:account|acct)\.?\s*(?:#|no\.?|number)?\s*[:#]?\s*([0-9][0-9 \-]{4,18}[0-9])"),
        "Routing #": re.compile(r"(?i)\b(?:routing|aba|rtn)\.?\s*(?:#|no\.?|number)?\s*[:#]?\s*([0-9]{9})\b"),
        "SSN": re.compile(r"\b(\d{3}-\d{2}-\d{4})\b"),
        "EIN / Tax ID": re.compile(r"\b(\d{2}-\d{7})\b"),
        "Card #": re.compile(r"\b((?:\d[ \-]?){12,18}\d)\b"),
        "Email": re.compile(r"\b([A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,})\b"),
        "Phone": re.compile(r"(\(?\b\d{3}\)?[ .\-]\d{3}[ .\-]\d{4}\b)"),
    }
    found, seen = [], set()
    with fitz.open(stream=pdf_bytes, filetype="pdf") as document:
        for page in document:
            text = page.get_text("text")
            for kind in kinds:
                for match in patterns[kind].finditer(text):
                    value = match.group(1).strip()
                    if kind == "Card #":
                        digits = re.sub(r"\D", "", value)
                        if not (13 <= len(digits) <= 19 and _luhn_ok(digits)):
                            continue
                    key = (page.number, value)
                    if key in seen:
                        continue
                    seen.add(key)
                    found.append({"page": page.number, "kind": kind, "text": value})
    return found


def _redaction_rects(document, terms: list[str], areas: list[dict]) -> dict[int, list]:
    rects: dict[int, list] = {}
    clean_terms = [t.strip() for t in terms if t and t.strip()]
    for page in document:
        found = []
        for term in clean_terms:
            found.extend(page.search_for(term))
        for area in areas:
            if area["page"] != page.number:
                continue
            v = page.rect
            r = fitz.Rect(v.x0 + v.width * area["x0"], v.y0 + v.height * area["y0"],
                          v.x0 + v.width * area["x1"], v.y0 + v.height * area["y1"])
            if r.is_valid and not r.is_empty:
                found.append(r * page.derotation_matrix)
        if found:
            rects[page.number] = found
    return rects


def redaction_preview_png(pdf_bytes: bytes, page_index: int, terms: list[str], areas: list[dict],
                          scale: float = 1.2) -> tuple[bytes, int]:
    """Page image with the boxes that would be removed outlined in red."""
    with fitz.open(stream=pdf_bytes, filetype="pdf") as document:
        rects = _redaction_rects(document, terms, areas).get(page_index, [])
        page = document[page_index]
        for rect in rects:
            page.draw_rect(rect, color=(0.86, 0.15, 0.15), fill=(0.86, 0.15, 0.15), fill_opacity=0.35,
                           width=1.5, overlay=True)
        pix = page.get_pixmap(matrix=fitz.Matrix(scale, scale), alpha=False)
        return pix.tobytes("png"), len(rects)


def redact_pdf(pdf_bytes: bytes, terms: list[str], areas: list[dict], label: str = "") -> dict:
    """Permanently remove text, image pixels and vector art under each box; scrub metadata."""
    with fitz.open(stream=pdf_bytes, filetype="pdf") as document:
        if document.needs_pass:
            raise ValueError("This PDF is password-protected. Unlock it first.")
        rects = _redaction_rects(document, terms, areas)
        boxes = 0
        for page_number, page_rects in rects.items():
            page = document[page_number]
            for rect in page_rects:
                page.add_redact_annot(rect, text=label or None, fontname="helv", fontsize=7,
                                      fill=(0, 0, 0), text_color=(1, 1, 1))
                boxes += 1
            page.apply_redactions(images=getattr(fitz, "PDF_REDACT_IMAGE_PIXELS", 2))
        try:
            document.scrub(attached_files=True, clean_pages=True, embedded_files=True, hidden_text=False,
                           javascript=True, metadata=True, redactions=False, redact_images=0,
                           remove_links=False, reset_fields=False, reset_responses=True,
                           thumbnails=True, xml_metadata=True)
        except Exception:
            document.set_metadata({})
        output = document.tobytes(garbage=4, deflate=True, clean=True)
    leftover = []
    with fitz.open(stream=output, filetype="pdf") as check:
        all_text = " ".join(page.get_text("text") for page in check).lower()
        for term in {t.strip() for t in terms if t and t.strip()}:
            if term.lower() in all_text:
                leftover.append(term)
    return {"pdf": output, "boxes": boxes, "pages": len(rects), "leftover": leftover}


def ensure_text_layer(pdf_bytes: bytes, languages: list[str] | None = None) -> tuple[bytes, bool]:
    """Add an OCR text layer when the PDF has (almost) no text. Returns (pdf, ocr_used)."""
    with tempfile.TemporaryDirectory() as work:
        src = Path(work) / "in.pdf"
        dst = Path(work) / "out.pdf"
        src.write_bytes(pdf_bytes)
        if has_searchable_text(str(src), minimum_chars=40):
            return pdf_bytes, False
        run_ocr(str(src), str(dst), languages, deskew=False, rotate=True, force=False)
        return dst.read_bytes(), True


# ---------------------------------------------------------------- compare

def _words(pdf_bytes: bytes) -> list[dict]:
    """All words in reading order with page number and position."""
    out = []
    with fitz.open(stream=pdf_bytes, filetype="pdf") as document:
        if document.needs_pass:
            raise ValueError("This PDF is password-protected. Unlock it first.")
        for page in document:
            for x0, y0, x1, y1, text, block, line, word in page.get_text("words", sort=True):
                if text.strip():
                    out.append({"page": page.number, "rect": (x0, y0, x1, y1), "text": text})
    return out


def _norm(text: str, loose: bool) -> str:
    import re

    if not loose:
        return text
    return re.sub(r"[^\w$%./-]", "", text.lower())


def _has_number(text: str) -> bool:
    return any(ch.isdigit() for ch in text)


def _mark(pdf_bytes: bytes, marks: dict[int, list], color: tuple[float, float, float]) -> bytes:
    with fitz.open(stream=pdf_bytes, filetype="pdf") as document:
        for page_number, rects in marks.items():
            page = document[page_number]
            for rect in rects:
                annot = page.add_highlight_annot(fitz.Rect(rect))
                annot.set_colors(stroke=color)
                annot.set_opacity(0.45)
                annot.update()
        return document.tobytes(garbage=3, deflate=True)


def compare_pdfs(old_bytes: bytes, new_bytes: bytes, loose: bool = False, max_words: int = 80000) -> dict:
    """Word-level comparison of two PDFs (text layer). Returns highlighted copies and a change list."""
    import difflib

    old_words, new_words = _words(old_bytes), _words(new_bytes)
    if len(old_words) + len(new_words) > max_words:
        raise ValueError("These PDFs are too long to compare here. Split them into smaller parts first.")
    a = [_norm(w["text"], loose) for w in old_words]
    b = [_norm(w["text"], loose) for w in new_words]
    matcher = difflib.SequenceMatcher(None, a, b, autojunk=False)

    changes = []
    old_marks: dict[int, list] = {}
    new_marks: dict[int, list] = {}
    added = removed = 0
    for tag, i1, i2, j1, j2 in matcher.get_opcodes():
        if tag == "equal":
            continue
        before = " ".join(w["text"] for w in old_words[i1:i2])
        after = " ".join(w["text"] for w in new_words[j1:j2])
        for w in old_words[i1:i2]:
            old_marks.setdefault(w["page"], []).append(w["rect"])
        for w in new_words[j1:j2]:
            new_marks.setdefault(w["page"], []).append(w["rect"])
        removed += i2 - i1
        added += j2 - j1
        kind = {"replace": "Changed", "delete": "Removed", "insert": "Added"}[tag]
        context = " ".join(w["text"] for w in new_words[max(0, j1 - 4):j1]) or \
            " ".join(w["text"] for w in old_words[max(0, i1 - 4):i1])
        page_new = new_words[j1]["page"] + 1 if j1 < len(new_words) else (new_words[-1]["page"] + 1 if new_words else None)
        page_old = old_words[i1]["page"] + 1 if i1 < len(old_words) else (old_words[-1]["page"] + 1 if old_words else None)
        changes.append({
            "type": kind, "before": before, "after": after, "context": context,
            "page_old": page_old, "page_new": page_new,
            "numbers": _has_number(before) or _has_number(after),
        })

    similarity = round(matcher.ratio() * 100, 1) if (a or b) else 100.0
    return {
        "changes": changes,
        "added_words": added,
        "removed_words": removed,
        "similarity": similarity,
        "old_marked": _mark(old_bytes, old_marks, (0.94, 0.27, 0.27)) if old_marks else old_bytes,
        "new_marked": _mark(new_bytes, new_marks, (0.13, 0.77, 0.37)) if new_marks else new_bytes,
        "old_words": len(old_words),
        "new_words": len(new_words),
    }


def changes_csv(changes: list[dict]) -> bytes:
    import csv

    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow(["#", "Type", "Before (original)", "After (revised)", "Page (original)", "Page (revised)", "Has numbers"])
    for index, change in enumerate(changes, start=1):
        writer.writerow([index, change["type"], change["before"], change["after"], change["page_old"],
                         change["page_new"], "yes" if change["numbers"] else ""])
    return buffer.getvalue().encode("utf-8-sig")
