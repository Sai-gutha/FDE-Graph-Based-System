# SAP Order-to-Cash Graph Explorer

A graph-based data modeling and query system over an SAP Order-to-Cash dataset. Users can visually explore entity relationships and query the data using natural language — which is translated into SQL dynamically by an LLM.

---

## Live Architecture

```
┌──────────────────┐      ┌──────────────────────┐      ┌──────────────────┐
│  React Frontend  │─────▶│   FastAPI Backend     │─────▶│  SQLite Database │
│                  │      │                       │      │  (sap_o2c.db)    │
│  Cytoscape.js    │◀─────│  /api/graph           │      └──────────────────┘
│  Graph Viewer    │      │  /api/chat            │               │
│                  │      │  /api/stats           │      ┌────────▼─────────┐
│  Chat Interface  │      │  /api/graph/flow/{id} │      │   Groq LLM API   │
└──────────────────┘      └──────────────────────┘      │ llama-3.1-70b    │
   localhost:5173               localhost:8001           └──────────────────┘
```

---

## Quick Start

### 1. Prerequisites

- Python 3.10+
- Node.js 18+
- A free Groq API key → https://console.groq.com

### 2. Set up environment

```bash
cp .env.example .env
# Edit .env and add your GROQ_API_KEY
```

### 3. Install & run backend

```bash
cd backend
pip install -r requirements.txt
python data_ingestion.py        # loads JSONL → SQLite (run once)
uvicorn main:app --port 8001 --reload
```

### 4. Install & run frontend

```bash
cd frontend
npm install
npm run dev
```

Open **http://localhost:5173**

---

## Architecture Decisions

### Database: SQLite

**Why SQLite over a dedicated graph database (Neo4j, ArangoDB)?**

The dataset has ~700 nodes and ~560 relationships — well within SQLite's capabilities. SQLite requires zero infrastructure setup, can run locally without a server, and supports the JOIN-heavy queries needed to traverse the O2C flow. For a production system at scale, migrating to Neo4j would be straightforward since the graph model is cleanly separated in `graph_builder.py`.

### Graph Layer: In-memory Python (no NetworkX dependency)

The graph is built from SQLite queries at startup and cached in memory. Cytoscape.js receives a JSON payload (`nodes` + `edges`) directly. This avoids adding a heavyweight NetworkX dependency for what is essentially a serialization step. The `graph_builder.py` module handles BFS traversal natively for subgraph extraction.

### LLM Strategy: Two-shot prompting with Groq

```
User question
    │
    ▼
Step 1: System prompt (full schema) + user question → LLM generates SQL JSON
    │
    ▼
Step 2: Execute SQL on SQLite → get result rows
    │
    ▼
Step 3: LLM formats rows into natural language answer
```

**Why two shots?** Separating SQL generation from answer formatting improves both SQL quality (focused prompt) and response quality (focused on explanation, not syntax). The LLM also auto-corrects SQL errors on a second attempt.

**Model**: `llama-3.1-70b-versatile` via Groq (free tier, very fast ~1–2s latency).

### Guardrails

Three layers of protection against off-topic queries:

1. **Keyword pre-filter** (`llm_service.py:OFF_TOPIC_KEYWORDS`) — fast, zero-cost check before any LLM call
2. **System prompt instruction** — LLM is instructed to return `{"type":"off_topic"}` JSON for non-dataset questions
3. **Response type enforcement** — backend only processes `data`, `info`, or `off_topic` response types; anything else returns an error

### Graph Visualization: Cytoscape.js + fCoSE Layout

- **fCoSE** (Force-directed Compound Spring Embedder) produces clean, readable layouts for medium-sized graphs (~700 nodes)
- Click any node → highlights its 1-hop neighborhood, dims everything else
- Click "Show O2C Flow" on a Sales Order → BFS traversal to show the complete Customer → SO → Delivery → Billing → JournalEntry → Payment chain
- Legend doubles as a type filter (click to show/hide node types)

---

## Graph Model

### Node Types

| Type | Color | Count | Key Field |
|------|-------|-------|-----------|
| Sales Order | Blue | 100 | `salesOrder` |
| Billing Document | Orange | 163 | `billingDocument` |
| Delivery | Green | 86 | `deliveryDocument` |
| Customer | Purple | 8 | `customer` |
| Product | Red | 69 | `product` |
| Plant | Teal | 44 | `plant` |
| Journal Entry | Yellow | 123 | `accountingDocument` |
| Payment | Bright Green | 120 | `accountingDocument` |

### Edge Relationships

| From | To | Relationship |
|------|----|-------------|
| Sales Order | Customer | `SOLD_TO` |
| Sales Order | Product | `CONTAINS` |
| Sales Order | Delivery | `FULFILLED_BY` |
| Sales Order | Billing Doc | `BILLED_AS` |
| Delivery | Plant | `SHIPS_FROM` |
| Billing Doc | Journal Entry | `POSTED_AS` |
| Billing Doc | Payment | `CLEARED_BY` |

---

## Example Queries

The chat interface can answer questions like:

- *"Which products are associated with the highest number of billing documents?"*
- *"Trace the full flow of billing document 90000001"*
- *"Which sales orders are delivered but not billed?"*
- *"Show me the top 5 customers by total order amount"*
- *"Which plants handle the most deliveries?"*
- *"What is the total payment amount received?"*
- *"Are there any billing documents that were cancelled?"*

Off-topic queries (weather, general knowledge, etc.) are rejected with a guardrail message.

---

## API Reference

| Endpoint | Description |
|----------|-------------|
| `GET /api/health` | Health check |
| `GET /api/stats` | Record counts per entity type |
| `GET /api/graph` | Full graph (nodes + edges) in Cytoscape format |
| `GET /api/graph/subgraph/{node_id}` | 1-hop subgraph around a node |
| `GET /api/graph/flow/{sales_order_id}` | Full O2C flow for a sales order (BFS) |
| `GET /api/sales-orders` | List all sales orders with customer names |
| `POST /api/chat` | Natural language chat `{message, history[]}` |

---

## Project Structure

```
├── backend/
│   ├── main.py            # FastAPI app, endpoints, lifespan
│   ├── database.py        # SQLite schema + connection
│   ├── data_ingestion.py  # JSONL → SQLite loader
│   ├── graph_builder.py   # Graph construction + BFS traversal
│   ├── llm_service.py     # Groq integration, NL→SQL, guardrails
│   └── requirements.txt
├── frontend/
│   └── src/
│       ├── App.jsx                      # Layout + stat bar
│       ├── App.css                      # Dark theme styles
│       └── components/
│           ├── GraphViewer.jsx          # Cytoscape.js graph
│           └── ChatInterface.jsx        # Chat UI + suggestion chips
├── data/
│   ├── sap-o2c-data/                   # Raw JSONL files
│   └── sap_o2c.db                      # Generated SQLite database
└── .env.example
```

---

## AI Tooling

This project was built using **Claude Code** as the primary AI coding assistant. Session transcripts are included in the submission ZIP as required.
