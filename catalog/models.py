from django.conf import settings
from django.db import models


class Category(models.Model):
    """Product category for organizing catalog."""
    name = models.CharField("nom", max_length=120, unique=True)
    slug = models.SlugField("slug", max_length=140, unique=True)

    class Meta:
        ordering = ["name"]
        verbose_name = "categorie"
        verbose_name_plural = "categories"

    def __str__(self):
        return self.name


class Shop(models.Model):
    """Vendor shop on the platform."""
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
    """Product in the catalog."""
    STATUS_PENDING = "pending"
    STATUS_APPROVED = "approved"
    STATUS_REJECTED = "rejected"
    STATUS_CHOICES = [
        (STATUS_PENDING, "En attente"),
        (STATUS_APPROVED, "Valide"),
        (STATUS_REJECTED, "Rejete"),
    ]

    CURRENCY_USD = "USD"
    CURRENCY_CHOICES = [
        (CURRENCY_USD, "Dollar americain"),
    ]

    shop = models.ForeignKey(
        Shop,
        on_delete=models.P                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                             ROTECT,
        related_name="products",
        verbose_name="boutique",
        null=True,
        blank=True,
    )
    category = models.ForeignKey(
        Category,
        on_delete=models.SET_NULL,
        related_name="products",
        verbose_name="categorie",
        null=True,
        blank=True,
    )
    name = models.CharField("nom", max_length=200)
    model = models.CharField("modele", max_length=120, blank=True)
    description = models.TextField("description")
    price = models.DecimalField("prix", max_digits=12, decimal_places=2)
    currency = models.CharField(
        "devise",
        max_length=3,
        choices=CURRENCY_CHOICES,
        default=CURRENCY_USD,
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
        default=STATUS_PENDING,  # ✅ FIXED: Products must be approved before publication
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
    def image_url(self):
        return self._safe_url(self.image)

    def _safe_url(self, field):
        try:
            return field.url
        except (ValueError, FileNotFoundError):
            return None

    @property
    def gallery_images(self):
        return [
            {"label": "Photo principale", "url": self._safe_url(self.image)},
            {"label": "Photo 2", "url": self._safe_url(self.image_2)},
            {"label": "Photo 3", "url": self._safe_url(self.image_3)},
            {"label": "Photo 4", "url": self._safe_url(self.image_4)},
            {"label": "Photo 5", "url": self._safe_url(self.image_5)},
            {"label": "Photo 6", "url": self._safe_url(self.image_6)},
        ]

    @property
    def average_rating(self):
        ratings = self.reviews.values_list("rating", flat=True)
        if ratings:
            return round(sum(ratings) / len(ratings), 1)
        return None

    @property
    def rating_count(self):
        return self.reviews.count()


class ProductImage(models.Model):
    """
    Product image gallery model.
    
    Replaces the 6 hardcoded image fields in Product with a flexible gallery system.
    
    ✅ IMPROVEMENTS:
    - No hard limit on number of images
    - Proper ordering with display_order
    - Can mark primary image for display
    - Each image is a separate database record
    - More maintainable and scalable
    """
    
    product = models.ForeignKey(
        Product,
        on_delete=models.CASCADE,
        related_name="gallery",
        verbose_name="produit",
    )
    image = models.ImageField(
        "image",
        upload_to="products/gallery/",
    )
    display_order = models.PositiveIntegerField(
        "ordre d'affichage",
        default=0,
        help_text="0 = première image (vue principale)"
    )
    is_primary = models.BooleanField(
        "image principale",
        default=False,
        help_text="Cochée pour utiliser comme miniature du produit"
    )
    uploaded_at = models.DateTimeField(
        "date d'upload",
        auto_now_add=True,
    )

    class Meta:
        ordering = ["display_order", "uploaded_at"]
        verbose_name = "image de produit"
        verbose_name_plural = "images de produit"
        indexes = [
            models.Index(fields=["product", "display_order"]),
        ]

    def __str__(self):
        return f"Image {self.display_order} - {self.product.name}"

    def save(self, *args, **kwargs):
        """Ensure only one primary image per product"""
        if self.is_primary:
            # Unset primary flag on other images
            ProductImage.objects.filter(
                product=self.product,
                is_primary=True
            ).exclude(pk=self.pk).update(is_primary=False)
        super().save(*args, **kwargs)


class Review(models.Model):
    """Product review with star rating."""
    product = models.ForeignKey(
        Product,
        on_delete=models.CASCADE,
        related_name="reviews",
        verbose_name="produit",
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="reviews",
        verbose_name="utilisateur",
    )
    rating = models.PositiveSmallIntegerField("note", choices=[(i, i) for i in range(1, 6)])
    comment = models.TextField("commentaire", blank=True)
    created_at = models.DateTimeField("date", auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "avis"
        verbose_name_plural = "avis"
        unique_together = ["product", "user"]
        indexes = [
            models.Index(fields=["product", "-created_at"]),
        ]

    def __str__(self):
        return f"{'★' * self.rating}{'☆' * (5 - self.rating)} - {self.user.username}"
