from django.conf import settings
from django.db import models
from django.db.models import Q

from apps.core.models import BaseModel


class Broker(BaseModel):
    name = models.CharField(max_length=200)
    broker_number = models.PositiveSmallIntegerField(unique=True)

    class Meta:
        ordering = ["broker_number"]

    def __str__(self):
        return f"{self.broker_number} - {self.name}"


class Transaction(BaseModel):
    class Type(models.TextChoices):
        BUY = "BUY", "Buy"
        SELL = "SELL", "Sell"
        IPO = "IPO", "IPO allotment"
        RIGHT = "RIGHT", "Right share"
        BONUS = "BONUS", "Bonus share"

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="transactions"
    )
    stock = models.ForeignKey(
        "stocks.Stock", on_delete=models.PROTECT, related_name="transactions"
    )
    type = models.CharField(max_length=10, choices=Type.choices)
    quantity = models.PositiveIntegerField()
    price = models.DecimalField(max_digits=12, decimal_places=2)
    date = models.DateField()
    clearance_date = models.DateField(null=True, blank=True)

    # Bill details (empty for IPO, bonus and other entries without a bill)
    broker = models.ForeignKey(
        Broker, on_delete=models.PROTECT, null=True, blank=True, related_name="transactions"
    )
    bill_number = models.CharField(max_length=50, blank=True)
    transaction_number = models.CharField(max_length=50, blank=True)

    # Charges, copied from the bill (per company line)
    commission = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    sebon_commission = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    name_transfer_fee = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    dp_charge = models.DecimalField(max_digits=12, decimal_places=2, default=0)

    # Sell only
    cgt = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    base_price = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)

    note = models.TextField(blank=True)

    class Meta:
        ordering = ["-date", "-created_at"]
        constraints = [
            models.CheckConstraint(condition=Q(quantity__gt=0), name="quantity_positive"),
            models.CheckConstraint(condition=Q(price__gte=0), name="price_not_negative"),
            models.UniqueConstraint(
                fields=["user", "transaction_number"],
                condition=~Q(transaction_number=""),
                name="unique_user_transaction_number",
            ),
        ]

    def __str__(self):
        return f"{self.type} {self.quantity} {self.stock.symbol} @ {self.price}"

    @property
    def amount(self):
        return self.quantity * self.price

    @property
    def total_charges(self):
        return (
            self.commission
            + self.sebon_commission
            + self.name_transfer_fee
            + self.dp_charge
        )

    @property
    def net_amount(self):
        """Buy side: what you paid. Sell side: what you received."""
        if self.type == self.Type.SELL:
            return self.amount - self.total_charges - self.cgt
        return self.amount + self.total_charges