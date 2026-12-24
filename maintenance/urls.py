from django.urls import path

from . import views

app_name = "maintenance"

urlpatterns = [
    path("", views.plan_list, name="list"),
    path("yeni/", views.plan_create, name="create"),
    path("<int:pk>/duzenle/", views.plan_update, name="update"),
    path("<int:pk>/tamamla/", views.plan_complete, name="complete"),
]
