from django.core.cache import cache
from django.db.models.signals import post_delete, post_save
from django.dispatch import receiver
from .models import Category, Product


@receiver([post_save, post_delete], sender=Category)
@receiver([post_save, post_delete], sender=Product)
def invalidate_shop_cache(**kwargs):
    cache.delete("root_categories")
    cache.delete("featured_products")