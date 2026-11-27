from decimal import Decimal

from .models import Transaction

ZERO = Decimal("0")


def calculate_holdings(user):
    """Return (holdings, totals) for a user, using the weighted average cost method."""
    positions = {}

    transactions = (
        Transaction.objects.filter(user=user)
        .select_related("stock")
        .order_by("date", "created_at")
    )

    for t in transactions:
        pos = positions.setdefault(
            t.stock_id,
            {"stock": t.stock, "units": 0, "cost": ZERO, "realized": ZERO},
        )
        if t.type == Transaction.Type.SELL:
            avg = pos["cost"] / pos["units"] if pos["units"] else ZERO
            cost_sold = avg * t.quantity
            pos["units"] -= t.quantity
            pos["cost"] -= cost_sold
            pos["realized"] += t.net_amount - cost_sold
        else:
            # BUY, IPO, RIGHT and BONUS all add units at their net cost
            pos["units"] += t.quantity
            pos["cost"] += t.net_amount

    holdings = []
    totals = {
        "investment": ZERO,
        "value": ZERO,
        "priced_cost": ZERO,
        "realized": ZERO,
    }

    for pos in positions.values():
        totals["realized"] += pos["realized"]
        if pos["units"] <= 0:
            continue

        latest = pos["stock"].prices.order_by("-date").first()
        item = {
            "stock": pos["stock"],
            "units": pos["units"],
            "investment": pos["cost"],
            "avg_cost": pos["cost"] / pos["units"],
            "ltp": latest.ltp if latest else None,
            "price_date": latest.date if latest else None,
            "value": None,
            "profit": None,
            "profit_pct": None,
        }
        totals["investment"] += pos["cost"]

        if latest:
            item["value"] = latest.ltp * pos["units"]
            item["profit"] = item["value"] - pos["cost"]
            if pos["cost"]:
                item["profit_pct"] = item["profit"] / pos["cost"] * 100
            totals["value"] += item["value"]
            totals["priced_cost"] += pos["cost"]

        holdings.append(item)

    totals["profit"] = totals["value"] - totals["priced_cost"]
    holdings.sort(key=lambda h: h["stock"].symbol)
    return holdings, totals


def units_held(user, stock, exclude_pk=None):
    """Units of a stock currently held, optionally ignoring one transaction (when editing it)."""
    qs = Transaction.objects.filter(user=user, stock=stock)
    if exclude_pk:
        qs = qs.exclude(pk=exclude_pk)
    total = 0
    for t in qs:
        total += -t.quantity if t.type == Transaction.Type.SELL else t.quantity
    return total


