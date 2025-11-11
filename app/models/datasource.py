from sqlalchemy import Column, Integer, String, ForeignKey, DateTime, Text, JSON
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
from app.core.database import Base

class DataSource(Base):
    __tablename__ = "datasources"

    id = Column(Integer, primary_key=True, index=True)
    org_id = Column(Integer, ForeignKey("organizations.id", ondelete="CASCADE"))
    name = Column(String, nullable=False)
    type = Column(String, nullable=False, default="postgres")
    config_json = Column(JSON, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    organization = relationship("Organization", back_populates="datasources")
    logs = relationship("DataSourceLog", back_populates="datasource", cascade="all,delete")

class DataSourceLog(Base):
    __tablename__ = "datasource_logs"

    id = Column(Integer, primary_key=True, index=True)
    datasource_id = Column(Integer, ForeignKey("datasources.id", ondelete="CASCADE"))
    message = Column(Text)
    status = Column(String)
    timestamp = Column(DateTime(timezone=True), server_default=func.now())

    datasource = relationship("DataSource", back_populates="logs")
