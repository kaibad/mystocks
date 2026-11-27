from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from apps.stocks.models import Stock

from .forms import TransactionForm
from .models import Transaction
from .services import calculate_holdings


@login_required
def dashboard(request):
    holdings, totals = calculate_holdings(request.user)
    return render(request, "home.html", {"holdings": holdings, "totals": totals})


@login_required
def transactions(request, transaction_id=None):
    editing = (
        get_object_or_404(Transaction, pk=transaction_id, user=request.user)
        if transaction_id
        else None
    )

    if request.method == "POST":
        form = TransactionForm(request.POST, instance=editing, user=request.user)
        if form.is_valid():
            tx = form.save(commit=False)
            tx.user = request.user
            tx.save()
            verb = "Updated" if editing else "Added"
            messages.success(request, f"{verb}: {tx}")
            return redirect("transactions")
    elif editing:
        form = TransactionForm(instance=editing, user=request.user)
    else:
        form = TransactionForm(initial={"date": timezone.localdate()}, user=request.user)

    rows = Transaction.objects.filter(user=request.user).select_related("stock", "broker")
    symbol = request.GET.get("stock", "")
    if symbol:
        rows = rows.filter(stock__symbol=symbol)

    return render(
        request,
        "portfolio/transactions.html",
        {
            "form": form,
            "editing": editing,
            "rows": rows,
            "symbol": symbol,
            "symbols": Stock.objects.filter(transactions__user=request.user).distinct(),
        },
    )