from django.conf import settings
from django.db import models
from django.db.models import Q

from apps.core.models import BaseModel


class WatchlistItem(BaseModel):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="watchlist_items"
    )
    stock = models.ForeignKey(
        "stocks.Stock", on_delete=models.CASCADE, related_name="watchlist_items"
    )
    target_buy_price = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    week52_high = models.DecimalField(
        "52-week high", max_digits=12, decimal_places=2, null=True, blank=True
    )
    week52_low = models.DecimalField(
        "52-week low", max_digits=12, decimal_places=2, null=True, blank=True
    )
    eps = models.DecimalField(
        "EPS (latest annual)", max_digits=10, decimal_places=2, null=True, blank=True
    )
    book_value_per_share = models.DecimalField(
        max_digits=12, decimal_places=2, null=True, blank=True
    )
    notes = models.TextField(blank=True)

    class Meta:
        ordering = ["stock__symbol"]
        constraints = [
            models.UniqueConstraint(fields=["user", "stock"], name="unique_user_watchlist_stock"),
        ]

    def __str__(self):
        return self.stock.symbol


class QuarterlyReport(BaseModel):
    stock = models.ForeignKey(
        "stocks.Stock", on_delete=models.CASCADE, related_name="quarterly_reports"
    )
    fiscal_year = models.CharField(max_length=9, help_text="e.g. 2082/83")
    quarter = models.PositiveSmallIntegerField(help_text="1 to 4")
    net_profit = models.DecimalField(
        max_digits=18, decimal_places=2, help_text="Use the same unit every time, e.g. full rupees"
    )
    eps = models.DecimalField(
        "EPS", max_digits=10, decimal_places=2, null=True, blank=True,
        help_text="As reported for this quarter",
    )
    reserves = models.DecimalField(max_digits=18, decimal_places=2, null=True, blank=True)
    npl = models.DecimalField(
        "NPL %", max_digits=6, decimal_places=2, null=True, blank=True,
        help_text="Mainly for banks and finance companies",
    )

    class Meta:
        ordering = ["-fiscal_year", "-quarter"]
        constraints = [
            models.UniqueConstraint(
                fields=["stock", "fiscal_year", "quarter"], name="unique_stock_quarter"
            ),
            models.CheckConstraint(condition=Q(quarter__range=(1, 4)), name="quarter_1_to_4"),
        ]

    def __str__(self):
        return f"{self.stock.symbol} {self.fiscal_year} Q{self.quarter}"


class Dividend(BaseModel):
    stock = models.ForeignKey("stocks.Stock", on_delete=models.CASCADE, related_name="dividends")
    fiscal_year = models.CharField(max_length=9, help_text="e.g. 2081/82")
    cash_percent = models.DecimalField(
        "Cash dividend %", max_digits=6, decimal_places=2, default=0
    )
    bonus_percent = models.DecimalField(
        "Bonus share %", max_digits=6, decimal_places=2, default=0
    )
    book_closure_date = models.DateField(null=True, blank=True)
    agm_date = models.DateField("AGM date", null=True, blank=True)

    class Meta:
        ordering = ["-fiscal_year"]
        constraints = [
            models.UniqueConstraint(fields=["stock", "fiscal_year"], name="unique_stock_dividend_year"),
            models.CheckConstraint(
                condition=Q(cash_percent__gte=0) & Q(bonus_percent__gte=0),
                name="dividend_percent_not_negative",
            ),
        ]

    def __str__(self):
        return f"{self.stock.symbol} {self.fiscal_year}"