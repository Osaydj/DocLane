# DocLane

PDF and OCR tools for trucking back offices, and anyone stuck with read-only PDFs.

DocLane started as RC Rescue: some brokers send rate confirmations as screenshots, scans or image-only PDFs. A person can read them, but AI and document automation see little or no text. DocLane adds the missing text layer and now covers the wider set of PDF jobs around it.

## Live tools

| Tool | What it does |
| --- | --- |
| Make PDF searchable | Adds an invisible OCR text layer; the page looks the same. Language choice, straighten and auto-rotate options. |
| Batch OCR | Up to 10 PDFs (150 MB) at once, one .zip back with a report. |
| Image to text | JPG, PNG, TIFF, BMP, WebP to text, or to one searchable PDF. |
| Area OCR | Set a box on a page and read only that part. |
| Extract RC data | Pulls common rate confirmation fields to CSV/JSON for checking. |
| PDF to Word | Editable .docx; runs OCR first for scanned PDFs. |
| PDF to Excel | Detected tables to .xlsx (one sheet per table) or CSV. |
| Merge PDFs | Combine files in the order you set. |
| Split & extract pages | By page ranges, one file per page, or chosen pages into one file. |
| Reorder & rotate | Rotate, reorder or remove pages from a page table with thumbnails. |
| Crop pages | Trim edges on every page or one page, with a live preview. |
| Compress PDF | Ghostscript image resampling (Light, Balanced, Smallest); never returns a larger file. |
| Add a password | AES-256 encryption with print and copy permissions. |
| Remove a password | Saves an unlocked copy when you know the password (no cracking). |
| Sign & stamp | Signature image, typed signature, text, or RECEIVED / PAID style stamps. Visual only, not a certified digital signature. |
| Fill & sign forms | Fill fillable PDF fields (text, checkboxes, choices), type onto flat or scanned forms, sign, and flatten so answers are locked. |
| Redact | Finds bank account, routing, SSN, EIN and card numbers (or anything you type), then permanently deletes the text and image pixels under each box and clears metadata. Works on scans via OCR. |

OCR languages installed by default: English, Spanish, French, German, Portuguese and Italian. Add more `tesseract-ocr-<code>` lines to `packages.txt`.

## Privacy

Uploads are processed in temporary storage and are not written to any database or document store. Originals are never changed.

## Stack

Python, Streamlit, OCRmyPDF, Tesseract OCR, Ghostscript, PyMuPDF, pypdf, pdf2docx, python-docx, openpyxl, Pillow.

## Files

- `app.py`: the Streamlit interface
- `core.py`: OCR, conversion and readability helpers (no Streamlit)
- `rc_fields.py`: rate confirmation field matching

## Developer

Developed by Osayd Jahanzeb. Built for trucking companies handling read-only PDFs.

## License

Copyright (c) 2026 Osayd Jahanzeb. All rights reserved.

The source code is public for viewing only; it is not open source. You may use the free hosted app at [doclane.streamlit.app](https://doclane.streamlit.app), but copying, modifying, redistributing or self-hosting the code requires written permission. See [LICENSE](LICENSE).
