# SokoLetu

![Python](https://img.shields.io/badge/Python-3.11+-3776AB?logo=python&logoColor=white)
![Django](https://img.shields.io/badge/Django-5.x-092E20?logo=django&logoColor=white)
![Tailwind CSS](https://img.shields.io/badge/Tailwind_CSS-06B6D4?logo=tailwindcss&logoColor=white)
![License](https://img.shields.io/badge/license-MIT-green)

**SokoLetu** (*"our market"* in Swahili) is a local marketplace built with Django. Shops publish products,
customers place orders, and buyers and sellers talk to each other directly on the platform.

## Features

- **Product catalog** with filters by category, shop, model, currency and price
- **Product pages** with a gallery of up to 6 photos
- **Customer product submissions**, reviewed before publication
- **Cash-on-delivery checkout**, paid in cash or with Airtel Money
- **Transparent pricing** — the platform commission is added to the customer total, the seller receives the subtotal after discount, and delivery is calculated on the subtotal plus commission
- **Messaging** threads on orders and on products
- **Custom back office**, separate from the Django admin
- **Privacy by design** — shop contact details are visible to central administration only

## Architecture

The code follows a **domain-driven modular layout**:

| App | Responsibility |
| --- | --- |
| `catalog/` | Products, categories and shops |
| `orders/` | Orders, with services and policies |
| `pricing/` | Central pricing engine (commission, discounts, delivery) |
| `messaging/` | Product and order messages |
| `market/` | Main user-facing views, forms and seed data |
| `core/` | Shared utilities (auth, exceptions, context processors) |

Design patterns used throughout:

- **Services** encapsulate business logic
- **Selectors** encapsulate optimised queries
- **Policies** encapsulate authorisation rules
- **Thin views** contain only HTTP handling

## Tech stack

Django 5 · SQLite (development) · Tailwind CSS · Pillow · WhiteNoise

## Getting started

```bash
git clone https://github.com/DestinBir/SokoLetu.git
cd SokoLetu
python -m venv env
source env/bin/activate          # Windows: env\Scripts\activate
pip install -r requirements.txt
cp .env.example .env             # then fill in your own values
python manage.py migrate
python manage.py seed_fr         # optional: load demo data
python manage.py createsuperuser
python manage.py runserver
```

## Useful commands

```bash
python manage.py check
python manage.py test            # run the full test suite
python manage.py test pricing    # test the pricing engine only
```

## Main routes

| Route | Page |
| --- | --- |
| `/` | Public catalog |
| `/connexion/` | Sign in |
| `/produits/nouveau/` | Submit a product |
| `/gestion/` | Central administration |
| `/boutiques/<slug>/administration/` | Shop administration |
| `/admin/` | Django admin |

## Documentation

- [Architecture](specs/architecture.md) — technical architecture and patterns
- [Requirements](specs/requirements.md) — functional specification
- [Engineering rules](specs/stacks_tech.md) — stack and coding conventions

## Logging

Logs are written to `logs/`: `orders.log` (order operations), `pricing.log` (pricing calculations) and `sokoletu.log` (general events).

## License

Released under the [MIT License](LICENSE).

## Author

**Destin Biringanine** — [GitHub](https://github.com/DestinBir) · [Code Growth Alive](https://codegrowthalive.com)
