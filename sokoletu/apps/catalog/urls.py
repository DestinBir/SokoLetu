from django.urls import path
from django.contrib.auth import views as auth_views

# Temporarily importing from market.views until refactored
# TODO: Refactor to use views from catalog app
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '../../..'))
from market import views


urlpatterns = [
    path("", views.product_list, name="product_list"),
    path("inscription/", views.register, name="register"),
    path(
        "connexion/",
        auth_views.LoginView.as_view(template_name="registration/login.html"),
        name="login",
    ),
    path(
        "deconnexion/",
        auth_views.LogoutView.as_view(next_page="product_list"),
        name="logout",
    ),
    path("produits/nouveau/", views.submit_product, name="submit_product"),
    path("produits/<int:pk>/soumis/", views.submission_success, name="submission_success"),
    path("produits/<int:pk>/", views.product_detail, name="product_detail"),
    path("produits/<int:pk>/commander/", views.create_order, name="create_order"),
    path("commande/<int:pk>/succes/", views.order_success, name="order_success"),
    path("boutiques/<slug:slug>/administration/", views.shop_dashboard, name="shop_dashboard"),
    path("gestion/", views.central_dashboard, name="central_dashboard"),
    path("administration/", views.central_dashboard, name="central_dashboard_legacy"),
    path("panier/", views.view_cart, name="view_cart"),
    path("panier/ajouter/<int:product_id>/", views.add_to_cart, name="add_to_cart"),
    path("panier/retirer/<int:product_id>/", views.remove_from_cart, name="remove_from_cart"),
    path("panier/mettre-a-jour/<int:product_id>/", views.update_cart_quantity, name="update_cart_quantity"),
]
