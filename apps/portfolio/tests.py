from datetime import date
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from apps.stocks.models import DailyPrice, Sector, Stock

from .models import Transaction
from .services import calculate_holdings, units_held

User = get_user_model()


class BaseCase(TestCase):
    def setUp(self):
        self.user = User.objects.create_user("tester", password="pw")
        sector = Sector.objects.create(name="Commercial Banks")
        self.stock = Stock.objects.create(symbol="NABIL", name="Nabil Bank Limited", sector=sector)

    def tx(self, type, qty, price, day, **extra):
        extra = {name: Decimal(value) for name, value in extra.items()}
        return Transaction.objects.create(
            user=self.user, stock=self.stock, type=type, quantity=qty,
            price=Decimal(price), date=day, **extra,
        )

    def holding(self):
        holdings, totals = calculate_holdings(self.user)
        return (holdings[0] if holdings else None), totals


class HoldingsTests(BaseCase):
    def test_weighted_average_of_two_buys(self):
        self.tx("BUY", 1, "500", date(2026, 1, 1))
        self.tx("BUY", 100, "450", date(2026, 1, 2))
        h, _ = self.holding()
        self.assertEqual(h["units"], 101)
        self.assertEqual(h["investment"], Decimal("45500"))
        self.assertEqual(round(h["avg_cost"], 2), Decimal("450.50"))

    def test_bill_charges_are_part_of_the_cost(self):
        # The real Nabil buy bill: 10 @ 543.70, you paid 5,482.39 in total
        t = self.tx("BUY", 10, "543.70", date(2026, 10, 28),
                    commission="19.57", sebon_commission="0.82", dp_charge="25.00")
        self.assertEqual(t.net_amount, Decimal("5482.39"))
        h, _ = self.holding()
        self.assertEqual(h["investment"], Decimal("5482.39"))

    def test_sell_realized_profit_after_charges_and_cgt(self):
        # The real HBL sell bill: you received 1,916.22
        self.tx("IPO", 10, "100", date(2026, 2, 10))
        s = self.tx("SELL", 10, "196.50", date(2026, 11, 18),
                    commission="10.00", sebon_commission="0.29", dp_charge="25.00", cgt="13.49")
        self.assertEqual(s.net_amount, Decimal("1916.22"))
        h, totals = self.holding()
        self.assertIsNone(h)  # nothing left to hold
        self.assertEqual(totals["realized"], Decimal("916.22"))

    def test_selling_keeps_the_average_cost_of_the_rest(self):
        self.tx("BUY", 10, "100", date(2026, 1, 1))
        self.tx("BUY", 10, "200", date(2026, 1, 2))   # average cost 150
        self.tx("SELL", 5, "300", date(2026, 1, 3))
        h, totals = self.holding()
        self.assertEqual(h["units"], 15)
        self.assertEqual(h["investment"], Decimal("2250"))
        self.assertEqual(h["avg_cost"], Decimal("150"))
        self.assertEqual(totals["realized"], Decimal("750"))  # 1500 received - 750 cost

    def test_bonus_shares_lower_the_average_cost(self):
        self.tx("BUY", 100, "500", date(2026, 1, 1))
        self.tx("BONUS", 10, "0", date(2026, 2, 1))
        h, _ = self.holding()
        self.assertEqual(h["units"], 110)
        self.assertEqual(h["investment"], Decimal("50000"))
        self.assertEqual(round(h["avg_cost"], 2), Decimal("454.55"))

    def test_unrealized_profit_uses_the_newest_price(self):
        self.tx("BUY", 10, "100", date(2026, 1, 1))
        DailyPrice.objects.create(stock=self.stock, date=date(2026, 3, 1), open=90, high=95,
                                  low=88, close=90, ltp=90)
        DailyPrice.objects.create(stock=self.stock, date=date(2026, 3, 2), open=118, high=125,
                                  low=117, close=120, ltp=120)
        h, totals = self.holding()
        self.assertEqual(h["value"], Decimal("1200"))
        self.assertEqual(h["profit"], Decimal("200"))
        self.assertEqual(totals["profit"], Decimal("200"))

    def test_units_held_can_ignore_the_transaction_being_edited(self):
        self.tx("BUY", 10, "100", date(2026, 1, 1))
        sell = self.tx("SELL", 4, "120", date(2026, 1, 2))
        self.assertEqual(units_held(self.user, self.stock), 6)
        self.assertEqual(units_held(self.user, self.stock, exclude_pk=sell.pk), 10)


class PageAccessTests(BaseCase):
    def test_anonymous_visitor_is_sent_to_login(self):
        response = self.client.get(reverse("home"))
        self.assertRedirects(response, "/accounts/login/?next=/")

    def test_dashboard_loads_for_logged_in_user(self):
        self.tx("BUY", 10, "100", date(2026, 1, 1))
        self.client.login(username="tester", password="pw")
        response = self.client.get(reverse("home"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "NABIL")

    def test_cannot_open_another_users_transaction(self):
        other = User.objects.create_user("other", password="pw")
        theirs = Transaction.objects.create(
            user=other, stock=self.stock, type="BUY", quantity=5,
            price=Decimal("100"), date=date(2026, 1, 1),
        )
        self.client.login(username="tester", password="pw")
        response = self.client.get(reverse("transaction-edit", args=[theirs.pk]))
        self.assertEqual(response.status_code, 404)