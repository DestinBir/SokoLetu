from django import forms
from pricing.models import PlatformSettings
from django.core.exceptions import ValidationError
from django.contrib.auth.models import User
import re

from .models import Category, Order, Product, ProductMessage, Shop
from catalog.models import Review


def validate_phone_number(value):
    """Validate phone number format"""
    if not value:
        raise ValidationError("Phone number is required")
    
    # Remove spaces, dashes, plus sign for validation
    cleaned = re.sub(r'[\s\-+]', '', value)
    
    # Check if it's digits only and between 7-15 digits
    if not re.match(r'^\d{7,15}$', cleaned):
        raise ValidationError(
            "Invalid phone number. Please enter a valid format (7-15 digits)."
        )
    return value


def validate_address(value):
    """Validate address field"""
    if not value or not value.strip():
        raise ValidationError("Address is required")
    
    if len(value.strip()) < 5:
        raise ValidationError("Address must be at least 5 characters long")
    
    if len(value.strip()) > 255:
        raise ValidationError("Address must not exceed 255 characters")
    
    return value


def validate_full_name(value):
    """Validate full name field"""
    if not value or not value.strip():
        raise ValidationError("Full name is required")
    
    if len(value.strip()) < 2:
        raise ValidationError("Name must be at least 2 characters long")
    
    if len(value.strip()) > 160:
        raise ValidationError("Name must not exceed 160 characters")
    
    # Allow letters, spaces, hyphens, apostrophes
    if not re.match(r"^[a-zA-Z\s\-']+$", value.strip()):
        raise ValidationError("Name can only contain letters, spaces, hyphens, and apostrophes")
    
    return value


class OrderForm(forms.ModelForm):
    """
    Form for creating a new order.
    
    ✅ FIXED:
    - Added validation for phone number format
    - Added validation for address length and content
    - Added validation for full name
    - Better error messages
    """
    
    class Meta:
        model = Order
        fields = ["full_name", "phone", "address", "quantity", "payment_method", "notes"]
        widgets = {
            "full_name": forms.TextInput(attrs={
                "placeholder": "Votre nom complet",
                "class": "form-control"
            }),
            "phone": forms.TextInput(attrs={
                "placeholder": "+260 ... ou 0123456789",
                "class": "form-control"
            }),
            "address": forms.TextInput(attrs={
                "placeholder": "Quartier, rue, repère",
                "class": "form-control"
            }),
            "quantity": forms.NumberInput(attrs={
                "min": 1,
                "class": "form-control"
            }),
            "payment_method": forms.RadioSelect,
            "notes": forms.Textarea(
                attrs={
                    "rows": 3,
                    "placeholder": "Message pour la boutique: couleur, taille, livraison...",
                    "class": "form-control"
                }
            ),
        }

    def clean_quantity(self):
        """Validate quantity is positive integer"""
        quantity = self.cleaned_data.get("quantity")
        if quantity is None:
            raise ValidationError("Quantity is required")
        if not isinstance(quantity, int):
            raise ValidationError("Quantity must be a whole number")
        if quantity < 1:
            raise ValidationError("Quantity must be at least 1")
        if quantity > 1000:  # Reasonable upper limit
            raise ValidationError("Quantity cannot exceed 1000")
        return quantity

    def clean_full_name(self):
        """Validate full name"""
        full_name = self.cleaned_data.get("full_name", "").strip()
        return validate_full_name(full_name)

    def clean_phone(self):
        """Validate phone number"""
        phone = self.cleaned_data.get("phone", "").strip()
        return validate_phone_number(phone)

    def clean_address(self):
        """Validate delivery address"""
        address = self.cleaned_data.get("address", "").strip()
        return validate_address(address)

    def clean_payment_method(self):
        """Validate payment method is selected"""
        payment_method = self.cleaned_data.get("payment_method")
        if not payment_method:
            raise ValidationError("Payment method is required")
        return payment_method

    def clean_notes(self):
        """Validate notes (if provided)"""
        notes = self.cleaned_data.get("notes", "").strip()
        if notes and len(notes) > 1000:
            raise ValidationError("Notes must not exceed 1000 characters")
        return notes


class ProductSubmissionForm(forms.ModelForm):
    """
    Form for submitting a new product.
    """
    
    class Meta:
        model = Product
        fields = [
            "name",
            "model",
            "description",
            "price",
            "stock_quantity",
            "category",
            "shop",
            "image",
            "image_2",
            "image_3",
            "image_4",
            "image_5",
            "image_6",
        ]
        widgets = {
            "name": forms.TextInput(attrs={"placeholder": "Nom du produit"}),
            "model": forms.TextInput(attrs={"placeholder": "Modèle ou référence"}),
            "description": forms.Textarea(attrs={
                "rows": 5,
                "placeholder": "Description détaillée du produit..."
            }),
            "price": forms.NumberInput(attrs={"min": 0, "step": "0.01"}),
            "stock_quantity": forms.NumberInput(attrs={"min": 0}),
            "shop": forms.Select(),
        }

    def __init__(self, *args, **kwargs):
        user = kwargs.pop("user", None)
        super().__init__(*args, **kwargs)
        if user is not None and not user.is_staff:
            self.fields["shop"].queryset = Shop.objects.filter(
                is_active=True, owner=user
            )
        else:
            self.fields["shop"].queryset = Shop.objects.filter(is_active=True)
        self.fields["shop"].required = True

    def clean_price(self):
        """Validate price is positive"""
        price = self.cleaned_data.get("price")
        if price is not None and price < 0:
            raise ValidationError("Price cannot be negative")
        return price

    def clean_stock_quantity(self):
        """Validate stock quantity is non-negative"""
        quantity = self.cleaned_data.get("stock_quantity")
        if quantity is not None and quantity < 0:
            raise ValidationError("Stock quantity cannot be negative")
        return quantity

    def clean_description(self):
        """Validate description"""
        description = self.cleaned_data.get("description", "").strip()
        if not description:
            raise ValidationError("Product description is required")
        if len(description) < 10:
            raise ValidationError("Description must be at least 10 characters long")
        if len(description) > 2000:
            raise ValidationError("Description must not exceed 2000 characters")
        return description

    def clean(self):
        """
        Validate that at least one image is uploaded.
        
        ✅ FIXED: Properly check if InMemoryUploadedFile exists in FILES
        instead of checking cleaned_data (which returns None for missing files)
        """
        cleaned_data = super().clean()
        
        # Check request.FILES for uploaded images
        # Using cleaned_data doesn't work for missing file fields
        image_fields = ["image", "image_2", "image_3", "image_4", "image_5", "image_6"]
        has_image = False
        
        # Check both cleaned_data and FILES for any uploaded image
        for field_name in image_fields:
            if field_name in self.files and self.files[field_name]:
                has_image = True
                break
        
        # Also check if editing existing product (might have images already)
        if self.instance and self.instance.pk:
            if any(getattr(self.instance, field, None) for field in image_fields):
                has_image = True
        
        if not has_image:
            raise ValidationError(
                "At least one product photo is required. "
                "Please upload at least one image."
            )
        
        return cleaned_data

    def clean_image(self):
        """Validate image file if provided"""
        image = self.cleaned_data.get("image")
        if image:
            return self._validate_image_file(image)
        return image

    def clean_image_2(self):
        """Validate image_2 file if provided"""
        image = self.cleaned_data.get("image_2")
        if image:
            return self._validate_image_file(image)
        return image

    def clean_image_3(self):
        """Validate image_3 file if provided"""
        image = self.cleaned_data.get("image_3")
        if image:
            return self._validate_image_file(image)
        return image

    def clean_image_4(self):
        """Validate image_4 file if provided"""
        image = self.cleaned_data.get("image_4")
        if image:
            return self._validate_image_file(image)
        return image

    def clean_image_5(self):
        """Validate image_5 file if provided"""
        image = self.cleaned_data.get("image_5")
        if image:
            return self._validate_image_file(image)
        return image

    def clean_image_6(self):
        """Validate image_6 file if provided"""
        image = self.cleaned_data.get("image_6")
        if image:
            return self._validate_image_file(image)
        return image

    @staticmethod
    def _validate_image_file(image_file):
        """
        Validate image file format and size.
        
        Checks:
        - File size < 5MB
        - File type is image (jpg, png, gif, webp)
        """
        if not image_file:
            return image_file
        
        # Check file size (5MB limit)
        max_size = 5 * 1024 * 1024  # 5MB
        if image_file.size > max_size:
            raise ValidationError(
                f"Image file is too large. Maximum size is 5MB, "
                f"but you uploaded {image_file.size / (1024*1024):.1f}MB"
            )
        
        # Check file type
        allowed_types = ['image/jpeg', 'image/png', 'image/gif', 'image/webp']
        if image_file.content_type not in allowed_types:
            raise ValidationError(
                f"Invalid image format: {image_file.content_type}. "
                f"Allowed formats: JPEG, PNG, GIF, WebP"
            )
        
        return image_file


class ProductMessageForm(forms.ModelForm):
    """Form for asking questions about a product"""
    
    class Meta:
        model = ProductMessage
        fields = ["body"]
        widgets = {
            "body": forms.Textarea(
                attrs={
                    "rows": 3,
                    "placeholder": "Posez une question ou donnez une précision sur le produit...",
                }
            )
        }

    def clean_body(self):
        """Validate message body"""
        body = self.cleaned_data.get("body", "").strip()
        if not body:
            raise ValidationError("Message cannot be empty")
        if len(body) < 2:
            raise ValidationError("Message must be at least 2 characters long")
        if len(body) > 2000:
            raise ValidationError("Message must not exceed 2000 characters")
        return body


class ReviewForm(forms.ModelForm):
    """Form for submitting a product review with star rating."""

    class Meta:
        model = Review
        fields = ["rating", "comment"]
        widgets = {
            "rating": forms.HiddenInput(),
            "comment": forms.Textarea(
                attrs={
                    "rows": 3,
                    "placeholder": "Partagez votre experience avec ce produit...",
                    "class": "w-full rounded-lg border border-slate-700 bg-slate-900 px-3 py-2 text-sm text-white placeholder-slate-500 focus:border-orange-500 focus:ring-2 focus:ring-orange-500/20",
                }
            ),
        }

    def clean_rating(self):
        rating = self.cleaned_data.get("rating")
        if rating is None or rating < 1 or rating > 5:
            raise ValidationError("La note doit etre comprise entre 1 et 5.")
        return rating


class AdminProductForm(forms.ModelForm):
    """
    Simplified product form for admins.
    - No submitter info required
    - Product is auto-approved
    - Shop is optional
    """

    class Meta:
        model = Product
        fields = [
            "name",
            "model",
            "description",
            "price",
            "stock_quantity",
            "category",
            "shop",
            "image",
            "image_2",
            "image_3",
            "image_4",
            "image_5",
            "image_6",
        ]
        widgets = {
            "name": forms.TextInput(attrs={"placeholder": "Nom du produit"}),
            "model": forms.TextInput(attrs={"placeholder": "Modèle ou référence"}),
            "description": forms.Textarea(attrs={
                "rows": 4,
                "placeholder": "Description détaillée du produit..."
            }),
            "price": forms.NumberInput(attrs={"min": 0, "step": "0.01"}),
            "stock_quantity": forms.NumberInput(attrs={"min": 0}),
            "shop": forms.Select(),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["shop"].queryset = Shop.objects.filter(is_active=True)
        self.fields["shop"].required = False
        self.fields["shop"].empty_label = "Aucune boutique (produit SokoLetu)"
        self.fields["category"].widget.attrs["class"] = "w-full rounded-lg bg-slate-800 border-white/50 text-slate-200 px-4 py-2.5 text-sm focus:border-white focus:ring-2 focus:ring-orange-500/20"
        self.fields["shop"].widget.attrs["class"] = "w-full rounded-lg bg-slate-800 border-white/50 text-slate-200 px-4 py-2.5 text-sm focus:border-white focus:ring-2 focus:ring-orange-500/20"
        self.fields["description"].required = False

    @property
    def image_fields(self):
        labels = {
            "image": "Image principale",
            "image_2": "Image 2",
            "image_3": "Image 3",
            "image_4": "Image 4",
            "image_5": "Image 5",
            "image_6": "Image 6",
        }
        result = []
        for name in labels:
            img = getattr(self.instance, name, None)
            result.append((name, labels[name], img.url if img else None))
        return result

    def clean_price(self):
        price = self.cleaned_data.get("price")
        if price is not None and price < 0:
            raise ValidationError("Price cannot be negative")
        return price

    def clean_stock_quantity(self):
        quantity = self.cleaned_data.get("stock_quantity")
        if quantity is not None and quantity < 0:
            raise ValidationError("Stock quantity cannot be negative")
        return quantity

    def clean_description(self):
        description = self.cleaned_data.get("description", "").strip()
        if not description:
            raise ValidationError("Product description is required")
        if len(description) < 10:
            raise ValidationError("Description must be at least 10 characters long")
        if len(description) > 2000:
            raise ValidationError("Description must not exceed 2000 characters")
        return description


class ShopProductForm(forms.ModelForm):
    """
    Product form for shop owners.
    - Shop is auto-set to the owner's shop
    - Product is auto-approved
    """

    class Meta:
        model = Product
        fields = [
            "name",
            "model",
            "description",
            "price",
            "stock_quantity",
            "category",
            "image",
            "image_2",
            "image_3",
            "image_4",
            "image_5",
            "image_6",
        ]
        widgets = {
            "name": forms.TextInput(attrs={"placeholder": "Nom du produit"}),
            "model": forms.TextInput(attrs={"placeholder": "Modèle ou référence"}),
            "description": forms.Textarea(attrs={"rows": 4, "placeholder": "Description détaillée du produit..."}),
            "price": forms.NumberInput(attrs={"min": 0, "step": "0.01"}),
            "stock_quantity": forms.NumberInput(attrs={"min": 0}),
            "category": forms.Select(attrs={"class": "w-full rounded-lg bg-slate-800 border-white/50 text-slate-200 px-4 py-2.5 text-sm focus:border-white focus:ring-2 focus:ring-orange-500/20"}),
        }

    @property
    def image_fields(self):
        labels = {
            "image": "Image principale",
            "image_2": "Image 2",
            "image_3": "Image 3",
            "image_4": "Image 4",
            "image_5": "Image 5",
            "image_6": "Image 6",
        }
        result = []
        for name in labels:
            img = getattr(self.instance, name, None)
            result.append((name, labels[name], img.url if img else None))
        return result

    def clean_price(self):
        price = self.cleaned_data.get("price")
        if price is not None and price < 0:
            raise ValidationError("Price cannot be negative")
        return price

    def clean_stock_quantity(self):
        quantity = self.cleaned_data.get("stock_quantity")
        if quantity is not None and quantity < 0:
            raise ValidationError("Stock quantity cannot be negative")
        return quantity

    def clean_description(self):
        description = self.cleaned_data.get("description", "").strip()
        if not description:
            raise ValidationError("Product description is required")
        if len(description) < 10:
            raise ValidationError("Description must be at least 10 characters long")
        if len(description) > 2000:
            raise ValidationError("Description must not exceed 2000 characters")
        return description


class CategoryForm(forms.ModelForm):
    class Meta:
        model = Category
        fields = ["name", "slug"]
        widgets = {
            "name": forms.TextInput(attrs={
                "placeholder": "Nom de la categorie",
                "class": "w-full rounded-lg bg-slate-800 border-white/50 text-slate-200 px-4 py-2.5 text-sm placeholder-slate-500 focus:border-white focus:ring-2 focus:ring-orange-500/20",
            }),
            "slug": forms.TextInput(attrs={
                "placeholder": "slug-de-la-categorie",
                "class": "w-full rounded-lg bg-slate-800 border-white/50 text-slate-200 px-4 py-2.5 text-sm placeholder-slate-500 focus:border-white focus:ring-2 focus:ring-orange-500/20",
            }),
        }

    def clean_name(self):
        name = self.cleaned_data.get("name", "").strip()
        if not name:
            raise ValidationError("Le nom de la categorie est requis")
        if len(name) < 2:
            raise ValidationError("Le nom doit contenir au moins 2 caracteres")
        if len(name) > 120:
            raise ValidationError("Le nom ne doit pas depasser 120 caracteres")
        return name

    def clean_slug(self):
        slug = self.cleaned_data.get("slug", "").strip()
        if not slug:
            raise ValidationError("Le slug est requis")
        if not re.match(r'^[a-z0-9]+(?:-[a-z0-9]+)*$', slug):
            raise ValidationError("Le slug doit contenir uniquement des lettres minuscules, chiffres et tirets")
        return slug


class ShopForm(forms.ModelForm):
    class Meta:
        model = Shop
        fields = ["owner", "name", "description", "phone", "address"]
        widgets = {
            "owner": forms.Select(attrs={
                "class": "w-full rounded-lg bg-slate-800 border-white/50 text-slate-200 px-4 py-2.5 text-sm placeholder-slate-500 focus:border-white focus:ring-2 focus:ring-orange-500/20",
            }),
            "name": forms.TextInput(attrs={
                "placeholder": "Nom de votre boutique",
                "class": "w-full rounded-lg bg-slate-800 border-white/50 text-slate-200 px-4 py-2.5 text-sm placeholder-slate-500 focus:border-white focus:ring-2 focus:ring-orange-500/20",
            }),
            "description": forms.Textarea(attrs={
                "rows": 4,
                "placeholder": "Decrivez votre boutique...",
                "class": "w-full rounded-lg bg-slate-800 border-white/50 text-slate-200 px-4 py-2.5 text-sm placeholder-slate-500 focus:border-white focus:ring-2 focus:ring-orange-500/20",
            }),
            "phone": forms.TextInput(attrs={
                "placeholder": "+243 ... ou 0123456789",
                "class": "w-full rounded-lg bg-slate-800 border-white/50 text-slate-200 px-4 py-2.5 text-sm placeholder-slate-500 focus:border-white focus:ring-2 focus:ring-orange-500/20",
            }),
            "address": forms.TextInput(attrs={
                "placeholder": "Quartier, rue, repere",
                "class": "w-full rounded-lg bg-slate-800 border-white/50 text-slate-200 px-4 py-2.5 text-sm placeholder-slate-500 focus:border-white focus:ring-2 focus:ring-orange-500/20",
            }),
        }

    def __init__(self, *args, **kwargs):
        user = kwargs.pop("user", None)
        super().__init__(*args, **kwargs)
        if user is not None and not user.is_staff:
            self.fields.pop("owner", None)
        else:
            self.fields["owner"].queryset = User.objects.all().order_by("username")
            self.fields["owner"].required = True
            self.fields["owner"].label_from_instance = lambda obj: f"{obj.get_full_name() or obj.username} ({obj.email})"

    def clean_name(self):
        name = self.cleaned_data.get("name", "").strip()
        if not name:
            raise ValidationError("Le nom de la boutique est requis")
        if len(name) < 3:
            raise ValidationError("Le nom doit contenir au moins 3 caracteres")
        if len(name) > 160:
            raise ValidationError("Le nom ne doit pas depasser 160 caracteres")
        return name

    def clean_phone(self):
        phone = self.cleaned_data.get("phone", "").strip()
        if phone:
            return validate_phone_number(phone)
        return phone

    def clean_address(self):
        address = self.cleaned_data.get("address", "").strip()
        if address:
            return validate_address(address)
        return address


class UserRegistrationForm(forms.ModelForm):
    """Form for user registration and account creation"""
    
    password1 = forms.CharField(
        label="Password",
        widget=forms.PasswordInput(attrs={"placeholder": "••••••••"})
    )
    password2 = forms.CharField(
        label="Confirm Password",
        widget=forms.PasswordInput(attrs={"placeholder": "••••••••"})
    )
    
    class Meta:
        model = User
        fields = ['username', 'email', 'first_name', 'last_name']
        widgets = {
            'username': forms.TextInput(attrs={'placeholder': 'jean2024'}),
            'email': forms.EmailInput(attrs={'placeholder': 'votre@email.com'}),
            'first_name': forms.TextInput(attrs={'placeholder': 'Jean'}),
            'last_name': forms.TextInput(attrs={'placeholder': 'Dupont'}),
        }
    
    def clean_username(self):
        """Validate username uniqueness"""
        username = self.cleaned_data.get('username')
        if User.objects.filter(username=username).exists():
            raise ValidationError("This username is already taken. Please choose another one.")
        if len(username) < 3:
            raise ValidationError("Username must be at least 3 characters long")
        if len(username) > 150:
            raise ValidationError("Username must not exceed 150 characters")
        return username
    
    def clean_email(self):
        """Validate email uniqueness"""
        email = self.cleaned_data.get('email')
        if not email:
            return email
        if User.objects.filter(email=email).exists():
            raise ValidationError("This email address is already registered. Please log in or use another email.")
        return email
    
    def clean_password1(self):
        """Validate password strength"""
        password1 = self.cleaned_data.get('password1')
        if len(password1) < 6:
            raise ValidationError("Password must be at least 6 characters long")
        return password1
    
    def clean_password2(self):
        """Validate password confirmation"""
        password1 = self.cleaned_data.get('password1')
        password2 = self.cleaned_data.get('password2')
        if password1 != password2:
            raise ValidationError("Passwords do not match. Please try again.")
        return password2
    
    def save(self, commit=True):
        """Save user with password"""
        user = super().save(commit=False)
        user.set_password(self.cleaned_data['password1'])
        if commit:
            user.save()
        return user


class PlatformSettingsForm(forms.ModelForm):
    class Meta:
        model = PlatformSettings
        fields = [
            "delivery_fee_percent",
            "delivery_fee_threshold",
            "delivery_flat_fee",
            "platform_commission_percent",
        ]
        widgets = {
            "delivery_fee_percent": forms.NumberInput(attrs={
                "class": "w-full rounded-lg bg-slate-800 border-white/50 text-slate-200 px-4 py-2.5 text-sm focus:border-white focus:ring-2 focus:ring-orange-500/20",
                "step": "0.01", "min": "0",
            }),
            "delivery_fee_threshold": forms.NumberInput(attrs={
                "class": "w-full rounded-lg bg-slate-800 border-white/50 text-slate-200 px-4 py-2.5 text-sm focus:border-white focus:ring-2 focus:ring-orange-500/20",
                "step": "0.01", "min": "0",
            }),
            "delivery_flat_fee": forms.NumberInput(attrs={
                "class": "w-full rounded-lg bg-slate-800 border-white/50 text-slate-200 px-4 py-2.5 text-sm focus:border-white focus:ring-2 focus:ring-orange-500/20",
                "step": "0.01", "min": "0",
            }),
            "platform_commission_percent": forms.NumberInput(attrs={
                "class": "w-full rounded-lg bg-slate-800 border-white/50 text-slate-200 px-4 py-2.5 text-sm focus:border-white focus:ring-2 focus:ring-orange-500/20",
                "step": "0.01", "min": "0",
            }),
        }
        labels = {
            "delivery_fee_percent": "% frais de livraison",
            "delivery_fee_threshold": "Seuil livraison ($)",
            "delivery_flat_fee": "Frais fixes livraison ($)",
            "platform_commission_percent": "% commission SokoLetu",
        }
        help_texts = {
            "delivery_fee_percent": "Pourcentage applique au sous-total pour les commandes ≥ seuil",
            "delivery_fee_threshold": "Montant en $ a partir duquel le % s'applique",
            "delivery_flat_fee": "Frais fixes pour les commandes en dessous du seuil",
            "platform_commission_percent": "Pourcentage preleve par SokoLetu sur chaque vente",
        }
