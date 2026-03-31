# 🏥 Medical Information RAG Assistant

A domain-specific Retrieval-Augmented Generation (RAG) system for medical information. Ask health-related questions and receive simplified, source-backed answers from verified PubMed research articles.

![Python](https://img.shields.io/badge/Python-3.10+-3776AB?style=flat&logo=python)
![FastAPI](https://img.shields.io/badge/FastAPI-0.115-009688?style=flat&logo=fastapi)
![FAISS](https://img.shields.io/badge/FAISS-Vector_Search-blue?style=flat)
![Ollama](https://img.shields.io/badge/Ollama-Local_LLM-black?style=flat)

> ⚠️ **DISCLAIMER**: This tool provides educational information only. It is NOT a substitute for professional medical advice, diagnosis, or treatment. Always consult a healthcare provider for medical concerns.

## ✨ Features

- **PubMed Integration** — Fetches verified medical articles directly from NCBI PubMed
- **FAISS Vector Search** — Fast similarity search across medical document embeddings
- **Local LLM (Ollama)** — Privacy-preserving, no data leaves your machine
- **Source Citations** — Every answer comes with links to original PubMed articles
- **Medical Disclaimer** — Responsible AI with clear disclaimers on every response
- **Premium Web UI** — Beautiful dark-mode interface with glassmorphism design
- **Domain-Specific RAG** — Purpose-built for medical information retrieval

## 🏗️ Architecture

```
User Question → Embed Query → FAISS Search → Retrieve Chunks
    → Build Context with Sources → Ollama LLM → Formatted Answer + Citations
```

**Stack:**
- **Data Source**: PubMed (NCBI E-utilities API via Biopython)
- **Vector Store**: FAISS (Facebook AI Similarity Search)
- **Embeddings**: Sentence-Transformers (`all-MiniLM-L6-v2`)
- **LLM**: Ollama (local, supports llama3, mistral, gemma, etc.)
- **Backend**: FastAPI + Uvicorn
- **Metadata**: SQLite
- **Frontend**: Vanilla HTML/CSS/JS with premium design

## 📋 Prerequisites

1. **Python 3.10+**
2. **Ollama** — Install from [ollama.ai](https://ollama.ai)
3. Pull an LLM model:
   ```bash
   ollama pull llama3
   ```

## 🚀 Setup

### 1. Install Dependencies

```bash
cd "d:\Projects\Medical Information RAG Assistant"
pip install -r requirements.txt
```

### 2. Configure (Optional)

Create a `.env` file in the project root:
```env
OLLAMA_MODEL=llama3
PUBMED_EMAIL=your-email@example.com
OLLAMA_HOST=http://localhost:11434
```

### 3. Seed the Knowledge Base

```bash
python -m scripts.seed_data
```

This fetches ~200 medical articles from PubMed across 10 topics and builds the FAISS index. Takes ~2-5 minutes depending on your internet connection.

### 4. Start the Server

```bash
python -m uvicorn backend.main:app --reload --host 0.0.0.0 --port 8000
```

### 5. Open the UI

Navigate to [http://localhost:8000](http://localhost:8000)

## 📡 API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/api/query` | Ask a medical question |
| `POST` | `/api/ingest` | Ingest articles from PubMed |
| `GET` | `/api/sources` | List ingested sources |
| `GET` | `/api/health` | System health check |

### Example Query
```bash
curl -X POST http://localhost:8000/api/query \
  -H "Content-Type: application/json" \
  -d '{"question": "What are the symptoms of diabetes?"}'
```

## 📁 Project Structure

```
├── requirements.txt          # Dependencies
├── README.md                 # Documentation
├── backend/
│   ├── main.py              # FastAPI application
│   ├── config.py             # Configuration
│   ├── routers/              # API endpoints
│   ├── services/             # Business logic (RAG, embeddings, etc.)
│   ├── models/               # Pydantic schemas
│   ├── database/             # SQLite metadata store
│   └── data/                 # FAISS index + SQLite DB
├── frontend/
│   ├── index.html            # Web UI
│   ├── styles.css            # Premium styling
│   └── app.js                # Frontend logic
├── scripts/
│   └── seed_data.py          # Data seeding script
└── README.md
```

## 🔧 Configuration Options

| Variable | Default | Description |
|----------|---------|-------------|
| `OLLAMA_MODEL` | `llama3` | Ollama model to use |
| `OLLAMA_HOST` | `http://localhost:11434` | Ollama API URL |
| `PUBMED_EMAIL` | `your-email@example.com` | Email for PubMed API |
| `EMBEDDING_MODEL` | `all-MiniLM-L6-v2` | Sentence-transformers model |
| `CHUNK_SIZE` | `500` | Text chunk size (chars) |
| `TOP_K_RESULTS` | `5` | Number of similar chunks to retrieve |

## 📄 License

This project is for educational purposes only. Medical information sourced from PubMed is subject to NCBI's terms of use.
