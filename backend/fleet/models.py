from datetime import timedelta

from django.conf import settings
from django.core.validators import MinValueValidator
from django.db import models


class Driver(models.Model):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        related_name="driver_profile",
        verbose_name="Учётная запись",
        null=True,
        blank=True,
    )
    full_name = models.CharField("ФИО", max_length=120)
    phone = models.CharField("Телефон", max_length=30, blank=True)
    license_number = models.CharField("Водительское удостоверение", max_length=30, unique=True)
    license_categories = models.CharField("Категории", max_length=30, default="B")
    is_active = models.BooleanField("Работает", default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Водитель"
        verbose_name_plural = "Водители"
        ordering = ["full_name"]

    def __str__(self):
        return self.full_name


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
    driver = models.ForeignKey(
        Driver,
        on_delete=models.SET_NULL,
        related_name="vehicles",
        verbose_name="Текущий водитель",
        null=True,
        blank=True,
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


class DowntimeRecord(models.Model):
    vehicle = models.ForeignKey(
        Vehicle,
        on_delete=models.CASCADE,
        related_name="downtime_records",
        verbose_name="Автомобиль",
    )
    start_date = models.DateField("Начало простоя")
    end_date = models.DateField("Окончание простоя")
    reason = models.CharField("Причина", max_length=255)
    loss_amount = models.DecimalField(
        "Потери за весь простой, ₽",
        max_digits=12,
        decimal_places=2,
        validators=[MinValueValidator(0)],
    )
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        verbose_name="Кто внёс",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Простой"
        verbose_name_plural = "Простои"
        ordering = ["-start_date", "-id"]
        indexes = [models.Index(fields=["start_date", "end_date"])]

    @property
    def days(self):
        return (self.end_date - self.start_date).days + 1

    def __str__(self):
        return f"{self.vehicle.plate_number} · {self.start_date} · {self.reason}"
