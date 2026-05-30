from __future__ import annotations

import base64
import io
import os
import re
from dataclasses import dataclass
from pathlib import Path
from tempfile import NamedTemporaryFile
from typing import Iterable

import fitz
import pytesseract
from docx import Document
from fastapi import UploadFile
from PIL import Image


SUPPORTED_EXTENSIONS = {".pdf", ".docx", ".txt", ".png", ".jpg", ".jpeg", ".webp"}
MIN_TEXT_CHARS_PER_PAGE = 40


@dataclass
class ExtractedDocument:
    file_name: str
    file_type: str
    extraction_method: str
    text: str
    page_count: int | None = None
    warnings: list[str] | None = None


def normalize_text(text: str) -> str:
    text = text.replace("\x00", " ")
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def clean_for_model(text: str) -> str:
    text = normalize_text(text).lower()
    text = text.replace("machine-learning", "machine learning")
    text = text.replace("deep-learning", "deep learning")
    text = re.sub(r"\bml\b", " machine learning ", text)
    text = re.sub(r"\bai\b", " artificial intelligence ", text)
    text = re.sub(r"[^a-z0-9+#.\n ]", " ", text)
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


async def save_upload_to_temp(upload: UploadFile) -> Path:
    suffix = Path(upload.filename or "").suffix.lower()
    if suffix not in SUPPORTED_EXTENSIONS:
        allowed = ", ".join(sorted(SUPPORTED_EXTENSIONS))
        raise ValueError(f"Unsupported file type '{suffix}'. Allowed: {allowed}")

    with NamedTemporaryFile(delete=False, suffix=suffix) as temp_file:
        content = await upload.read()
        temp_file.write(content)
        return Path(temp_file.name)


def extract_document(path: Path, original_name: str | None = None) -> ExtractedDocument:
    suffix = path.suffix.lower()
    file_name = original_name or path.name

    if suffix == ".pdf":
        return extract_pdf(path, file_name)
    if suffix == ".docx":
        return extract_docx(path, file_name)
    if suffix == ".txt":
        return extract_txt(path, file_name)
    if suffix in {".png", ".jpg", ".jpeg", ".webp"}:
        return extract_image(path, file_name)

    raise ValueError(f"Unsupported file type '{suffix}'")


def extract_txt(path: Path, file_name: str) -> ExtractedDocument:
    text = path.read_text(encoding="utf-8", errors="ignore")
    return ExtractedDocument(
        file_name=file_name,
        file_type="txt",
        extraction_method="text",
        text=normalize_text(text),
        page_count=None,
        warnings=[],
    )


def extract_docx(path: Path, file_name: str) -> ExtractedDocument:
    document = Document(str(path))
    paragraphs = [paragraph.text for paragraph in document.paragraphs if paragraph.text]
    table_text = []
    for table in document.tables:
        for row in table.rows:
            table_text.append(" | ".join(cell.text for cell in row.cells if cell.text))

    text = "\n".join(paragraphs + table_text)
    return ExtractedDocument(
        file_name=file_name,
        file_type="docx",
        extraction_method="docx-text",
        text=normalize_text(text),
        page_count=None,
        warnings=[],
    )


def extract_pdf(path: Path, file_name: str) -> ExtractedDocument:
    warnings: list[str] = []
    method_parts = ["pdf-text"]
    page_texts: list[str] = []

    with fitz.open(path) as document:
        for page_index, page in enumerate(document):
            embedded_text = normalize_text(page.get_text("text"))

            if len(embedded_text) >= MIN_TEXT_CHARS_PER_PAGE:
                page_texts.append(embedded_text)
                continue

            ocr_text = ocr_pdf_page(page, page_index, warnings)
            if ocr_text:
                method_parts.append("ocr")
                page_texts.append(ocr_text)
            elif embedded_text:
                page_texts.append(embedded_text)
            else:
                warnings.append(f"Page {page_index + 1}: no readable text detected.")

        page_count = document.page_count

    method = "+".join(dict.fromkeys(method_parts))
    return ExtractedDocument(
        file_name=file_name,
        file_type="pdf",
        extraction_method=method,
        text=normalize_text("\n\n".join(page_texts)),
        page_count=page_count,
        warnings=warnings,
    )


def extract_image(path: Path, file_name: str) -> ExtractedDocument:
    warnings: list[str] = []
    image = Image.open(path)
    text = run_ocr(image, warnings=warnings, page_label=file_name)
    return ExtractedDocument(
        file_name=file_name,
        file_type=path.suffix.lower().replace(".", ""),
        extraction_method=current_ocr_provider(),
        text=normalize_text(text),
        page_count=1,
        warnings=warnings,
    )


def ocr_pdf_page(page: fitz.Page, page_index: int, warnings: list[str]) -> str:
    pixmap = page.get_pixmap(matrix=fitz.Matrix(2, 2), alpha=False)
    image = Image.open(io.BytesIO(pixmap.tobytes("png")))
    return run_ocr(image, warnings=warnings, page_label=f"Page {page_index + 1}")


def current_ocr_provider() -> str:
    return os.getenv("OCR_PROVIDER", "local").strip().lower()


def run_ocr(image: Image.Image, warnings: list[str], page_label: str) -> str:
    provider = current_ocr_provider()

    if provider == "gemini":
        text = run_gemini_ocr(image, warnings, page_label)
        if text:
            return text
        warnings.append(f"{page_label}: Gemini OCR unavailable, falling back to local OCR.")

    return run_local_ocr(image, warnings, page_label)


def run_local_ocr(image: Image.Image, warnings: list[str], page_label: str) -> str:
    tesseract_cmd = os.getenv("TESSERACT_CMD")
    if tesseract_cmd:
        pytesseract.pytesseract.tesseract_cmd = tesseract_cmd

    try:
        return normalize_text(pytesseract.image_to_string(image, lang="eng+ind"))
    except Exception as exc:
        warnings.append(f"{page_label}: local OCR failed ({exc}).")
        return ""


def run_gemini_ocr(image: Image.Image, warnings: list[str], page_label: str) -> str:
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        warnings.append(f"{page_label}: GEMINI_API_KEY is not configured.")
        return ""

    try:
        import google.generativeai as genai

        genai.configure(api_key=api_key)
        model = genai.GenerativeModel("gemini-1.5-flash")

        buffer = io.BytesIO()
        image.save(buffer, format="PNG")
        encoded = base64.b64encode(buffer.getvalue()).decode("utf-8")

        response = model.generate_content(
            [
                {
                    "mime_type": "image/png",
                    "data": encoded,
                },
                (
                    "Extract the readable CV or certificate text from this image. "
                    "Return only the extracted text. Do not infer SKKNI level, "
                    "do not score the candidate, and do not add recommendations."
                ),
            ]
        )
        return normalize_text(response.text or "")
    except Exception as exc:
        warnings.append(f"{page_label}: Gemini OCR failed ({exc}).")
        return ""


def merge_documents(documents: Iterable[ExtractedDocument]) -> str:
    chunks = []
    for document in documents:
        if document.text:
            chunks.append(f"--- {document.file_name} ---\n{document.text}")
    return normalize_text("\n\n".join(chunks))


def extract_candidate_signals(text: str) -> dict[str, list[str]]:
    cleaned = clean_for_model(text)
    skill_patterns = {
        "python": r"\bpython\b",
        "tensorflow": r"\btensorflow\b|\bkeras\b",
        "machine learning": r"\bmachine learning\b",
        "deep learning": r"\bdeep learning\b|neural network",
        "nlp": r"\bnlp\b|natural language processing",
        "computer vision": r"computer vision|image classification|object detection",
        "sql": r"\bsql\b",
        "cloud": r"\bcloud\b|aws|gcp|google cloud|azure",
        "mlops": r"\bmlops\b|model deployment|model monitoring|pipeline",
    }

    skills = [name for name, pattern in skill_patterns.items() if re.search(pattern, cleaned)]
    certificate_names = []
    for line in normalize_text(text).lower().splitlines():
        if not re.search(r"\b(certificate|certification|certified)\b", line):
            continue
        if "candidate" in line:
            continue
        compact_line = re.sub(r"[^a-z0-9 .+#-]", " ", line)
        compact_line = re.sub(r"\s+", " ", compact_line).strip(" .-")
        if 2 <= len(compact_line.split()) <= 12:
            certificate_names.append(compact_line)

    return {
        "detected_skills": skills,
        "detected_certifications": sorted(set(certificate_names))[:10],
    }
