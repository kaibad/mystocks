from django.urls import path

from . import views

urlpatterns = [
    path("transactions/", views.transactions, name="transactions"),
    path("transactions/<uuid:transaction_id>/edit/", views.transactions, name="transaction-edit"),
]