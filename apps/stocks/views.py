from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from .forms import DailyPriceForm
from .models import DailyPrice, Stock


@login_required
def stock_detail(request, symbol, price_id=None):
    stock = get_object_or_404(Stock, symbol=symbol.upper())
    editing = get_object_or_404(DailyPrice, pk=price_id, stock=stock) if price_id else None

    if request.method == "POST":
        form = DailyPriceForm(request.POST, instance=editing)
        if form.is_valid():
            data = form.cleaned_data
            if editing:
                clash = stock.prices.filter(date=data["date"]).exclude(pk=editing.pk).exists()
                if clash:
                    form.add_error("date", "Another row already exists for this date.")
                else:
                    form.save()
                    messages.success(request, f"Updated {stock.symbol} for {data['date']}.")
                    return redirect("stock-detail", symbol=stock.symbol)
            else:
                _, created = DailyPrice.objects.update_or_create(
                    stock=stock,
                    date=data["date"],
                    defaults={k: v for k, v in data.items() if k != "date"},
                )
                verb = "Saved" if created else "Updated"
                messages.success(request, f"{verb} {stock.symbol} for {data['date']}.")
                return redirect("stock-detail", symbol=stock.symbol)
    elif editing:
        form = DailyPriceForm(instance=editing)
    else:
        form = DailyPriceForm(initial={"date": timezone.localdate()})

    prices = list(stock.prices.order_by("date"))
    previous_close = None
    for p in prices:
        if previous_close:
            p.change = p.close - previous_close
            p.change_pct = p.change / previous_close * 100
        else:
            p.change = None
            p.change_pct = None
        previous_close = p.close
    prices.reverse()  # newest first


    chart_payload = {
        "today": timezone.localdate(),
        "selected": editing.date if editing else None,
        "prices": [
            {
                "date": p.date,
                "open": p.open,
                "high": p.high,
                "low": p.low,
                "close": p.close,
                "ltp": p.ltp,
                "volume": p.volume,
                "change": p.change,
                "change_pct": p.change_pct,
            }
            for p in prices
        ],
    }

    today = timezone.localdate()
    closure = (
        stock.dividends.filter(book_closure_date__gte=today)
        .order_by("book_closure_date")
        .first()
    )

    return render(
        request,
        "stocks/detail.html",
        {
            "stock": stock,
            "form": form,
            "prices": prices,
            "latest": prices[0] if prices else None,
            "editing": editing,
            "chart_payload": chart_payload,
            "closure": closure,
            "closure_days": (closure.book_closure_date - today).days if closure else None,
        },
    )