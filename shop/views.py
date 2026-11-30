from django.core.cache import cache
from django.core.paginator import EmptyPage, PageNotAnInteger, Paginator
from django.db.models import Q
from django.shortcuts import get_object_or_404, render
from .models import Category, Product


def home(request):
    featured_products = cache.get("featured_products")
    if featured_products is None:
        featured_products = list(
            Product.objects.filter(is_available=True, is_featured=True)
            .select_related("category")
            .prefetch_related("images")[:8]
        )
        cache.set("featured_products", featured_products, timeout=300)

    latest_products = (
        Product.objects.filter(is_available=True)
        .select_related("category")
        .prefetch_related("images")[:8]
    )
    return render(
        request,
        "shop/home.html",
        {
            "featured_products": featured_products,
            "latest_products": latest_products,
        },
    )


def product_list(request, category_slug=None):
    category = None
    queryset = (
        Product.objects.filter(is_available=True)
        .select_related("category")
        .prefetch_related("images")
    )

    if category_slug:
        category = get_object_or_404(Category, slug=category_slug, is_active=True)
        child_ids = list(category.children.filter(is_active=True).values_list("id", flat=True))
        queryset = queryset.filter(Q(category=category) | Q(category_id__in=child_ids))

    q = request.GET.get("q", "").strip()
    if q:
        queryset = queryset.filter(Q(name__icontains=q) | Q(description__icontains=q))

    sort = request.GET.get("sort", "newest")
    sort_map = {
        "price_asc": "price",
        "price_desc": "-price",
        "name": "name",
        "newest": "-created_at",
    }
    queryset = queryset.order_by(sort_map.get(sort, "-created_at"))

    paginator = Paginator(queryset, 12)
    page_num = request.GET.get("page", 1)
    try:
        products = paginator.page(page_num)
    except PageNotAnInteger:
        products = paginator.page(1)
    except EmptyPage:
        products = paginator.page(paginator.num_pages)

    return render(
        request,
        "shop/product_list.html",
        {
            "category": category,
            "products": products,
            "q": q,
            "sort": sort,
        },
    )


def product_detail(request, pk, slug):
    product = get_object_or_404(
        Product.objects.select_related("category").prefetch_related("images"),
        pk=pk,
        slug=slug,
        is_available=True,
    )

    viewed = request.session.get("recently_viewed", [])
    if product.id in viewed:
        viewed.remove(product.id)
    viewed.insert(0, product.id)
    request.session["recently_viewed"] = viewed[:10]
    request.session.modified = True

    related = (
        Product.objects.filter(category=product.category, is_available=True)
        .exclude(pk=product.pk)
        .select_related("category")[:4]
    )

    return render(
        request,
        "shop/product_detail.html",
        {
            "product": product,
            "related_products": related,
        },
    )