from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.models.datasource import DataSource, DataSourceLog
from app.schemas.datasource import (
    DataSourceCreate,
    DataSourceResponse,
    DataSourceTestResponse,
    TableInfo,
    TableColumn,
)
from app.core.security import encrypt_text, decrypt_text
from app.routes.deps import get_current_user
from app.models.membership import Membership
from psycopg2 import connect
from psycopg2.errors import OperationalError
import json

router = APIRouter(prefix="/api/dataSources", tags=["DataSources"])


# helper: role check
def check_role(db: Session, user_id: int, org_id: int, allowed_roles: list):
    membership = db.query(Membership).filter_by(user_id=user_id, org_id=org_id).first()
    if not membership or membership.role not in allowed_roles:
        raise HTTPException(status_code=403, detail="Not allowed")


# 1️⃣ Add data source
@router.post("/", response_model=DataSourceResponse)
def add_datasource(
    payload: DataSourceCreate,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    check_role(db, current_user.id, current_user.org_id, ["Admin", "Analyst"])

    config = {
        "host": payload.host,
        "port": payload.port,
        "dbname": payload.database,
        "user": payload.username,
        "password": encrypt_text(payload.password),
    }

    ds = DataSource(
        org_id=current_user.org_id,
        name=payload.name,
        type=payload.type,
        config_json=config,
    )
    db.add(ds)
    db.commit()
    db.refresh(ds)

    db.add(
        DataSourceLog(
            datasource_id=ds.id, message="Datasource created", status="success"
        )
    )
    db.commit()

    return ds


# 2️⃣ List datasources
@router.get("/", response_model=list[DataSourceResponse])
def list_datasources(
    db: Session = Depends(get_db), current_user=Depends(get_current_user)
):
    datasources = db.query(DataSource).filter_by(org_id=current_user.org_id).all()
    return datasources


# 3️⃣ Validate connection
@router.post("/{ds_id}/test", response_model=DataSourceTestResponse)
def test_connection(
    ds_id: int, db: Session = Depends(get_db), current_user=Depends(get_current_user)
):
    ds = db.query(DataSource).filter_by(id=ds_id, org_id=current_user.org_id).first()
    if not ds:
        raise HTTPException(status_code=404, detail="Datasource not found")

    conf = ds.config_json
    try:
        conn = connect(
            host=conf["host"],
            port=conf["port"],
            dbname=conf["dbname"],
            user=conf["user"],
            password=decrypt_text(conf["password"]),
            connect_timeout=5,
        )
        conn.close()
        status = "success"
        msg = "Connection successful."
    except OperationalError as e:
        status = "failure"
        msg = str(e)
    db.add(DataSourceLog(datasource_id=ds.id, message=msg, status=status))
    db.commit()
    return DataSourceTestResponse(status=status, message=msg)


# 4️⃣ List tables
@router.get("/{ds_id}/tables", response_model=list[TableInfo])
def list_tables(
    ds_id: int, db: Session = Depends(get_db), current_user=Depends(get_current_user)
):
    ds = db.query(DataSource).filter_by(id=ds_id, org_id=current_user.org_id).first()
    if not ds:
        raise HTTPException(status_code=404, detail="Datasource not found")

    conf = ds.config_json
    try:
        conn = connect(
            host=conf["host"],
            port=conf["port"],
            dbname=conf["dbname"],
            user=conf["user"],
            password=decrypt_text(conf["password"]),
        )
        cursor = conn.cursor()
        cursor.execute(
            """
            SELECT table_name FROM information_schema.tables
            WHERE table_schema = 'public'
        """
        )
        tables = cursor.fetchall()
        result = []
        for (tname,) in tables:
            cursor.execute(
                f"""
                SELECT column_name, data_type FROM information_schema.columns
                WHERE table_name = '{tname}'
            """
            )
            cols = [TableColumn(name=c[0], type=c[1]) for c in cursor.fetchall()]
            result.append(TableInfo(name=tname, columns=cols))
        cursor.close()
        conn.close()
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
