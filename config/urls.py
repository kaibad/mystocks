from django.contrib import admin
from django.urls import path,include

from apps.portfolio.views import dashboard

urlpatterns = [
    path("admin/", admin.site.urls),
    path("", dashboard, name="home"),
    path("", include("apps.stocks.urls")),
    path("", include("apps.portfolio.urls")),
    path("", include("apps.watchlist.urls")),
    path("", include("apps.accounts.urls")),
    path("api/", include("apps.api.urls")),
]