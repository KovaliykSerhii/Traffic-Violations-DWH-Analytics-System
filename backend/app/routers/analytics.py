from fastapi import APIRouter, HTTPException
from typing import List
from app.database import execute_query
from app.models import (
    AnalyticsDistrictArticleOut,
    AnalyticsMaxDistrictOut,
    AnalyticsRecidivistOut,
    AnalyticsUnpaidFinesOut
)

router = APIRouter(prefix="/api/analytics", tags=["Analytical Reports"])

@router.get("/by-district-and-article", response_model=List[AnalyticsDistrictArticleOut])
def get_analytics_by_district_and_article():
    query = """
    SELECT 
        loc.city,
        loc.district,
        vt.code_article,
        vt.description AS violation_title,
        COUNT(f.id) AS violations_count,
        COALESCE(SUM(f.fine_amount), 0) AS total_fine_amount,
        COALESCE(ROUND(AVG(f.fine_amount), 2), 0) AS avg_fine_amount,
        COALESCE(SUM(f.demerit_points), 0) AS total_demerit_points
    FROM fact_violations f
    JOIN dim_location loc ON f.location_id = loc.id
    JOIN dim_violation_type vt ON f.violation_type_id = vt.id
    GROUP BY loc.city, loc.district, vt.code_article, vt.description
    ORDER BY loc.district, violations_count DESC;
    """
    return execute_query(query)


@router.get("/max-violations-district", response_model=List[AnalyticsMaxDistrictOut])
def get_district_with_max_violations():
    query = """
    WITH district_counts AS (
        SELECT 
            loc.city,
            loc.district,
            COUNT(f.id) AS total_violations,
            COALESCE(SUM(f.fine_amount), 0) AS total_fines
        FROM fact_violations f
        JOIN dim_location loc ON f.location_id = loc.id
        GROUP BY loc.city, loc.district
    )
    SELECT 
        city,
        district,
        total_violations,
        total_fines
    FROM district_counts
    WHERE total_violations = (SELECT MAX(total_violations) FROM district_counts);
    """
    return execute_query(query)


@router.get("/recidivists", response_model=List[AnalyticsRecidivistOut])
def get_recidivist_drivers(limit: int = 100):
    query = """
    SELECT 
        d.id AS driver_id,
        d.driver_license,
        d.full_name,
        d.address,
        COUNT(f.id) AS repeat_violations_count,
        COALESCE(SUM(f.fine_amount), 0) AS total_penalties_accrued,
        COALESCE(SUM(f.demerit_points), 0) AS total_demerit_points,
        MAX(dt.date) AS last_violation_date
    FROM fact_violations f
    JOIN dim_driver d ON f.driver_id = d.id
    JOIN dim_date dt ON f.date_id = dt.id
    GROUP BY d.id, d.driver_license, d.full_name, d.address
    HAVING COUNT(f.id) > 1
    ORDER BY repeat_violations_count DESC, total_demerit_points DESC
    LIMIT %s;
    """
    return execute_query(query, (limit,))


@router.get("/chronic-unpaid-fines", response_model=List[AnalyticsUnpaidFinesOut])
def get_chronic_unpaid_fines(limit: int = 100):
    query = """
    SELECT 
        d.driver_license,
        d.full_name,
        COUNT(f.id) FILTER (WHERE f.is_paid = FALSE) AS unpaid_violations_count,
        COUNT(f.id) FILTER (WHERE f.is_paid = TRUE) AS paid_violations_count,
        COUNT(f.id) AS total_violations,
        COALESCE(SUM(CASE WHEN f.is_paid = FALSE THEN f.fine_amount ELSE 0 END), 0) AS total_debt_amount,
        COALESCE(SUM(f.fine_amount), 0) AS total_fines_incurred,
        COALESCE(ROUND(
            (SUM(CASE WHEN f.is_paid = FALSE THEN f.fine_amount ELSE 0 END)::NUMERIC / 
             NULLIF(SUM(f.fine_amount), 0)) * 100, 2
        ), 0) AS debt_percentage
    FROM fact_violations f
    JOIN dim_driver d ON f.driver_id = d.id
    GROUP BY d.driver_license, d.full_name
    HAVING COUNT(f.id) >= 2 
       AND SUM(CASE WHEN f.is_paid = FALSE THEN f.fine_amount ELSE 0 END) > 0
    ORDER BY total_debt_amount DESC, unpaid_violations_count DESC
    LIMIT %s;
    """
    return execute_query(query, (limit,))
