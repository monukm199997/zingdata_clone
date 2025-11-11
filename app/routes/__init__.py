from fastapi import APIRouter
from app.routes import routes_auth, routes_org, datasources,queries

api_router = APIRouter()

api_router.include_router(routes_auth.router,tags=["Auth"])
api_router.include_router(routes_org.router,tags=["Organizations"])
api_router.include_router(datasources.router,tags=["DataSources"])
api_router.include_router(queries.router,tags=["Queries"])