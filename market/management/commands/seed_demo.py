from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model

from market.models import Category, Product, Shop


class Command(BaseCommand):
    help = "Ajoute quelques categories et produits de demonstration."

    def handle(self, *args, **options):
        User = get_user_model()
        owner, _ = User.objects.get_or_create(
            username="vendeur_demo",
            defaults={"email": "vendeur@sokoletu.local"},
        )

        shops = {
            "tech-plus": {
                "name": "Tech Plus",
                "description": "Telephones, laptops et accessoires pour usage quotidien.",
                "phone": "+260 970 000 001",
            },
            "maison-market": {
                "name": "Maison Market",
                "description": "Articles utiles pour la maison et petits equipements.",
                "phone": "+260 970 000 002",
            },
        }
        shop_objects = {}
        for slug, data in shops.items():
            shop_objects[slug], _ = Shop.objects.get_or_create(
                slug=slug,
                defaults={"owner": owner, **data},
            )

        categories = {
            "telephones": "Telephones",
            "ordinateurs": "Ordinateurs",
            "accessoires": "Accessoires",
            "maison": "Maison",
        }
        category_objects = {}
        for slug, name in categories.items():
            category_objects[slug], _ = Category.objects.get_or_create(
                slug=slug,
                defaults={"name": name},
            )

        products = [
            {
                "shop": shop_objects["tech-plus"],
                "category": category_objects["telephones"],
                "name": "Samsung Galaxy A15",
                "model": "A15",
                "price": "4250.00",
                "currency": Product.CURRENCY_USD,
                "stock_quantity": 12,
                "description": "Smartphone Android fiable avec grand ecran, bonne autonomie et stockage confortable pour usage quotidien.",
            },
            {
                "shop": shop_objects["tech-plus"],
                "category": category_objects["telephones"],
                "name": "iPhone 12 reconditionne",
                "model": "iPhone 12",
                "price": "310.00",
                "currency": Product.CURRENCY_USD,
                "stock_quantity": 4,
                "description": "Telephone premium reconditionne, ideal pour photo, video et applications professionnelles.",
            },
            {
                "shop": shop_objects["tech-plus"],
                "category": category_objects["ordinateurs"],
                "name": "HP EliteBook 840 G6",
                "model": "840 G6",
                "price": "420.00",
                "currency": Product.CURRENCY_USD,
                "stock_quantity": 6,
                "description": "Laptop professionnel compact avec clavier confortable, SSD rapide et chassis solide.",
            },
            {
                "shop": shop_objects["tech-plus"],
                "category": category_objects["accessoires"],
                "name": "Ecouteurs Bluetooth Pro",
                "model": "BT-Pro",
                "price": "450.00",
                "currency": Product.CURRENCY_USD,
                "stock_quantity": 30,
                "description": "Ecouteurs sans fil avec boitier de charge, controles tactiles et son clair.",
            },
            {
                "shop": shop_objects["maison-market"],
                "category": category_objects["maison"],
                "name": "Blender 1.5L",
                "model": "BL-1500",
                "price": "650.00",
                "currency": Product.CURRENCY_USD,
                "stock_quantity": 10,
                "description": "Blender pratique pour jus et preparation cuisine, avec bol resistant et plusieurs vitesses.",
            },
        ]

        created = 0
        for data in products:
            product, was_created = Product.objects.get_or_create(
                name=data["name"],
                defaults=data,
            )
            if not was_created:
                for field, value in data.items():
                    setattr(product, field, value)
                product.is_available = data["stock_quantity"] > 0
                product.save()
            created += int(was_created)

        self.stdout.write(self.style.SUCCESS(f"Demo prete: {created} nouveau(x) produit(s)."))
