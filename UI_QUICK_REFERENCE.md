# SokoLetu Modern UI - Quick Reference

## 🎨 Color Palette

```
Primary:     #ff6b35 (Red-Orange)
Secondary:   #f77f00 (Orange)
Success:     #06b6d4 (Cyan)
Warning:     #f59e0b (Amber)
Danger:      #ef4444 (Red)
Dark:        #1f2937 (Gray-900)
Light:       #f9fafb (Gray-50)
Border:      #e5e7eb (Gray-200)
```

## 📦 Main UI Components

### Buttons
```html
<a href="#" class="btn btn-primary">
  <i class="fas fa-icon"></i> Primary Button
</a>

<button class="btn btn-secondary">Secondary</button>
<button class="btn btn-outline">Outline</button>
<button class="btn btn-ghost">Ghost</button>
```

### Cards
```html
<div class="card">
  <h3>Card Title</h3>
  <p>Card content goes here</p>
</div>

<div class="card card-highlight">
  <p>Highlighted card</p>
</div>
```

### Badges
```html
<span class="badge badge-primary">Primary</span>
<span class="badge badge-success">Success</span>
<span class="badge badge-warning">Warning</span>
<span class="badge badge-danger">Danger</span>
```

### Stat Cards
```html
<div class="stat-card">
  <div class="stat-label">Metric Name</div>
  <div class="stat-value">999</div>
  <div class="stat-change">+12% vs last month</div>
</div>
```

### Product Cards
```html
<a href="#" class="product-card">
  <img src="" class="product-image">
  <div class="product-content">
    <h3 class="product-name">Product Name</h3>
    <div class="product-shop">Shop Name</div>
    <div class="product-price">$99.99</div>
    <div class="product-stock">In Stock</div>
    <div class="product-actions">
      <button class="btn-primary">View</button>
    </div>
  </div>
</a>
```

## 📱 Responsive Breakpoints

- Mobile: < 768px (1 column)
- Tablet: 768px - 1024px (2 columns)
- Desktop: > 1024px (3-4 columns)

## 🔑 Key Pages

1. **base.html** - Master template with sticky header, footer
2. **central_dashboard.html** - Admin dashboard with KPIs
3. **shop_dashboard.html** - Vendor dashboard
4. **product_list.html** - Product browsing with filters
5. **product_detail.html** - Product view with gallery
6. **app.css** - All component styles

## 🎯 Design Principles

✅ **Visual Hierarchy:** Clear primary, secondary, tertiary actions
✅ **Consistent Spacing:** 4px base unit multiples
✅ **Color Meaning:** Color conveys purpose (green=success, red=danger)
✅ **Responsive:** Mobile-first approach
✅ **Icons:** Font Awesome 6.4.0 for visual clarity
✅ **Typography:** Clean, readable fonts with proper contrast

## 📊 Layout Patterns

### 2-Column (Sidebar + Main)
```
[Filters] [Main Content]
```
Used in: product_list.html

### 3-Column (Sidebar + Main + Aside)
```
[Left] [Center] [Right]
```
Used in: product_detail.html

### Dashboard Grid
```
[Stat 1] [Stat 2] [Stat 3] [Stat 4]
[Sidebar] [Main Content][Main Content]
```
Used in: central_dashboard.html, shop_dashboard.html

## 🚀 Quick CSS Classes

- `btn btn-primary` - Primary action button
- `card` - Content container
- `badge badge-primary` - Label badge
- `grid-products` - 3-column product grid
- `stat-card` - KPI metric display
- `product-card` - Product listing item
- `sticky top-24` - Sticky sidebar positioning
- `line-clamp-2` - Truncate text to 2 lines
- `hover:shadow-lg` - Shadow on hover

## 🔗 Icon Reference

Common icons used throughout:

```
Shopping:     fas fa-shopping-cart
Products:     fas fa-shopping-bag
Store:        fas fa-store
Dashboard:    fas fa-chart-line
Plus:         fas fa-plus
Check:        fas fa-check-circle
Clock:        fas fa-hourglass-half
Box:          fas fa-box
Star:         fas fa-star
Dollar:       fas fa-dollar-sign
Filter:       fas fa-filter
Search:       fas fa-search
Phone:        fas fa-phone
```

---

**Last Updated:** 2026
**Version:** 1.0 - Modern Alibaba-Inspired Design
