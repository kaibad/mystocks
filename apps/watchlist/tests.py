from datetime import date
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.test import TestCase

from apps.stocks.models import DailyPrice, Sector, Stock

from .metrics import calculate_metrics
from .models import Dividend, QuarterlyReport, WatchlistItem


class MetricsTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user("tester", password="pw")
        sector = Sector.objects.create(name="Others")
        self.stock = Stock.objects.create(
            symbol="NTC", name="Nepal Telecom", sector=sector,
            listed_shares=10_000_000, paid_up_capital=Decimal("1000000000"),
        )

    def add_prices_and_reports(self):
        DailyPrice.objects.create(stock=self.stock, date=date(2026, 11, 26), open=598, high=605,
                                  low=595, close=600, ltp=600)
        QuarterlyReport.objects.create(stock=self.stock, fiscal_year="2082/83", quarter=2,
                                       net_profit=1, eps=Decimal("18"))
        QuarterlyReport.objects.create(stock=self.stock, fiscal_year="2081/82", quarter=4,
                                       net_profit=1, eps=Decimal("40"))
        WatchlistItem.objects.create(user=self.user, stock=self.stock,
                                     book_value_per_share=Decimal("200"))
        Dividend.objects.create(stock=self.stock, fiscal_year="2081/82",
                                cash_percent=Decimal("20"), bonus_percent=Decimal("10"))

    def test_worked_example(self):
        self.add_prices_and_reports()
        m = calculate_metrics(self.stock, self.user)
        self.assertEqual(m["eps"], Decimal("36"))                 # 18 x 4 / 2
        self.assertEqual(round(m["pe"], 2), Decimal("16.67"))     # 600 / 36
        self.assertEqual(m["pb"], Decimal("3"))                   # 600 / 200
        self.assertEqual(m["dps"], Decimal("20"))                 # 20% of Rs 100
        self.assertEqual(round(m["yield"], 2), Decimal("3.33"))   # 20 / 600
        self.assertEqual(m["payout"], Decimal("50"))              # 20 / 40
        self.assertEqual(m["roe"], Decimal("18"))                 # 36 / 200
        self.assertEqual(m["market_cap_arba"], Decimal("6"))      # 600 x 10,000,000

    def test_negative_eps_gives_no_pe(self):
        DailyPrice.objects.create(stock=self.stock, date=date(2026, 11, 26), open=598, high=605,
                                  low=595, close=600, ltp=600)
        QuarterlyReport.objects.create(stock=self.stock, fiscal_year="2082/83", quarter=1,
                                       net_profit=-5, eps=Decimal("-2"))
        m = calculate_metrics(self.stock, self.user)
        self.assertIsNone(m["pe"])

    def test_empty_stock_does_not_crash(self):
        m = calculate_metrics(self.stock, self.user)
        self.assertIsNone(m["pe"])
        self.assertIsNone(m["market_cap"])