import re
from django import forms

from apps.stocks.models import Stock

from .models import Dividend, QuarterlyReport,WatchlistItem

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


FISCAL_YEAR_RE = re.compile(r"^\d{4}/\d{2}$")


def validate_fiscal_year(value):
    value = (value or "").strip()
    if not FISCAL_YEAR_RE.match(value) or int(value[5:]) != (int(value[:4]) + 1) % 100:
        raise forms.ValidationError("Use the format 2082/83 (the second part is the next year).")
    return value


class StockFactForm(forms.ModelForm):
    """Shared base for forms whose rows belong to one stock."""

    def __init__(self, *args, stock=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.stock = stock
        for field in self.fields.values():
            field.widget.attrs["class"] = INPUT_CLASS

    def clean_fiscal_year(self):
        return validate_fiscal_year(self.cleaned_data.get("fiscal_year"))


class QuarterlyReportForm(StockFactForm):
    class Meta:
        model = QuarterlyReport
        fields = ["fiscal_year", "quarter", "net_profit", "eps", "reserves", "npl"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["fiscal_year"].widget.attrs["placeholder"] = "2082/83"
        self.fields["net_profit"].help_text = "In thousands of rupees, exactly as printed in the report."
        self.fields["reserves"].help_text = "Same unit as net profit."

    def clean_quarter(self):
        quarter = self.cleaned_data.get("quarter")
        if quarter is not None and not 1 <= quarter <= 4:
            raise forms.ValidationError("Quarter must be 1, 2, 3 or 4.")
        return quarter

    def clean(self):
        cleaned = super().clean()
        year, quarter = cleaned.get("fiscal_year"), cleaned.get("quarter")
        if year and quarter:
            clash = (
                QuarterlyReport.objects.filter(stock=self.stock, fiscal_year=year, quarter=quarter)
                .exclude(pk=self.instance.pk)
                .exists()
            )
            if clash:
                self.add_error("quarter", f"{year} Q{quarter} already exists for {self.stock.symbol}.")
        return cleaned


class DividendForm(StockFactForm):
    class Meta:
        model = Dividend
        fields = ["fiscal_year", "cash_percent", "bonus_percent", "book_closure_date", "agm_date"]
        widgets = {
            "book_closure_date": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
            "agm_date": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["fiscal_year"].widget.attrs["placeholder"] = "2081/82"
        self.fields["book_closure_date"].help_text = "In AD. Notices often show BS dates, so convert first."

    def _not_negative(self, name):
        value = self.cleaned_data.get(name)
        if value is not None and value < 0:
            raise forms.ValidationError("Cannot be negative.")
        return value

    def clean_cash_percent(self):
        return self._not_negative("cash_percent")

    def clean_bonus_percent(self):
        return self._not_negative("bonus_percent")

    def clean(self):
        cleaned = super().clean()
        year = cleaned.get("fiscal_year")
        if year:
            clash = (
                Dividend.objects.filter(stock=self.stock, fiscal_year=year)
                .exclude(pk=self.instance.pk)
                .exists()
            )
            if clash:
                self.add_error("fiscal_year", f"{year} already exists for {self.stock.symbol}.")
        return cleaned