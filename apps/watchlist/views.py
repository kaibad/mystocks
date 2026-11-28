from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from .forms import WatchlistItemForm
from .models import WatchlistItem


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

    items = WatchlistItem.objects.filter(user=request.user).select_related("stock__sector")
    rows = []
    for item in items:
        latest = item.stock.prices.order_by("-date").first()
        ltp = latest.ltp if latest else None
        row = {"item": item, "ltp": ltp, "vs_target": None, "from_high": None, "range_pos": None}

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