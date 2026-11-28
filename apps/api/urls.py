from django.urls import path
from rest_framework.routers import DefaultRouter

from . import views

app_name = "api"

router = DefaultRouter()
router.register("sectors", views.SectorViewSet, basename="sector")
router.register("stocks", views.StockViewSet, basename="stock")
router.register("prices", views.DailyPriceViewSet, basename="price")
router.register("transactions", views.TransactionViewSet, basename="transaction")

urlpatterns = [path("holdings/", views.HoldingsView.as_view(), name="holdings")] + router.urls