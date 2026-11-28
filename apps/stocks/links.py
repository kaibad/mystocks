from urllib.parse import quote

# {symbol} is replaced with the stock's symbol.
# To add another site, add one more line here.
LIVE_DATA_SITES = [
    ("Merolagani", "https://eng.merolagani.com/CompanyDetail.aspx?symbol={symbol}"),
    ("NepseAlpha", "https://nepsealpha.com/search?q={symbol}"),
    ("Analysis Chart", "https://nepsealpha.com/trading/chart?symbol={symbol}"),


]


def live_links(symbol):
    safe = quote(symbol)
    return [{"name": name, "url": url.format(symbol=safe)} for name, url in LIVE_DATA_SITES]