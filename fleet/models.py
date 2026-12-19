from datetime import timedelta

from django.conf import settings
from django.core.validators import MinValueValidator
from django.db import models


class Vehicle(models.Model):
    class VehicleType(models.TextChoices):
        CAR = "car", "Легковой"
        VAN = "van", "Фургон"
        TRUCK = "truck", "Грузовой"

    plate_number = models.CharField("Госномер", max_length=20, unique=True)
    make = models.CharField("Марка", max_length=80)
    model = models.CharField("Модель", max_length=80)
    year = models.PositiveSmallIntegerField("Год выпуска")
    vehicle_type = models.CharField(
        "Тип", max_length=10, choices=VehicleType.choices, default=VehicleType.CAR
    )
    purchase_date = models.DateField("Дата приобретения")
    purchase_price = models.DecimalField(
        "Стоимость приобретения, ₽",
        max_digits=12,
        decimal_places=2,
        validators=[MinValueValidator(0)],
    )
    useful_life_years = models.PositiveSmallIntegerField(
        "Срок полезного использования, лет", default=5
    )
    service_interval_days = models.PositiveSmallIntegerField(
        "Интервал обслуживания, дней", default=90
    )
    last_service_date = models.DateField("Последнее ТО", null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Транспортное средство"
        verbose_name_plural = "Транспортные средства"
        ordering = ["plate_number"]

    def __str__(self):
        return f"{self.make} {self.model} · {self.plate_number}"

    @property
    def next_service_date(self):
        if not self.last_service_date:
            return None
        return self.last_service_date + timedelta(days=self.service_interval_days)


class Expense(models.Model):
    class Category(models.TextChoices):
        FUEL = "fuel", "Топливо"
        PLANNED_SERVICE = "planned_service", "Плановое ТО"
        REPAIR = "repair", "Внеплановый ремонт"
        TIRES = "tires", "Шины"
        INSURANCE = "insurance", "Страхование"
        TAX = "tax", "Налоги"
        OTHER = "other", "Прочее"

    vehicle = models.ForeignKey(
        Vehicle, on_delete=models.CASCADE, related_name="expenses", verbose_name="Автомобиль"
    )
    date = models.DateField("Дата")
    category = models.CharField("Категория", max_length=20, choices=Category.choices)
    amount = models.DecimalField(
        "Сумма, ₽",
        max_digits=12,
        decimal_places=2,
        validators=[MinValueValidator(0.01)],
    )
    description = models.CharField("Комментарий", max_length=255, blank=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        verbose_name="Кто внёс",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Расход"
        verbose_name_plural = "Расходы"
        ordering = ["-date", "-id"]
        indexes = [models.Index(fields=["date", "category"])]

    def __str__(self):
        return f"{self.vehicle.plate_number} · {self.get_category_display()} · {self.amount} ₽"


class MileageRecord(models.Model):
    vehicle = models.ForeignKey(
        Vehicle,
        on_delete=models.CASCADE,
        related_name="mileage_records",
        verbose_name="Автомобиль",
    )
    date = models.DateField("Дата")
    kilometers = models.DecimalField(
        "Пробег, км",
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(0.01)],
    )
    note = models.CharField("Комментарий", max_length=255, blank=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        verbose_name="Кто внёс",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Запись о пробеге"
        verbose_name_plural = "Пробег"
        ordering = ["-date", "-id"]
        indexes = [models.Index(fields=["date"])]

    def __str__(self):
        return f"{self.vehicle.plate_number} · {self.date} · {self.kilometers} км"
