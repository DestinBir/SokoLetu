from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from django.utils.text import slugify

from market.models import Category, Product, Shop


class Command(BaseCommand):
    help = "Cree les categories en francais et une dizaine de produits de demonstration."

    def handle(self, *args, **options):
        User = get_user_model()
        admin, _ = User.objects.get_or_create(
            username="admin",
            defaults={"email": "admin@sokoletu.local", "is_staff": True},
        )

        categories_data = [
            "Alimentation",
            "Électronique",
            "Mode & Vetements",
            "Maison & Decoration",
            "Sante & Beaute",
            "Sports & Loisirs",
            "Livres & Papeterie",
            "Jouets & Jeux",
            "Automobile & Moto",
            "Services",
        ]

        categories = {}
        for name in categories_data:
            slug = slugify(name)
            cat, _ = Category.objects.get_or_create(slug=slug, defaults={"name": name})
            categories[name] = cat
            if _:
                self.stdout.write(f"  + Categorie creee: {name}")

        products_data = [
            {
                "name": "Huile de palme rouge 1L",
                "category": "Alimentation",
                "price": "8.50",
                "stock_quantity": 50,
                "description": "Huile de palme rouge pure, ideale pour la cuisine congolaise. Conditionnee en bouteille de 1 litre.",
            },
            {
                "name": "Farine de manioc 5kg",
                "category": "Alimentation",
                "price": "12.00",
                "stock_quantity": 30,
                "description": "Farine de manioc fine et pure, parfaite pour preparer la chikwangue et le fufu. Sac de 5 kg.",
            },
            {
                "name": "Smartphone Tecno Spark 20",
                "category": "Électronique",
                "price": "285.00",
                "stock_quantity": 15,
                "description": "Smartphone 4G avec ecran 6.6 pouces, batterie 5000mAh et appareil photo 50MP. Dual SIM.",
            },
            {
                "name": "Casque Bluetooth sans fil",
                "category": "Électronique",
                "price": "45.00",
                "stock_quantity": 25,
                "description": "Casque audio sans fil avec reduction de bruit, autonomie de 20 heures et confort optimal.",
            },
            {
                "name": "Pagne wax traditionnel",
                "category": "Mode & Vetements",
                "price": "18.00",
                "stock_quantity": 40,
                "description": "Pagne wax haut de gamme aux motifs traditionnels congolais. 6 yards. Parfait pour les ceremonies.",
            },
            {
                "name": "Ensemble bazin riche homme",
                "category": "Mode & Vetements",
                "price": "95.00",
                "stock_quantity": 10,
                "description": "Ensemble bazin riche compose d'une chemise et d'un pantalon. Taille M-L. Fait main.",
            },
            {
                "name": "Set de casseroles 5 pieces",
                "category": "Maison & Decoration",
                "price": "65.00",
                "stock_quantity": 20,
                "description": "Set de 5 casseroles en acier inoxydable avec couvercles. Anti-adhesives, compatibles toutes cuissons.",
            },
            {
                "name": "Savon noir artisanal 500g",
                "category": "Sante & Beaute",
                "price": "6.50",
                "stock_quantity": 60,
                "description": "Savon noir traditionnel a base de cendres vegetales et d'huile de palme. Nettoie et nourrit la peau.",
            },
            {
                "name": "Ballon de football taille 5",
                "category": "Sports & Loisirs",
                "price": "22.00",
                "stock_quantity": 35,
                "description": "Ballon de football officiel taille 5. En cuir synthetique resistant, coutures renforcees.",
            },
            {
                "name": "Cahier 200 pages grand format",
                "category": "Livres & Papeterie",
                "price": "4.50",
                "stock_quantity": 100,
                "description": "Cahier grand format (A4) 200 pages, papier lignepremium. Couverture cartonnee.",
            },
        ]

        shop, _ = Shop.objects.get_or_create(
            slug="boutique-demo",
            defaults={
                "name": "Boutique Demo",
                "owner": admin,
                "description": "Boutique de demonstration SokoLetu.",
                "phone": "+243 800 000 000",
            },
        )

        created = 0
        for data in products_data:
            category = categories[data["category"]]
            product_defaults = {
                "shop": shop,
                "category": category,
                "model": slugify(data["name"]),
                "price": data["price"],
                "currency": Product.CURRENCY_USD,
                "stock_quantity": data["stock_quantity"],
                "description": data["description"],
            }
            product, was_created = Product.objects.get_or_create(
                name=data["name"],
                defaults=product_defaults,
            )
            if was_created:
                created += 1
                self.stdout.write(f"  + Produit cree: {data['name']}")
            else:
                for field, value in product_defaults.items():
                    setattr(product, field, value)
                product.is_available = product.stock_quantity > 0
                product.save()

        self.stdout.write(self.style.SUCCESS(f"\nTermine: {len(categories)} categories, {created} nouveau(x) produit(s)."))
