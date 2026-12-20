from datetime import date
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from fleet.models import Expense, MileageRecord, Vehicle


class ViewTests(TestCase):
    def setUp(self):
        User = get_user_model()
        self.user = User.objects.create_superuser("manager", password="test-password")
        self.vehicle = Vehicle.objects.create(
            plate_number="А001АА29",
            make="Lada",
            model="Vesta",
            year=2022,
            vehicle_type="car",
            purchase_date=date(2024, 1, 1),
            purchase_price=Decimal("1000000"),
            useful_life_years=5,
            last_service_date=date(2026, 11, 1),
        )

    def login(self):
        self.client.force_login(self.user)

    def test_dashboard_requires_login(self):
        response = self.client.get(reverse("dashboard"))
        self.assertRedirects(response, f"{reverse('login')}?next=/")

    def test_main_pages_open_for_authorized_user(self):
        self.login()
        for name in ("dashboard", "vehicle_list", "expense_list", "compare", "report"):
            with self.subTest(name=name):
                response = self.client.get(reverse(name))
                self.assertEqual(response.status_code, 200)

    def test_vehicle_detail_opens(self):
        self.login()
        response = self.client.get(reverse("vehicle_detail", args=[self.vehicle.pk]))
        self.assertContains(response, "Lada Vesta")

    def test_create_vehicle(self):
        self.login()
        response = self.client.post(
            reverse("vehicle_create"),
            {
                "plate_number": "В002ВВ29",
                "make": "ГАЗ",
                "model": "Газель",
                "year": 2021,
                "vehicle_type": "van",
                "purchase_date": "2024-02-01",
                "purchase_price": "1500000",
                "useful_life_years": 6,
                "service_interval_days": 90,
                "last_service_date": "2026-12-01",
            },
        )
        self.assertEqual(response.status_code, 302)
        self.assertTrue(Vehicle.objects.filter(plate_number="В002ВВ29").exists())

    def test_create_expense_and_mileage(self):
        self.login()
        expense_response = self.client.post(
            reverse("expense_create"),
            {
                "vehicle": self.vehicle.pk,
                "date": "2026-12-10",
                "category": "fuel",
                "amount": "2500.50",
                "description": "Тестовая заправка",
            },
        )
        self.assertEqual(expense_response.status_code, 302)
        expense = Expense.objects.get(description="Тестовая заправка")
        self.assertEqual(expense.created_by, self.user)

        mileage_response = self.client.post(
            reverse("mileage_create"),
            {
                "vehicle": self.vehicle.pk,
                "date": "2026-12-11",
                "kilometers": "340",
                "note": "Тестовый рейс",
            },
        )
        self.assertEqual(mileage_response.status_code, 302)
        self.assertTrue(MileageRecord.objects.filter(note="Тестовый рейс").exists())

    def test_regular_user_cannot_add_vehicle(self):
        regular = get_user_model().objects.create_user("viewer", password="test-password")
        self.client.force_login(regular)
        response = self.client.get(reverse("vehicle_create"))
        self.assertEqual(response.status_code, 403)

    def test_report_export_returns_csv(self):
        self.login()
        response = self.client.get(reverse("report_export"))
        self.assertEqual(response.status_code, 200)
        self.assertIn("text/csv", response["Content-Type"])
        content = response.content.decode("utf-8-sig")
        self.assertIn("А001АА29", content)

    def test_health_is_public(self):
        response = self.client.get(reverse("health"))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["status"], "ok")
