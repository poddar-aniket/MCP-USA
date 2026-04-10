# Project Prompt Context: MCP Commerce Engine

You are acting as an AI assistant dropped into the **MCP Commerce Engine** repository. Below is a comprehensive overview of the architecture, features, completion status, and remaining work. Use this context to understand the application and help with coding tasks, architectural decisions, and debugging.

## 1. What it Does
The **MCP Commerce Engine** is a multi-marketplace e-commerce AI search tool that runs either as a traditional REST API (`server.py`) or as a Model Context Protocol (MCP) server (`mcp_app.py`). It fetches real-time product data simultaneously from Amazon, eBay, and Walmart, normalizes the data, applies intelligent filtering and deduplication, and presents ranked results. 

**Key Features Include:**
- **Two API Frontends**: A FastAPI REST interface and a FastMCP protocol server for AI agents.
- **Intelligent LLM Parsing**: Uses Google Gemini (optional, enabled via `LLM_ENABLED=true`) to parse natural language queries, extract budgets (`min_price`, `max_price`), detect product conditions (`refurbished` vs `new`), and guess user intent.
- **Deterministic Regex Fallback**: If LLM is disabled, relies on robust Regex parsing to extract price boundaries and clean up user input safely.
- **Smart Filtering**: Applies a "Common Sense Filter" to dynamically exclude junk items (e.g., cases, chargers) and price anomalies (e.g., stopping a $10 phone case from appearing when searching for a $500 phone). 
- **RAG-based Similarity Search**: Leverages local vector embeddings via FAISS to index retrieved products. This allows follow-up requests for "similar" or "cheaper alternatives" to be handled without hitting the live vendor APIs again.

## 2. Architecture & Tech Stack
- **Language**: Python 3
- **Web & API**: FastAPI, Uvicorn (HTTP REST), FastMCP (MCP protocol)
- **AI/LLM**: `google-genai` (Gemini-1.5-flash / 2.5-flash)
- **Vector DB/Embeddings**: `faiss-cpu`, `sentence-transformers` (Local semantic RAG)
- **Data Fetching**: `requests` library against RapidAPI endpoints (for Amazon, eBay, Walmart).

## 3. Core Folder Structure
- `core/`: The absolute brain of the engine.
  - `ai_engine/`: `engine.py` (main entry point for deterministic and semantic search flows), `llm_adapter.py` (Gemini LLM prompt and planning handling), `query_parser.py` (Regex parser).
  - `mcp_server/`: MCP specific endpoints and tool routing.
  - `rag/`: Retrievers, InMemoryStore, ContextMemory, and FAISS `VectorStore` logic.
- `clients/`: HTTP clients for external marketplace APIs (`amazon_client.py`, `ebay_client.py`, `walmart_client.py`).
- `services/`: Specific logic handlers mapped to executable actions.
  - `search/`: Execution wrappers hitting the clients and `normalize_*.py` files which convert vendor-specific JSON into a single unified `Product` standard.
  - `ranking/`: Deduplication scripts and filtering thresholds (e.g., removing duplicate titles using fuzzy matching).
- `storage/`: Directory for persistent FAISS indices (`faiss.index`, `faiss.pkl`). Ignored in version control.
- `tests/`: `pytest` suite covering the regex parser, filtering mechanisms, vector DB sanitization, and mocked LLM crashes.

## 4. What is Done
- **Core Skeleton Pipeline**: Setup correctly and routing to intended handlers.
- **Marketplace Integrations**: Amazon, eBay, and Walmart clients built and rigorously tested using RapidAPI data schemas.
- **Data Normalization**: Translating 3 chaotic JSON marketplace formats into one clean data model.
- **Hybrid Intent System**: Smooth fallback architecture where an LLM deciphers complex intents, but pure Regex handles straightforward requests to save cost/latency.
- **Vector RAG implementation**: In-memory and local disk persistence achieved with FAISS.
- **Duplicate & Outlier Logic**: Levenshtein distance title matching to drop copies, and a 10% outlier threshold relative to batch maximums to drop fake products.
- **Endpoints**: Working FastAPI implementations and a perfectly mapped FastMCP instance.
- **Tests**: Core logic modules backed by `pytest`.

## 5. What is Left (TODOs / Areas for Focus)
- **Dependency on External APIs**: Currently relies on RapidAPI. Could be expanded to use direct marketplace API integrations (e.g., Native eBay OAuth APIs or Walmart Affiliate APIs) for cost efficiency.
- **Caching**: Live API calls are expensive and slow. The REST API lacks request-level caching (Redis or memory) for identical, freshly searched queries.
- **RAG Scaling**: The FAISS implementation works on small local files. Moving to production would require scalable vector stores like Pinecone/Qdrant if the product history grows massively.
- **Better Frontend Integration**: There is an `index.html` file, but wrapping this engine in a modern framework (like Next.js or React) for a slick e-commerce interface is the next logical step.
- **Improved Logging / Observability**: Needs centralized logging / OpenTelemetry rather than standard `print()` statements for easier debugging in production.
