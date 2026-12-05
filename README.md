<p align="center">
  <a href="https://doclane.streamlit.app">
    <img src="docs/img/banner.png" alt="DocLane: You can read it. Your automation can't." width="100%">
  </a>
</p>

<p align="center">
  <a href="https://doclane.streamlit.app"><img alt="Live app" src="https://img.shields.io/badge/live%20app-doclane.streamlit.app-2F5BFF?style=for-the-badge&logo=streamlit&logoColor=white"></a>
  <img alt="18 tools" src="https://img.shields.io/badge/tools-18-111827?style=for-the-badge">
  <img alt="Nothing saved" src="https://img.shields.io/badge/files-never%20saved-16A34A?style=for-the-badge">
</p>

<p align="center">
  <img alt="Python" src="https://img.shields.io/badge/Python-3776AB?logo=python&logoColor=white">
  <img alt="Streamlit" src="https://img.shields.io/badge/Streamlit-FF4B4B?logo=streamlit&logoColor=white">
  <img alt="Tesseract OCR" src="https://img.shields.io/badge/Tesseract-OCR-5A5A5A">
  <img alt="PyMuPDF" src="https://img.shields.io/badge/PyMuPDF-PDF%20engine-0F766E">
  <img alt="License" src="https://img.shields.io/badge/license-all%20rights%20reserved-lightgrey">
</p>

<h3 align="center">
  <a href="https://doclane.streamlit.app">Try it live</a> ·
  <a href="#-what-it-does">Features</a> ·
  <a href="#-see-it-in-action">Screenshots</a> ·
  <a href="#-privacy">Privacy</a>
</h3>

---

## The problem

Brokers send rate confirmations, BOLs and PODs as **scans, phone photos and image-only PDFs**. A person can read them. Search bars, TMS imports and AI automation see **nothing**, so someone retypes load numbers and rates by hand.

**DocLane fixes the document first.** It adds the missing text layer, pulls out the data, and handles the rest of the PDF busywork a back office does every day, all in the browser with nothing to install.

<p align="center">
  <img src="docs/img/before-after.gif" alt="Before and after: an image-only rate confirmation becomes searchable text" width="560">
  <br>
  <sub><b>Left:</b> after DocLane, real text you can search and copy. <b>Right:</b> the original scan, which automation can't read.</sub>
</p>

## ✨ What it does

<table>
  <tr>
    <td width="50%" valign="top">
      <h4>🔍 OCR</h4>
      <ul>
        <li><b>Make PDF searchable</b>: invisible text layer, page looks identical</li>
        <li><b>Batch OCR</b>: up to 10 PDFs, one .zip back with a report</li>
        <li><b>Image to text</b>: photos and screenshots to text or PDF</li>
        <li><b>Area OCR</b>: read just one box, like a rate or reference #</li>
        <li><b>Extract RC data</b>: load #, lanes, dates and rate to CSV/JSON</li>
      </ul>
    </td>
    <td width="50%" valign="top">
      <h4>🔁 Convert</h4>
      <ul>
        <li><b>PDF to Word</b>: editable .docx, even from scans</li>
        <li><b>PDF to Excel</b>: detected tables to .xlsx or CSV</li>
      </ul>
      <h4>📑 Organize</h4>
      <ul>
        <li><b>Compare PDFs</b>: spot every changed word, rate and date between two versions</li>
        <li><b>Merge</b> RC, BOL and POD into one file</li>
        <li><b>Split &amp; extract</b> pages by range</li>
        <li><b>Reorder &amp; rotate</b> with thumbnails</li>
        <li><b>Crop</b> fax borders with a live preview</li>
        <li><b>Compress</b> big scans for email and portals</li>
      </ul>
    </td>
  </tr>
  <tr>
    <td width="50%" valign="top">
      <h4>✍️ Fill &amp; sign</h4>
      <ul>
        <li><b>Fill &amp; sign forms</b>: W-9s, carrier packets, any PDF form, then lock the answers</li>
        <li><b>Sign &amp; stamp</b>: signature image, typed signature, or RECEIVED / PAID stamps</li>
      </ul>
    </td>
    <td width="50%" valign="top">
      <h4>🔒 Secure</h4>
      <ul>
        <li><b>Redact</b>: finds bank, routing, SSN, EIN and card numbers and truly deletes them</li>
        <li><b>Add a password</b>: AES-256 with print / copy permissions</li>
        <li><b>Remove a password</b> you already know</li>
      </ul>
    </td>
  </tr>
</table>

## 📸 See it in action

### Make any scan searchable
Upload a scanned or image-only PDF and get the same pages back with a real text layer, plus a readability score and a page-by-page report.

<p align="center"><img src="docs/img/ocr.png" alt="Make PDF searchable results with readability score" width="92%"></p>

### Catch the rate that quietly changed
Upload the original rate confirmation and the "updated" one. DocLane compares every word, highlights additions in green and removals in red side by side, and puts **changed numbers first**: rates, dates, detention, accessorials. Download both highlighted PDFs or a CSV change report. Scans work too.

<p align="center"><img src="docs/img/compare.png" alt="Compare two versions of a rate confirmation" width="92%"></p>

### Fill and sign carrier packets in minutes
DocLane finds every fillable field, labels it, and previews your answers live. Drop a typed or image signature on the line, then flatten the form so nothing can be changed.

<p align="center"><img src="docs/img/fill.png" alt="Fill and sign a carrier setup form" width="92%"></p>

### Redaction that actually removes the data
Most "redactions" are black boxes drawn over text that can still be copied. DocLane finds sensitive numbers automatically and **deletes the text and the image pixels underneath**, then checks the saved file to confirm nothing is left. Scanned pages work too.

<p align="center"><img src="docs/img/redact.png" alt="Redact bank account, routing, SSN, EIN and card numbers" width="92%"></p>

### 18 tools, one clean home page

<p align="center"><img src="docs/img/grid.png" alt="DocLane tool grid" width="92%"></p>

## 🔐 Privacy

Uploads are processed in temporary storage and are **never written to a database or document store**. Originals are never changed; every tool hands back a new file.

## 🧰 Built with

Python · Streamlit · OCRmyPDF · Tesseract OCR · Ghostscript · PyMuPDF · pypdf · pdf2docx · python-docx · openpyxl · Pillow

OCR languages: English, Spanish, French, German, Portuguese and Italian.

## 👤 Developer

Designed and built by **Osayd Jahanzeb** for trucking companies that deal with read-only PDFs every day.

<p align="center">
  <a href="https://doclane.streamlit.app"><b>→ Open DocLane</b></a>
</p>

## License

Copyright © 2026 Osayd Jahanzeb. All rights reserved.

The source code is public for viewing only; it is not open source. You're welcome to use the free hosted app at [doclane.streamlit.app](https://doclane.streamlit.app), but copying, modifying, redistributing or self-hosting the code requires written permission. See [LICENSE](LICENSE).
