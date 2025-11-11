from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Annotated
from datetime import datetime

class DataSourceCreate(BaseModel):
    name: str
    type: str = "postgres"
    host: str
    port: int
    database: str
    username: str
    password: str

class DataSourceResponse(BaseModel):
    id: int
    name: str
    type: str
    created_at: datetime

    class Config:
        from_attributes = True

class DataSourceTestResponse(BaseModel):
    status: str
    message: str

class TableColumn(BaseModel):
    name: str
    type: str

class TableInfo(BaseModel):
    name: str
    columns: List[TableColumn]
