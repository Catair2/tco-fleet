from datetime import date, timedelta
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group, Permission
from django.core.management.base import BaseCommand

from fleet.calculations import shift_month
from fleet.models import Expense, MileageRecord, Vehicle


class Command(BaseCommand):
    help = "Создаёт демонстрационных пользователей и учебные данные автопарка"

    def handle(self, *args, **options):
        User = get_user_model()
        demo, created = User.objects.get_or_create(
            username="demo",
            defaults={"first_name": "Демо", "last_name": "Пользователь", "is_staff": True},
        )
        if created:
            demo.set_password("demo12345")
            demo.is_superuser = True
            demo.save()

        managers, _ = Group.objects.get_or_create(name="Руководители автопарка")
        mechanics, _ = Group.objects.get_or_create(name="Механики")
        fleet_permissions = Permission.objects.filter(content_type__app_label="fleet")
        managers.permissions.set(fleet_permissions)
        mechanics.permissions.set(
            fleet_permissions.filter(
                codename__in=["add_expense", "change_expense", "add_mileagerecord"]
            )
        )
        demo.groups.add(managers)
        mechanic, mechanic_created = User.objects.get_or_create(
            username="mechanic", defaults={"first_name": "Иван", "last_name": "Механик"}
        )
        if mechanic_created:
            mechanic.set_password("mechanic12345")
            mechanic.save()
        mechanic.groups.add(mechanics)

        today = date.today()

        def demo_date(month, day):
            return min(month.replace(day=day), today)

        vehicles_data = [
            ("А123ВС29", "Ford", "Transit", 2021, "van", 1850000, 6),
            ("В456ОР29", "ГАЗ", "Соболь", 2020, "van", 1350000, 6),
            ("С789КХ29", "Hyundai", "Solaris", 2022, "car", 1400000, 5),
            ("Е234МН29", "КАМАЗ", "5490", 2019, "truck", 5200000, 7),
            ("М567ТУ29", "Renault", "Dokker", 2021, "van", 1550000, 6),
        ]
        vehicles = []
        for index, data in enumerate(vehicles_data):
            plate, make, model, year, kind, price, life = data
            vehicle, _ = Vehicle.objects.get_or_create(
                plate_number=plate,
                defaults={
                    "make": make,
                    "model": model,
                    "year": year,
                    "vehicle_type": kind,
                    "purchase_date": today - timedelta(days=730 + index * 90),
                    "purchase_price": price,
                    "useful_life_years": life,
                    "service_interval_days": 90,
                    "last_service_date": today - timedelta(days=25 + index * 18),
                },
            )
            vehicles.append(vehicle)

        for vehicle_index, vehicle in enumerate(vehicles):
            for month_offset in range(-5, 1):
                month = shift_month(today.replace(day=1), month_offset)
                expense_date = demo_date(month, min(8 + vehicle_index, 26))
                fuel_amount = Decimal(5800 + vehicle_index * 1450 + (month_offset + 5) * 370)
                Expense.objects.get_or_create(
                    vehicle=vehicle,
                    date=expense_date,
                    category=Expense.Category.FUEL,
                    description="Демо: заправка за месяц",
                    defaults={"amount": fuel_amount, "created_by": demo},
                )
                MileageRecord.objects.get_or_create(
                    vehicle=vehicle,
                    date=expense_date,
                    note="Демо: месячный пробег",
                    defaults={
                        "kilometers": Decimal(1250 + vehicle_index * 320 + (month_offset + 5) * 95),
                        "created_by": demo,
                    },
                )
                if month_offset % 3 == 0:
                    Expense.objects.get_or_create(
                        vehicle=vehicle,
                        date=demo_date(month, 18),
                        category=Expense.Category.PLANNED_SERVICE,
                        description="Демо: плановое обслуживание",
                        defaults={
                            "amount": Decimal(7200 + vehicle_index * 1800),
                            "created_by": demo,
                        },
                    )
                if (vehicle_index + month_offset) % 4 == 0:
                    Expense.objects.get_or_create(
                        vehicle=vehicle,
                        date=demo_date(month, 22),
                        category=Expense.Category.REPAIR,
                        description="Демо: замена изношенных деталей",
                        defaults={
                            "amount": Decimal(4500 + vehicle_index * 1100),
                            "created_by": demo,
                        },
                    )

        self.stdout.write(self.style.SUCCESS("Демонстрационные данные готовы."))
        self.stdout.write("Менеджер: demo / demo12345")
        self.stdout.write("Механик: mechanic / mechanic12345")
