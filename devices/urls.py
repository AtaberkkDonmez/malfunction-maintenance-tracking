from django.urls import path

from . import views

app_name = "devices"

urlpatterns = [
    path("", views.device_list, name="list"),
    path("yeni/", views.device_create, name="create"),
    path("<int:pk>/", views.device_detail, name="detail"),
    path("<int:pk>/duzenle/", views.device_update, name="update"),
]
