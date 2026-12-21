from datetime import date, timedelta
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group, Permission
from django.core.management.base import BaseCommand

from fleet.calculations import shift_month
from fleet.models import DowntimeRecord, Driver, Expense, MileageRecord, Vehicle


class Command(BaseCommand):
    help = "Создаёт демонстрационных пользователей и учебные данные автопарка"

    def handle(self, *args, **options):
        User = get_user_model()
        admin = User.objects.filter(username="admin").first()
        set_default_password = admin is None
        if admin is None:
            admin = User.objects.filter(username="demo").first()
        if admin is None:
            admin = User(username="admin")
        if admin.username != "admin":
            admin.username = "admin"
            set_default_password = True
        admin.first_name = "Администратор"
        admin.last_name = "Автопарка"
        admin.is_staff = True
        admin.is_superuser = True
        if set_default_password:
            admin.set_password("admin12345")
        admin.save()

        managers, _ = Group.objects.get_or_create(name="Руководители автопарка")
        mechanics, _ = Group.objects.get_or_create(name="Механики")
        accountants, _ = Group.objects.get_or_create(name="Бухгалтеры")
        drivers, _ = Group.objects.get_or_create(name="Водители")
        fleet_permissions = Permission.objects.filter(content_type__app_label="fleet")
        managers.permissions.set(fleet_permissions)
        mechanics.permissions.set(
            fleet_permissions.filter(
                codename__in=[
                    "add_expense",
                    "change_expense",
                    "add_mileagerecord",
                    "add_downtimerecord",
                    "change_downtimerecord",
                ]
            )
        )
        accountants.permissions.set(fleet_permissions.filter(codename__startswith="view_"))
        drivers.permissions.set(
            fleet_permissions.filter(
                codename__in=[
                    "add_expense",
                    "add_mileagerecord",
                    "add_downtimerecord",
                ]
            )
        )
        admin.groups.add(managers)
        mechanic, mechanic_created = User.objects.get_or_create(
            username="mechanic", defaults={"first_name": "Иван", "last_name": "Механик"}
        )
        if mechanic_created:
            mechanic.set_password("mechanic12345")
            mechanic.save()
        mechanic.groups.add(mechanics)
        accountant, accountant_created = User.objects.get_or_create(
            username="accountant", defaults={"first_name": "Ольга", "last_name": "Бухгалтер"}
        )
        if accountant_created:
            accountant.set_password("accountant12345")
            accountant.save()
        accountant.groups.add(accountants)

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

        drivers_data = [
            ("Алексей Петров", "+7 911 555-01-01", "2926 100001", "B, C"),
            ("Дмитрий Соколов", "+7 911 555-01-02", "2926 100002", "B, C"),
            ("Игорь Волков", "+7 911 555-01-03", "2926 100003", "B"),
            ("Сергей Морозов", "+7 911 555-01-04", "2926 100004", "C, CE"),
            ("Николай Фролов", "+7 911 555-01-05", "2926 100005", "B, C"),
        ]
        for index, (vehicle, data) in enumerate(
            zip(vehicles, drivers_data, strict=True), start=1
        ):
            full_name, phone, license_number, categories = data
            driver, _ = Driver.objects.get_or_create(
                license_number=license_number,
                defaults={
                    "full_name": full_name,
                    "phone": phone,
                    "license_categories": categories,
                },
            )
            first_name, last_name = full_name.split(" ", 1)
            driver_user, user_created = User.objects.get_or_create(
                username=f"driver{index}",
                defaults={"first_name": first_name, "last_name": last_name},
            )
            if user_created:
                driver_user.set_password("driver12345")
                driver_user.save()
            driver_user.groups.add(drivers)
            if driver.user_id != driver_user.id:
                driver.user = driver_user
                driver.save(update_fields=["user"])
            if vehicle.driver_id != driver.id:
                vehicle.driver = driver
                vehicle.save(update_fields=["driver"])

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
                    defaults={"amount": fuel_amount, "created_by": admin},
                )
                MileageRecord.objects.get_or_create(
                    vehicle=vehicle,
                    date=expense_date,
                    note="Демо: месячный пробег",
                    defaults={
                        "kilometers": Decimal(1250 + vehicle_index * 320 + (month_offset + 5) * 95),
                        "created_by": admin,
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
                            "created_by": admin,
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
                            "created_by": admin,
                        },
                    )

        downtime_data = [
            (0, 16, 2, Decimal("6000"), "Демо: ожидание запчастей"),
            (1, 35, 3, Decimal("12000"), "Демо: ремонт после поломки"),
            (3, 10, 1, Decimal("9000"), "Демо: внеплановая диагностика"),
        ]
        for vehicle_index, days_ago, duration, loss, reason in downtime_data:
            start_date = today - timedelta(days=days_ago)
            DowntimeRecord.objects.get_or_create(
                vehicle=vehicles[vehicle_index],
                start_date=start_date,
                reason=reason,
                defaults={
                    "end_date": start_date + timedelta(days=duration - 1),
                    "loss_amount": loss,
                    "created_by": admin,
                },
            )

        self.stdout.write(self.style.SUCCESS("Демонстрационные данные готовы."))
        self.stdout.write("Администратор: admin / admin12345")
        self.stdout.write("Механик: mechanic / mechanic12345")
        self.stdout.write("Бухгалтер: accountant / accountant12345")
        self.stdout.write("Водители: driver1—driver5 / driver12345")
