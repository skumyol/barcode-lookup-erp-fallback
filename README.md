# Barcode Lookup with ERP Fallback

Product barcode lookup via online search, LLM web search, and optional ERP fallback.

```text
product_name
→ query ERP first (optional)
→ if ERP product exists, return ERP barcode
→ if ERP product does not exist, run external barcode lookup pipeline
→ return JSON with source, confidence, candidates, pipeline trace, and visual barcode
```

## Modes

| Mode | Search | LLM | Description |
|------|--------|-----|-------------|
| `rule_based` | External provider | No | Regex extraction + deterministic scoring from search results |
| `deepseek_judge` | External provider | Yes | Search first, then DeepSeek picks the best candidate |
| `openrouter_web_search` | LLM-native | Yes | OpenRouter searches the web directly and returns a barcode |
| `qwen_web_search` | LLM-native | Yes | Qwen with built-in web search tool |

**Default:** `deepseek_judge` — searches the Turkish internet and uses DeepSeek to pick the best barcode candidate.

**Note:** `rule_based` and `deepseek_judge` require a real `SEARCH_PROVIDER` (serper, google_cse, or serpapi) with API keys. `openrouter_web_search` and `qwen_web_search` use LLM-native web search and do not need an external search provider.

## Quick Start (Local Dev)

```bash
# 1. Configure environment
cp apps/api/.env.example apps/api/.env
# Edit apps/api/.env — add your API keys

# 2. Start everything
./run_dev.sh
```

The dev script starts API on port 9001 and web on port 3001.

## API Reference

Base URL: `http://localhost:9000` (production) or `http://localhost:9001` (dev)

All endpoints accept **JSON** (default) and **XML** (`Content-Type: application/xml`).
All endpoints can return **XML** when `Accept: application/xml` is sent.

---

### `POST /lookup`

Find the barcode for a product name.

**JSON Request:**

```bash
curl -X POST http://localhost:9000/lookup \
  -H "Content-Type: application/json" \
  -d '{
    "product_name": "Ülker Çokoprens",
    "query_word": "barkodu nedir",
    "mode": "deepseek_judge"
  }'
```

**XML Request:**

```bash
curl -X POST http://localhost:9000/lookup \
  -H "Content-Type: application/xml" \
  -d '<?xml version="1.0" encoding="UTF-8"?>
  <LookupRequest>
    <product_name>Ülker Çokoprens</product_name>
    <query_word>barkodu nedir</query_word>
    <mode>deepseek_judge</mode>
  </LookupRequest>'
```

**XML Response** (add `Accept: application/xml`):

```bash
curl -X POST http://localhost:9000/lookup \
  -H "Content-Type: application/json" \
  -H "Accept: application/xml" \
  -d '{"product_name": "Ülker Çokoprens"}'
```

**Example JSON Response:**

```json
{
  "mode": "deepseek_judge",
  "product_name": "Ülker Çokoprens",
  "query": "Ülker Çokoprens barkodu nedir",
  "barcode": "8690504007807",
  "confidence": 0.815,
  "candidates": [
    {
      "barcode": "8690504007807",
      "barcode_type": "EAN13",
      "valid_checksum": true,
      "score": 0.815,
      "source": "online_search",
      "source_title": "Ülker Çokoprens Atıştırmalık 81 G - Migros Toptan",
      "source_url": "https://toptan.migros.com.tr/..."
    }
  ],
  "status": "matched",
  "source": "online_search",
  "pipeline": [
    {"stage": "mode", "status": "selected", "detail": "deepseek_judge: will run LLM judge on candidates."},
    {"stage": "query_build", "status": "completed", "detail": "Query variant 1/5 produced 5 candidate(s)."},
    {"stage": "candidate_extraction", "status": "completed", "detail": "Extracted 5 barcode candidate(s).", "score": 0.815},
    {"stage": "llm_judge", "status": "matched", "detail": "DeepSeek: Highest score with strong evidence from multiple sources including exact product name match and valid checksum.", "score": 0.815}
  ],
  "raw_model_output": {
    "barcode": "8690504007807",
    "confidence": 0.815,
    "status": "matched",
    "reason": "Highest score with strong evidence from multiple sources including exact product name match and valid checksum."
  }
}
```

| Field | Description |
|-------|-------------|
| `barcode` | The found barcode (null if not found) |
| `confidence` | Confidence score (0.0 to 1.0) |
| `status` | `matched`, `review`, `not_found`, or `error` |
| `candidates` | All found candidates with scores |
| `pipeline` | Step-by-step trace of the lookup |
| `raw_model_output` | Raw LLM response (when LLM was used) |

---

### `POST /compare`

Run the same product through multiple modes and compare results.

```bash
curl -X POST http://localhost:9000/compare \
  -H "Content-Type: application/json" \
  -d '{
    "product_name": "Ülker Çokoprens",
    "query_word": "barkodu nedir",
    "modes": ["rule_based", "deepseek_judge", "openrouter_web_search", "qwen_web_search"]
  }'
```

**XML Request:**

```bash
curl -X POST http://localhost:9000/compare \
  -H "Content-Type: application/xml" \
  -d '<?xml version="1.0" encoding="UTF-8"?>
  <CompareRequest>
    <product_name>Ülker Çokoprens</product_name>
    <modes>
      <mode>rule_based</mode>
      <mode>deepseek_judge</mode>
      <mode>openrouter_web_search</mode>
    </modes>
  </CompareRequest>'
```

---

### `GET /health`

Check API health and configuration.

```bash
curl http://localhost:9000/health
```

**Response:**

```json
{
  "ok": true,
  "version": "0.1.0",
  "default_mode": "deepseek_judge",
  "search_provider": "serper",
  "llm_enabled": false
}
```

---

### `GET /modes`

List available lookup modes and their capabilities.

```bash
curl http://localhost:9000/modes
```

**Response:**

```json
{
  "modes": [
    {"id": "rule_based", "label": "Rule Based", "uses_search": true, "uses_llm": false},
    {"id": "deepseek_judge", "label": "DeepSeek Judge", "uses_search": true, "uses_llm": true},
    {"id": "openrouter_web_search", "label": "OpenRouter Web Search", "uses_search": true, "uses_llm": true},
    {"id": "qwen_web_search", "label": "Qwen Web Search", "uses_search": true, "uses_llm": true}
  ]
}
```

---

### Debug Endpoints

#### `POST /search/test`

Test a search provider directly.

```bash
curl -X POST http://localhost:9000/search/test \
  -H "Content-Type: application/json" \
  -d '{"query": "Ülker Çokoprens barkodu nedir", "provider": "serper", "max_results": 5}'
```

#### `POST /debug/extract-barcodes`

Extract barcodes from any text.

```bash
curl -X POST http://localhost:9000/debug/extract-barcodes \
  -H "Content-Type: application/json" \
  -d '{"text": "Ülker Çokoprens barkod: 8690504007807"}'
```

#### `POST /debug/score-candidates`

Score barcode candidates from search results.

```bash
curl -X POST http://localhost:9000/debug/score-candidates \
  -H "Content-Type: application/json" \
  -d '{
    "product_name": "Ülker Çokoprens",
    "search_results": [
      {"title": "Ülker Çokoprens 81g", "snippet": "Barkod: 8690504007807", "url": "https://example.com"}
    ]
  }'
```

---

## Production Deploy (VPS / Docker)

### Prerequisites

- Docker & Docker Compose installed on the VPS
- Your API keys configured in `apps/api/.env`

### Step 1: Configure

```bash
cp apps/api/.env.example apps/api/.env
# Edit apps/api/.env and add your real API keys
```

Key variables to set:
- `OPENROUTER_API_KEY` — Required for default mode
- `DASHSCOPE_API_KEY` — Required for Qwen mode
- `DEEPSEEK_API_KEY` — Required for DeepSeek judge mode
- `CORS_ORIGINS` — Set to your domain for production (e.g. `https://yourdomain.com`)

### Step 2: Deploy

```bash
./run_prod.sh
```

This builds and starts both services via Docker Compose:
- API: http://localhost:9000
- Web: http://localhost:3000

### Step 3: Verify

```bash
./run_prod.sh --check
```

### Step 4: Reverse Proxy (Recommended)

For a customer-facing demo, put Nginx or Traefik in front:

```nginx
server {
    listen 80;
    server_name yourdomain.com;

    location / {
        proxy_pass http://localhost:3000;
        proxy_http_version 1.1;
        proxy_set_header Host $host;
    }

    location /api/ {
        proxy_pass http://localhost:9000/;
        proxy_http_version 1.1;
        proxy_set_header Host $host;
    }
}
```

If using a reverse proxy on the same domain, update the web build:

```bash
NEXT_PUBLIC_API_URL=https://yourdomain.com/api docker compose up --build -d
```

### Stop

```bash
./run_prod.sh --down
```

## Environment Variables

See `apps/api/.env.example` for the full list. Key variables:

| Variable | Description | Default |
|----------|-------------|---------|
| `DEFAULT_MODE` | Default lookup mode | `deepseek_judge` |
| `OPENROUTER_API_KEY` | OpenRouter API key | (empty) |
| `OPENROUTER_SEARCH_MODEL` | Model for web search | `qwen/qwen3.6-flash` |
| `OPENROUTER_JUDGE_MODEL` | Model for candidate judging | `deepseek/deepseek-v4-flash` |
| `DASHSCOPE_API_KEY` | Alibaba DashScope (Qwen) key | (empty) |
| `DEEPSEEK_API_KEY` | DeepSeek API key | (empty) |
| `CORS_ORIGINS` | Allowed CORS origins | `*` |
| `ERP_MODE` | ERP mode: mock or sql | `mock` |
| `SEARCH_PROVIDER` | External search: mock/serper/google_cse/serpapi | `mock` |

## SQL ERP Integration

Set:

```env
ERP_MODE="sql"
ERP_DATABASE_URL="postgresql+asyncpg://user:password@host:5432/db"
ERP_SQL_QUERY="SELECT product_name, barcode, erp_code, supplier_code FROM products WHERE lower(product_name)=lower(:product_name) LIMIT 1"
```

The query must accept `:product_name` and should return `barcode` and `product_name`.
