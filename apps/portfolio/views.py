from django.contrib.auth.decorators import login_required
from django.shortcuts import render

from .services import calculate_holdings


@login_required
def dashboard(request):
    holdings, totals = calculate_holdings(request.user)
    return render(request, "home.html", {"holdings": holdings, "totals": totals})