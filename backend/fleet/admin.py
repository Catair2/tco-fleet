from django.contrib import admin

from .models import Expense, MileageRecord, Vehicle


@admin.register(Vehicle)
class VehicleAdmin(admin.ModelAdmin):
    list_display = ("plate_number", "make", "model", "year", "vehicle_type")
    list_filter = ("vehicle_type", "year")
    search_fields = ("plate_number", "make", "model")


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
