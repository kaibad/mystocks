from rest_framework import serializers

from apps.portfolio.models import Broker, Transaction
from apps.portfolio.services import units_held
from apps.stocks.models import DailyPrice, Sector, Stock

CHARGES = ("price", "commission", "sebon_commission", "name_transfer_fee", "dp_charge", "cgt")


class SectorSerializer(serializers.ModelSerializer):
    class Meta:
        model = Sector
        fields = ["id", "name"]


class StockSerializer(serializers.ModelSerializer):
    sector_name = serializers.CharField(source="sector.name", read_only=True)

    class Meta:
        model = Stock
        fields = ["id", "symbol", "name", "sector", "sector_name", "paid_up_capital", "listed_shares"]

    def validate_symbol(self, value):
        value = value.strip().upper()
        clash = Stock.objects.filter(symbol=value)
        if self.instance:
            clash = clash.exclude(pk=self.instance.pk)
        if clash.exists():
            raise serializers.ValidationError("A stock with this symbol already exists.")
        return value


class DailyPriceSerializer(serializers.ModelSerializer):
    stock = serializers.SlugRelatedField(slug_field="symbol", queryset=Stock.objects.all())

    class Meta:
        model = DailyPrice
        fields = ["id", "stock", "date", "open", "high", "low", "close", "ltp", "volume"]

    def validate(self, data):
        def get(name):  # on a partial update, fall back to the saved value
            return data.get(name, getattr(self.instance, name, None))

        o, h, l, c = (get(k) for k in ("open", "high", "low", "close"))
        if None not in (o, h, l, c):
            if h < max(o, l, c):
                raise serializers.ValidationError({"high": "High must be the highest price of the day."})
            if l > min(o, h, c):
                raise serializers.ValidationError({"low": "Low must be the lowest price of the day."})
        return data


class TransactionSerializer(serializers.ModelSerializer):
    stock = serializers.SlugRelatedField(slug_field="symbol", queryset=Stock.objects.all())
    broker = serializers.PrimaryKeyRelatedField(
        queryset=Broker.objects.all(), required=False, allow_null=True
    )
    net_amount = serializers.DecimalField(max_digits=14, decimal_places=2, read_only=True)

    class Meta:
        model = Transaction
        fields = [
            "id", "stock", "type", "quantity", "price", "date", "clearance_date",
            "broker", "bill_number", "transaction_number",
            "commission", "sebon_commission", "name_transfer_fee", "dp_charge",
            "cgt", "base_price", "note", "net_amount",
        ]
        extra_kwargs = {
            "quantity": {"min_value": 1},
            **{name: {"min_value": 0} for name in CHARGES},
        }

    def validate(self, data):
        user = self.context["request"].user

        def get(name):
            return data.get(name, getattr(self.instance, name, None))

        stock, kind, quantity = get("stock"), get("type"), get("quantity")
        if kind == Transaction.Type.SELL and stock and quantity:
            held = units_held(user, stock, self.instance.pk if self.instance else None)
            if quantity > held:
                raise serializers.ValidationError(
                    {"quantity": f"You only hold {held} units of {stock.symbol}."}
                )

        number = get("transaction_number")
        if number:
            clash = Transaction.objects.filter(user=user, transaction_number=number)
            if self.instance:
                clash = clash.exclude(pk=self.instance.pk)
            if clash.exists():
                raise serializers.ValidationError(
                    {"transaction_number": "This transaction number is already entered."}
                )
        return data