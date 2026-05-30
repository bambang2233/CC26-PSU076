# React + TypeScript + Vite + shadcn/ui

This is a template for a new Vite project with React, TypeScript, and shadcn/ui.

## CV Reader API

The CV reader is a separate FastAPI preprocessing service in `api/`. It extracts
text from CV and certificate files before the trained TensorFlow SKKNI model
receives the text.

This service does not determine SKKNI/KKNI level and does not verify certificate
authenticity. OCR is only used for reading scanned documents.

Run the API:

```bash
cd api
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
uvicorn main:app --reload --port 8000
```

Open the API docs:

```text
http://127.0.0.1:8000/docs
```

Front-end environment:

```env
VITE_CV_READER_API_URL=http://127.0.0.1:8000
```

## Adding components

To add components to your app, run the following command:

```bash
npx shadcn@latest add button
```

This will place the ui components in the `src/components` directory.

## Using components

To use the components in your app, import them as follows:

```tsx
import { Button } from "@/components/ui/button"
```
