from django import forms

from .models import Transaction
from .services import units_held

INPUT_CLASS = "w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-base sm:text-sm"
WIDE_FIELDS = {"stock", "date", "clearance_date", "broker", "bill_number", "transaction_number", "note"}


class TransactionForm(forms.ModelForm):
    class Meta:
        model = Transaction
        fields = [
            "stock", "type", "quantity", "price", "date", "clearance_date",
            "broker", "bill_number", "transaction_number",
            "commission", "sebon_commission", "name_transfer_fee", "dp_charge",
            "cgt", "base_price", "note",
        ]
        labels = {
            "clearance_date": "Clearance date",
            "bill_number": "Bill number",
            "transaction_number": "Transaction number",
            "sebon_commission": "SEBON commission",
            "name_transfer_fee": "Name transfer",
            "dp_charge": "DP charge",
            "cgt": "CGT (sell only)",
            "base_price": "Base price (sell only)",
        }
        widgets = {
            "date": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
            "clearance_date": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
            "note": forms.Textarea(attrs={"rows": 2}),
        }

    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.user = user
        for name, field in self.fields.items():
            field.widget.attrs["class"] = INPUT_CLASS
            field.wide = name in WIDE_FIELDS

    def clean(self):
        cleaned = super().clean()
        quantity = cleaned.get("quantity")
        stock = cleaned.get("stock")

        if quantity is not None and quantity < 1:
            self.add_error("quantity", "Quantity must be at least 1.")
        elif cleaned.get("type") == Transaction.Type.SELL and stock and quantity:
            held = units_held(self.user, stock, self.instance.pk)
            if quantity > held:
                self.add_error("quantity", f"You only hold {held} units of {stock.symbol}.")

        number = cleaned.get("transaction_number")
        if number:
            clash = (
                Transaction.objects.filter(user=self.user, transaction_number=number)
                .exclude(pk=self.instance.pk)
                .exists()
            )
            if clash:
                self.add_error("transaction_number", "This transaction number is already entered.")
        return cleaned