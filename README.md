# Advanced RAG for Enterprise

A chat assistant for company documents. Upload files such as policies, handbooks and reports, then ask questions about them. The app finds the most relevant parts of your documents and an AI model writes the answer from them.

This technique is called RAG (Retrieval-Augmented Generation).

## Features

- Upload, preview and delete PDF, DOCX, TXT, MD and CSV files
- Hybrid search: by meaning (vectors) and by keywords (BM25)
- Re-ranking, so only the 3 best excerpts reach the AI model
- Automatic choice between searching the documents and answering directly
- Follow-up questions that use the earlier chat
- User roles: admins and editors can change documents, viewers can only read them and chat

## Tech stack

| Part | Technology |
| --- | --- |
| Backend | Python 3.12+, FastAPI, Uvicorn |
| Frontend | React 19, Vite, Lucide icons |
| Answer model | `openai/gpt-oss-20b` on Groq, through LangChain |
| Embedding model | `sentence-transformers/all-MiniLM-L6-v2` |
| Re-ranker model | `cross-encoder/ms-marco-MiniLM-L-6-v2` |
| Choice model (search or not) | `convaiinnovations/laya` |
| Vector database | ChromaDB |
| Main database | SQLite (users and document details) |
| Keyword search | `rank-bm25` |
| Package managers | uv (Python), npm (frontend) |

The embedding, re-ranker and choice models run on your machine. The answer model runs on Groq, so each question, its chat history and the matching excerpts are sent to Groq.

## How it works

### When you upload a document

1. The backend checks the user's role and the file type.
2. The file is saved in `src/uploads` and its details in SQLite.
3. Its text is read and split into chunks of up to 800 characters, with an overlap of up to 120.
4. Each chunk is turned into a vector and saved in ChromaDB.

### When you ask a question

```text
Question
   │
   ▼
Choice model: are the company documents needed?
   │                         │
   │ yes                     │ no
   ▼                         │
Vector search + BM25         │
   ▼                         │
Merge into the best 10       │
   ▼                         │
Re-rank and keep the best 3  │
   │                         │
   └────────────┬────────────┘
                ▼
     Groq model writes the answer
```

## Run the project

### 1. Install the requirements

- [Python](https://www.python.org/) 3.12 or newer
- [uv](https://docs.astral.sh/uv/)
- [Node.js](https://nodejs.org/) 20.19+ or 22.12+
- A [Groq API key](https://console.groq.com/keys)
- A [Hugging Face token](https://huggingface.co/settings/tokens), used to download the models

### 2. Add your keys

Create a file named `.env` in the project's root folder:

```env
GROQ_API_KEY=your_groq_api_key
HF_TOKEN=your_hugging_face_token
```

Git ignores this file. Never commit your real keys.

### 3. Start the backend

From the root folder:

```bash
uv sync
uv run src/main.py
```

The first start downloads the models, so it takes longer and needs internet access. The backend is ready when the terminal shows `Uvicorn running on http://127.0.0.1:8000`.

### 4. Start the frontend

Open a second terminal in the root folder:

```bash
cd rag-frontend
npm install
npm run dev
```

Open the address shown in the terminal, usually <http://localhost:5173>. Keep both terminals running.

### 5. Try it

1. Select the **CEO** or **HR** user, because viewers can't upload.
2. Upload a document on the Documents page.
3. Open the Chat page and ask a question about it.

## Users

These users are created on the first start:

| User | Role | View and chat | Upload and delete |
| --- | --- | --- | --- |
| CEO | admin | Yes | Yes |
| HR | editor | Yes | Yes |
| EMP1 | viewer | Yes | No |
| EMP2 | viewer | Yes | No |

> **Warning:** There is no login or password. Anyone who can reach the app can pick any user, so add real authentication before using it outside your own machine.

## API

Interactive API docs are at <http://127.0.0.1:8000/docs> while the backend is running.

| Method | Path | Purpose |
| --- | --- | --- |
| GET | `/users` | List the users |
| GET | `/documents` | List the documents |
| POST | `/documents` | Upload a document |
| GET | `/documents/{document_id}/file` | Preview or download a file |
| DELETE | `/documents/{document_id}` | Delete a document |
| POST | `/search` | Get the 3 best excerpts for a question |
| POST | `/chat` | Get an answer to a message |

## Project structure

```text
├── src/
│   ├── main.py          # Starts the backend and loads the models
│   └── app/
│       ├── api/         # API endpoints and permission checks
│       ├── chat/        # Search-or-not choice, prompts and chat flow
│       ├── config/      # Environment, databases and upload folder
│       ├── model/       # Loads the AI models
│       └── rag/         # Read, split, store, search and re-rank
├── rag-frontend/
│   ├── src/             # React app
│   └── tests/           # Frontend tests
├── tests/               # Backend tests
└── pyproject.toml       # Python dependencies
```

The backend creates these folders when it runs:

| Folder | Contents |
| --- | --- |
| `src/MainDB` | SQLite database |
| `src/RagDB` | ChromaDB vectors |
| `src/uploads` | Uploaded files |
| `src/EM_cache` | Downloaded models |

## Tests

Backend, from the root folder:

```bash
uv run pytest
```

Frontend, from `rag-frontend`:

```bash
npm test
npm run lint
```

## Limits

- A question can have up to 2,000 characters.
- A chat can have about 16,000 characters. After that, start a new chat. because of limited access to the Groq API
- Chats are not saved. Reloading the page or switching users clears them.
- Scanned PDFs without selectable text can be uploaded, but not searched.
