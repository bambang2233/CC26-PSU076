# YourPath CV Reader API

This service extracts readable text from CV and certificate uploads before the
separate SKKNI level model receives the text.

It is designed to stay aligned with the capstone playbook:

- It does not determine SKKNI/KKNI level.
- It does not verify certificate authenticity.
- Local/Gemini OCR is used only as preprocessing for scanned documents.
- The level prediction model remains the separate TensorFlow model built by the
  AI Engineer team.

## Run Locally

```bash
cd api
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
uvicorn main:app --reload --port 8000
```

Open:

```text
http://127.0.0.1:8000/docs
```

## OCR Modes

Default mode uses embedded PDF/DOCX text first and falls back to local
Tesseract OCR only for scanned/low-text pages.

```env
OCR_PROVIDER=local
TESSERACT_CMD=C:\Program Files\Tesseract-OCR\tesseract.exe
```

Optional Gemini OCR can be enabled for scanned pages:

```env
OCR_PROVIDER=gemini
GEMINI_API_KEY=your_key
```

Gemini must only extract text. It must not classify the candidate, decide SKKNI
level, or generate the final career recommendation.

## Endpoint

`POST /read-cv`

Form data:

- `cv_file`: required, PDF/DOCX/TXT/image
- `certificate_files`: optional list, PDF/DOCX/TXT/image

Response includes:

- raw extracted text
- cleaned text for the model
- detected skill hints
- detected certification text hints
- extraction warnings
