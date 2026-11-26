from django.contrib import admin

from .models import DailyPrice, Sector, Stock


@admin.register(Sector)
class SectorAdmin(admin.ModelAdmin):
    list_display = ["name"]


@admin.register(Stock)
class StockAdmin(admin.ModelAdmin):
    list_display = ["symbol", "name", "sector"]
    list_filter = ["sector"]
    search_fields = ["symbol", "name"]


@admin.register(DailyPrice)
class DailyPriceAdmin(admin.ModelAdmin):
    list_display = ["stock", "date", "open", "high", "low", "close", "ltp"]
    list_filter = ["stock"]
    date_hierarchy = "date"