from django.urls import path

from . import views

urlpatterns = [
    path("watchlist/", views.watchlist, name="watchlist"),
    path("watchlist/<uuid:item_id>/edit/", views.watchlist, name="watchlist-edit"),
    path("watchlist/<uuid:item_id>/remove/", views.watchlist_remove, name="watchlist-remove"),
    path("stocks/<str:symbol>/fundamentals/", views.fundamentals, name="fundamentals"),
    path("stocks/<str:symbol>/fundamentals/<str:kind>/<uuid:obj_id>/edit/", views.fundamentals, name="fundamentals-edit"),
    path("stocks/<str:symbol>/fundamentals/<str:kind>/<uuid:obj_id>/delete/", views.fundamentals_delete, name="fundamentals-delete"),
]