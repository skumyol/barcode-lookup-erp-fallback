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

**Default:** `openrouter_web_search` — works with just an OpenRouter API key. No external search provider keys needed.

**Note:** `rule_based` and `deepseek_judge` require a real `SEARCH_PROVIDER` (serper, google_cse, or serpapi) with API keys.

## Quick Start (Local Dev)

```bash
# 1. Configure environment
cp apps/api/.env.example apps/api/.env
# Edit apps/api/.env — add your API keys

# 2. Start everything
./run_dev.sh
```

The dev script starts API on port 9001 and web on port 3001.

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
| `DEFAULT_MODE` | Default lookup mode | `openrouter_web_search` |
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
