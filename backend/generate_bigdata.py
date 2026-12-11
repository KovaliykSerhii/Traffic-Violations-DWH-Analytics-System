import sys
import os
import random
import csv
from datetime import datetime, timedelta
import psycopg2
from psycopg2.extras import execute_batch

sys.path.append(os.path.dirname(os.path.abspath(__file__)))
from app.config import settings

UKRAINIAN_SURNAMES = [
    'Коваленко', 'Шевченко', 'Бондаренко', 'Бойко', 'Мельник', 
    'Кравченко', 'Лисенко', 'Ткаченко', 'Мороз', 'Григоренко',
    'Поліщук', 'Ткачук', 'Савченко', 'Руденко', 'Марченко',
    'Петренко', 'Кузьменко', 'Олійник', 'Левченко', 'Василенко'
]

UKRAINIAN_NAMES = [
    'Олександр', 'Богдан', 'Дмитро', 'Тарас', 'Андрій', 
    'Сергій', 'Максим', 'Владислав', 'Ірина', 'Олена', 
    'Анна', 'Ярослав', 'Віктор', 'Микола', 'Василь'
]

UKRAINIAN_PATRONYMICS = [
    'Сергійович', 'Юрійович', 'Миколайович', 'Вікторович', 'Васильович', 
    'Олексійович', 'Андрійович', 'Володимирович', 'Олександрович', 'Іванович'
]

BRANDS_MODELS = [
    ('Volkswagen', 'Passat'), ('Toyota', 'Camry'), ('BMW', 'X5'),
    ('Mercedes-Benz', 'E-Class'), ('Skoda', 'Octavia'), ('Renault', 'Megane'),
    ('Audi', 'A6'), ('Ford', 'Focus'), ('Hyundai', 'Tucson'), ('Nissan', 'Qashqai')
]

COLORS = ['Чорний', 'Білий', 'Сірий', 'Сріблястий', 'Синій', 'Червоний', 'Коричневий']

DISTRICTS_STREETS = [
    ('Шевченківський', 'вул. Хрещатик'),
    ('Шевченківський', 'пр-т Берестейський (Перемоги)'),
    ('Шевченківський', 'вул. Велика Васильківська'),
    ('Печерський', 'б-р Лесі Українки'),
    ('Печерський', 'вул. Михайла Грушевського'),
    ('Оболонський', 'пр-т Володимира Івасюка'),
    ('Оболонський', 'Оболонський проспект'),
    ('Подільський', 'вул. Набережно-Хрещатицька'),
    ('Голосіївський', 'пр-т Академіка Глушкова'),
    ('Дніпровський', 'пр-т Соборності'),
    ('Дарницький', 'пр-т Миколи Бажана'),
    ('Солом\'янський', 'пр-т Повітряних Сил'),
    ('Святошинський', 'пр-т Академіка Палладіна'),
    ('Деснянський', 'вул. Братиславська')
]

ARTICLES = [
    ('ст. 122 ч.1', 340.0, 1),
    ('ст. 122 ч.2', 510.0, 2),
    ('ст. 122 ч.3', 680.0, 2),
    ('ст. 122 ч.4', 1700.0, 3),
    ('ст. 124', 850.0, 3),
    ('ст. 130 ч.1', 17000.0, 5),
    ('ст. 121-3 ч.1', 1190.0, 2),
]

def generate_csv_dataset(num_records: int = 50000, output_path: str = None):
    if not output_path:
        base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        output_path = os.path.join(base_dir, "sample_data", f"big_violations_{num_records}.csv")

    print(f"Генерація Big Data CSV ({num_records:,} записів) у {output_path}...")

    drivers = []
    for i in range(1, max(500, num_records // 15)):
        drivers.append({
            'license': f"ВХА{i:06d}",
            'name': f"{random.choice(UKRAINIAN_SURNAMES)} {random.choice(UKRAINIAN_NAMES)} {random.choice(UKRAINIAN_PATRONYMICS)}",
            'birth': (datetime(1970, 1, 1) + timedelta(days=random.randint(0, 12000))).strftime("%Y-%m-%d"),
            'address': f"м. Київ, адреса №{i}"
        })

    vehicles = []
    for i in range(1, max(800, num_records // 10)):
        b, m = random.choice(BRANDS_MODELS)
        vehicles.append({
            'plate': f"AA{i:04d}XX",
            'brand': b,
            'model': m,
            'color': random.choice(COLORS),
            'year': random.randint(2005, 2024)
        })

    start_date = datetime(2024, 1, 1)
    
    with open(output_path, 'w', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        writer.writerow([
            'violation_date', 'driver_license', 'full_name', 'birth_date', 'address',
            'plate_number', 'brand', 'model', 'color', 'year',
            'city', 'district', 'street', 'code_article', 'fine_amount', 'demerit_points', 'is_paid'
        ])

        for i in range(num_records):
            if i % 10 < 4:
                d = drivers[i % min(50, len(drivers))]
                is_paid = random.choice([False, False, True]) # частіше боржники
            else:
                d = random.choice(drivers)
                is_paid = random.choice([True, True, False])

            v = random.choice(vehicles)
            dist, street = random.choice(DISTRICTS_STREETS)
            art, fine, pts = random.choice(ARTICLES)
            v_date = (start_date + timedelta(days=random.randint(0, 750))).strftime("%Y-%m-%d")

            writer.writerow([
                v_date, d['license'], d['name'], d['birth'], d['address'],
                v['plate'], v['brand'], v['model'], v['color'], v['year'],
                'Київ', dist, street, art, f"{fine:.2f}", pts, str(is_paid).lower()
            ])

    print(f"Готово! Згенеровано {num_records:,} рядків у {output_path}.")
    return output_path

if __name__ == "__main__":
    count = 50000
    if len(sys.argv) > 1:
        count = int(sys.argv[1])
    generate_csv_dataset(count)
