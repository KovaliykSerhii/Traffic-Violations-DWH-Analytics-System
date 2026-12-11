from fastapi import APIRouter, HTTPException
from decimal import Decimal
from app.database import execute_query
from app.models import DashboardOverviewOut

router = APIRouter(prefix="/api/dashboard", tags=["Dashboard"])

@router.get("/overview", response_model=DashboardOverviewOut)
def get_dashboard_overview():
    try:
        stats_query = """
        SELECT 
            COUNT(id) AS total_violations,
            COALESCE(SUM(fine_amount), 0) AS total_fines_amount,
            COALESCE(SUM(CASE WHEN is_paid = FALSE THEN fine_amount ELSE 0 END), 0) AS total_unpaid_amount
        FROM fact_violations;
        """
        stats = execute_query(stats_query, fetch_one=True)

        drivers_query = "SELECT COUNT(id) AS total_drivers FROM dim_driver;"
        drivers_res = execute_query(drivers_query, fetch_one=True)

        etl_query = "SELECT COUNT(id) AS total_runs FROM sys_metadata;"
        etl_res = execute_query(etl_query, fetch_one=True)

        top_district_query = """
        SELECT loc.district, COUNT(f.id) AS cnt
        FROM fact_violations f
        JOIN dim_location loc ON f.location_id = loc.id
        GROUP BY loc.district
        ORDER BY cnt DESC
        LIMIT 1;
        """
        top_dist = execute_query(top_district_query, fetch_one=True)

        top_art_query = """
        SELECT vt.code_article, COUNT(f.id) AS cnt
        FROM fact_violations f
        JOIN dim_violation_type vt ON f.violation_type_id = vt.id
        GROUP BY vt.code_article
        ORDER BY cnt DESC
        LIMIT 1;
        """
        top_art = execute_query(top_art_query, fetch_one=True)

        return DashboardOverviewOut(
            total_violations=stats['total_violations'] if stats else 0,
            total_fines_amount=Decimal(str(stats['total_fines_amount'])) if stats else Decimal("0"),
            total_unpaid_amount=Decimal(str(stats['total_unpaid_amount'])) if stats else Decimal("0"),
            total_drivers_registered=drivers_res['total_drivers'] if drivers_res else 0,
            total_etl_runs=etl_res['total_runs'] if etl_res else 0,
            most_dangerous_district=top_dist['district'] if top_dist else "Немає даних",
            most_frequent_article=top_art['code_article'] if top_art else "Немає даних"
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Помилка завантаження дашборду: {str(e)}")
