from datetime import date

from django import forms

from .models import Expense, MileageRecord, Vehicle


class StyledFormMixin:
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            css_class = "form-control"
            if isinstance(field.widget, forms.CheckboxInput):
                css_class = "form-check"
            field.widget.attrs["class"] = css_class


class VehicleForm(StyledFormMixin, forms.ModelForm):
    class Meta:
        model = Vehicle
        fields = [
            "plate_number",
            "make",
            "model",
            "year",
            "vehicle_type",
            "purchase_date",
            "purchase_price",
            "useful_life_years",
            "service_interval_days",
            "last_service_date",
        ]
        widgets = {
            "purchase_date": forms.DateInput(attrs={"type": "date"}),
            "last_service_date": forms.DateInput(attrs={"type": "date"}),
        }

    def clean_year(self):
        year = self.cleaned_data["year"]
        if year < 1950 or year > date.today().year + 1:
            raise forms.ValidationError("Проверьте год выпуска автомобиля.")
        return year


class ExpenseForm(StyledFormMixin, forms.ModelForm):
    class Meta:
        model = Expense
        fields = ["vehicle", "date", "category", "amount", "description"]
        widgets = {
            "date": forms.DateInput(attrs={"type": "date"}),
            "description": forms.Textarea(attrs={"rows": 3}),
        }


class MileageForm(StyledFormMixin, forms.ModelForm):
    class Meta:
        model = MileageRecord
        fields = ["vehicle", "date", "kilometers", "note"]
        widgets = {
            "date": forms.DateInput(attrs={"type": "date"}),
            "note": forms.Textarea(attrs={"rows": 3}),
        }
