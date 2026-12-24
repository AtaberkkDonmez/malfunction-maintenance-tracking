from django.contrib import admin
from django.urls import include, path

from accounts import views as accounts_views
from dashboard import views as dashboard_views

urlpatterns = [
    path("admin/", admin.site.urls),
    path("giris/", accounts_views.LoginView.as_view(), name="login"),
    path("cikis/", accounts_views.LogoutView.as_view(), name="logout"),
    path("cihazlar/", include("devices.urls")),
    path("arizalar/", include("faults.urls")),
    path("bakim/", include("maintenance.urls")),
    path("", dashboard_views.dashboard, name="home"),
]
