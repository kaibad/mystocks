from django.utils.dateparse import parse_date
from rest_framework import mixins, serializers, viewsets
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.portfolio.models import Transaction
from apps.portfolio.services import calculate_holdings
from apps.stocks.models import DailyPrice, Sector, Stock

from .serializers import (
    DailyPriceSerializer,
    SectorSerializer,
    StockSerializer,
    TransactionSerializer,
)


def date_param(request, name):
    raw = request.query_params.get(name)
    if not raw:
        return None
    value = parse_date(raw)
    if value is None:
        raise serializers.ValidationError({name: "Use the format YYYY-MM-DD."})
    return value


class SectorViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Sector.objects.all()
    serializer_class = SectorSerializer


class StockViewSet(viewsets.ModelViewSet):
    queryset = Stock.objects.select_related("sector")
    serializer_class = StockSerializer
    lookup_field = "symbol"
    # No DELETE: a stock with transactions cannot be removed. Use the admin for that.
    http_method_names = ["get", "post", "put", "patch", "head", "options"]


class DailyPriceViewSet(viewsets.ModelViewSet):
    serializer_class = DailyPriceSerializer

    def get_queryset(self):
        qs = DailyPrice.objects.select_related("stock")
        symbol = self.request.query_params.get("stock")
        if symbol:
            qs = qs.filter(stock__symbol=symbol.upper())
        start, end = date_param(self.request, "from"), date_param(self.request, "to")
        if start:
            qs = qs.filter(date__gte=start)
        if end:
            qs = qs.filter(date__lte=end)
        return qs


class TransactionViewSet(viewsets.ModelViewSet):
    serializer_class = TransactionSerializer

    def get_queryset(self):
        qs = Transaction.objects.filter(user=self.request.user).select_related("stock", "broker")
        symbol = self.request.query_params.get("stock")
        kind = self.request.query_params.get("type")
        if symbol:
            qs = qs.filter(stock__symbol=symbol.upper())
        if kind:
            qs = qs.filter(type=kind.upper())
        return qs

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)


def money(value):
    return None if value is None else round(value, 2)


class HoldingsView(APIView):
    def get(self, request):
        holdings, totals = calculate_holdings(request.user)
        return Response(
            {
                "holdings": [
                    {
                        "symbol": h["stock"].symbol,
                        "name": h["stock"].name,
                        "sector": h["stock"].sector.name,
                        "units": h["units"],
                        "avg_cost": money(h["avg_cost"]),
                        "investment": money(h["investment"]),
                        "ltp": h["ltp"],
                        "price_date": h["price_date"],
                        "value": money(h["value"]),
                        "profit": money(h["profit"]),
                        "profit_pct": money(h["profit_pct"]),
                    }
                    for h in holdings
                ],
                "totals": {name: money(value) for name, value in totals.items()},
            }
        )