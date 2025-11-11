# app/workers/tasks.py
import os
import time
import json
import asyncio
from celery import Celery
from sqlalchemy.orm import sessionmaker
from app.core.database import engine
from app.models.query import Query, QueryResult
from app.models.datasource import DataSource
from app.core.security import decrypt_text as decrypt_config

# Configure Celery (Redis broker)
REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379/0")
celery = Celery("app/workers/tasks", broker=REDIS_URL, backend=REDIS_URL)
SessionLocal = sessionmaker(bind=engine)

# psycopg async
import psycopg
from psycopg.rows import dict_row

@celery.task(bind=True, name="run_query_task")
def run_query_task(self, query_id: int):
    db = SessionLocal()
    try:
        q = db.query(Query).filter(Query.id == query_id).first()
        if not q:
            return {"status": "error", "message": "Query not found"}

        ds = db.query(DataSource).filter(DataSource.id == q.datasource_id).first()
        if not ds:
            qr = QueryResult(query_id=q.id, data_json={"error": "Datasource not found"}, status="failure")
            db.add(qr); db.commit()
            return {"status": "failure", "message": "datasource not found"}

        conf = decrypt_config(ds.config_json)

        async def execute_and_store():
            start = time.time()
            try:
                async with await psycopg.AsyncConnection.connect(
                    host=conf["host"],
                    port=conf["port"],
                    user=conf.get("user"),
                    password=conf.get("password"),
                    dbname=conf["dbname"],
                    row_factory=dict_row,
                    connect_timeout=60
                ) as conn:
                    async with conn.cursor() as cur:
                        await cur.execute(q.sql)
                        rows = await cur.fetchall()

                runtime = (time.time() - start) * 1000.0
                # store result
                result = QueryResult(
                    query_id=q.id,
                    data_json=[dict(r) for r in rows],
                    status="success",
                    runtime_ms=runtime
                )
            except Exception as exc:
                result = QueryResult(
                    query_id=q.id,
                    data_json={"error": str(exc)},
                    status="failure"
                )

            # push into DB
            db.add(result)
            db.commit()

        # run the async function in event loop
        asyncio.run(execute_and_store())

        return {"status": "success", "query_id": q.id}
    except Exception as e:
        return {"status": "failure", "message": str(e)}
    finally:
        db.close()
