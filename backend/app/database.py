import psycopg2
from psycopg2.extras import RealDictCursor
import logging
from contextlib import contextmanager
from app.config import settings

logger = logging.getLogger("dwh_database")
logging.basicConfig(level=logging.INFO)

def get_connection():
    
    return psycopg2.connect(
        host=settings.DB_HOST,
        port=settings.DB_PORT,
        dbname=settings.DB_NAME,
        user=settings.DB_USER,
        password=settings.DB_PASSWORD,
        cursor_factory=RealDictCursor
    )

@contextmanager
def get_db():
    conn = None
    try:
        conn = get_connection()
        yield conn
        conn.commit()
    except Exception as e:
        if conn:
            conn.rollback()
        logger.error(f"Database error: {e}")
        raise
    finally:
        if conn:
            conn.close()

def execute_query(query: str, params: tuple = None, fetch_one: bool = False, fetch_all: bool = True):
    with get_db() as conn:
        with conn.cursor() as cur:
            cur.execute(query, params)
            if fetch_one:
                return cur.fetchone()
            if fetch_all:
                return cur.fetchall()
            return None

def execute_mutation(query: str, params: tuple = None, return_id: bool = False):
    with get_db() as conn:
        with conn.cursor() as cur:
            cur.execute(query, params)
            if return_id:
                res = cur.fetchone()
                return res['id'] if res and 'id' in res else None
            return cur.rowcount
