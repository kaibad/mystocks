from django.contrib import admin

from .models import Dividend, QuarterlyReport, WatchlistItem


@admin.register(WatchlistItem)
class WatchlistItemAdmin(admin.ModelAdmin):
    list_display = ["stock", "sector", "target_buy_price", "week52_high", "week52_low", "eps"]
    list_filter = ["stock__sector"]

    @admin.display(description="Sector", ordering="stock__sector__name")
    def sector(self, obj):
        return obj.stock.sector


@admin.register(QuarterlyReport)
class QuarterlyReportAdmin(admin.ModelAdmin):
    list_display = ["stock", "fiscal_year", "quarter", "net_profit", "eps"]
    list_filter = ["stock", "fiscal_year"]


@admin.register(Dividend)
class DividendAdmin(admin.ModelAdmin):
    list_display = ["stock", "fiscal_year", "cash_percent", "bonus_percent", "book_closure_date"]
    list_filter = ["stock"]
    date_hierarchy = "book_closure_date"