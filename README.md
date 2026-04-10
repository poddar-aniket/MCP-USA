## MCP Commerce Search Project

### Overview
- **Core**: MCP server (`mcp_app.py`) + REST API (`server.py`) sharing the same AI engine (`core/ai_engine/engine.py`).
- **Features**:
  - Multi-marketplace search (Amazon, eBay, Walmart).
  - Result ranking, junk filtering, and basic RAG-based similarity search.

### How to run (local)
- **Install deps**:

```bash
pip install -r requirements.txt
```

- **Create env file**:

```bash
cp .env.example .env
```

- **Run REST API**:

```bash
python server.py
```

- **Run MCP server**:

```bash
python mcp_app.py
```

### Configuration
- `LLM_ENABLED=false` (recommended default for deterministic flow)
- `EMBEDDING_MODE=sentence_transformers` (semantic quality) or `hash` (offline fallback)
- `EMBEDDING_DIM=384`

### API parity (REST and MCP)
Both server surfaces support the same core inputs:
- `query` (required)
- `history` (optional, list)
- `result_mode` (`top_5_overall` or `top_1_each`)
- `item_condition` (`any`, `new`, `refurbished`)

### Example REST request
```bash
curl -X POST http://localhost:8000/api/search \
  -H "Content-Type: application/json" \
  -d "{\"query\":\"laptop under 700\",\"history\":[],\"result_mode\":\"top_5_overall\",\"item_condition\":\"any\"}"
```

### Testing
Run automated tests:

```bash
pytest -q
```

### Completion status (non-deployment)
- [x] Single Google SDK dependency path (`google-genai`)
- [x] Pinned baseline package versions
- [x] `.env.example` added (no secrets)
- [x] Tool-planning references aligned to Amazon/eBay/Walmart
- [x] Query parser platform list aligned to Amazon/eBay/Walmart
- [x] RAG persisted storage path standardized to `storage/faiss.*`
- [x] Loaded FAISS metadata sanitized (empty/invalid records handled)
- [x] Pytest-based automated tests added for parser, LLM deterministic fallback, and vector-store sanitize behavior

### Still required from your side
- [ ] Rotate exposed API keys in your local `.env` immediately if they were ever shared.
