from django import forms

from .models import DailyPrice

INPUT_CLASS = "w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"


class DailyPriceForm(forms.ModelForm):
    class Meta:
        model = DailyPrice
        fields = ["date", "open", "high", "low", "close", "ltp", "volume"]
        labels = {"ltp": "LTP"}
        widgets = {"date": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d")}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs["class"] = INPUT_CLASS

    def clean(self):
        cleaned = super().clean()
        o, h, l, c = (cleaned.get(k) for k in ("open", "high", "low", "close"))
        if None not in (o, h, l, c):
            if h < max(o, l, c):
                raise forms.ValidationError("High must be the highest price of the day.")
            if l > min(o, h, c):
                raise forms.ValidationError("Low must be the lowest price of the day.")
        return cleaned