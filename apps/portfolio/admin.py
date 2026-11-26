from django.contrib import admin

from .models import Broker, Transaction


@admin.register(Broker)
class BrokerAdmin(admin.ModelAdmin):
    list_display = ["broker_number", "name"]


@admin.register(Transaction)
class TransactionAdmin(admin.ModelAdmin):
    list_display = ["date", "stock", "type", "quantity", "price", "net_amount", "bill_number"]
    list_filter = ["type", "stock", "broker"]
    search_fields = ["bill_number", "transaction_number"]
    date_hierarchy = "date"