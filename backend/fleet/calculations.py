from datetime import date, timedelta
from decimal import Decimal

from django.db.models import Sum
from django.db.models.functions import TruncMonth

from .models import Expense

ZERO = Decimal("0.00")


def default_period():
    today = date.today()
    return date(today.year, 1, 1), today


def shift_month(value, offset):
    month_index = value.year * 12 + value.month - 1 + offset
    return date(month_index // 12, month_index % 12 + 1, 1)


def add_years(value, years):
    try:
        return value.replace(year=value.year + years)
    except ValueError:
        return value.replace(year=value.year + years, day=28)


def depreciation_for_period(vehicle, start, end):
    useful_life_end = add_years(vehicle.purchase_date, vehicle.useful_life_years)
    actual_start = max(start, vehicle.purchase_date)
    actual_end = min(end, useful_life_end)
    if actual_end < actual_start:
        return ZERO
    days = (actual_end - actual_start).days + 1
    daily_cost = vehicle.purchase_price / Decimal(vehicle.useful_life_years * 365)
    return (daily_cost * days).quantize(Decimal("0.01"))


def forecast_next_month(vehicle, reference_date):
    current_month = reference_date.replace(day=1)
    monthly_totals = []
    for offset in (-3, -2, -1):
        month_start = shift_month(current_month, offset)
        month_end = shift_month(current_month, offset + 1) - timedelta(days=1)
        total = vehicle.expenses.filter(
            date__range=(month_start, month_end)
        ).aggregate(total=Sum("amount"))["total"]
        monthly_totals.append(total or ZERO)
    return (sum(monthly_totals, ZERO) / Decimal(3)).quantize(Decimal("0.01"))


def downtime_loss_for_period(vehicle, start, end):
    records = vehicle.downtime_records.filter(start_date__lte=end, end_date__gte=start)
    total = ZERO
    for record in records:
        actual_start = max(start, record.start_date)
        actual_end = min(end, record.end_date)
        days = (actual_end - actual_start).days + 1
        total += record.loss_amount * Decimal(days) / Decimal(record.days)
    return total.quantize(Decimal("0.01"))


def vehicle_metrics(vehicle, start, end):
    expenses = vehicle.expenses.filter(date__range=(start, end)).aggregate(
        total=Sum("amount")
    )["total"] or ZERO
    mileage = vehicle.mileage_records.filter(date__range=(start, end)).aggregate(
        total=Sum("kilometers")
    )["total"] or ZERO
    depreciation = depreciation_for_period(vehicle, start, end)
    downtime_losses = downtime_loss_for_period(vehicle, start, end)
    tco = (expenses + depreciation + downtime_losses).quantize(Decimal("0.01"))
    cost_per_km = (tco / mileage).quantize(Decimal("0.01")) if mileage else None
    return {
        "vehicle": vehicle,
        "expenses": expenses,
        "depreciation": depreciation,
        "downtime_losses": downtime_losses,
        "mileage": mileage,
        "tco": tco,
        "cost_per_km": cost_per_km,
        "forecast": forecast_next_month(vehicle, end),
    }


def fleet_metrics(vehicles, start, end):
    return [vehicle_metrics(vehicle, start, end) for vehicle in vehicles]


def category_breakdown(start, end):
    rows = (
        Expense.objects.filter(date__range=(start, end))
        .values("category")
        .annotate(total=Sum("amount"))
        .order_by("-total")
    )
    labels = dict(Expense.Category.choices)
    total = sum((row["total"] for row in rows), ZERO)
    return [
        {
            "category": row["category"],
            "label": labels[row["category"]],
            "total": row["total"],
            "percent": round(row["total"] * 100 / total, 1) if total else 0,
        }
        for row in rows
    ]


def monthly_expense_series(months=6, reference_date=None):
    reference_date = reference_date or date.today()
    current_month = reference_date.replace(day=1)
    first_month = shift_month(current_month, -(months - 1))
    rows = (
        Expense.objects.filter(date__gte=first_month, date__lte=reference_date)
        .annotate(month=TruncMonth("date"))
        .values("month")
        .annotate(total=Sum("amount"))
        .order_by("month")
    )
    values = {(row["month"].year, row["month"].month): row["total"] for row in rows}
    result = []
    for offset in range(-(months - 1), 1):
        month = shift_month(current_month, offset)
        result.append(
            {
                "month": month,
                "total": values.get((month.year, month.month), ZERO),
            }
        )
    maximum = max((item["total"] for item in result), default=ZERO)
    for item in result:
        item["percent"] = round(item["total"] * 100 / maximum) if maximum else 0
    return result
