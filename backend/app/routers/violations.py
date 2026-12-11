from fastapi import APIRouter, HTTPException, Query
from typing import List, Optional
from app.models import ViolationDetailOut, ManualViolationInput
from app.database import execute_query, execute_mutation
from app.etl.etl_service import ETLService

router = APIRouter(prefix="/api/violations", tags=["Violations"])

@router.get("", response_model=List[ViolationDetailOut])
def get_violations(
    district: Optional[str] = Query(None, description="Фільтр за районом"),
    is_paid: Optional[bool] = Query(None, description="Фільтр за статусом оплати"),
    search: Optional[str] = Query(None, description="Пошук за водієм або номером авто"),
    limit: int = Query(50, ge=1, le=500),
    offset: int = Query(0, ge=0)
):
    query = """
    SELECT 
        f.id,
        dt.date AS violation_date,
        d.full_name AS driver_name,
        d.driver_license,
        v.plate_number,
        (v.brand || ' ' || v.model) AS vehicle_desc,
        loc.city,
        loc.district,
        loc.street,
        vt.code_article,
        vt.description AS article_desc,
        f.fine_amount,
        f.demerit_points,
        f.is_paid
    FROM fact_violations f
    JOIN dim_date dt ON f.date_id = dt.id
    JOIN dim_driver d ON f.driver_id = d.id
    JOIN dim_vehicle v ON f.vehicle_id = v.id
    JOIN dim_location loc ON f.location_id = loc.id
    JOIN dim_violation_type vt ON f.violation_type_id = vt.id
    WHERE 1=1
    """
    params = []
    if district:
        query += " AND loc.district = %s"
        params.append(district)
    if is_paid is not None:
        query += " AND f.is_paid = %s"
        params.append(is_paid)
    if search:
        query += " AND (d.full_name ILIKE %s OR v.plate_number ILIKE %s OR d.driver_license ILIKE %s)"
        pattern = f"%{search}%"
        params.extend([pattern, pattern, pattern])

    query += " ORDER BY dt.date DESC, f.id DESC LIMIT %s OFFSET %s;"
    params.extend([limit, offset])

    return execute_query(query, tuple(params))

@router.post("", status_code=201)
def create_manual_violation(data: ManualViolationInput):
    try:
        fact_id = ETLService.insert_manual_violation(data)
        return {"id": fact_id, "message": "Правопорушення успішно зафіксовано в сховищі"}
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Помилка створення порушення: {str(e)}")

@router.patch("/{violation_id}/toggle-payment")
def toggle_violation_payment(violation_id: int):
    query = """
    UPDATE fact_violations 
    SET is_paid = NOT is_paid
    WHERE id = %s
    RETURNING id, is_paid;
    """
    res = execute_query(query, (violation_id,), fetch_one=True)
    if not res:
        raise HTTPException(status_code=404, detail="Порушення не знайдено")
    return {"id": res['id'], "is_paid": res['is_paid'], "message": "Статус оплати оновлено"}

@router.get("/districts", response_model=List[str])
def get_available_districts():
    query = "SELECT DISTINCT district FROM dim_location ORDER BY district;"
    rows = execute_query(query)
    return [r['district'] for r in rows]

@router.get("/articles", response_model=List[dict])
def get_available_articles():
    query = "SELECT id, code_article, description, base_fine FROM dim_violation_type ORDER BY code_article;"
    return execute_query(query)
