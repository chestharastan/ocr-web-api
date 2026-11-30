# ocr-web-api: Khmer OCR backend

FastAPI backend for the Khmer OCR web app ([ocr-web-ui](https://github.com/chestharastan/ocr-web-ui)).
Upload an image of a Khmer document, get back the recognised text, a preview image with the detected text boxes, and an editable Word (`.docx`) file. Every job is saved to a history you can reopen, edit and delete.

<!-- Add a screenshot here: uploaded page → detected boxes → extracted text -->
<!-- ![Demo](docs/demo.png) -->

## How it works

```
image ─► PaddleOCR detection (PP-OCRv4) ─► Khmer recognition model (custom-trained PP-OCR) ─► text lines ─► .docx + history (SQLite)
```

- **Detection:** PaddleOCR `ch_PP-OCRv4_det` finds the text lines.
- **Recognition:** a PaddleOCR recognition model trained on Khmer text, using the Khmer character dictionary in `app/artifacts/models/dict/`.
- **Output:** recognised lines are joined into plain text and written to a `.docx` with `python-docx`.
- **Storage:** job files go in `storage/jobs/`; history is kept in SQLite through SQLAlchemy.

OCR runs as a subprocess (`predict_system.py` from PaddleOCR) inside a thread pool, so the API stays responsive while a page is processed.

## API

All routes are under `/api/v1`.

| Method | Route | What it does |
|---|---|---|
| `GET` | `/health` | Health check |
| `POST` | `/ocr` | Upload an image (`multipart/form-data`, field `file`) and run OCR |
| `GET` | `/ocr/result/{job_id}/image?type=original\|processed` | Original image, or the image with detected boxes drawn on it |
| `GET` | `/ocr/result/{job_id}/docx` | Download the Word file for a job |
| `GET` | `/ocr/history` | List past jobs |
| `GET` | `/ocr/history/by-job/{job_id}` | One job's history entry |
| `PUT` | `/ocr/history/{id_or_job_id}` | Save edited text for a job |
| `DELETE` | `/ocr/history/{history_id}` | Delete a job |
| `POST` | `/files/upload` | Upload a file |
| `GET` | `/files/preview/{filename}` | Preview an uploaded file |

Interactive docs: `http://localhost:8000/docs` once the server is running.

## Setup

Requirements: Python 3.10+, a separate Python environment with [PaddleOCR](https://github.com/PaddlePaddle/PaddleOCR) installed, and a Khmer font (e.g. Noto Sans Khmer) for drawing results.

```bash
python -m venv .venv && source .venv/bin/activate
pip install fastapi "uvicorn[standard]" sqlalchemy pydantic-settings python-docx python-multipart
```

Create a `.env` file. The defaults in `app/core/config.py` point to the author's machine, so set your own paths:

```env
FRONTEND_ORIGINS=http://localhost:3000
JWT_SECRET=replace-with-a-long-random-secret

OCR_PYTHON_PATH=/path/to/paddle-env/bin/python
OCR_PREDICT_SCRIPT=/path/to/PaddleOCR/tools/infer/predict_system.py
OCR_DET_MODEL_DIR=app/artifacts/models/ch_PP-OCRv4_det_infer
OCR_REC_MODEL_DIR=app/artifacts/models/Thareah-PPOCR-v1
OCR_DICT_PATH=app/artifacts/models/dict/khmer_dict.txt
OCR_VIS_FONT_PATH=/usr/share/fonts/truetype/noto/NotoSansKhmer-Regular.ttf
OCR_USE_GPU=false
```

Run:

```bash
uvicorn app.main:app --reload --port 8000
```

## Project layout

```
app/
├── api/v1/endpoints/   # health, ocr, files, users
├── services/           # ocr_service (runs PaddleOCR, builds .docx), model_registry
├── repositories/       # history and user data access
├── models/             # SQLAlchemy models
├── core/               # settings, security, logging
├── db/                 # database session
└── artifacts/models/   # detection + recognition models, Khmer dictionary
migrate_*.py            # one-off scripts that import old job folders into the history table
```

## Related

- Frontend: [ocr-web-ui](https://github.com/chestharastan/ocr-web-ui)
- Newer, full pipeline (layout + ONNX models): [document_system_ocr](https://github.com/chestharastan/document_system_ocr)
