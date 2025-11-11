# app/routes/queries.py
import traceback
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List
import requests
from app.core.database import get_db
from app.models.query import Query, QueryResult
from app.models.datasource import DataSource
import os
from app.schemas.query import (
    QueryCreateIn,
    QueryCreateOut,
    QueryPreviewRequest,
    QueryPreviewResponse,
    QueryGenerateRequest,
    QueryResultOut,
)
import sqlparse
import re, redis
from app.utils.ai_sql import generate_sql_from_text
from app.core.security import decrypt_config
from app.core.security import decrypt_text
from app.routes.deps import get_current_user
import psycopg2
import psycopg2.extras
from psycopg.rows import dict_row
from dotenv import load_dotenv
load_dotenv()

router = APIRouter(prefix="/api/query", tags=["Queries"])


OLLAMA_URL = "http://localhost:11434/api/generate"
OLLAMA_MODEL = "sqlcoder"

redis_client = redis.Redis(host="localhost", port=6379, db=0, decode_responses=True)

# ---------- Preview (run standard SQL with LIMIT 50) ----------
@router.post("/preview", response_model=QueryPreviewResponse)
def preview_query(
    payload: QueryPreviewRequest,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    # 1. Validate datasource ownership
    ds = (
        db.query(DataSource)
        .filter_by(id=payload.datasource_id, org_id=current_user.org_id)
        .first()
    )
    if not ds:
        raise HTTPException(status_code=404, detail="Datasource not found")

    # 2. Decrypt config safely
    config = decrypt_config(ds.config_json)
    config["connect_timeout"] = 5
    if "timeout" in config:
        del config["timeout"]

    # 3. Block destructive SQL
    sql = payload.sql.strip().rstrip(";")
    sql = sqlparse.format(sql, reindent=False, keyword_case="lower")
    if sql.lower().startswith(
        ("update ", "delete ", "drop ", "alter ", "create ", "truncate ", "insert ")
    ):
        raise HTTPException(status_code=400, detail="Preview disallows modifying statements")

    # 4. Execute and preview
    try:
        conn = psycopg2.connect(
            host=config["host"],
            port=config["port"],
            user=config["user"],
            password=decrypt_text(config["password"]),
            dbname=config["dbname"],
            connect_timeout=5
        )
        cursor = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
        preview_sql = f"SELECT * FROM ({sql}) AS _sub LIMIT 50"
        cursor.execute(preview_sql)
        rows = cursor.fetchall()

        cursor.close()
        conn.close()

        return QueryPreviewResponse(status="success", preview=rows)

    except Exception as e:
        print("🔥 SQL Preview Error:", e)
        print(traceback.format_exc())
        return QueryPreviewResponse(status="failure", preview=None, message=str(e))


# ---------- Queue a query (background execution) ----------
@router.post("/run", response_model=QueryCreateOut)
async def run_query(
    payload: QueryCreateIn,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    # Basic validation
    ds = (
        db.query(DataSource)
        .filter_by(id=payload.datasource_id, org_id=current_user.org_id)
        .first()
    )
    if not ds:
        raise HTTPException(status_code=404, detail="Datasource not found")

    # Create Query row
    q = Query(
        org_id=current_user.org_id,
        user_id=current_user.id,
        datasource_id=payload.datasource_id,
        sql=payload.sql,
    )
    db.add(q)
    db.commit()
    db.refresh(q)

    # enqueue background worker
    try:
        # import inside function to avoid worker import cycles
        from app.workers.tasks import run_query_task

        run_query_task.delay(q.id)
    except Exception as exc:
        # mark as failure if enqueue fails
        qr = QueryResult(
            query_id=q.id,
            data_json={"error": f"enqueue failed: {str(exc)}"},
            status="failure",
        )
        db.add(qr)
        db.commit()
        return QueryCreateOut(query_id=q.id, status="failed")

    return QueryCreateOut(query_id=q.id, status="queued")


# ---------- Get query result ----------
@router.get("/result/{query_id}", response_model=QueryResultOut)
def get_result(
    query_id: int, db: Session = Depends(get_db), current_user=Depends(get_current_user)
):
    # ensure query belongs to user's org
    q = db.query(Query).filter_by(id=query_id, org_id=current_user.org_id).first()
    if not q:
        raise HTTPException(status_code=404, detail="Query not found")

    result = (
        db.query(QueryResult)
        .filter_by(query_id=q.id)
        .order_by(QueryResult.created_at.desc())
        .first()
    )
    if not result:
        return QueryResultOut(status="pending", data=None)
    return QueryResultOut(
        status=result.status, data=result.data_json, runtime_ms=result.runtime_ms
    )


# ---------- AI: generate SQL ----------
     
@router.post("/query/generate_sql")
def generate_sql_from_text(payload: QueryGenerateRequest):
    user_prompt = payload.prompt

    if not user_prompt:
        raise HTTPException(status_code=400, detail="Missing 'prompt' in request body")
    
    cache_key = f"sql_cache:{user_prompt.lower().strip()}"
    cached_result = redis_client.get(cache_key)
    if cached_result:
        return {"sql": cached_result, "cached": True}
    
    try:
        response = requests.post(
            OLLAMA_URL,
            json={
                "model": OLLAMA_MODEL,
                "prompt": f"Convert this text to SQL query only (no comments): {user_prompt}",
                "stream": False
            },
            timeout=300
        )
        data = response.json()
        raw_text = data.get("response", "")

        # Extract clean SQL (remove comments, text)
        match = re.search(r"SELECT[\s\S]+?;", raw_text, re.IGNORECASE)
        sql_text = match.group(0).strip() if match else raw_text.strip()

        redis_client.setex(cache_key, 86400, sql_text)  # Cache for 24 hours

        return {"sql": sql_text, "cached": False}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))