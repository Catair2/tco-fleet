import csv
from datetime import date
from decimal import Decimal

from django.contrib import messages
from django.contrib.auth.decorators import login_required, permission_required
from django.core.exceptions import PermissionDenied
from django.db import connections
from django.db.models import Q
from django.http import HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render

from .calculations import (
    category_breakdown,
    default_period,
    fleet_metrics,
    monthly_expense_series,
)
from .forms import (
    MECHANIC_EXPENSE_CATEGORIES,
    DowntimeForm,
    DriverForm,
    EmployeeCreationForm,
    ExpenseForm,
    MileageForm,
    VehicleForm,
)
from .models import DowntimeRecord, Driver, Expense, Vehicle

ZERO = Decimal("0.00")


def can_edit_expense(user, expense):
    if not user.has_perm("fleet.change_expense"):
        return False
    if user.is_superuser:
        return True
    if user.groups.filter(name="Механики").exists():
        return expense.category in MECHANIC_EXPENSE_CATEGORIES
    return True


def requested_period(request):
    default_start, default_end = default_period()
    try:
        start = date.fromisoformat(request.GET.get("start", str(default_start)))
        end = date.fromisoformat(request.GET.get("end", str(default_end)))
        if start > end:
            raise ValueError
    except ValueError:
        messages.error(request, "Некорректный период. Показаны данные за текущий год.")
        return default_start, default_end
    return start, end


def totals_for(metrics):
    return {
        "expenses": sum((item["expenses"] for item in metrics), ZERO),
        "depreciation": sum((item["depreciation"] for item in metrics), ZERO),
        "downtime_losses": sum((item["downtime_losses"] for item in metrics), ZERO),
        "mileage": sum((item["mileage"] for item in metrics), ZERO),
        "tco": sum((item["tco"] for item in metrics), ZERO),
        "forecast": sum((item["forecast"] for item in metrics), ZERO),
        "maintenance_forecast": sum(
            (item["maintenance_forecast"] for item in metrics), ZERO
        ),
    }


@login_required
def dashboard(request):
    start, end = requested_period(request)
    vehicles = list(Vehicle.objects.all())
    metrics = fleet_metrics(vehicles, start, end)
    totals = totals_for(metrics)
    totals["cost_per_km"] = (
        (totals["tco"] / totals["mileage"]).quantize(Decimal("0.01"))
        if totals["mileage"]
        else None
    )
    recommendations = [
        recommendation
        for item in metrics
        for recommendation in item["recommendations"]
    ]
    return render(
        request,
        "fleet/dashboard.html",
        {
            "start": start,
            "end": end,
            "metrics": metrics,
            "totals": totals,
            "vehicle_count": len(vehicles),
            "monthly": monthly_expense_series(reference_date=end),
            "categories": category_breakdown(start, end),
            "recommendations": recommendations,
            "recent_expenses": Expense.objects.select_related("vehicle")[:6],
        },
    )


@login_required
def user_create(request):
    if not request.user.is_superuser:
        raise PermissionDenied
    form = EmployeeCreationForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = form.save()
        messages.success(request, f"Пользователь {user.username} создан.")
        return redirect("user_create")
    return render(request, "fleet/user_form.html", {"form": form})


@login_required
def driver_list(request):
    return render(
        request,
        "fleet/driver_list.html",
        {"drivers": Driver.objects.prefetch_related("vehicles")},
    )


@permission_required("fleet.add_driver", raise_exception=True)
def driver_create(request):
    form = DriverForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        driver = form.save()
        messages.success(request, f"Водитель {driver.full_name} добавлен.")
        return redirect("driver_list")
    return render(request, "fleet/driver_form.html", {"form": form, "is_edit": False})


@permission_required("fleet.change_driver", raise_exception=True)
def driver_edit(request, pk):
    driver = get_object_or_404(Driver, pk=pk)
    form = DriverForm(request.POST or None, instance=driver)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Данные водителя обновлены.")
        return redirect("driver_list")
    return render(
        request, "fleet/driver_form.html", {"form": form, "driver": driver, "is_edit": True}
    )


@login_required
def vehicle_list(request):
    query = request.GET.get("q", "").strip()
    vehicle_type = request.GET.get("type", "")
    vehicles = Vehicle.objects.all()
    if query:
        vehicles = vehicles.filter(
            Q(plate_number__icontains=query)
            | Q(make__icontains=query)
            | Q(model__icontains=query)
        )
    if vehicle_type in Vehicle.VehicleType.values:
        vehicles = vehicles.filter(vehicle_type=vehicle_type)
    return render(
        request,
        "fleet/vehicle_list.html",
        {
            "vehicles": vehicles,
            "query": query,
            "selected_type": vehicle_type,
            "vehicle_types": Vehicle.VehicleType.choices,
        },
    )


@permission_required("fleet.add_vehicle", raise_exception=True)
def vehicle_create(request):
    form = VehicleForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        vehicle = form.save()
        messages.success(request, "Автомобиль добавлен.")
        return redirect("vehicle_detail", pk=vehicle.pk)
    return render(request, "fleet/vehicle_form.html", {"form": form, "is_edit": False})


@permission_required("fleet.change_vehicle", raise_exception=True)
def vehicle_edit(request, pk):
    vehicle = get_object_or_404(Vehicle, pk=pk)
    form = VehicleForm(request.POST or None, instance=vehicle)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Данные автомобиля обновлены.")
        return redirect("vehicle_detail", pk=vehicle.pk)
    return render(
        request, "fleet/vehicle_form.html", {"form": form, "vehicle": vehicle, "is_edit": True}
    )


@login_required
def vehicle_detail(request, pk):
    vehicle = get_object_or_404(Vehicle, pk=pk)
    start, end = requested_period(request)
    all_metrics = fleet_metrics(Vehicle.objects.all(), start, end)
    metrics = next(item for item in all_metrics if item["vehicle"].pk == vehicle.pk)
    return render(
        request,
        "fleet/vehicle_detail.html",
        {
            "vehicle": vehicle,
            "metrics": metrics,
            "recommendations": metrics["recommendations"],
            "start": start,
            "end": end,
            "expenses": vehicle.expenses.all()[:10],
            "mileage_records": vehicle.mileage_records.all()[:10],
            "downtime_records": vehicle.downtime_records.all()[:10],
        },
    )


@login_required
def expense_list(request):
    expenses = Expense.objects.select_related("vehicle", "created_by")
    selected_vehicle = request.GET.get("vehicle", "")
    selected_category = request.GET.get("category", "")
    if selected_vehicle.isdigit():
        expenses = expenses.filter(vehicle_id=selected_vehicle)
    if selected_category in Expense.Category.values:
        expenses = expenses.filter(category=selected_category)
    start, end = requested_period(request)
    expenses = expenses.filter(date__range=(start, end))
    expense_rows = list(expenses[:250])
    for expense in expense_rows:
        expense.can_edit = can_edit_expense(request.user, expense)
    return render(
        request,
        "fleet/expense_list.html",
        {
            "expenses": expense_rows,
            "vehicles": Vehicle.objects.all(),
            "categories": Expense.Category.choices,
            "selected_vehicle": selected_vehicle,
            "selected_category": selected_category,
            "start": start,
            "end": end,
        },
    )


@permission_required("fleet.add_expense", raise_exception=True)
def expense_create(request):
    initial = {"date": date.today()}
    if request.GET.get("vehicle", "").isdigit():
        initial["vehicle"] = request.GET["vehicle"]
    form = ExpenseForm(request.POST or None, initial=initial, user=request.user)
    if request.method == "POST" and form.is_valid():
        expense = form.save(commit=False)
        expense.created_by = request.user
        expense.save()
        messages.success(request, "Расход сохранён.")
        return redirect("expense_list")
    return render(request, "fleet/expense_form.html", {"form": form, "is_edit": False})


@permission_required("fleet.change_expense", raise_exception=True)
def expense_edit(request, pk):
    expense = get_object_or_404(Expense, pk=pk)
    if not can_edit_expense(request.user, expense):
        raise PermissionDenied
    form = ExpenseForm(request.POST or None, instance=expense, user=request.user)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Расход обновлён.")
        return redirect("expense_list")
    return render(
        request, "fleet/expense_form.html", {"form": form, "expense": expense, "is_edit": True}
    )


@permission_required("fleet.add_mileagerecord", raise_exception=True)
def mileage_create(request):
    initial = {"date": date.today()}
    if request.GET.get("vehicle", "").isdigit():
        initial["vehicle"] = request.GET["vehicle"]
    form = MileageForm(request.POST or None, initial=initial)
    if request.method == "POST" and form.is_valid():
        mileage = form.save(commit=False)
        mileage.created_by = request.user
        mileage.save()
        messages.success(request, "Пробег добавлен.")
        return redirect("vehicle_detail", pk=mileage.vehicle.pk)
    return render(request, "fleet/mileage_form.html", {"form": form})


@login_required
def downtime_list(request):
    start, end = requested_period(request)
    records = DowntimeRecord.objects.select_related("vehicle", "created_by").filter(
        start_date__lte=end, end_date__gte=start
    )
    selected_vehicle = request.GET.get("vehicle", "")
    if selected_vehicle.isdigit():
        records = records.filter(vehicle_id=selected_vehicle)
    return render(
        request,
        "fleet/downtime_list.html",
        {
            "records": records[:250],
            "vehicles": Vehicle.objects.all(),
            "selected_vehicle": selected_vehicle,
            "start": start,
            "end": end,
        },
    )


@permission_required("fleet.add_downtimerecord", raise_exception=True)
def downtime_create(request):
    initial = {"start_date": date.today(), "end_date": date.today()}
    if request.GET.get("vehicle", "").isdigit():
        initial["vehicle"] = request.GET["vehicle"]
    form = DowntimeForm(request.POST or None, initial=initial)
    if request.method == "POST" and form.is_valid():
        downtime = form.save(commit=False)
        downtime.created_by = request.user
        downtime.save()
        messages.success(request, "Простой сохранён.")
        return redirect("downtime_list")
    return render(request, "fleet/downtime_form.html", {"form": form, "is_edit": False})


@permission_required("fleet.change_downtimerecord", raise_exception=True)
def downtime_edit(request, pk):
    downtime = get_object_or_404(DowntimeRecord, pk=pk)
    form = DowntimeForm(request.POST or None, instance=downtime)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Данные простоя обновлены.")
        return redirect("downtime_list")
    return render(
        request,
        "fleet/downtime_form.html",
        {"form": form, "downtime": downtime, "is_edit": True},
    )


@login_required
def compare(request):
    start, end = requested_period(request)
    metrics = fleet_metrics(Vehicle.objects.all(), start, end)
    metrics.sort(key=lambda item: item["tco"], reverse=True)
    return render(
        request, "fleet/compare.html", {"metrics": metrics, "start": start, "end": end}
    )


@login_required
def report(request):
    start, end = requested_period(request)
    metrics = fleet_metrics(Vehicle.objects.all(), start, end)
    return render(
        request,
        "fleet/report.html",
        {
            "metrics": metrics,
            "totals": totals_for(metrics),
            "categories": category_breakdown(start, end),
            "start": start,
            "end": end,
        },
    )


@login_required
def report_export(request):
    start, end = requested_period(request)
    metrics = fleet_metrics(Vehicle.objects.all(), start, end)
    response = HttpResponse(content_type="text/csv; charset=utf-8-sig")
    response["Content-Disposition"] = (
        f'attachment; filename="tco-fleet-{start}-{end}.csv"'
    )
    response.write("\ufeff")
    writer = csv.writer(response, delimiter=";")
    writer.writerow(
        [
            "Госномер",
            "Автомобиль",
            "Расходы",
            "Амортизация",
            "Потери от простоев",
            "TCO",
            "Пробег",
            "₽/км",
            "Прогноз",
            "Прогноз ТО и ремонта",
        ]
    )
    for item in metrics:
        vehicle = item["vehicle"]
        writer.writerow(
            [
                vehicle.plate_number,
                f"{vehicle.make} {vehicle.model}",
                item["expenses"],
                item["depreciation"],
                item["downtime_losses"],
                item["tco"],
                item["mileage"],
                item["cost_per_km"] or "",
                item["forecast"],
                item["maintenance_forecast"],
            ]
        )
    return response


def health(request):
    try:
        with connections["default"].cursor() as cursor:
            cursor.execute("SELECT 1")
            cursor.fetchone()
    except Exception:
        return JsonResponse({"status": "error", "database": "unavailable"}, status=503)
    return JsonResponse({"status": "ok", "database": "ok"})
