from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from cv_reader import (
    clean_for_model,
    extract_candidate_signals,
    extract_document,
    merge_documents,
    save_upload_to_temp,
)


class ParsedDocumentResponse(BaseModel):
    file_name: str
    file_type: str
    extraction_method: str
    page_count: int | None
    text: str
    cleaned_text: str
    detected_skills: list[str]
    detected_certifications: list[str]
    warnings: list[str]


class ParsedCandidateResponse(BaseModel):
    cv: ParsedDocumentResponse
    certificates: list[ParsedDocumentResponse]
    combined_text: str
    combined_cleaned_text: str
    detected_skills: list[str]
    detected_certifications: list[str]
    note: str


app = FastAPI(
    title="YourPath CV Reader API",
    description=(
        "Extracts text from CV and certificate files. This service is only for "
        "input reading/preprocessing; the SKKNI level model runs separately."
    ),
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:3000",
        "http://127.0.0.1:3000",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
def health_check() -> dict[str, str]:
    return {"message": "YourPath CV Reader API is running"}


@app.post("/read-cv", response_model=ParsedCandidateResponse)
async def read_cv(
    cv_file: UploadFile = File(...),
    certificate_files: list[UploadFile] | None = File(default=None),
) -> ParsedCandidateResponse:
    temp_paths: list[Path] = []

    try:
        cv_path = await save_upload_to_temp(cv_file)
        temp_paths.append(cv_path)
        cv_doc = extract_document(cv_path, cv_file.filename)

        certificate_docs = []
        for certificate_file in certificate_files or []:
            cert_path = await save_upload_to_temp(certificate_file)
            temp_paths.append(cert_path)
            certificate_docs.append(extract_document(cert_path, certificate_file.filename))

        all_docs = [cv_doc, *certificate_docs]
        combined_text = merge_documents(all_docs)
        signals = extract_candidate_signals(combined_text)

        return ParsedCandidateResponse(
            cv=to_response(cv_doc),
            certificates=[to_response(document) for document in certificate_docs],
            combined_text=combined_text,
            combined_cleaned_text=clean_for_model(combined_text),
            detected_skills=signals["detected_skills"],
            detected_certifications=signals["detected_certifications"],
            note=(
                "OCR/text extraction only. This endpoint does not predict, decide, "
                "or validate SKKNI/KKNI level."
            ),
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    finally:
        for path in temp_paths:
            try:
                path.unlink(missing_ok=True)
            except OSError:
                pass


def to_response(document) -> ParsedDocumentResponse:
    signals = extract_candidate_signals(document.text)
    return ParsedDocumentResponse(
        file_name=document.file_name,
        file_type=document.file_type,
        extraction_method=document.extraction_method,
        page_count=document.page_count,
        text=document.text,
        cleaned_text=clean_for_model(document.text),
        detected_skills=signals["detected_skills"],
        detected_certifications=signals["detected_certifications"],
        warnings=document.warnings or [],
    )
