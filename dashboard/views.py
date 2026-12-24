from django.contrib.auth.decorators import login_required
from django.shortcuts import render

from .services import build_dashboard_data


@login_required
def dashboard(request):
    return render(request, "dashboard/dashboard.html", build_dashboard_data(request.user))
