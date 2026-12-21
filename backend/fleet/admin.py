from django.contrib import admin

from .models import DowntimeRecord, Driver, Expense, MileageRecord, Vehicle


@admin.register(Vehicle)
class VehicleAdmin(admin.ModelAdmin):
    list_display = ("plate_number", "make", "model", "year", "vehicle_type", "driver")
    list_filter = ("vehicle_type", "year")
    search_fields = ("plate_number", "make", "model", "driver__full_name")


@admin.register(Driver)
class DriverAdmin(admin.ModelAdmin):
    list_display = ("full_name", "phone", "license_number", "license_categories", "is_active")
    list_filter = ("is_active",)
    search_fields = ("full_name", "phone", "license_number")


@admin.register(Expense)
class ExpenseAdmin(admin.ModelAdmin):
    list_display = ("date", "vehicle", "category", "amount", "created_by")
    list_filter = ("category", "date")
    search_fields = ("vehicle__plate_number", "description")
    date_hierarchy = "date"


@admin.register(MileageRecord)
class MileageRecordAdmin(admin.ModelAdmin):
    list_display = ("date", "vehicle", "kilometers", "created_by")
    list_filter = ("date",)
    search_fields = ("vehicle__plate_number", "note")


@admin.register(DowntimeRecord)
class DowntimeRecordAdmin(admin.ModelAdmin):
    list_display = ("start_date", "end_date", "vehicle", "reason", "loss_amount", "created_by")
    list_filter = ("start_date", "end_date")
    search_fields = ("vehicle__plate_number", "reason")
