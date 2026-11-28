from decimal import Decimal

from .models import WatchlistItem

DEFAULT_FACE_VALUE = Decimal("100")
ARBA = Decimal("1000000000")


def face_value(stock):
    """Paid-up value of one share. A cash dividend % is a % of this."""
    if stock.paid_up_capital and stock.listed_shares:
        return stock.paid_up_capital / stock.listed_shares
    return DEFAULT_FACE_VALUE


def calculate_metrics(stock, user):
    notes = {}  # why a metric is empty

    latest = stock.prices.order_by("-date").first()
    ltp = latest.ltp if latest else None
    if ltp is None:
        for key in ("pe", "pb", "yield", "market_cap"):
            notes[key] = "Save a daily price on the stock page."

    report = stock.quarterly_reports.order_by("-fiscal_year", "-quarter").first()
    item = WatchlistItem.objects.filter(user=user, stock=stock).first()

    # EPS: the latest quarterly report (annualized), else the annual EPS on the watchlist
    eps = eps_source = None
    if report and report.eps is not None:
        eps = report.eps * 4 / report.quarter
        if report.quarter == 4:
            eps_source = f"{report.fiscal_year} full-year EPS"
        else:
            eps_source = f"{report.fiscal_year} Q{report.quarter} EPS x 4/{report.quarter}"
    elif item and item.eps is not None:
        eps = item.eps
        eps_source = "annual EPS from your watchlist"
    else:
        notes["eps"] = "Add a quarterly report with EPS."

    bvps = item.book_value_per_share if item and item.book_value_per_share else None
    if bvps is None:
        notes["bvps"] = "Add the book value per share on your watchlist."

    pe = ltp / eps if ltp is not None and eps is not None and eps > 0 else None
    if pe is None and ltp is not None:
        notes["pe"] = (
            "Add a quarterly report with EPS." if eps is None
            else "EPS is not positive, so PE has no meaning."
        )

    pb = ltp / bvps if ltp is not None and bvps and bvps > 0 else None
    if pb is None and ltp is not None:
        notes["pb"] = "Add the book value per share on your watchlist."

    roe = eps / bvps * 100 if eps is not None and bvps and bvps > 0 else None
    if roe is None:
        notes["roe"] = "Needs EPS and the book value per share."

    dividend = stock.dividends.order_by("-fiscal_year").first()
    fv = face_value(stock)
    dps = dividend.cash_percent / 100 * fv if dividend else None
    div_yield = dps / ltp * 100 if dps is not None and ltp else None
    if dividend is None:
        notes["dps"] = "Add a dividend on the fundamentals page."
        notes.setdefault("yield", notes["dps"])

    payout = None
    if dividend and dps is not None:
        year_eps = (
            stock.quarterly_reports.filter(fiscal_year=dividend.fiscal_year, quarter=4)
            .values_list("eps", flat=True)
            .first()
        )
        if year_eps and year_eps > 0:
            payout = dps / year_eps * 100
    if payout is None:
        notes["payout"] = "Needs a dividend and the Q4 (full-year) EPS of the same fiscal year."

    market_cap = ltp * stock.listed_shares if ltp is not None and stock.listed_shares else None
    if market_cap is None and ltp is not None:
        notes["market_cap"] = "Set the listed shares on the stock in the admin."

    return {
        "ltp": ltp,
        "ltp_date": latest.date if latest else None,
        "eps": eps,
        "eps_source": eps_source,
        "bvps": bvps,
        "pe": pe,
        "pb": pb,
        "roe": roe,
        "dividend": dividend,
        "face_value": fv,
        "dps": dps,
        "yield": div_yield,
        "payout": payout,
        "market_cap": market_cap,
        "market_cap_arba": market_cap / ARBA if market_cap is not None else None,
        "notes": notes,
    }