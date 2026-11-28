from datetime import date
from decimal import Decimal

from django.contrib.auth import get_user_model
from rest_framework.test import APITestCase

from apps.portfolio.models import Transaction
from apps.stocks.models import DailyPrice, Sector, Stock

User = get_user_model()

PRICE = {
    "stock": "NABIL", "date": "2026-11-26", "open": "560", "high": "565",
    "low": "555", "close": "556.29", "ltp": "559", "volume": 72690,
}
BUY = {
    "stock": "NABIL", "type": "BUY", "quantity": 10, "price": "543.70", "date": "2026-10-28",
    "commission": "19.57", "sebon_commission": "0.82", "dp_charge": "25.00",
    "transaction_number": "2026102801004574",
}


class ApiTests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user("tester", password="pw")
        sector = Sector.objects.create(name="Commercial Banks")
        self.stock = Stock.objects.create(symbol="NABIL", name="Nabil Bank Limited", sector=sector)

    def login(self):
        self.client.force_authenticate(self.user)

    def test_login_is_required(self):
        self.assertIn(self.client.get("/api/holdings/").status_code, (401, 403))

    def test_add_a_daily_price(self):
        self.login()
        response = self.client.post("/api/prices/", PRICE, format="json")
        self.assertEqual(response.status_code, 201)
        self.assertEqual(DailyPrice.objects.count(), 1)

    def test_bad_high_is_rejected(self):
        self.login()
        response = self.client.post("/api/prices/", {**PRICE, "high": "550"}, format="json")
        self.assertEqual(response.status_code, 400)
        self.assertIn("high", response.json())

    def test_same_stock_and_date_twice_is_rejected(self):
        self.login()
        self.client.post("/api/prices/", PRICE, format="json")
        response = self.client.post("/api/prices/", PRICE, format="json")
        self.assertEqual(response.status_code, 400)

    def test_bad_date_filter_is_a_400(self):
        self.login()
        self.assertEqual(self.client.get("/api/prices/?from=banana").status_code, 400)

    def test_transaction_is_saved_for_the_logged_in_user(self):
        self.login()
        response = self.client.post("/api/transactions/", BUY, format="json")
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.json()["net_amount"], "5482.39")
        self.assertEqual(Transaction.objects.get().user, self.user)

    def test_cannot_sell_more_than_held(self):
        self.login()
        self.client.post("/api/transactions/", BUY, format="json")
        sell = {"stock": "NABIL", "type": "SELL", "quantity": 11, "price": "600", "date": "2026-11-01"}
        response = self.client.post("/api/transactions/", sell, format="json")
        self.assertEqual(response.status_code, 400)
        self.assertIn("quantity", response.json())

    def test_quantity_zero_is_rejected(self):
        self.login()
        response = self.client.post("/api/transactions/", {**BUY, "quantity": 0}, format="json")
        self.assertEqual(response.status_code, 400)

    def test_other_users_transactions_are_hidden(self):
        other = User.objects.create_user("other", password="pw")
        theirs = Transaction.objects.create(
            user=other, stock=self.stock, type="BUY", quantity=5,
            price=Decimal("100"), date=date(2026, 1, 1),
        )
        self.login()
        self.assertEqual(self.client.get("/api/transactions/").json()["count"], 0)
        self.assertEqual(self.client.get(f"/api/transactions/{theirs.pk}/").status_code, 404)

    def test_holdings_endpoint(self):
        Transaction.objects.create(
            user=self.user, stock=self.stock, type="BUY", quantity=10, price=Decimal("543.70"),
            date=date(2026, 10, 28), commission=Decimal("19.57"),
            sebon_commission=Decimal("0.82"), dp_charge=Decimal("25.00"),
        )
        DailyPrice.objects.create(stock=self.stock, date=date(2026, 11, 26), open=560, high=565,
                                  low=555, close=556, ltp=559)
        self.login()
        data = self.client.get("/api/holdings/").json()
        holding = data["holdings"][0]
        self.assertEqual(holding["symbol"], "NABIL")
        self.assertEqual(holding["units"], 10)
        self.assertEqual(holding["avg_cost"], "548.24")
        self.assertEqual(data["totals"]["investment"], "5482.39")
        self.assertEqual(data["totals"]["profit"], "107.61")