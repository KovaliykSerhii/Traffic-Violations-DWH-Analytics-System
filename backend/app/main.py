from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
import logging

from app.routers import dashboard, violations, etl, analytics
from app.config import settings

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("dwh_api")

app = FastAPI(
    title="Traffic Violations DWH API",
    description="Бекенд та ЕТЛ конвеєр для сховища даних аналізу порушень ПДР (Багатовимірна модель 'Зірка')",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(dashboard.router)
app.include_router(violations.router)
app.include_router(etl.router)
app.include_router(analytics.router)

@app.get("/")
def root():
    return {
        "project": "Traffic Violations DWH API",
        "status": "ONLINE",
        "docs_url": "/docs",
        "version": "1.0.0"
    }

@app.get("/health")
def health_check():
    return {"status": "HEALTHY"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app.main:app", host=settings.SERVER_HOST, port=settings.SERVER_PORT, reload=True)
