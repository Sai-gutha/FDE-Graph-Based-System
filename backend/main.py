import os
from contextlib import asynccontextmanager
from typing import List, Optional

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

load_dotenv(os.path.join(os.path.dirname(__file__), '..', '.env'))

from data_ingestion import ingest_all
from database import get_connection
from graph_builder import build_full_graph, get_node_subgraph, get_sales_order_flow
from llm_service import chat as llm_chat

DB_PATH = os.path.join(os.path.dirname(__file__), '..', 'data', 'sap_o2c.db')

_graph_cache = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    if not os.path.exists(DB_PATH):
        print("Database not found — running data ingestion...")
        ingest_all()
    else:
        print("Database found. Skipping ingestion.")
    yield


app = FastAPI(title="SAP O2C Graph System", version="1.0.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


# ── Health ─────────────────────────────────────────────────────────────────────
@app.get("/api/health")
def health():
    return {"status": "ok"}


# ── Graph endpoints ────────────────────────────────────────────────────────────
@app.get("/api/graph")
def get_graph():
    global _graph_cache
    if _graph_cache is None:
        _graph_cache = build_full_graph()
    return _graph_cache


@app.get("/api/graph/subgraph/{node_id:path}")
def subgraph(node_id: str):
    return get_node_subgraph(node_id)


@app.get("/api/graph/flow/{sales_order_id}")
def order_flow(sales_order_id: str):
    return get_sales_order_flow(sales_order_id)


# ── Data endpoints ─────────────────────────────────────────────────────────────
@app.get("/api/stats")
def stats():
    conn = get_connection()
    result = {}
    for tbl in [
        'sales_order_headers', 'billing_document_headers',
        'outbound_delivery_headers', 'journal_entry_items',
        'payments', 'business_partners', 'products', 'plants',
    ]:
        try:
            result[tbl] = conn.execute(f"SELECT COUNT(*) FROM {tbl}").fetchone()[0]
        except Exception:
            result[tbl] = 0
    conn.close()
    return result


@app.get("/api/sales-orders")
def list_sales_orders():
    conn = get_connection()
    rows = conn.execute(
        "SELECT soh.salesOrder, soh.salesOrderType, soh.soldToParty, soh.creationDate, "
        "soh.totalNetAmount, soh.transactionCurrency, "
        "soh.overallDeliveryStatus, soh.overallOrdReltdBillgStatus, "
        "bp.businessPartnerFullName AS customerName "
        "FROM sales_order_headers soh "
        "LEFT JOIN business_partners bp ON soh.soldToParty = bp.customer "
        "ORDER BY soh.creationDate DESC"
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


# ── Chat endpoint ──────────────────────────────────────────────────────────────
class ChatRequest(BaseModel):
    message: str
    history: Optional[List[dict]] = []


@app.post("/api/chat")
def chat(body: ChatRequest):
    try:
        return llm_chat(body.message, body.history)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
