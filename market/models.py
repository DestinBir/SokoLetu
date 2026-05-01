from django.conf import settings
from django.db import models


class Category(models.Model):
    name = models.CharField("nom", max_length=120, unique=True)
    slug = models.SlugField("slug", max_length=140, unique=True)

    class Meta:
        ordering = ["name"]
        verbose_name = "categorie"
        verbose_name_plural = "categories"

    def __str__(self):
        return self.name


class Shop(models.Model):
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="shops",
        verbose_name="proprietaire",
    )
    name = models.CharField("nom de la boutique", max_length=160, unique=True)
    slug = models.SlugField("slug", max_length=180, unique=True)
    description = models.TextField("description", blank=True)
    phone = models.CharField("telephone", max_length=40, blank=True)
    address = models.CharField("adresse", max_length=255, blank=True)
    is_active = models.BooleanField("active", default=True)
    created_at = models.DateTimeField("date de creation", auto_now_add=True)

    class Meta:
        ordering = ["name"]
        verbose_name = "boutique"
        verbose_name_plural = "boutiques"

    def __str__(self):
        return self.name


class Product(models.Model):
    STATUS_PENDING = "pending"
    STATUS_APPROVED = "approved"
    STATUS_REJECTED = "rejected"
    STATUS_CHOICES = [
        (STATUS_PENDING, "En attente"),
        (STATUS_APPROVED, "Valide"),
        (STATUS_REJECTED, "Rejete"),
    ]

    CURRENCY_USD = "USD"
    CURRENCY_FC = "FC"
    CURRENCY_CHOICES = [
        (CURRENCY_USD, "Dollar americain"),
        (CURRENCY_FC, "Franc congolais"),
    ]

    shop = models.ForeignKey(
        Shop,
        on_delete=models.PROTECT,
        related_name="products",
        verbose_name="boutique",
        null=True,
        blank=True,
    )
    category = models.ForeignKey(
        Category,
        on_delete=models.PROTECT,
        related_name="products",
        verbose_name="categorie",
    )
    name = models.CharField("nom", max_length=200)
    model = models.CharField("modele", max_length=120, blank=True)
    description = models.TextField("description")
    price = models.DecimalField("prix", max_digits=12, decimal_places=2)
    currency = models.CharField(
        "devise",
        max_length=3,
        choices=CURRENCY_CHOICES,
        default=CURRENCY_FC,
    )
    stock_quantity = models.PositiveIntegerField("quantite en stock", default=0)
    image = models.ImageField("image", upload_to="products/", blank=True)
    image_2 = models.ImageField("photo 2", upload_to="products/", blank=True)
    image_3 = models.ImageField("photo 3", upload_to="products/", blank=True)
    image_4 = models.ImageField("photo 4", upload_to="products/", blank=True)
    image_5 = models.ImageField("photo 5", upload_to="products/", blank=True)
    image_6 = models.ImageField("photo 6", upload_to="products/", blank=True)
    status = models.CharField(
        "statut",
        max_length=20,
        choices=STATUS_CHOICES,
        default=STATUS_APPROVED,
    )
    submitted_by_name = models.CharField("nom du client", max_length=160, blank=True)
    submitted_phone = models.CharField("telephone du client", max_length=40, blank=True)
    submitted_message = models.TextField("message du client", blank=True)
    submitted_at = models.DateTimeField("date de soumission", auto_now_add=True)
    is_available = models.BooleanField("disponible", default=True)
    created_at = models.DateTimeField("date d'ajout", auto_now_add=True)

    class Meta:
        ordering = ["name"]
        verbose_name = "produit"
        verbose_name_plural = "produits"

    def __str__(self):
        return self.name

    @property
    def is_in_stock(self):
        return self.stock_quantity > 0

    @property
    def gallery_images(self):
        return [
            {"label": "Photo principale", "image": self.image},
            {"label": "Photo 2", "image": self.image_2},
            {"label": "Photo 3", "image": self.image_3},
            {"label": "Photo 4", "image": self.image_4},
            {"label": "Photo 5", "image": self.image_5},
            {"label": "Photo 6", "image": self.image_6},
        ]


class ProductMessage(models.Model):
    SENDER_CLIENT = "client"
    SENDER_SHOP = "shop"
    SENDER_ADMIN = "admin"
    SENDER_CHOICES = [
        (SENDER_CLIENT, "Client"),
        (SENDER_SHOP, "Boutique"),
        (SENDER_ADMIN, "Administration"),
    ]

    product = models.ForeignKey(
        Product,
        on_delete=models.CASCADE,
        related_name="messages",
        verbose_name="produit",
    )
    sender = models.CharField("expediteur", max_length=20, choices=SENDER_CHOICES)
    body = models.TextField("message")
    created_at = models.DateTimeField("date d'envoi", auto_now_add=True)

    class Meta:
        ordering = ["created_at"]
        verbose_name = "message produit"
        verbose_name_plural = "messages produits"

    def __str__(self):
        return f"{self.get_sender_display()} - produit #{self.product_id}"


class Order(models.Model):
    PAYMENT_CASH = "cash"
    PAYMENT_AIRTEL = "airtel_money"
    PAYMENT_CHOICES = [
        (PAYMENT_CASH, "Cash a la livraison"),
        (PAYMENT_AIRTEL, "Airtel Money a la livraison"),
    ]
    STATUS_PENDING = "pending"
    STATUS_DISCUSSION = "discussion"
    STATUS_CONFIRMED = "confirmed"
    STATUS_DELIVERED = "delivered"
    STATUS_CANCELLED = "cancelled"
    STATUS_CHOICES = [
        (STATUS_PENDING, "En attente"),
        (STATUS_DISCUSSION, "En discussion"),
        (STATUS_CONFIRMED, "Confirmee"),
        (STATUS_DELIVERED, "Livree"),
        (STATUS_CANCELLED, "Annulee"),
    ]

    product = models.ForeignKey(
        Product,
        on_delete=models.PROTECT,
        related_name="orders",
        verbose_name="produit",
    )
    full_name = models.CharField("nom complet", max_length=160)
    phone = models.CharField("telephone", max_length=40)
    address = models.CharField("adresse de livraison", max_length=255)
    quantity = models.PositiveIntegerField("quantite", default=1)
    payment_method = models.CharField(
        "mode de paiement",
        max_length=20,
        choices=PAYMENT_CHOICES,
        default=PAYMENT_CASH,
    )
    status = models.CharField(
        "statut",
        max_length=20,
        choices=STATUS_CHOICES,
        default=STATUS_PENDING,
    )
    notes = models.TextField("notes", blank=True)
    created_at = models.DateTimeField("date de commande", auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "commande"
        verbose_name_plural = "commandes"

    def __str__(self):
        return f"{self.full_name} - {self.product.name}"


class OrderMessage(models.Model):
    SENDER_CLIENT = "client"
    SENDER_SHOP = "shop"
    SENDER_CHOICES = [
        (SENDER_CLIENT, "Client"),
        (SENDER_SHOP, "Boutique"),
    ]

    order = models.ForeignKey(
        Order,
        on_delete=models.CASCADE,
        related_name="messages",
        verbose_name="commande",
    )
    sender = models.CharField("expediteur", max_length=20, choices=SENDER_CHOICES)
    body = models.TextField("message")
    created_at = models.DateTimeField("date d'envoi", auto_now_add=True)

    class Meta:
        ordering = ["created_at"]
        verbose_name = "message de commande"
        verbose_name_plural = "messages de commande"

    def __str__(self):
        return f"{self.get_sender_display()} - commande #{self.order_id}"
