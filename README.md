<div align="center">

# PrismBoard

**Ask in plain English. Get a dashboard you can trace back to SQL.**

A governed analytics agent: the model picks approved metrics, the backend writes the SQL and enforces who can see what.

![Python](https://img.shields.io/badge/Python-3.11+-3776AB) ![FastAPI](https://img.shields.io/badge/FastAPI-backend-009688) ![DuckDB](https://img.shields.io/badge/DuckDB-warehouse-FFF000) ![React](https://img.shields.io/badge/React-TypeScript-61DAFB) ![NVIDIA](https://img.shields.io/badge/NVIDIA-Nemotron-76B900) ![License](https://img.shields.io/badge/License-MIT-blue)

![PrismBoard dashboard](docs/screenshots/dashboard.png)

</div>

## At a glance

| Model evaluation | Automated tests | Offline eval checks | Metrics | Dimensions | Agent tools |
|:---:|:---:|:---:|:---:|:---:|:---:|
| **20/20** | **48** | **47/47** | **18** | **9** | **7** |

**Synthetic data:** 24 months (Dec 2024 to Nov 2026), 40,000 customers, 62,563 orders, 106,202 order lines, 16 products and 5 marketing channels.

## Why

If a model writes its own SQL, "revenue" can be calculated differently each time, and users may see data they should not. PrismBoard limits the model to defined metrics, and access rules live in code it cannot change.

## Architecture

```mermaid
flowchart TB
    U([User]) --> UI[React dashboard]
    UI -->|REST| API[FastAPI]
    API --> AG[Agent loop]
    AG <-->|tool calls| LLM[NVIDIA model or offline script]
    AG --> T[7 governed tools]
    MCP([MCP client]) --> T
    T --> SL[Semantic layer YAML]
    SL --> C[Compiler + row-level access]
    C -->|SQL| DB[(DuckDB)]
    T --> S[(Saved dashboards)]
```

### One request, step by step

```mermaid
sequenceDiagram
    actor User
    participant Agent
    participant Model
    participant Compiler
    participant DB as DuckDB
    User->>Agent: Add net revenue by city
    Agent->>Model: Request + current dashboard + tools
    Model->>Agent: Tool call (metric, dimension)
    Agent->>Compiler: Validate and add access rules
    Compiler->>DB: Generated SQL
    DB-->>Agent: Rows
    Agent-->>User: Updated dashboard and reply
```

Invalid tool calls are returned to the model as errors so it can correct itself.

## Screenshots

### Ask in plain language
![Chat request and new chart](docs/screenshots/chat.png)

### Row-level access in the compiled SQL
![Region filter added by the compiler](docs/screenshots/access-sql.png)

### Restricted request
![Request outside the user's region](docs/screenshots/refused.png)

### Undefined metric
![Request for a metric that is not defined](docs/screenshots/undefined-metric.png)

## Demo users

| User | Role | Data visible |
|---|---|---|
| Riya Kapoor | Growth Lead | All rows |
| Vikram Shah | CFO | All rows |
| Anjali Deshmukh | Regional Manager | West only |
| Kabir Menon | Marketing Lead | All rows |

## Quick start

Needs Python 3.11+, [uv](https://docs.astral.sh/uv/) and Node.js 20+.

```bash
# Terminal 1: backend
cd server
cp .env.example .env
uv sync
uv run python -m app.cli generate
uv run uvicorn app.main:app --port 8010
```

```bash
# Terminal 2: frontend
cd client
cp .env.example .env
npm install
npm run dev
```

Open http://localhost:5188. It runs offline by default. For a real model, set this in `server/.env` and restart:

```
LLM=nvidia
NVIDIA_API_KEY=your-key
NVIDIA_MODEL=nvidia/nemotron-3.5-super-vl-120b-a12b
```

## Testing

```bash
cd server
uv run pytest -q                        # 48 tests
uv run python -m app.cli --fake eval    # 47 offline checks
uv run python evaluate_model.py         # 20 requests to the configured model
```

| Model evaluation (Nemotron 3.5, 120B) | Passed |
|---|:---:|
| Chart with the right metric and dimension | 16/16 |
| Unsupported or restricted request leaves the dashboard unchanged | 4/4 |

This is one run of simple, templated requests. Dates, filters, follow-up edits and reply text were not checked. The tests and offline checks use scripted or simulated replies.

## What I changed

- Adding a growth column no longer changes revenue.
- Year-over-year comparisons handle overlapping and incomplete periods.
- Results cut at 500 rows now show a warning, and time series keep the newest rows.
- City and state filters outside a restricted user's region are refused.
- Added synthetic satisfaction scores (0 to 100) and bulk-order outliers.
- Added NVIDIA model support and a model evaluation script.

## Limitations

- No login: the user is selected in the URL, so do not deploy this publicly.
- The brand and all data are fictional.
- A real model can misread requests. Check the query behind each widget.

## Credits

Based on Semantic Dashboard Agent by Aditya Bhatt. Released under the [MIT License](LICENSE).

More: [semantic layer](docs/semantic-layer.md) · [MCP setup](docs/connect-claude-code.md)