-- ============================================================================
-- АНАЛІТИЧНИЙ БЛОК SQL-ЗАПИТІВ ТА ПРЕДСТАВЛЕНЬ (VIEWS)
-- Курсова робота: "Збір, зберігання та аналіз даних про порушення ПДР"
-- ============================================================================

-- ----------------------------------------------------------------------------
-- ЗАПИТ 1: Агрегація кількості та сум штрафів за розрізом районів та статей порушень
-- Мета: Багатовимірний аналіз концентрації конкретних видів порушень по адміністративних районах
-- ----------------------------------------------------------------------------
CREATE OR REPLACE VIEW view_analytics_by_district_and_article AS
SELECT 
    loc.city,
    loc.district,
    vt.code_article,
    vt.description AS violation_title,
    COUNT(f.id) AS violations_count,
    SUM(f.fine_amount) AS total_fine_amount,
    ROUND(AVG(f.fine_amount), 2) AS avg_fine_amount,
    SUM(f.demerit_points) AS total_demerit_points
FROM fact_violations f
JOIN dim_location loc ON f.location_id = loc.id
JOIN dim_violation_type vt ON f.violation_type_id = vt.id
GROUP BY loc.city, loc.district, vt.code_article, vt.description
ORDER BY loc.city, loc.district, violations_count DESC;

-- Базовий запит 1 для виконання:
/*
SELECT * FROM view_analytics_by_district_and_article;
*/


-- ----------------------------------------------------------------------------
-- ЗАПИТ 2: Визначення району з максимальною кількістю зафіксованих порушень
-- Мета: Застосування агрегатних функцій MAX та GROUP BY для виявлення найбільш аварійно-небезпечного району
-- ----------------------------------------------------------------------------
-- Спосіб 1: Через вкладений підзапит з MAX(COUNT) згідно академічних стандартів SQL
WITH district_counts AS (
    SELECT 
        loc.city,
        loc.district,
        COUNT(f.id) AS total_violations,
        SUM(f.fine_amount) AS total_fines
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


-- ----------------------------------------------------------------------------
-- ЗАПИТ 3: Виявлення водіїв-рецидивістів (найбільша кількість повторних правопорушень)
-- Мета: Ідентифікація хронічних порушників ПДР, аналіз накопичених штрафних балів
-- ----------------------------------------------------------------------------
CREATE OR REPLACE VIEW view_recidivist_drivers AS
SELECT 
    d.id AS driver_id,
    d.driver_license,
    d.full_name,
    d.address,
    COUNT(f.id) AS repeat_violations_count,
    SUM(f.fine_amount) AS total_penalties_accrued,
    SUM(f.demerit_points) AS total_demerit_points,
    MAX(dt.date) AS last_violation_date
FROM fact_violations f
JOIN dim_driver d ON f.driver_id = d.id
JOIN dim_date dt ON f.date_id = dt.id
GROUP BY d.id, d.driver_license, d.full_name, d.address
HAVING COUNT(f.id) > 1 -- Рецидивіст: 2 та більше зафіксованих фактів
ORDER BY repeat_violations_count DESC, total_demerit_points DESC;

-- Базовий запит 3 для виконання:
/*
SELECT * FROM view_recidivist_drivers LIMIT 20;
*/


-- ----------------------------------------------------------------------------
-- ЗАПИТ 4: Звіт по сумах незакритих (несплачених) штрафів для злісних порушників
-- Мета: Фінансовий та правовий моніторинг заборгованості перед бюджетом
-- ----------------------------------------------------------------------------
CREATE OR REPLACE VIEW view_unpaid_fines_chronic_offenders AS
SELECT 
    d.driver_license,
    d.full_name,
    COUNT(f.id) FILTER (WHERE f.is_paid = FALSE) AS unpaid_violations_count,
    COUNT(f.id) FILTER (WHERE f.is_paid = TRUE) AS paid_violations_count,
    COUNT(f.id) AS total_violations,
    SUM(CASE WHEN f.is_paid = FALSE THEN f.fine_amount ELSE 0 END) AS total_debt_amount,
    SUM(f.fine_amount) AS total_fines_incurred,
    ROUND(
        (SUM(CASE WHEN f.is_paid = FALSE THEN f.fine_amount ELSE 0 END)::NUMERIC / 
         NULLIF(SUM(f.fine_amount), 0)) * 100, 2
    ) AS debt_percentage
FROM fact_violations f
JOIN dim_driver d ON f.driver_id = d.id
GROUP BY d.driver_license, d.full_name
HAVING COUNT(f.id) >= 2 -- Злісні порушники з кількома епізодами
   AND SUM(CASE WHEN f.is_paid = FALSE THEN f.fine_amount ELSE 0 END) > 0
ORDER BY total_debt_amount DESC, unpaid_violations_count DESC;

-- Базовий запит 4 для виконання:
/*
SELECT * FROM view_unpaid_fines_chronic_offenders;
*/
