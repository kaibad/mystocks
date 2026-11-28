from django.db import models
from django.db.models import F, Q

from apps.core.models import BaseModel
from .links import live_links


class Sector(BaseModel):
    name = models.CharField(max_length=100, unique=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name

class Stock(BaseModel):
    symbol = models.CharField(max_length=20, unique=True)
    name = models.CharField(max_length=200)
    sector = models.ForeignKey(Sector, on_delete=models.PROTECT, related_name="stocks")
    paid_up_capital = models.DecimalField(max_digits=18, decimal_places=2, null=True, blank=True)
    listed_shares = models.BigIntegerField(null=True, blank=True)

    class Meta:
        ordering = ["symbol"]

    def __str__(self):
        return self.symbol

    @property
    def live_links(self):
        return live_links(self.symbol)

class DailyPrice(BaseModel):
    stock = models.ForeignKey(Stock, on_delete=models.CASCADE, related_name="prices")
    date = models.DateField()
    open = models.DecimalField(max_digits=12, decimal_places=2)
    high = models.DecimalField(max_digits=12, decimal_places=2)
    low = models.DecimalField(max_digits=12, decimal_places=2)
    close = models.DecimalField(max_digits=12, decimal_places=2)
    ltp = models.DecimalField(max_digits=12, decimal_places=2)
    volume = models.BigIntegerField(null=True, blank=True)

    class Meta:
        ordering = ["-date"]
        constraints = [
            models.UniqueConstraint(fields=["stock", "date"], name="unique_stock_date"),
            models.CheckConstraint(
                condition=(
                    Q(high__gte=F("low"))
                    & Q(high__gte=F("open"))
                    & Q(high__gte=F("close"))
                    & Q(low__lte=F("open"))
                    & Q(low__lte=F("close"))
                ),
                name="valid_ohlc",
            ),
        ]

    def __str__(self):
        return f"{self.stock.symbol} {self.date}"

# on_delete=PROTECT on sector prevents deleting a sector that still has stocks.
# on_delete=CASCADE on prices means deleting a stock also deletes its price history.
# The two constraints are the rules , one row per stock per day, and the high must be the highest value and the low the lowest.