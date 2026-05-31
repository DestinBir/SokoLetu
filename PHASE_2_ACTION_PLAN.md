# SokoLetu Phase 2: HIGH PRIORITY FIXES
## Comprehensive Action Plan

**Date**: May 31, 2026 | **Status**: Ready for Execution | **Target Sprint**: 2 weeks | **Estimated Effort**: 15-21 hours

---

## OVERVIEW

This document provides a complete, step-by-step action plan for Phase 2 fixes based on the comprehensive audit report. All fixes are prioritized by impact and dependencies.

### What Gets Fixed

1. **Form Validation** (4-6 hours) - Users can now properly submit products and orders
2. **Gallery Model** (6-8 hours) - Replace 6 image fields with scalable ProductImage model
3. **Architecture Cleanup** (3-4 hours) - Remove sys.path hacks and organize views by domain
4. **Additional Validations** (2-3 hours) - Fix error handling and add service validation

### Current Status

✅ **ALREADY DONE**:
- Order creation requires login (@login_required decorator)
- Stock management moved to OrderService with atomic transactions
- Product default status set to PENDING (not APPROVED)

❌ **NEEDS WORK**:
- ProductSubmissionForm image validation broken (logic error)
- OrderForm missing phone/name/address validators
- Gallery has 6 hardcoded image fields
- URL configuration uses sys.path hack
- Error handling incomplete for image uploads
- Decimal operations not logged

---

## PHASE 2 EXECUTION PLAN

### FIX #1: FORM VALIDATION ENHANCEMENTS
**Priority**: 🔴 CRITICAL | **Effort**: 4-6 hours | **Complexity**: MEDIUM | **Risk**: LOW

#### What Needs Fixing

**1A: ProductSubmissionForm Image Validation is Broken**
- **Location**: [market/forms.py](market/forms.py#L76-L79)
- **Problem**: `if not any(cleaned_data.get(field) for field in [...])` - Logic checks if fields are truthy, but ImageField returns `None` when empty, causing form to always reject even with images
- **Impact**: Users cannot submit products with images (critical UX issue)

**1B: OrderForm Missing Field Validators**
- **Location**: [market/forms.py](market/forms.py#L6-L30)
- **Problems**:
  - Phone not validated for format
  - Name accepts empty/whitespace strings
  - Address can be empty
  - Quantity not checked against stock
- **Impact**: Invalid contact info stored, impossible deliveries

**1C: Image Upload Errors Not Caught**
- **Location**: [market/views.py](market/views.py#L125-L133)
- **Problem**: No try/except around image save, PIL errors cause 500 errors
- **Impact**: Bad user experience on corrupt uploads

#### How to Fix (Step-by-Step)

**Step 1: Fix ProductSubmissionForm.clean()**
```python
# File: market/forms.py (lines 76-79)
# CHANGE FROM (broken):
def clean(self):
    cleaned_data = super().clean()
    if not any(cleaned_data.get(field) for field in ["image", "image_2", ...]):
        raise forms.ValidationError("Au moins une photo du produit est requise.")
    return cleaned_data

# CHANGE TO (fixed):
def clean(self):
    cleaned_data = super().clean()
    image_fields = ["image", "image_2", "image_3", "image_4", "image_5", "image_6"]
    images = [cleaned_data.get(field) for field in image_fields if cleaned_data.get(field)]
    if not images:
        raise forms.ValidationError("Au moins une photo du produit est requise.")
    return cleaned_data
```

**Step 2: Add OrderForm Validators**
```python
# File: market/forms.py - add to OrderForm class
def clean_full_name(self):
    name = self.cleaned_data.get('full_name', '').strip()
    if not name or len(name) < 2:
        raise forms.ValidationError("Nom invalide. Minimum 2 caractères.")
    return name

def clean_phone(self):
    import re
    phone = self.cleaned_data.get('phone', '').strip()
    if not phone or len(phone) < 10:
        raise forms.ValidationError("Numéro invalide. Minimum 10 chiffres.")
    if not re.match(r'^\+?[\d\s\-\(\)]{10,}$', phone):
        raise forms.ValidationError("Format invalide. Ex: +260123456789")
    return phone

def clean_address(self):
    address = self.cleaned_data.get('address', '').strip()
    if not address or len(address) < 5:
        raise forms.ValidationError("Adresse invalide. Minimum 5 caractères.")
    return address
```

**Step 3: Add Image Upload Error Handling**
```python
# File: market/views.py - update submit_product view
@login_required
def submit_product(request):
    if request.method == "POST":
        form = ProductSubmissionForm(request.POST, request.FILES)
        if form.is_valid():
            try:
                from PIL import Image
                # Validate each image is actually an image
                for field_name in ["image", "image_2", "image_3", "image_4", "image_5", "image_6"]:
                    image_file = request.FILES.get(field_name)
                    if image_file:
                        Image.open(image_file)
                        image_file.seek(0)
                
                product = form.save(commit=False)
                product.status = Product.STATUS_PENDING
                product.is_available = False
                product.save()
                messages.success(request, "Produit reçu. Vérification en cours.")
                return redirect("submission_success", pk=product.pk)
            except (IOError, OSError) as e:
                messages.error(request, f"Erreur upload: Image corrompu ou format invalide")
                import logging
                logging.error(f"Image upload error: {e}")
    else:
        form = ProductSubmissionForm()
    return render(request, "market/product_submit.html", {"form": form})
```

#### Testing

```python
# Test 1: Image validation
def test_product_form_requires_images():
    form = ProductSubmissionForm(data={...}, files={})
    assert not form.is_valid()
    assert "Au moins une photo" in str(form.errors)

# Test 2: Phone validation
def test_order_form_phone_validation():
    form = OrderForm(data={'phone': '123', ...})
    assert not form.is_valid()
    
    form = OrderForm(data={'phone': '+260123456789', ...})
    assert form.is_valid()
```

#### Manual Testing Checklist
- [ ] Submit product without images → Error shown
- [ ] Submit product with 1 image → Success
- [ ] Create order with phone "123" → Error
- [ ] Create order with "+260..." → Success
- [ ] Upload corrupt image → Error message shown
- [ ] Upload valid image → Success

#### Dependencies
- None (can start immediately)

#### Effort & Risk
- **Hours**: 4-6
- **Risk**: LOW (forms-only, no database changes)
- **Rollback**: Easy (revert forms.py)

---

### FIX #2: GALLERY MODEL MIGRATION
**Priority**: 🟠 HIGH | **Effort**: 6-8 hours | **Complexity**: HIGH | **Risk**: MEDIUM

#### What Needs Fixing

**Problem**: Product model has 6 hardcoded image fields (image, image_2, ... image_6)
- Can't add more images without schema change
- `gallery_images` property creates new list on every call (inefficient)
- Makes Product model 107+ lines (too large)
- Violates DRY principle

**Impact**: Scalability issue, code maintainability problem

#### How to Fix (Step-by-Step)

**Step 1: Create ProductImage Model**
```python
# File: sokoletu/apps/catalog/models.py - ADD NEW MODEL
class ProductImage(models.Model):
    """Gallery image for a product"""
    product = models.ForeignKey(
        Product,
        on_delete=models.CASCADE,
        related_name='gallery',
        verbose_name='produit',
    )
    image = models.ImageField('image', upload_to='products/%Y/%m/')
    display_order = models.PositiveIntegerField('ordre', default=0)
    is_primary = models.BooleanField('image principale', default=False)
    created_at = models.DateTimeField('date d\'ajout', auto_now_add=True)

    class Meta:
        ordering = ['display_order', 'created_at']
        verbose_name = 'image de produit'
        verbose_name_plural = 'images de produit'
        constraints = [
            models.UniqueConstraint(
                fields=['product', 'is_primary'],
                condition=models.Q(is_primary=True),
                name='unique_primary_image_per_product'
            )
        ]

    def __str__(self):
        return f"Image {self.display_order} - {self.product.name}"

    def save(self, *args, **kwargs):
        if self.is_primary:
            ProductImage.objects.filter(product=self.product).update(is_primary=False)
        super().save(*args, **kwargs)
```

**Step 2: Update Product Model**
```python
# File: sokoletu/apps/catalog/models.py - IN PRODUCT MODEL
# DELETE lines 85-96 (the 6 image fields)
# REPLACE gallery_images property with:

@property
def primary_image(self):
    """Get primary image or first image in gallery"""
    img = self.gallery.filter(is_primary=True).first()
    return img or self.gallery.first()

@property
def gallery_images(self):
    """Get all gallery images"""
    return self.gallery.all()
```

**Step 3: Create Migrations**
```bash
# Create ProductImage model migration
python manage.py makemigrations catalog --name add_product_image_model

# Create data migration
python manage.py makemigrations catalog --empty --name migrate_product_images_to_gallery

# Edit 0002_migrate_product_images_to_gallery.py and add:
def migrate_images_forward(apps, schema_editor):
    Product = apps.get_model('catalog', 'Product')
    ProductImage = apps.get_model('catalog', 'ProductImage')
    
    for product in Product.objects.all():
        order = 0
        for field_name in ['image', 'image_2', 'image_3', 'image_4', 'image_5', 'image_6']:
            image_file = getattr(product, field_name, None)
            if image_file:
                ProductImage.objects.create(
                    product=product,
                    image=image_file,
                    display_order=order,
                    is_primary=(order == 0),
                )
                order += 1

# Run migrations
python manage.py migrate catalog
```

**Step 4: Update Forms**
```python
# File: market/forms.py - UPDATE ProductSubmissionForm Meta
class Meta:
    model = Product
    fields = [
        'name', 'model', 'description', 'price', 'currency',
        'stock_quantity', 'category', 'shop',
        'submitted_by_name', 'submitted_phone', 'submitted_message',
    ]
    # REMOVE: 'image', 'image_2', 'image_3', 'image_4', 'image_5', 'image_6'

# ADD TO ProductSubmissionForm:
images = forms.FileField(
    label='Photos du produit (au moins 1)',
    widget=forms.ClearableFileInput(attrs={'multiple': True, 'accept': 'image/*'}),
    required=True,
)

def clean_images(self):
    images = self.files.getlist('images')
    if not images:
        raise forms.ValidationError("Au moins une photo requise.")
    
    from PIL import Image as PILImage
    for image_file in images:
        if image_file.size > 5 * 1024 * 1024:
            raise forms.ValidationError(f"Image '{image_file.name}' > 5MB")
        try:
            img = PILImage.open(image_file)
            img.verify()
        except:
            raise forms.ValidationError(f"Image invalide: {image_file.name}")
    return images

def save(self, commit=True):
    product = super().save(commit=commit)
    if commit:
        images = self.cleaned_data.get('images', [])
        for idx, image_file in enumerate(images):
            ProductImage.objects.create(
                product=product,
                image=image_file,
                display_order=idx,
                is_primary=(idx == 0),
            )
    return product
```

**Step 5: Update Templates**
```html
<!-- File: templates/market/product_detail.html -->
<!-- CHANGE FROM: -->
<div class="product-images">
    {% if product.image %}
        <img src="{{ product.image.url }}" alt="{{ product.name }}">
    {% endif %}
</div>

<!-- CHANGE TO: -->
<div class="product-gallery">
    {% if product.gallery %}
        {% for image in product.gallery.all %}
            <img src="{{ image.image.url }}" alt="{{ product.name }}" class="product-image">
        {% endfor %}
    {% endif %}
</div>
```

#### Testing

```python
# Test migration
def test_product_image_migration():
    from sokoletu.apps.catalog.models import Product, ProductImage
    
    # Create product with image
    product = Product.objects.create(name="Test", image="test.jpg")
    
    # After migration, should have ProductImage record
    assert ProductImage.objects.filter(product=product).exists()
    assert ProductImage.objects.get(product=product).is_primary
```

#### Manual Testing Checklist
- [ ] Migration runs without errors
- [ ] Product images appear in ProductImage table
- [ ] product.gallery.all() returns all images
- [ ] Templates display images correctly
- [ ] Submit form with multiple images
- [ ] All images save with correct order
- [ ] Primary image marked correctly

#### Dependencies
- **Before**: Should complete FIX #1 (form validation)
- **Blocks**: FIX #3 (can work in parallel)

#### Effort & Risk
- **Hours**: 6-8
- **Risk**: MEDIUM (schema changes, migration)
- **Rollback**: Possible with reverse migration

---

### FIX #3: ARCHITECTURE CLEANUP - Remove sys.path Hacks
**Priority**: 🟡 MEDIUM | **Effort**: 3-4 hours | **Complexity**: MEDIUM | **Risk**: MEDIUM

#### What Needs Fixing

**Problem**: URL configuration uses `sys.path.insert(0, ...)` hack
```python
# File: sokoletu/apps/catalog/urls.py (lines 6-9)
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '../../..'))
from market import views  # ❌ Wrong way to import
```

**Impact**: Violates Python best practices, makes refactoring harder, confusing codebase structure

#### How to Fix (Step-by-Step)

**Step 1: Create catalog/views.py**
```python
# File: sokoletu/apps/catalog/views.py (NEW FILE)
"""Catalog views - Product listing and detail"""
from django.shortcuts import get_object_or_404, render, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from decimal import Decimal, InvalidOperation

from .models import Product
from .selectors import ProductSelector
from sokoletu.apps.messaging.models import ProductMessage
from market.forms import ProductMessageForm, ProductSubmissionForm

@login_required
def submit_product(request):
    """Submit a new product for approval"""
    if request.method == "POST":
        form = ProductSubmissionForm(request.POST, request.FILES)
        if form.is_valid():
            try:
                product = form.save(commit=False)
                product.status = Product.STATUS_PENDING
                product.is_available = False
                product.save()
                messages.success(request, "Produit reçu. Vérification en cours.")
                return redirect("submission_success", pk=product.pk)
            except IOError as e:
                messages.error(request, "Erreur upload")
                return render(request, "market/product_submit.html", {"form": form})
    else:
        form = ProductSubmissionForm()
    return render(request, "market/product_submit.html", {"form": form})

def submission_success(request, pk):
    """Show product submission confirmation"""
    product = get_object_or_404(Product.objects.select_related("category", "shop"), pk=pk)
    return render(request, "market/submission_success.html", {"product": product})

def product_list(request):
    """List products with filtering"""
    products = ProductSelector.public_products()
    categories = ProductSelector.get_categories()
    # ... rest of view (copy from market/views.py)

def product_detail(request, pk):
    """Show product details"""
    product = get_object_or_404(ProductSelector.public_products(), pk=pk)
    # ... rest of view (copy from market/views.py)
```

**Step 2: Create orders/views.py**
```python
# File: sokoletu/apps/orders/views.py (NEW FILE)
"""Order views"""
from django.shortcuts import get_object_or_404, render, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import Http404

from .services import OrderService
from .selectors import OrderSelector
from .models import Order
from sokoletu.apps.catalog.models import Product
from market.forms import OrderForm

@login_required
def create_order(request, pk):
    """Create a new order"""
    product = get_object_or_404(
        Product.objects.select_related("category", "shop"),
        pk=pk,
        status=Product.STATUS_APPROVED,
        is_available=True,
        stock_quantity__gt=0,
    )
    
    if request.method == "POST":
        form = OrderForm(request.POST)
        if form.is_valid():
            try:
                order = OrderService.create_order(
                    product=product,
                    full_name=form.cleaned_data["full_name"],
                    phone=form.cleaned_data["phone"],
                    address=form.cleaned_data["address"],
                    quantity=form.cleaned_data["quantity"],
                    payment_method=form.cleaned_data["payment_method"],
                    notes=form.cleaned_data.get("notes", ""),
                )
                messages.success(request, "Commande envoyée")
                return redirect("order_success", pk=order.pk)
            except ValueError as e:
                form.add_error(None, str(e))
    else:
        form = OrderForm()
    
    return render(request, "market/order_form.html", {"form": form, "product": product})

def order_success(request, pk):
    """Show order confirmation"""
    order = OrderSelector.get_order_with_messages(pk)
    if not order:
        raise Http404(f"Order {pk} not found")
    return render(request, "market/order_success.html", {"order": order})
```

**Step 3: Update catalog/urls.py**
```python
# File: sokoletu/apps/catalog/urls.py - REPLACE ENTIRE FILE
from django.urls import path
from django.contrib.auth import views as auth_views
from . import views as catalog_views
from sokoletu.apps.orders import views as order_views

urlpatterns = [
    path("", catalog_views.product_list, name="product_list"),
    path("connexion/", auth_views.LoginView.as_view(template_name="registration/login.html"), name="login"),
    path("deconnexion/", auth_views.LogoutView.as_view(next_page="product_list"), name="logout"),
    path("produits/nouveau/", catalog_views.submit_product, name="submit_product"),
    path("produits/<int:pk>/soumis/", catalog_views.submission_success, name="submission_success"),
    path("produits/<int:pk>/", catalog_views.product_detail, name="product_detail"),
    path("produits/<int:pk>/commander/", order_views.create_order, name="create_order"),
    path("commande/<int:pk>/succes/", order_views.order_success, name="order_success"),
    # ... rest of urls (copy shop_dashboard and central_dashboard if in this file)
]
```

#### Testing

```python
# Test URL configuration loads
def test_urls_load():
    from sokoletu.apps.catalog import urls
    assert hasattr(urls, 'urlpatterns')

# Test views are importable
def test_views_importable():
    from sokoletu.apps.catalog.views import product_list
    from sokoletu.apps.orders.views import create_order
    assert callable(product_list)
    assert callable(create_order)

# Test URL reversal
def test_url_reversal():
    from django.urls import reverse
    assert reverse('product_list') == '/'
    assert reverse('product_detail', args=[1]) == '/produits/1/'
```

#### Manual Testing Checklist
- [ ] Server starts without errors
- [ ] No sys.path warnings in logs
- [ ] Product list loads
- [ ] Product detail loads
- [ ] Can create order
- [ ] All links work
- [ ] No 404s on valid pages

#### Dependencies
- **Before**: Should complete FIX #1 (form changes first)
- **Blocks**: None

#### Effort & Risk
- **Hours**: 3-4
- **Risk**: MEDIUM (URL/import changes)
- **Rollback**: Easy (revert URL files)

---

### FIX #4: ADDITIONAL VALIDATIONS
**Priority**: 🟡 MEDIUM | **Effort**: 2-3 hours | **Complexity**: LOW | **Risk**: LOW

#### What Needs Fixing

**4A**: Missing 404 error handling in order_success (incorrect usage of `get_object_or_404`)
**4B**: Decimal operation errors not logged
**4C**: Service layer doesn't validate decimal inputs

#### How to Fix

**Fix 4A**: 
```python
# File: market/views.py (lines 198-200)
# CHANGE FROM:
raise get_object_or_404(Order, pk=pk)

# CHANGE TO:
from django.http import Http404
raise Http404(f"Order {pk} not found")
```

**Fix 4B**:
```python
# File: market/views.py (lines 55-63)
import logging
logger = logging.getLogger(__name__)

if min_price or max_price:
    try:
        if min_price:
            min_p = Decimal(min_price)
    except InvalidOperation as e:
        logger.warning(f"Invalid min_price: {min_price}")
        messages.warning(request, "Prix minimum invalide")
```

**Fix 4C**:
```python
# File: sokoletu/apps/pricing/services.py
from decimal import Decimal, InvalidOperation

def calculate_product_total(self, product_price, quantity, discount_amount=None):
    if not isinstance(product_price, Decimal):
        try:
            product_price = Decimal(str(product_price))
        except (InvalidOperation, TypeError):
            raise ValueError("Invalid price format")
    
    if product_price < 0:
        raise ValueError("Price cannot be negative")
```

#### Testing
- Test invalid price filters show warnings
- Test 404 returns proper status code
- Test service validation works

#### Effort & Risk
- **Hours**: 2-3
- **Risk**: LOW (error handling only)

---

## EXECUTION TIMELINE

### Week 1
```
Day 1-2: Form Validation Fixes (4-6 hours)
  ✓ ProductSubmissionForm image validation
  ✓ OrderForm validators
  ✓ Error handling
  ✓ Testing

Day 3-4: Gallery Model Migration (6-8 hours)
  ✓ ProductImage model
  ✓ Data migration
  ✓ Form updates
  ✓ Template updates
  ✓ Testing
```

### Week 2
```
Day 5-6: Architecture Cleanup (3-4 hours)
  ✓ Move views to domain apps
  ✓ Update URL configuration
  ✓ Testing

Day 7: Additional Validations (2-3 hours)
  ✓ Fix 404 handling
  ✓ Add logging
  ✓ Service validation

Day 8: Integration & Final Testing
  ✓ Run all tests
  ✓ Manual smoke testing
  ✓ Performance verification
```

---

## SUCCESS CRITERIA

Phase 2 is complete when:

1. ✅ **Form Validation**
   - ProductSubmissionForm rejects forms without images
   - OrderForm validates all fields
   - Error messages are clear

2. ✅ **Gallery Model**
   - ProductImage table created
   - All images migrated
   - Templates display correctly

3. ✅ **Architecture**
   - No sys.path hacks
   - Views organized by domain
   - All URLs work

4. ✅ **Tests Pass**
   - Form tests pass
   - View tests pass
   - Migration tests pass
   - No functionality broken

---

## QUICK REFERENCE

**Total Changes**: 11 files modified/created | **~370 lines** | **15-21 hours** | **Team**: 2-3 developers

For detailed step-by-step instructions, see:
- 📋 [Phase 2 Prioritized Checklist](PHASE_2_CHECKLIST.md)
- 📊 [File Changes Summary](PHASE_2_FILES.md)
- 📖 [Detailed Action Plan](PHASE_2_PLAN.md)

---

## GET STARTED

1. Create feature branch: `git checkout -b feature/phase2-fixes`
2. Start with FIX #1 (Form Validation) - 4-6 hours
3. Then FIX #2 (Gallery Model) - 6-8 hours
4. Then FIX #3 (Architecture) - 3-4 hours
5. Then FIX #4 (Additional Validations) - 2-3 hours
6. Create pull request for review
7. Merge to main when all tests pass

**First Day**: Complete FIX #1 (form validation)
**Second Day**: Complete FIX #2 (gallery model)
**Third Day**: Complete FIX #3 (architecture)
**Fourth Day**: Complete FIX #4 + testing

---

## Support

For detailed information on:
- **What to fix**: See "What Needs Fixing" section for each FIX
- **Where to change**: File paths with line numbers
- **How to implement**: Step-by-step code examples
- **How to test**: Test cases and manual testing checklist
- **Dependencies**: What must be done before/after

All documented in this plan.
