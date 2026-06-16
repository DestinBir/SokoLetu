from django.urls import path
from django.contrib.auth import views as auth_views

from . import views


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
        views.logout_view,
        name="logout",
    ),
    path("produits/nouveau/", views.submit_product, name="submit_product"),
    path("produits/<int:pk>/soumis/", views.submission_success, name="submission_success"),
    path("produits/<int:pk>/", views.product_detail, name="product_detail"),
    path("produits/<int:pk>/commander/", views.create_order, name="create_order"),
    path("commande/<int:pk>/succes/", views.order_success, name="order_success"),
    path("commandes/<int:pk>/statut/", views.update_order_status, name="update_order_status"),
    path("commandes/<int:pk>/messages/", views.add_order_message, name="add_order_message"),
    path("livraisons/<int:pk>/", views.update_delivery, name="update_delivery"),
    path("boutiques/nouvelle/", views.shop_create, name="shop_create"),
    path("boutiques/<slug:slug>/", views.shop_detail, name="shop_detail"),
    path("boutiques/<slug:slug>/modifier/", views.shop_edit, name="shop_edit"),
    path("boutiques/<slug:slug>/supprimer/", views.shop_delete, name="shop_delete"),
    path("boutiques/<slug:slug>/administration/", views.shop_dashboard, name="shop_dashboard"),
    path("dashboard/", views.dashboard_home, name="dashboard"),
    path("gestion/", views.central_dashboard, name="central_dashboard"),
    path("administration/", views.central_dashboard, name="central_dashboard_legacy"),
    path("gestion/produits/nouveau/", views.admin_add_product, name="admin_add_product"),
    path("gestion/produits/<int:pk>/moderation/", views.moderate_product, name="moderate_product"),
    path("gestion/produits/", views.dashboard_product_list, name="dashboard_product_list"),
    path("gestion/produits/<int:pk>/modifier/", views.dashboard_product_edit, name="dashboard_product_edit"),
    path("gestion/categories/", views.dashboard_category_list, name="dashboard_category_list"),
    path("gestion/categories/nouveau/", views.category_create, name="category_create"),
    path("gestion/categories/<slug:slug>/modifier/", views.category_edit, name="category_edit"),
    path("gestion/categories/<slug:slug>/supprimer/", views.category_delete, name="category_delete"),
    path("gestion/boutiques/", views.dashboard_shop_list, name="dashboard_shop_list"),
    path("gestion/commandes/", views.dashboard_order_list, name="dashboard_order_list"),
    path("gestion/livraisons/", views.dashboard_delivery_list, name="dashboard_delivery_list"),
    path("gestion/notifications/", views.dashboard_notification_list, name="dashboard_notification_list"),
    path("notifications/<int:pk>/lue/", views.mark_notification_read, name="mark_notification_read"),
    path("notifications/toutes-lues/", views.mark_all_notifications_read, name="mark_all_notifications_read"),
    path("panier/", views.view_cart, name="view_cart"),
    path("panier/ajouter/<int:product_id>/", views.add_to_cart, name="add_to_cart"),
    path("panier/retirer/<int:product_id>/", views.remove_from_cart, name="remove_from_cart"),
    path("panier/mettre-a-jour/<int:product_id>/", views.update_cart_quantity, name="update_cart_quantity"),
]
