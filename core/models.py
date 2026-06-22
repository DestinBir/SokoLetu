from django.conf import settings
from django.db import models
from django.db.models.signals import post_save
from django.dispatch import receiver


class Profile(models.Model):
    ROLE_ADMIN = "admin"
    ROLE_OWNER = "owner"
    ROLE_CUSTOMER = "customer"
    ROLE_CHOICES = [
        (ROLE_ADMIN, "Admin"),
        (ROLE_OWNER, "Proprietaire"),
        (ROLE_CUSTOMER, "Client"),
    ]

    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="profile")
    avatar = models.ImageField("photo de profil", upload_to="avatars/", blank=True)
    phone = models.CharField("telephone", max_length=40, blank=True)
    address = models.CharField("adresse", max_length=255, blank=True)
    bio = models.TextField("biographie", blank=True, max_length=500)
    role = models.CharField("role", max_length=20, choices=ROLE_CHOICES, default=ROLE_CUSTOMER)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "profil"
        verbose_name_plural = "profils"

    def __str__(self):
        return f"Profil de {self.user.username}"

    def is_admin(self):
        return self.role == self.ROLE_ADMIN

    def is_owner(self):
        return self.role == self.ROLE_OWNER

    def is_customer(self):
        return self.role == self.ROLE_CUSTOMER

    def can_manage_shop(self):
        return self.role in (self.ROLE_ADMIN, self.ROLE_OWNER)


@receiver(post_save, sender=settings.AUTH_USER_MODEL)
def create_or_user_profile(sender, instance, **kwargs):
    profile, created = Profile.objects.get_or_create(user=instance)
    if created and instance.is_staff:
        profile.role = Profile.ROLE_ADMIN
        profile.save()
