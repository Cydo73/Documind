# DocuMind
Read [how I built DocuMind](docs/how-i-built-documind.md).

DocuMind answers questions about your documentation and shows the passages it used. Upload Markdown, PDF or HTML files, ask a question in plain English, and get an answer with numbered sources.

## How it works

1. Text is extracted from each file and split into chunks of up to 1200 characters.
2. FastEmbed (`BAAI/bge-small-en-v1.5`) creates embeddings on your machine.
3. Qdrant stores them locally.
4. A question retrieves 20 candidate chunks. A reranker (`Xenova/ms-marco-MiniLM-L-6-v2`) reorders them and the best 5 are kept. Chunks below the minimum search score are dropped.
5. Gemini writes an answer from the remaining chunks. If none remain, DocuMind says the documents do not contain enough information.

Built with Python 3.12 and FastAPI.

## Quickstart (Windows PowerShell)

You need 64 bit Python 3.12, Git and a Gemini API key from [Google AI Studio](https://aistudio.google.com/apikey).

Clone this repository, open its folder, then run:

```powershell
py -3.12 -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
```

Add your key to `.env`:

```text
GEMINI_API_KEY=paste_your_key_here
GEMINI_MODEL=gemini-3.5-flash-lite
```

Start the server:

```powershell
python -m uvicorn app.main:app
```

Open http://127.0.0.1:8000/docs. The first upload and first search download the models, so they take longer.

## API

| Method and path | Purpose |
|---|---|
| `POST /documents` | Upload a file |
| `GET /documents` | List indexed documents |
| `GET /documents/{document_id}` | Show one document |
| `DELETE /documents/{document_id}` | Remove a document |
| `POST /search` | Retrieve passages without calling Gemini |
| `POST /query` | Get an answer with sources |
| `GET /health` | Check the server is running |

## Retrieval results

Measured in December 2026 with 14 questions over four [HTTPX](https://github.com/encode/httpx) documentation files (quickstart, timeouts, authentication and clients).

| Setup | Recall@5 | MRR |
|---|---|---|
| Vector search only | 0.93 | 0.83 |
| With reranking | 1.00 | 0.93 |

Reranking was added after a real miss. For a question about adding a URL prefix to every request, the right passage ranked 8th. After reranking it ranked 1st.

Read these numbers with care. The test set is small, the questions were written with the answers in view, and one of them prompted the change. They measure retrieval only, not the accuracy of Gemini's answers.

To repeat the test, upload the four files, keep the server running and run `python benchmarks/evaluate.py` in a second terminal.

## Tests

```powershell
pytest
```

Five tests cover chunking, the health check, unsupported file types and refusal when nothing is retrieved. They do not call Gemini.

## Limitations

* No login, rate limiting or separation between users. Run it locally only.
* Scanned PDFs are not supported because there is no OCR.
* Questions and retrieved passages are sent to Google. Do not use confidential documents on the free tier.
* Local Qdrant storage can be opened by only one process at a time.
* Response time depends on the Gemini model and your connection.
