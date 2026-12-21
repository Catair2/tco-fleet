from django.urls import path

from . import views

urlpatterns = [
    path("", views.dashboard, name="dashboard"),
    path("users/add/", views.user_create, name="user_create"),
    path("drivers/", views.driver_list, name="driver_list"),
    path("drivers/add/", views.driver_create, name="driver_create"),
    path("drivers/<int:pk>/edit/", views.driver_edit, name="driver_edit"),
    path("vehicles/", views.vehicle_list, name="vehicle_list"),
    path("vehicles/add/", views.vehicle_create, name="vehicle_create"),
    path("vehicles/<int:pk>/", views.vehicle_detail, name="vehicle_detail"),
    path("vehicles/<int:pk>/edit/", views.vehicle_edit, name="vehicle_edit"),
    path(
        "vehicles/<int:pk>/driver/",
        views.vehicle_driver_update,
        name="vehicle_driver_update",
    ),
    path("expenses/", views.expense_list, name="expense_list"),
    path("expenses/add/", views.expense_create, name="expense_create"),
    path("expenses/<int:pk>/edit/", views.expense_edit, name="expense_edit"),
    path("mileage/add/", views.mileage_create, name="mileage_create"),
    path("downtime/", views.downtime_list, name="downtime_list"),
    path("downtime/add/", views.downtime_create, name="downtime_create"),
    path("downtime/<int:pk>/edit/", views.downtime_edit, name="downtime_edit"),
    path("compare/", views.compare, name="compare"),
    path("reports/", views.report, name="report"),
    path("reports/export/", views.report_export, name="report_export"),
    path("health/", views.health, name="health"),
]
