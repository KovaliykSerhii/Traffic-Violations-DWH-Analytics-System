from pydantic import BaseModel, Field
from typing import Optional, List, Any
from datetime import date, datetime
from decimal import Decimal

class ViolationTypeCreate(BaseModel):
    code_article: str = Field(..., example="ст. 122 ч.1")
    description: str = Field(..., example="Перевищення встановлених обмежень швидкості")
    base_fine: Decimal = Field(default=Decimal("340.00"), example=340.00)

class ViolationTypeOut(ViolationTypeCreate):
    id: int

class DriverCreate(BaseModel):
    driver_license: str = Field(..., example="ВХА123456")
    full_name: str = Field(..., example="Коваленко Олександр Сергійович")
    birth_date: Optional[date] = None
    address: Optional[str] = None

class VehicleCreate(BaseModel):
    plate_number: str = Field(..., example="AA1234BP")
    brand: str = Field(..., example="Volkswagen")
    model: str = Field(..., example="Passat")
    color: Optional[str] = None
    year: Optional[int] = Field(None, ge=1970, le=2030)

class LocationCreate(BaseModel):
    city: str = Field(default="Київ", example="Київ")
    district: str = Field(..., example="Шевченківський")
    street: str = Field(..., example="вул. Хрещатик")
    latitude: Optional[Decimal] = None
    longitude: Optional[Decimal] = None

class ManualViolationInput(BaseModel):
    violation_date: date = Field(..., example="2025-03-25")
    driver_license: str = Field(..., min_length=4, max_length=20, example="ВХА123456")
    driver_name: str = Field(..., min_length=3, example="Коваленко Олександр")
    plate_number: str = Field(..., min_length=4, max_length=15, example="AA1234BP")
    vehicle_brand: str = Field(default="Невідомо", example="Toyota")
    vehicle_model: str = Field(default="Невідомо", example="Camry")
    city: str = Field(default="Київ", example="Київ")
    district: str = Field(..., example="Шевченківський")
    street: str = Field(..., example="вул. Хрещатик")
    code_article: str = Field(..., example="ст. 122 ч.1")
    fine_amount: Decimal = Field(..., ge=0, example=340.00)
    demerit_points: int = Field(default=1, ge=0, le=20, example=1)
    is_paid: bool = Field(default=False)

class ViolationDetailOut(BaseModel):
    id: int
    violation_date: date
    driver_name: str
    driver_license: str
    plate_number: str
    vehicle_desc: str
    city: str
    district: str
    street: str
    code_article: str
    article_desc: str
    fine_amount: Decimal
    demerit_points: int
    is_paid: bool

class MetadataLogOut(BaseModel):
    id: int
    etl_process_name: str
    execution_time: datetime
    rows_inserted: int
    status: str
    details: Optional[str] = None

class AnalyticsDistrictArticleOut(BaseModel):
    city: str
    district: str
    code_article: str
    violation_title: str
    violations_count: int
    total_fine_amount: Decimal
    avg_fine_amount: Decimal
    total_demerit_points: int

class AnalyticsMaxDistrictOut(BaseModel):
    city: str
    district: str
    total_violations: int
    total_fines: Decimal

class AnalyticsRecidivistOut(BaseModel):
    driver_id: int
    driver_license: str
    full_name: str
    address: Optional[str]
    repeat_violations_count: int
    total_penalties_accrued: Decimal
    total_demerit_points: int
    last_violation_date: Optional[date]

class AnalyticsUnpaidFinesOut(BaseModel):
    driver_license: str
    full_name: str
    unpaid_violations_count: int
    paid_violations_count: int
    total_violations: int
    total_debt_amount: Decimal
    total_fines_incurred: Decimal
    debt_percentage: Decimal

class DashboardOverviewOut(BaseModel):
    total_violations: int
    total_fines_amount: Decimal
    total_unpaid_amount: Decimal
    total_drivers_registered: int
    total_etl_runs: int
    most_dangerous_district: Optional[str] = None
    most_frequent_article: Optional[str] = None
