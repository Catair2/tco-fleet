from datetime import date
from decimal import Decimal

from django.test import TestCase

from fleet.calculations import (
    depreciation_for_period,
    forecast_next_month,
    shift_month,
    vehicle_metrics,
)
from fleet.models import Expense, MileageRecord, Vehicle


class CalculationTests(TestCase):
    def setUp(self):
        self.vehicle = Vehicle.objects.create(
            plate_number="Т001ЕС29",
            make="Test",
            model="Van",
            year=2023,
            vehicle_type="van",
            purchase_date=date(2024, 1, 1),
            purchase_price=Decimal("1200000"),
            useful_life_years=5,
        )

    def test_shift_month_across_year(self):
        self.assertEqual(shift_month(date(2026, 1, 1), -1), date(2025, 12, 1))
        self.assertEqual(shift_month(date(2026, 11, 1), 2), date(2027, 1, 1))

    def test_depreciation_for_full_year(self):
        result = depreciation_for_period(
            self.vehicle, date(2025, 1, 1), date(2025, 12, 31)
        )
        self.assertEqual(result, Decimal("240000.00"))

    def test_depreciation_before_purchase_is_zero(self):
        result = depreciation_for_period(
            self.vehicle, date(2023, 1, 1), date(2023, 12, 31)
        )
        self.assertEqual(result, Decimal("0.00"))

    def test_tco_and_cost_per_kilometer(self):
        Expense.objects.create(
            vehicle=self.vehicle,
            date=date(2025, 3, 10),
            category="fuel",
            amount=Decimal("12000"),
        )
        MileageRecord.objects.create(
            vehicle=self.vehicle, date=date(2025, 3, 11), kilometers=Decimal("12000")
        )
        result = vehicle_metrics(self.vehicle, date(2025, 1, 1), date(2025, 12, 31))
        self.assertEqual(result["tco"], Decimal("252000.00"))
        self.assertEqual(result["cost_per_km"], Decimal("21.00"))

    def test_cost_per_kilometer_requires_mileage(self):
        result = vehicle_metrics(self.vehicle, date(2025, 1, 1), date(2025, 12, 31))
        self.assertIsNone(result["cost_per_km"])

    def test_forecast_uses_three_complete_months(self):
        for month, amount in ((9, 3000), (10, 6000), (11, 9000)):
            Expense.objects.create(
                vehicle=self.vehicle,
                date=date(2026, month, 15),
                category="repair",
                amount=Decimal(amount),
            )
        Expense.objects.create(
            vehicle=self.vehicle,
            date=date(2026, 12, 15),
            category="repair",
            amount=Decimal("99999"),
        )
        result = forecast_next_month(self.vehicle, date(2026, 12, 19))
        self.assertEqual(result, Decimal("6000.00"))
