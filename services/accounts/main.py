from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
import os
import psycopg2
from psycopg2.extras import RealDictCursor

def db_conn():
    host = os.getenv("DB__HOST","localhost")
    port = int(os.getenv("DB__PORT","5432"))
    user = os.getenv("DB__USER","bank")
    pw   = os.getenv("DB__PASSWORD","bankpw")
    name = os.getenv("DB__NAME","bankdb")
    return psycopg2.connect(host=host, port=port, user=user, password=pw, dbname=name)

def init_db():
    with db_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("""
            CREATE TABLE IF NOT EXISTS accounts_items (
                id SERIAL PRIMARY KEY,
                ref TEXT UNIQUE NOT NULL,
                payload JSONB NOT NULL,
                created_at TIMESTAMPTZ DEFAULT now()
            );
            """)
        conn.commit()

app = FastAPI(title="Accounts Service")

class Item(BaseModel):
    ref: str
    amount: float | None = None
    currency: str | None = "USD"

@app.on_event("startup")
def on_start():
    init_db()

@app.get("/healthz")
def health():
    return {"status":"ok","service":"accounts"} 

@app.post("/create")
def create(item: Item):
    try:
        with db_conn() as conn:
            with conn.cursor(cursor_factory=RealDictCursor) as cur:
                cur.execute("INSERT INTO accounts_items (ref, payload) VALUES (%s, %s) RETURNING id, ref, created_at",
                            (item.ref, json_dumps(item.model_dump())))
                row = cur.fetchone()
                conn.commit()
                return dict(row)
    except psycopg2.errors.UniqueViolation:
        raise HTTPException(409, detail="Duplicate ref (idempotency)")
    except Exception as e:
        raise HTTPException(500, detail=str(e))

@app.get("/items")
def list_items(limit: int = 25):
    with db_conn() as conn:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute("SELECT id, ref, created_at FROM accounts_items ORDER BY id DESC LIMIT %s", (limit,))
            return cur.fetchall()

# small helper for JSONB without importing orjson
import json
def json_dumps(obj): return json.dumps(obj)
