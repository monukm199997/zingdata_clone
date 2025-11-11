# app/models/query.py
from sqlalchemy import Column, Integer, String, ForeignKey, DateTime, JSON, Float, Text
from sqlalchemy.sql import func
from app.core.database import Base
from sqlalchemy.orm import relationship

class Query(Base):
    __tablename__ = "queries"

    id = Column(Integer, primary_key=True, index=True)
    org_id = Column(Integer, index=True)
    user_id = Column(Integer, index=True)
    datasource_id = Column(Integer, ForeignKey("datasources.id", ondelete="CASCADE"))
    sql = Column(Text, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    results = relationship("QueryResult", back_populates="query", cascade="all,delete")

class QueryResult(Base):
    __tablename__ = "query_results"

    id = Column(Integer, primary_key=True, index=True)
    query_id = Column(Integer, ForeignKey("queries.id", ondelete="CASCADE"), index=True)
    data_json = Column(JSON, nullable=True)        # store small results inline; for large results use Redis / blob
    status = Column(String, default="pending")     # pending | success | failure
    runtime_ms = Column(Float, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    query = relationship("Query", back_populates="results")
