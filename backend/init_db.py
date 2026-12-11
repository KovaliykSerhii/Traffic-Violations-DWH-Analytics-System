import os
import sys
import psycopg2
from psycopg2.extensions import ISOLATION_LEVEL_AUTOCOMMIT
from app.config import settings

def ensure_database_exists():
    print(f"1. Перевірка наявності БД '{settings.DB_NAME}' на {settings.DB_HOST}:{settings.DB_PORT}...")
    try:
        conn = psycopg2.connect(
            host=settings.DB_HOST,
            port=settings.DB_PORT,
            dbname="postgres",
            user=settings.DB_USER,
            password=settings.DB_PASSWORD
        )
        conn.set_isolation_level(ISOLATION_LEVEL_AUTOCOMMIT)
        with conn.cursor() as cur:
            cur.execute(f"SELECT 1 FROM pg_catalog.pg_database WHERE datname = '{settings.DB_NAME}';")
            exists = cur.fetchone()
            if not exists:
                print(f"   Створення бази даних '{settings.DB_NAME}'...")
                cur.execute(f"CREATE DATABASE {settings.DB_NAME};")
                print(f"   Базу '{settings.DB_NAME}' успішно створено!")
            else:
                print(f"   База даних '{settings.DB_NAME}' вже існує.")
        conn.close()
    except Exception as e:
        print(f"   [УВАГА] Не вдалося автоматично перевірити/створити БД через postgres: {e}")
        print("   Спробуємо підключитися напряму...")

def run_sql_file(conn, file_path, label=""):
    print(f"-> Запуск {label} ({os.path.basename(file_path)})...")
    with open(file_path, 'r', encoding='utf-8') as f:
        sql = f.read()
    with conn.cursor() as cur:
        cur.execute(sql)
    conn.commit()
    print(f"   Успішно виконано: {os.path.basename(file_path)}")

def init_database():
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    schema_file = os.path.join(base_dir, "database", "schema.sql")
    seed_file = os.path.join(base_dir, "database", "seed_data.sql")
    analytical_file = os.path.join(base_dir, "database", "analytical_queries.sql")

    ensure_database_exists()

    print(f"\n2. Підключення до DWH '{settings.DB_NAME}'...")
    try:
        conn = psycopg2.connect(
            host=settings.DB_HOST,
            port=settings.DB_PORT,
            dbname=settings.DB_NAME,
            user=settings.DB_USER,
            password=settings.DB_PASSWORD
        )
        print("   З'єднання встановлено!")

        has_data = False
        with conn.cursor() as cur:
            cur.execute("""
                SELECT EXISTS (
                    SELECT FROM information_schema.tables 
                    WHERE table_schema = 'public' AND table_name = 'fact_violations'
                );
            """)
            table_exists = cur.fetchone()[0]
            if table_exists:
                cur.execute("SELECT COUNT(*) FROM fact_violations;")
                count = cur.fetchone()[0]
                if count > 0:
                    has_data = True

        if has_data:
            print("\n   [i] База даних вже містить дані. Пропускаємо повторну генерацію, щоб зберегти існуючі записи.")
            run_sql_file(conn, analytical_file, "Створення/Оновлення аналітичних Views")
        else:
            run_sql_file(conn, schema_file, "Розгортання схеми 'Зірка' (Таблиці та індекси)")

            print("\n-> Генерація масиву BIG DATA (50 000+ фактів, 3 000 водіїв, 4 000 авто)...")
            run_sql_file(conn, seed_file, "Завантаження масивного набору даних")

            run_sql_file(conn, analytical_file, "Створення аналітичних Views")

        with conn.cursor() as cur:
            cur.execute("SELECT COUNT(*) FROM fact_violations;")
            total_facts = cur.fetchone()[0]
            cur.execute("SELECT COUNT(*) FROM dim_driver;")
            total_drivers = cur.fetchone()[0]
            cur.execute("SELECT COUNT(*) FROM dim_vehicle;")
            total_vehicles = cur.fetchone()[0]

        conn.close()

        print("\n" + "="*70)
        print(" УСПІШНО! СХОВИЩЕ ДАНИХ НАПОВНЕНО ВЕЛИКИМ ОБСЯГОМ ДАНИХ (BIG DATA):")
        print(f"  • Фактів правопорушень (fact_violations): {total_facts:,} рядків")
        print(f"  • Унікальних водіїв (dim_driver):        {total_drivers:,} осіб")
        print(f"  • Транспортних засобів (dim_vehicle):    {total_vehicles:,} авто")
        print("="*70)

    except psycopg2.OperationalError as e:
        print(f"\n[ПОМИЛКА ПІДКЛЮЧЕННЯ ДО POSTGRESQL]:")
        print(f"{e}")
        print("\nПідказка: переконайтеся, що служба PostgreSQL запущена та перевірте пароль у файлі backend/.env (за замовчуванням postgres / postgres).")
    except Exception as e:
        print(f"\n[ПОМИЛКА]: {e}")

if __name__ == "__main__":
    init_database()
