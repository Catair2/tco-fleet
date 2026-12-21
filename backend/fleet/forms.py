from datetime import date

from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import Group, Permission

from .models import DowntimeRecord, Driver, Expense, MileageRecord, Vehicle
from .roles import DRIVER, GROUP_NAMES, MECHANIC, get_user_role

MECHANIC_EXPENSE_CATEGORIES = {
    Expense.Category.PLANNED_SERVICE,
    Expense.Category.REPAIR,
}
DRIVER_EXPENSE_CATEGORIES = {
    Expense.Category.FUEL,
    Expense.Category.TIRES,
    Expense.Category.OTHER,
}


class StyledFormMixin:
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            css_class = "form-control"
            if isinstance(field.widget, forms.CheckboxInput):
                css_class = "form-check"
            field.widget.attrs["class"] = css_class


class EmployeeCreationForm(StyledFormMixin, UserCreationForm):
    field_order = (
        "username",
        "first_name",
        "last_name",
        "email",
        "role",
        "driver",
        "password1",
        "password2",
    )
    role = forms.ChoiceField(
        label="Роль",
        choices=[
            ("driver", "Водитель"),
            ("mechanic", "Механик"),
            ("accountant", "Бухгалтер"),
            ("manager", "Руководитель автопарка"),
        ],
    )
    driver = forms.ModelChoiceField(
        label="Карточка водителя",
        queryset=Driver.objects.filter(user__isnull=True),
        required=False,
        help_text="Только для роли водителя. Показаны водители без учётной записи.",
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

    def clean(self):
        cleaned_data = super().clean()
        if cleaned_data.get("role") == DRIVER and not cleaned_data.get("driver"):
            self.add_error("driver", "Выберите водителя, для которого создаётся аккаунт.")
        return cleaned_data

    def save(self, commit=True):
        user = super().save(commit=False)
        if commit:
            user.save()
            role = self.cleaned_data["role"]
            group, _ = Group.objects.get_or_create(name=GROUP_NAMES[role])
            fleet_permissions = Permission.objects.filter(content_type__app_label="fleet")
            if role == MECHANIC:
                fleet_permissions = fleet_permissions.filter(
                    codename__in=[
                        "add_expense",
                        "change_expense",
                        "add_mileagerecord",
                        "add_downtimerecord",
                        "change_downtimerecord",
                    ]
                )
            elif role == DRIVER:
                fleet_permissions = fleet_permissions.filter(
                    codename__in=[
                        "add_expense",
                        "add_mileagerecord",
                        "add_downtimerecord",
                    ]
                )
            elif role == "accountant":
                fleet_permissions = fleet_permissions.filter(codename__startswith="view_")
            group.permissions.set(fleet_permissions)
            user.groups.add(group)
            if role == DRIVER:
                driver = self.cleaned_data["driver"]
                driver.user = user
                driver.save(update_fields=["user"])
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
            "purchase_date": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
            "last_service_date": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
        }

    def clean_year(self):
        year = self.cleaned_data["year"]
        if year < 1950 or year > date.today().year + 1:
            raise forms.ValidationError("Проверьте год выпуска автомобиля.")
        return year


class VehicleDriverForm(StyledFormMixin, forms.ModelForm):
    class Meta:
        model = Vehicle
        fields = ["driver"]
        labels = {"driver": "Водитель"}
        help_texts = {
            "driver": "Можно назначить работающего водителя или заменить текущего."
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["driver"].queryset = Driver.objects.filter(is_active=True)
        self.fields["driver"].required = True
        self.fields["driver"].empty_label = "Выберите водителя"


class ExpenseForm(StyledFormMixin, forms.ModelForm):
    class Meta:
        model = Expense
        fields = ["vehicle", "date", "category", "amount", "description"]
        widgets = {
            "date": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
            "description": forms.Textarea(attrs={"rows": 3}),
        }

    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, **kwargs)
        role = get_user_role(user) if user else None
        categories = {
            MECHANIC: MECHANIC_EXPENSE_CATEGORIES,
            DRIVER: DRIVER_EXPENSE_CATEGORIES,
        }.get(role)
        if categories:
            self.fields["category"].choices = [
                (value, label)
                for value, label in self.fields["category"].choices
                if not value or value in categories
            ]
        if role == DRIVER:
            self.fields["vehicle"].queryset = Vehicle.objects.filter(driver__user=user)


class MileageForm(StyledFormMixin, forms.ModelForm):
    class Meta:
        model = MileageRecord
        fields = ["vehicle", "date", "kilometers", "note"]
        widgets = {
            "date": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
            "note": forms.Textarea(attrs={"rows": 3}),
        }

    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, **kwargs)
        if user and get_user_role(user) == DRIVER:
            self.fields["vehicle"].queryset = Vehicle.objects.filter(driver__user=user)


class DriverForm(StyledFormMixin, forms.ModelForm):
    class Meta:
        model = Driver
        fields = ["full_name", "phone", "license_number", "license_categories", "is_active"]


class DowntimeForm(StyledFormMixin, forms.ModelForm):
    class Meta:
        model = DowntimeRecord
        fields = ["vehicle", "start_date", "end_date", "reason", "loss_amount"]
        widgets = {
            "start_date": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
            "end_date": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
            "reason": forms.Textarea(attrs={"rows": 3}),
        }

    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, **kwargs)
        if user and get_user_role(user) == DRIVER:
            self.fields["vehicle"].queryset = Vehicle.objects.filter(driver__user=user)

    def clean(self):
        cleaned_data = super().clean()
        start_date = cleaned_data.get("start_date")
        end_date = cleaned_data.get("end_date")
        if start_date and end_date and end_date < start_date:
            self.add_error("end_date", "Окончание простоя не может быть раньше начала.")
        return cleaned_data
