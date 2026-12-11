import io
import csv
import json
import logging
from datetime import datetime, date
from decimal import Decimal
from typing import List, Dict, Any, Tuple

from app.database import get_db, execute_query, execute_mutation
from app.models import ManualViolationInput

logger = logging.getLogger("etl_service")

UKRAINIAN_WEEKDAYS = [
    'Понеділок', 'Вівторок', 'Середа', 'Четвер', 'П\'ятниця', 'Субота', 'Неділя'
]

def log_etl_metadata(process_name: str, rows_inserted: int, status: str, details: str = None) -> int:
    query = """
    INSERT INTO sys_metadata (etl_process_name, execution_time, rows_inserted, status, details)
    VALUES (%s, CURRENT_TIMESTAMP, %s, %s, %s)
    RETURNING id;
    """
    return execute_mutation(query, (process_name, rows_inserted, status, details), return_id=True)


def ensure_date_dimension(cur, v_date: date) -> int:
    cur.execute("SELECT id FROM dim_date WHERE date = %s;", (v_date,))
    row = cur.fetchone()
    if row:
        return row['id']
    
    day = v_date.day
    month = v_date.month
    quarter = (month - 1) // 3 + 1
    year = v_date.year
    day_of_week = UKRAINIAN_WEEKDAYS[v_date.weekday()]
    
    cur.execute("""
        INSERT INTO dim_date (date, day, month, quarter, year, day_of_week)
        VALUES (%s, %s, %s, %s, %s, %s)
        RETURNING id;
    """, (v_date, day, month, quarter, year, day_of_week))
    return cur.fetchone()['id']


def get_or_create_driver(cur, license_num: str, full_name: str, birth_date=None, address=None) -> int:
    cur.execute("SELECT id FROM dim_driver WHERE driver_license = %s;", (license_num,))
    row = cur.fetchone()
    if row:
        return row['id']
    
    cur.execute("""
        INSERT INTO dim_driver (driver_license, full_name, birth_date, address)
        VALUES (%s, %s, %s, %s)
        RETURNING id;
    """, (license_num, full_name, birth_date, address or "Не вказано"))
    return cur.fetchone()['id']


def get_or_create_vehicle(cur, plate_num: str, brand="Невідомо", model="Невідомо", color=None, year=None) -> int:
    cur.execute("SELECT id FROM dim_vehicle WHERE plate_number = %s;", (plate_num,))
    row = cur.fetchone()
    if row:
        return row['id']
    
    cur.execute("""
        INSERT INTO dim_vehicle (plate_number, brand, model, color, year)
        VALUES (%s, %s, %s, %s, %s)
        RETURNING id;
    """, (plate_num, brand, model, color or "Не вказано", year or 2018))
    return cur.fetchone()['id']


def get_or_create_location(cur, city: str, district: str, street: str, lat=None, lon=None) -> int:
    cur.execute("""
        SELECT id FROM dim_location 
        WHERE city = %s AND district = %s AND street = %s;
    """, (city, district, street))
    row = cur.fetchone()
    if row:
        return row['id']
    
    cur.execute("""
        INSERT INTO dim_location (city, district, street, latitude, longitude)
        VALUES (%s, %s, %s, %s, %s)
        RETURNING id;
    """, (city, district, street, lat or 50.4501, lon or 30.5234))
    return cur.fetchone()['id']


def get_or_create_violation_type(cur, code_article: str, description=None, base_fine=Decimal("340.00")) -> int:
    cur.execute("SELECT id FROM dim_violation_type WHERE code_article = %s;", (code_article,))
    row = cur.fetchone()
    if row:
        return row['id']
    
    desc = description or f"Правопорушення згідно {code_article}"
    cur.execute("""
        INSERT INTO dim_violation_type (code_article, description, base_fine)
        VALUES (%s, %s, %s)
        RETURNING id;
    """, (code_article, desc, base_fine))
    return cur.fetchone()['id']


class ETLService:
    @staticmethod
    def process_json_violation_types(json_content: str) -> Dict[str, Any]:
        try:
            data = json.loads(json_content)
            if not isinstance(data, list):
                raise ValueError("JSON має містити список об'єктів статей")
            
            inserted_count = 0
            with get_db() as conn:
                with conn.cursor() as cur:
                    for item in data:
                        code = item.get("code_article")
                        desc = item.get("description", "")
                        fine = Decimal(str(item.get("base_fine", 340.00)))
                        
                        cur.execute("""
                            INSERT INTO dim_violation_type (code_article, description, base_fine)
                            VALUES (%s, %s, %s)
                            ON CONFLICT (code_article) DO UPDATE 
                            SET description = EXCLUDED.description,
                                base_fine = EXCLUDED.base_fine;
                        """, (code, desc, fine))
                        inserted_count += 1
            
            log_etl_metadata(
                process_name="ETL_IMPORT_JSON_ARTICLES",
                rows_inserted=inserted_count,
                status="SUCCESS",
                details=f"Успішно оновлено/додано {inserted_count} статей КУпАП"
            )
            return {"status": "SUCCESS", "rows_inserted": inserted_count, "message": "Дані JSON успішно імпортовано"}
        except Exception as e:
            logger.error(f"Error in process_json_violation_types: {e}")
            log_etl_metadata(
                process_name="ETL_IMPORT_JSON_ARTICLES",
                rows_inserted=0,
                status="FAILED",
                details=f"Помилка: {str(e)}"
            )
            raise e

    @staticmethod
    def process_csv_violations(csv_content: str) -> Dict[str, Any]:
        try:
            reader = csv.DictReader(io.StringIO(csv_content))
            inserted_facts = 0

            with get_db() as conn:
                with conn.cursor() as cur:
                    for row in reader:
                        v_date_str = row.get("violation_date", "").strip()
                        v_date = datetime.strptime(v_date_str, "%Y-%m-%d").date()
                        date_id = ensure_date_dimension(cur, v_date)

                        driver_id = get_or_create_driver(
                            cur,
                            license_num=row.get("driver_license", "").strip(),
                            full_name=row.get("full_name", "").strip(),
                            birth_date=row.get("birth_date") or None,
                            address=row.get("address") or None
                        )

                        vehicle_id = get_or_create_vehicle(
                            cur,
                            plate_num=row.get("plate_number", "").strip(),
                            brand=row.get("brand", "Невідомо").strip(),
                            model=row.get("model", "Невідомо").strip(),
                            color=row.get("color"),
                            year=int(row["year"]) if row.get("year") else None
                        )

                        location_id = get_or_create_location(
                            cur,
                            city=row.get("city", "Київ").strip(),
                            district=row.get("district", "Центральний").strip(),
                            street=row.get("street", "Головна").strip()
                        )

                        code_art = row.get("code_article", "ст. 122 ч.1").strip()
                        violation_type_id = get_or_create_violation_type(cur, code_art)

                        fine_amt = Decimal(str(row.get("fine_amount", 340.00)))
                        demerit_pts = int(row.get("demerit_points", 1))
                        is_paid_val = str(row.get("is_paid", "false")).lower() in ('true', '1', 't', 'yes', 'так')

                        cur.execute("""
                            INSERT INTO fact_violations 
                            (date_id, driver_id, vehicle_id, location_id, violation_type_id, fine_amount, demerit_points, is_paid)
                            VALUES (%s, %s, %s, %s, %s, %s, %s, %s);
                        """, (date_id, driver_id, vehicle_id, location_id, violation_type_id, fine_amt, demerit_pts, is_paid_val))
                        inserted_facts += 1

            log_etl_metadata(
                process_name="ETL_IMPORT_CSV_VIOLATIONS",
                rows_inserted=inserted_facts,
                status="SUCCESS",
                details=f"Трансформовано та завантажено {inserted_facts} фактів правопорушень у схему 'Зірка'"
            )
            return {"status": "SUCCESS", "rows_inserted": inserted_facts, "message": "Дані CSV успішно інтегровано в DWH"}
        except Exception as e:
            logger.error(f"Error in process_csv_violations: {e}")
            log_etl_metadata(
                process_name="ETL_IMPORT_CSV_VIOLATIONS",
                rows_inserted=0,
                status="FAILED",
                details=f"Помилка: {str(e)}"
            )
            raise e

    @staticmethod
    def insert_manual_violation(data: ManualViolationInput) -> int:
        with get_db() as conn:
            with conn.cursor() as cur:
                date_id = ensure_date_dimension(cur, data.violation_date)
                driver_id = get_or_create_driver(cur, data.driver_license, data.driver_name)
                vehicle_id = get_or_create_vehicle(cur, data.plate_number, data.vehicle_brand, data.vehicle_model)
                location_id = get_or_create_location(cur, data.city, data.district, data.street)
                violation_type_id = get_or_create_violation_type(cur, data.code_article)

                cur.execute("""
                    INSERT INTO fact_violations 
                    (date_id, driver_id, vehicle_id, location_id, violation_type_id, fine_amount, demerit_points, is_paid)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                    RETURNING id;
                """, (date_id, driver_id, vehicle_id, location_id, violation_type_id, data.fine_amount, data.demerit_points, data.is_paid))
                fact_id = cur.fetchone()['id']
                
        log_etl_metadata(
            process_name="MANUAL_VIOLATION_INPUT",
            rows_inserted=1,
            status="SUCCESS",
            details=f"Додано факт порушення ID: {fact_id} для водія {data.driver_name}"
        )
        return fact_id
