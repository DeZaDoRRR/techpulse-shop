from django.contrib import messages
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST
from shop.models import Product
from .cart import Cart
from .models import PromoCode


def cart_detail(request):
    cart = Cart(request)
    return render(request, "cart/detail.html", {"cart": cart})


@require_POST
def cart_add(request, product_id):
    cart = Cart(request)
    product = get_object_or_404(Product, id=product_id, is_available=True)

    try:
        quantity = max(1, int(request.POST.get("quantity", 1)))
    except (TypeError, ValueError):
        quantity = 1

    override = request.POST.get("override_quantity") in ("true", "1", "on")

    if product.stock <= 0:
        if request.headers.get("x-requested-with") == "XMLHttpRequest":
            return JsonResponse({"ok": False, "error": "Товар закінчився на складі"}, status=400)
        messages.error(request, "Товар закінчився на складі.")
        return redirect(product.get_absolute_url())

    cart.add(product=product, quantity=quantity, override_quantity=override)

    if request.headers.get("x-requested-with") == "XMLHttpRequest":
        return JsonResponse(
            {
                "ok": True,
                "cart_count": len(cart),
                "subtotal": str(cart.get_subtotal()),
                "total": str(cart.get_total_price()),
            }
        )

    messages.success(request, f"Додано до кошика: {product.name}")
    next_url = request.POST.get("next") or request.META.get("HTTP_REFERER") or "cart:detail"
    return redirect(next_url)


@require_POST
def cart_remove(request, product_id):
    cart = Cart(request)
    product = get_object_or_404(Product, id=product_id)
    cart.remove(product)
    messages.info(request, f"Видалено з кошика: {product.name}")
    return redirect("cart:detail")


@require_POST
def apply_promo(request):
    cart = Cart(request)
    code_raw = request.POST.get("code", "").strip().upper()
    if not code_raw:
        cart.set_promo_code(None)
        messages.info(request, "Промокод очищено.")
        return redirect("cart:detail")

    promo = PromoCode.objects.filter(code__iexact=code_raw).first()
    if promo and promo.is_valid_now():
        cart.set_promo_code(promo)
        messages.success(request, f"Застосовано промокод {promo.code} (-{promo.discount_percent}%).")
    else:
        cart.set_promo_code(None)
        messages.error(request, "Промокод недійсний або термін його дії завершився.")

    return redirect("cart:detail")