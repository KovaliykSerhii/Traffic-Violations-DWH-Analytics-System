-- ============================================================================
-- СХЕМА СХОВИЩА ДАНИХ (DATA WAREHOUSE) - ТИП "ЗІРКА" (STAR SCHEMA)
-- Тема: "Розробка програмного забезпечення для збору, зберігання та аналізу даних
--        про порушення правил дорожнього руху"
-- СУБД: PostgreSQL 14+
-- ============================================================================

-- Очищення попередніх об'єктів при перезапуску
DROP TABLE IF EXISTS fact_violations CASCADE;
DROP TABLE IF EXISTS dim_date CASCADE;
DROP TABLE IF EXISTS dim_driver CASCADE;
DROP TABLE IF EXISTS dim_vehicle CASCADE;
DROP TABLE IF EXISTS dim_location CASCADE;
DROP TABLE IF EXISTS dim_violation_type CASCADE;
DROP TABLE IF EXISTS sys_metadata CASCADE;

-- ----------------------------------------------------------------------------
-- 1. ТАБЛИЦІ ВИМІРІВ (DIMENSION TABLES)
-- ----------------------------------------------------------------------------

-- 1.1. Вимір Часу (dim_date)
-- Дозволяє проводити зрізи за роками, кварталами, місяцями, днями тижня
CREATE TABLE dim_date (
    id SERIAL PRIMARY KEY,
    date DATE NOT NULL UNIQUE,
    day INT NOT NULL CHECK (day BETWEEN 1 AND 31),
    month INT NOT NULL CHECK (month BETWEEN 1 AND 12),
    quarter INT NOT NULL CHECK (quarter BETWEEN 1 AND 4),
    year INT NOT NULL CHECK (year >= 2000),
    day_of_week VARCHAR(20) NOT NULL -- 'Понеділок', 'Вівторок' тощо
);

CREATE INDEX idx_dim_date_lookup ON dim_date(date);
CREATE INDEX idx_dim_date_ym ON dim_date(year, month);

-- 1.2. Вимір Водія (dim_driver)
CREATE TABLE dim_driver (
    id SERIAL PRIMARY KEY,
    driver_license VARCHAR(32) NOT NULL UNIQUE,
    full_name VARCHAR(150) NOT NULL,
    birth_date DATE,
    address VARCHAR(255)
);

CREATE INDEX idx_dim_driver_license ON dim_driver(driver_license);
CREATE INDEX idx_dim_driver_name ON dim_driver(full_name);

-- 1.3. Вимір Транспортного засобу (dim_vehicle)
CREATE TABLE dim_vehicle (
    id SERIAL PRIMARY KEY,
    plate_number VARCHAR(20) NOT NULL UNIQUE,
    brand VARCHAR(60) NOT NULL,
    model VARCHAR(60) NOT NULL,
    color VARCHAR(40),
    year INT CHECK (year >= 1970 AND year <= 2030)
);

CREATE INDEX idx_dim_vehicle_plate ON dim_vehicle(plate_number);

-- 1.4. Вимір Локації (dim_location)
CREATE TABLE dim_location (
    id SERIAL PRIMARY KEY,
    city VARCHAR(80) NOT NULL,
    district VARCHAR(100) NOT NULL,
    street VARCHAR(150) NOT NULL,
    latitude NUMERIC(9, 6),
    longitude NUMERIC(9, 6),
    CONSTRAINT uq_location UNIQUE (city, district, street)
);

CREATE INDEX idx_dim_location_district ON dim_location(district);

-- 1.5. Вимір Типу порушення (dim_violation_type)
-- Кодекс України про адміністративні правопорушення (КУпАП)
CREATE TABLE dim_violation_type (
    id SERIAL PRIMARY KEY,
    code_article VARCHAR(50) NOT NULL UNIQUE, -- Наприклад "ст. 122 ч.1 КУпАП"
    description TEXT NOT NULL,
    base_fine NUMERIC(10, 2) NOT NULL DEFAULT 340.00
);

CREATE INDEX idx_dim_violation_code ON dim_violation_type(code_article);

-- ----------------------------------------------------------------------------
-- 2. ТАБЛИЦЯ ФАКТІВ (FACT TABLE)
-- ----------------------------------------------------------------------------

-- Центральна сутність сховища даних з гранулярністю "Один факт фіксації правопорушення"
CREATE TABLE fact_violations (
    id SERIAL PRIMARY KEY,
    date_id INT NOT NULL REFERENCES dim_date(id) ON DELETE RESTRICT,
    driver_id INT NOT NULL REFERENCES dim_driver(id) ON DELETE RESTRICT,
    vehicle_id INT NOT NULL REFERENCES dim_vehicle(id) ON DELETE RESTRICT,
    location_id INT NOT NULL REFERENCES dim_location(id) ON DELETE RESTRICT,
    violation_type_id INT NOT NULL REFERENCES dim_violation_type(id) ON DELETE RESTRICT,
    fine_amount NUMERIC(10, 2) NOT NULL CHECK (fine_amount >= 0),
    demerit_points INT NOT NULL DEFAULT 0 CHECK (demerit_points >= 0),
    is_paid BOOLEAN NOT NULL DEFAULT FALSE,
    created_at TIMESTAMP WITHOUT TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- Індекси для швидкої агрегації та з'єднання (Star Schema joins)
CREATE INDEX idx_fact_date_id ON fact_violations(date_id);
CREATE INDEX idx_fact_driver_id ON fact_violations(driver_id);
CREATE INDEX idx_fact_vehicle_id ON fact_violations(vehicle_id);
CREATE INDEX idx_fact_location_id ON fact_violations(location_id);
CREATE INDEX idx_fact_violation_type_id ON fact_violations(violation_type_id);
CREATE INDEX idx_fact_is_paid ON fact_violations(is_paid);

-- ----------------------------------------------------------------------------
-- 3. ТАБЛИЦЯ МЕТАДАНИХ (METADATA TABLE ДЛЯ ЕТЛ-ПРОЦЕСІВ)
-- ----------------------------------------------------------------------------

CREATE TABLE sys_metadata (
    id SERIAL PRIMARY KEY,
    etl_process_name VARCHAR(120) NOT NULL,
    execution_time TIMESTAMP WITHOUT TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    rows_inserted INT NOT NULL DEFAULT 0,
    status VARCHAR(30) NOT NULL CHECK (status IN ('SUCCESS', 'FAILED', 'IN_PROGRESS', 'WARNING')),
    details TEXT
);

CREATE INDEX idx_sys_metadata_exec_time ON sys_metadata(execution_time DESC);

-- ----------------------------------------------------------------------------
-- 4. ДОПОМІЖНА ХРАНИМА ФУНКЦІЯ: ГЕНЕРАЦІЯ ВИМІРУ ДАТ
-- ----------------------------------------------------------------------------

CREATE OR REPLACE FUNCTION fn_populate_dim_date(start_date DATE, end_date DATE)
RETURNS VOID AS $$
DECLARE
    curr_date DATE := start_date;
    ua_days TEXT[] := ARRAY['Неділя', 'Понеділок', 'Вівторок', 'Середа', 'Четвер', 'П''ятниця', 'Субота'];
    dow_idx INT;
BEGIN
    WHILE curr_date <= end_date LOOP
        dow_idx := EXTRACT(DOW FROM curr_date)::INT;
        INSERT INTO dim_date (date, day, month, quarter, year, day_of_week)
        VALUES (
            curr_date,
            EXTRACT(DAY FROM curr_date)::INT,
            EXTRACT(MONTH FROM curr_date)::INT,
            EXTRACT(QUARTER FROM curr_date)::INT,
            EXTRACT(YEAR FROM curr_date)::INT,
            ua_days[dow_idx + 1]
        )
        ON CONFLICT (date) DO NOTHING;

        curr_date := curr_date + INTERVAL '1 day';
    END LOOP;
END;
$$ LANGUAGE plpgsql;

-- Попереднє наповнення календаря на 2024-2026 роки
SELECT fn_populate_dim_date('2024-01-01', '2026-12-31');
