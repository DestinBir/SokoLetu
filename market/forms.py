from django import forms

from .models import Order, Product, ProductMessage, Shop


class OrderForm(forms.ModelForm):
    class Meta:
        model = Order
        fields = ["full_name", "phone", "address", "quantity", "payment_method", "notes"]
        widgets = {
            "full_name": forms.TextInput(attrs={"placeholder": "Votre nom complet"}),
            "phone": forms.TextInput(attrs={"placeholder": "+260 ..."}),
            "address": forms.TextInput(attrs={"placeholder": "Quartier, rue, repere"}),
            "quantity": forms.NumberInput(attrs={"min": 1}),
            "payment_method": forms.RadioSelect,
            "notes": forms.Textarea(
                attrs={
                    "rows": 3,
                    "placeholder": "Message pour la boutique: couleur, taille, livraison...",
                }
            ),
        }

    def clean_quantity(self):
        quantity = self.cleaned_data["quantity"]
        if quantity < 1:
            raise forms.ValidationError("La quantite doit etre au moins 1.")
        return quantity


class ProductSubmissionForm(forms.ModelForm):
    class Meta:
        model = Product
        fields = [
            "name",
            "model",
            "description",
            "price",
            "currency",
            "stock_quantity",
            "category",
            "shop",
            "submitted_by_name",
            "submitted_phone",
            "submitted_message",
            "image",
            "image_2",
            "image_3",
            "image_4",
            "image_5",
            "image_6",
        ]
        widgets = {
            "name": forms.TextInput(attrs={"placeholder": "Nom du produit"}),
            "model": forms.TextInput(attrs={"placeholder": "Modele ou reference"}),
            "description": forms.Textarea(attrs={"rows": 5, "placeholder": "Description detaillee"}),
            "price": forms.NumberInput(attrs={"min": 0, "step": "0.01"}),
            "stock_quantity": forms.NumberInput(attrs={"min": 0}),
            "shop": forms.Select(),
            "submitted_by_name": forms.TextInput(attrs={"placeholder": "Votre nom"}),
            "submitted_phone": forms.TextInput(attrs={"placeholder": "+260 ..."}),
            "submitted_message": forms.Textarea(
                attrs={
                    "rows": 3,
                    "placeholder": "Parlez-nous du produit, de l'etat, du prix souhaite...",
                }
            ),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["shop"].queryset = Shop.objects.filter(is_active=True)
        self.fields["shop"].required = False
        self.fields["shop"].empty_label = "Aucune boutique"
        self.fields["currency"].widget = forms.Select()

    def clean(self):
        cleaned_data = super().clean()
        if not any(cleaned_data.get(field) for field in ["image", "image_2", "image_3", "image_4", "image_5", "image_6"]):
            raise forms.ValidationError("Au moins une photo du produit est requise.")
        return cleaned_data


class ProductMessageForm(forms.ModelForm):
    class Meta:
        model = ProductMessage
        fields = ["body"]
        widgets = {
            "body": forms.Textarea(
                attrs={
                    "rows": 3,
                    "placeholder": "Posez une question ou donnez une precision sur le produit...",
                }
            )
        }
