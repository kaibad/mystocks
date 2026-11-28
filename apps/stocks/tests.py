from datetime import date
from decimal import Decimal

from django.db import IntegrityError, transaction
from django.test import TestCase

from .forms import DailyPriceForm
from .models import DailyPrice, Sector, Stock


class DailyPriceTests(TestCase):
    def setUp(self):
        sector = Sector.objects.create(name="Commercial Banks")
        self.stock = Stock.objects.create(symbol="NABIL", name="Nabil Bank Limited", sector=sector)

    def make(self, **overrides):
        values = dict(stock=self.stock, date=date(2026, 11, 26), open=560, high=565,
                      low=555, close=556, ltp=559)
        values.update(overrides)
        return DailyPrice.objects.create(**values)

    def test_high_below_low_is_rejected_by_the_database(self):
        with self.assertRaises(IntegrityError), transaction.atomic():
            self.make(high=550)

    def test_same_stock_and_date_twice_is_rejected(self):
        self.make()
        with self.assertRaises(IntegrityError), transaction.atomic():
            self.make()

    def test_form_gives_a_clear_message_for_a_bad_high(self):
        form = DailyPriceForm(data={
            "date": "2026-11-26", "open": "560", "high": "550",
            "low": "540", "close": "556", "ltp": "559",
        })
        self.assertFalse(form.is_valid())
        self.assertIn("High must be the highest price", str(form.errors))

    def test_live_links_use_the_symbol(self):
        urls = [link["url"] for link in self.stock.live_links]
        self.assertIn("https://eng.merolagani.com/CompanyDetail.aspx?symbol=NABIL", urls)