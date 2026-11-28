from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from apps.stocks.models import Stock

from .forms import DividendForm, QuarterlyReportForm, WatchlistItemForm
from .models import Dividend, QuarterlyReport, WatchlistItem

from .metrics import calculate_metrics


@login_required
def watchlist(request, item_id=None):
    editing = (
        get_object_or_404(WatchlistItem, pk=item_id, user=request.user) if item_id else None
    )

    if request.method == "POST":
        form = WatchlistItemForm(request.POST, instance=editing, user=request.user)
        if form.is_valid():
            item = form.save(commit=False)
            item.user = request.user
            item.save()
            verb = "Updated" if editing else "Added"
            messages.success(request, f"{verb} {item.stock.symbol} in the watchlist.")
            return redirect("watchlist")
    else:
        form = WatchlistItemForm(instance=editing, user=request.user)

    items = list(
        WatchlistItem.objects.filter(user=request.user).select_related("stock__sector")
    )

    # Next book closure per stock: one query for the whole list
    today = timezone.localdate()
    upcoming = {}
    closures = Dividend.objects.filter(
        stock_id__in=[i.stock_id for i in items], book_closure_date__gte=today
    ).order_by("book_closure_date")
    for d in closures:
        upcoming.setdefault(d.stock_id, d)

    rows = []
    for item in items:
        latest = item.stock.prices.order_by("-date").first()
        ltp = latest.ltp if latest else None
        closure = upcoming.get(item.stock_id)
        metrics = calculate_metrics(item.stock, request.user)
        row = {
            "item": item,
            "ltp": ltp,
            "vs_target": None,
            "from_high": None,
            "range_pos": None,
            "closure": closure,
            "closure_days": (closure.book_closure_date - today).days if closure else None,
            "eps": metrics["eps"],
            "pe": metrics["pe"],
        }

        if ltp is not None and item.target_buy_price:
            # positive: price is above your target; zero or negative: at or below it
            row["vs_target"] = (ltp - item.target_buy_price) / item.target_buy_price * 100
        if ltp is not None and item.week52_high:
            row["from_high"] = (item.week52_high - ltp) / item.week52_high * 100
        if ltp is not None and item.week52_high and item.week52_low and item.week52_high > item.week52_low:
            pos = (ltp - item.week52_low) / (item.week52_high - item.week52_low) * 100
            row["range_pos"] = max(0, min(100, pos))
        rows.append(row)

    return render(
        request, "watchlist/watchlist.html", {"form": form, "editing": editing, "rows": rows}
    )

@login_required
@require_POST
def watchlist_remove(request, item_id):
    item = get_object_or_404(WatchlistItem, pk=item_id, user=request.user)
    symbol = item.stock.symbol
    item.delete()
    messages.success(request, f"Removed {symbol} from the watchlist.")
    return redirect("watchlist")


@login_required
def fundamentals(request, symbol, kind=None, obj_id=None):
    stock = get_object_or_404(Stock, symbol=symbol.upper())
    if kind not in (None, "report", "dividend"):
        raise Http404

    editing_report = editing_dividend = None
    if kind == "report":
        editing_report = get_object_or_404(QuarterlyReport, pk=obj_id, stock=stock)
    elif kind == "dividend":
        editing_dividend = get_object_or_404(Dividend, pk=obj_id, stock=stock)

    which = request.POST.get("which") if request.method == "POST" else None
    report_form = QuarterlyReportForm(
        request.POST if which == "report" else None,
        prefix="r", stock=stock, instance=editing_report,
    )
    dividend_form = DividendForm(
        request.POST if which == "dividend" else None,
        prefix="d", stock=stock, instance=editing_dividend,
    )

    if which in ("report", "dividend"):
        form = report_form if which == "report" else dividend_form
        if form.is_valid():
            obj = form.save(commit=False)
            obj.stock = stock
            obj.save()
            messages.success(request, f"Saved {obj}.")
            return redirect("fundamentals", symbol=stock.symbol)

    today = timezone.localdate()
    dividends = list(stock.dividends.all())
    for d in dividends:
        d.total_percent = d.cash_percent + d.bonus_percent
    upcoming = stock.dividends.filter(book_closure_date__gte=today).order_by("book_closure_date").first()

    return render(
        request,
        "watchlist/fundamentals.html",
        {
            "stock": stock,
            "reports": stock.quarterly_reports.all(),
            "dividends": dividends,
            "upcoming": upcoming,
            "days_left": (upcoming.book_closure_date - today).days if upcoming else None,
            "report_form": report_form,
            "dividend_form": dividend_form,
            "editing_report": editing_report,
            "editing_dividend": editing_dividend,
            "m": calculate_metrics(stock, request.user),
        },
    )


@login_required
@require_POST
def fundamentals_delete(request, symbol, kind, obj_id):
    stock = get_object_or_404(Stock, symbol=symbol.upper())
    if kind not in ("report", "dividend"):
        raise Http404
    model = QuarterlyReport if kind == "report" else Dividend
    obj = get_object_or_404(model, pk=obj_id, stock=stock)
    label = str(obj)
    obj.delete()
    messages.success(request, f"Deleted {label}.")
    return redirect("fundamentals", symbol=stock.symbol)


