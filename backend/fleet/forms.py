from datetime import date

from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import Group, Permission

from .models import Expense, MileageRecord, Vehicle


class StyledFormMixin:
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            css_class = "form-control"
            if isinstance(field.widget, forms.CheckboxInput):
                css_class = "form-check"
            field.widget.attrs["class"] = css_class


class EmployeeCreationForm(StyledFormMixin, UserCreationForm):
    field_order = ("username", "first_name", "last_name", "email", "role", "password1", "password2")
    role = forms.ChoiceField(
        label="Роль",
        choices=[
            ("mechanic", "Механик"),
            ("manager", "Руководитель автопарка"),
        ],
    )

    class Meta(UserCreationForm.Meta):
        model = get_user_model()
        fields = ("username", "first_name", "last_name", "email")
        labels = {
            "username": "Логин",
            "first_name": "Имя",
            "last_name": "Фамилия",
            "email": "Email",
        }

    def save(self, commit=True):
        user = super().save(commit=False)
        if commit:
            user.save()
            role = self.cleaned_data["role"]
            group_name = "Механики" if role == "mechanic" else "Руководители автопарка"
            group, _ = Group.objects.get_or_create(name=group_name)
            fleet_permissions = Permission.objects.filter(content_type__app_label="fleet")
            if role == "mechanic":
                fleet_permissions = fleet_permissions.filter(
                    codename__in=["add_expense", "change_expense", "add_mileagerecord"]
                )
            group.permissions.set(fleet_permissions)
            user.groups.add(group)
        return user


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
