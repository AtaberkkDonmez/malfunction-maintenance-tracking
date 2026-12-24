from django.urls import path

from . import views

app_name = "faults"

urlpatterns = [
    path("", views.fault_list, name="list"),
    path("yeni/", views.fault_create, name="create"),
    path("<int:pk>/", views.fault_detail, name="detail"),
]
