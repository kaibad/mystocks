from django.urls import path

from . import views

urlpatterns = [
    path("stocks/<str:symbol>/", views.stock_detail, name="stock-detail"),
    path("stocks/<str:symbol>/prices/<uuid:price_id>/edit/", views.stock_detail, name="price-edit"),
]