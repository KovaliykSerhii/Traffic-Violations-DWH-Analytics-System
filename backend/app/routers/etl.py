import os
from fastapi import APIRouter, UploadFile, File, HTTPException, Body
from typing import List, Optional
from app.models import MetadataLogOut
from app.etl.etl_service import ETLService
from app.database import execute_query

router = APIRouter(prefix="/api/etl", tags=["ETL Management"])

@router.post("/upload-csv")
async def upload_violations_csv(file: UploadFile = File(...)):
    try:
        content = await file.read()
        csv_str = content.decode('utf-8')
        result = ETLService.process_csv_violations(csv_str)
        return result
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Помилка обробки CSV: {str(e)}")

@router.post("/upload-json")
async def upload_articles_json(file: UploadFile = File(...)):
    try:
        content = await file.read()
        json_str = content.decode('utf-8')
        result = ETLService.process_json_violation_types(json_str)
        return result
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Помилка обробки JSON: {str(e)}")

@router.post("/run-sample-etl")
def run_sample_etl():
    base_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    json_path = os.path.join(base_dir, "sample_data", "kupap_articles.json")
    csv_path = os.path.join(base_dir, "sample_data", "violations_sample.csv")

    results = {}

    if os.path.exists(json_path):
        with open(json_path, "r", encoding="utf-8") as f:
            results["json_import"] = ETLService.process_json_violation_types(f.read())
    else:
        results["json_import"] = {"status": "SKIPPED", "message": "Файл не знайдено"}

    if os.path.exists(csv_path):
        with open(csv_path, "r", encoding="utf-8") as f:
            results["csv_import"] = ETLService.process_csv_violations(f.read())
    else:
        results["csv_import"] = {"status": "SKIPPED", "message": "Файл не знайдено"}

    return {"message": "Зразок ЕТЛ успішно виконано", "results": results}

@router.get("/metadata-logs", response_model=List[MetadataLogOut])
def get_metadata_logs():
    query = """
    SELECT id, etl_process_name, execution_time, rows_inserted, status, details
    FROM sys_metadata
    ORDER BY execution_time DESC
    LIMIT 100;
    """
    return execute_query(query)
