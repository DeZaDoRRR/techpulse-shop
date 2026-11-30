from django.core.cache import cache
from .models import Category, Product


def shop_context(request):
    root_categories = cache.get("root_categories")
    if root_categories is None:
        root_categories = list(
            Category.objects.filter(parent__isnull=True, is_active=True).prefetch_related("children")
        )
        cache.set("root_categories", root_categories, timeout=300)

    recently_viewed_ids = request.session.get("recently_viewed", [])
    recently_viewed = []
    if recently_viewed_ids:
        qs = Product.objects.filter(id__in=recently_viewed_ids, is_available=True).select_related("category")
        by_id = {p.id: p for p in qs}
        recently_viewed = [by_id[pid] for pid in recently_viewed_ids if pid in by_id][:10]

    return {
        "root_categories": root_categories,
        "recently_viewed": recently_viewed,
    }