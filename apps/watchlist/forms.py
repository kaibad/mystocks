from django import forms

from apps.stocks.models import Stock

from .models import WatchlistItem

INPUT_CLASS = "w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-base sm:text-sm"


class WatchlistItemForm(forms.ModelForm):
    class Meta:
        model = WatchlistItem
        fields = [
            "stock", "target_buy_price", "week52_high", "week52_low",
            "eps", "book_value_per_share", "notes",
        ]
        labels = {"book_value_per_share": "Book value per share"}
        widgets = {"notes": forms.Textarea(attrs={"rows": 3})}

    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs["class"] = INPUT_CLASS

        stock = self.fields["stock"]
        stock.label_from_instance = lambda s: f"{s.symbol} - {s.name}"
        if self.instance.pk:
            stock.disabled = True  # the stock of an existing item cannot change
        else:
            taken = WatchlistItem.objects.filter(user=user).values_list("stock_id", flat=True)
            stock.queryset = Stock.objects.exclude(pk__in=taken)

    def clean(self):
        cleaned = super().clean()
        high, low = cleaned.get("week52_high"), cleaned.get("week52_low")
        if high is not None and low is not None and high < low:
            self.add_error("week52_high", "The 52-week high cannot be lower than the low.")
        return cleaned