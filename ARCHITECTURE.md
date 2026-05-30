# SokoLetu Architecture Updates

This document describes the architectural improvements implemented to align with the SokoLetu specification.

## Architecture Overview

The project has been restructured from a monolithic `market` app into a **modular, domain-driven architecture** with clear separation of concerns.

### Domain-Based Apps Structure

```
sokoletu/apps/
├── catalog/        # Product catalog and shop management
│   ├── models.py   # Product, Category, Shop
│   ├── admin.py    # Django admin configuration
│   ├── selectors.py  # Optimized queries
│   └── urls.py
├── orders/         # Order management
│   ├── models.py   # Order, OrderMessage
│   ├── services.py # Business logic (create, update, status)
│   ├── policies.py # Authorization rules
│   ├── selectors.py  # Optimized queries
│   └── admin.py
├── pricing/        # Pricing engine
│   ├── services.py # PricingService (MUST use for all pricing)
│   ├── tests.py    # Unit tests
│   └── admin.py
├── messaging/      # Product inquiries messaging
│   ├── models.py   # ProductMessage
│   └── admin.py
├── core/           # Shared utilities
│   ├── auth.py     # User roles and permissions
│   ├── exceptions.py  # Custom exceptions
│   └── policies/   # Authorization policies (to expand)
└── [future apps]   # negotiation/, delivery/, discounts/, dashboard/, analytics/
```

## Design Patterns

### 1. Services Pattern

**Location:** `apps/{domain}/services.py`

Encapsulates business logic for a domain. All domain operations should go through services.

```python
# Example: OrderService
order = OrderService.create_order(
    product=product,
    full_name="John Doe",
    phone="123456",
    address="123 Main St",
    quantity=2,
    payment_method=Order.PAYMENT_CASH,
)
```

**Rules:**
- ❌ NO business logic in views
- ❌ NO business logic in models
- ✅ ALL business logic in services

### 2. Selectors Pattern

**Location:** `apps/{domain}/selectors.py`

Encapsulates complex queries. All queries should use selectors for optimization.

```python
# Example: ProductSelector
products = ProductSelector.public_products()
products = ProductSelector.search_products("query")
products = ProductSelector.filter_by_price_range(products, min_price, max_price)
```

**Benefits:**
- ✅ Prevents N+1 queries (uses select_related/prefetch_related)
- ✅ Centralizes query logic
- ✅ Easy to test

### 3. Policies Pattern

**Location:** `apps/{domain}/policies.py`

Encapsulates authorization and business rules validation.

```python
# Example: OrderPolicy
is_allowed, reason = OrderPolicy.can_cancel_order(order, user)
is_allowed, reason = OrderPolicy.can_confirm_delivery(order, user)
```

**Rules:**
- ✅ Use Policy classes for authorization
- ❌ NEVER use `if request.user.is_staff` in views
- ❌ NEVER use direct permission checks

## Key Services

### PricingService

**CRITICAL:** All price calculations MUST go through `PricingService`.

```python
from sokoletu.apps.pricing import PricingService

pricing = PricingService()
result = pricing.calculate_product_total(
    product_price=Decimal("1000"),
    quantity=2,
    discount_amount=Decimal("100"),
)
# Returns: {
#     "subtotal": Decimal("2000"),
#     "discount": Decimal("100"),
#     "subtotal_after_discount": Decimal("1900"),
#     "logistics_fee": Decimal("500"),
#     "platform_commission": Decimal("190"),
#     "total": Decimal("2590"),
# }
```

### OrderService

Handles all order operations with validation.

```python
# Create order
order = OrderService.create_order(
    product=product,
    full_name="John Doe",
    phone="+1234567",
    address="123 Main St",
    quantity=2,
    payment_method=Order.PAYMENT_CASH,
)

# Update status
order = OrderService.update_order_status(
    order=order,
    new_status=Order.STATUS_VALIDATED,
    message="Order validated by system",
)

# Get summary with pricing
summary = OrderService.get_order_summary(order)
```

## Thin Views Pattern

Views should be as thin as possible:

```python
def create_order(request, pk):
    product = get_object_or_404(Product, pk=pk)
    
    if request.method == "POST":
        form = OrderForm(request.POST)
        if form.is_valid():
            # Use service for business logic
            order = OrderService.create_order(
                product=product,
                full_name=form.cleaned_data["full_name"],
                phone=form.cleaned_data["phone"],
                address=form.cleaned_data["address"],
                quantity=form.cleaned_data["quantity"],
                payment_method=form.cleaned_data["payment_method"],
            )
            return redirect("order_success", pk=order.pk)
    else:
        form = OrderForm()
    
    return render(request, "order_form.html", {"form": form, "product": product})
```

**View Responsibilities (ONLY):**
1. ✅ Validate HTTP request
2. ✅ Call appropriate service
3. ✅ Format response (template/JSON)
4. ❌ NO business logic
5. ❌ NO complex queries

## Logging

Logging is configured per specification:

- **Orders:** `logs/orders.log`
- **Pricing:** `logs/pricing.log`
- **Application:** `logs/sokoletu.log`

All critical operations are logged:

```python
logger.info(f"Order {order.id} created for {customer_name}")
logger.info(f"Order {order.id} status changed: {old} -> {new}")
logger.warning(f"Insufficient stock for product {product.id}")
logger.error(f"Pricing calculation failed: {error}")
```

## User Roles

Per SokoLetu specification:

```python
from sokoletu.apps.core.auth import UserRoles, PermissionChecks

# Get user role
role = UserRoles.get_user_role(user)  # Returns: SUPER_ADMIN, CENTRAL_OPERATOR, SELLER, CUSTOMER

# Check permissions
if PermissionChecks.can_manage_order(user, order):
    # Allow operation
```

**Roles:**
- **Super Admin:** Full system control
- **Central Operator:** Operational management
- **Seller:** Shop/vendor management
- **Delivery Agent:** Delivery/logistics (to be implemented)
- **Customer:** Purchase and tracking

## Testing

Each service should have comprehensive tests:

```bash
# Run tests for pricing service (10 tests, all passing)
python manage.py test sokoletu.apps.pricing

# Run all tests
python manage.py test
```

## Migration Path

**Old code (market app):** Still works via re-exports for backwards compatibility

**New code (domain apps):** Use the new structure

**Transition:** Gradually migrate views/forms to use domain apps' services and selectors.

## Future Enhancements

The architecture is prepared for:
- [ ] `delivery/` app - Delivery and logistics management
- [ ] `negotiation/` app - Price negotiation system
- [ ] `discounts/` app - Configurable promotions
- [ ] `dashboard/` app - Admin dashboards
- [ ] `analytics/` app - Business intelligence
- [ ] **Celery integration** for async tasks
- [ ] **Redis** for caching and task queues
- [ ] **S3/R2** for image storage

## References

- [SokoLetu Architecture Spec](../specs/architecture.md)
- [SokoLetu Requirements](../specs/requirements.md)
- [SokoLetu Engineering Rules](../specs/stacks_tech.md)
