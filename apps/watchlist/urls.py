from django.urls import path

from . import views

urlpatterns = [
    path("watchlist/", views.watchlist, name="watchlist"),
    path("watchlist/<uuid:item_id>/edit/", views.watchlist, name="watchlist-edit"),
    path("watchlist/<uuid:item_id>/remove/", views.watchlist_remove, name="watchlist-remove"),
]