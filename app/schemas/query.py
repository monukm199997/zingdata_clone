# app/schemas/query.py
from pydantic import BaseModel
from typing import Any, List, Optional
from datetime import datetime

class QueryCreateIn(BaseModel):
    datasource_id: int
    sql: str

class QueryCreateOut(BaseModel):
    query_id: int
    status: str = "queued"

class QueryPreviewRequest(BaseModel):
    datasource_id: int
    sql: str

class QueryPreviewResponse(BaseModel):
    status: str
    preview: Optional[List[dict]] = None
    message: Optional[str] = None

class QueryGenerateRequest(BaseModel):
    prompt: str

class QueryResultOut(BaseModel):
    status: str
    data: Optional[Any] = None
    runtime_ms: Optional[float] = None
