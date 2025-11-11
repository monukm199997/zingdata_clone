from fastapi import FastAPI
# from app.routes import routes_org, routes_auth, datasources
from app.core import database
from app.routes import api_router



app = FastAPI(title="ZingData Clone Backend")


@app.get("/")
def read_root():
    return {"message": "ZingData Clone Backend Running"}


# create DB tables (for development convenience)
database.Base.metadata.create_all(bind=database.engine)

app.include_router(api_router)
