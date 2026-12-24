from django.urls import path

from . import views

app_name = "faults"

urlpatterns = [
    path("", views.fault_list, name="list"),
    path("yeni/", views.fault_create, name="create"),
    path("<int:pk>/", views.fault_detail, name="detail"),
    path("<int:pk>/ata/", views.fault_assign, name="assign"),
    path("<int:pk>/baslat/", views.fault_start, name="start"),
    path("<int:pk>/kapat/", views.fault_close, name="close"),
    path("<int:pk>/yeniden-ac/", views.fault_reopen, name="reopen"),
    path("<int:pk>/not-ekle/", views.fault_add_note, name="add_note"),
]
