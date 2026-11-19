# PDF wala.ai

PDF wala.ai is an AI-assisted PDF document discovery and booklet-generation MVP. It uploads or imports PDFs, extracts embedded and printed URLs, verifies public documents, runs rule-based analysis, and builds PDF outputs. Gemini is optional; the application remains usable without a key.

## Requirements

- Python 3.11 or newer
- Node.js 20 or newer
- npm
- Git (optional for version control)

## Windows setup

Run from the project folder:

```bat
setup.bat
start.bat
```

Open:

- Frontend: http://localhost:5173
- Backend: http://localhost:8000
- API documentation: http://localhost:8000/docs

Stop both development servers with:

```bat
stop.bat
```

## Manual setup

```bat
python -m venv .venv
.venv\Scripts\activate
pip install -r backend\requirements.txt
python -m playwright install chromium
cd frontend
npm install
```

Copy `backend\.env.example` to `.env` for local configuration. Never commit API keys or `.env`.

## Manual start

Terminal 1:

```bat
cd backend
..\.venv\Scripts\python.exe run.py
```

Terminal 2:

```bat
cd frontend
npm run dev
```

## Tests

```bat
cd backend
..\.venv\Scripts\python.exe -m pytest -q
```

Frontend build:

```bat
cd frontend
npm run build
```

## Demo and real documents

The app starts in demo mode. Upload any readable PDF through the Upload page. To test the CBSE-style workflow, place a source PDF at `data\input\Psychology 12th.pdf` if you have it. Demo data is never presented as authentic CBSE material.

## Security

Public URL imports reject private, loopback, link-local, multicast, reserved, and local-network targets. Credentials, unsupported protocols, cross-host redirects, oversized uploads, and unreadable PDFs are rejected.
