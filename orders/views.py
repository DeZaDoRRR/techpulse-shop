from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.mail import send_mail
from django.db import transaction
from django.db.models import F
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST
from accounts.models import UserProfile
from cart.cart import Cart
from shop.models import Product
from .forms import OrderCreateForm
from .models import Order, OrderItem


@login_required
def checkout(request):
    cart = Cart(request)
    items = list(cart)
    if not items:
        messages.warning(request, "Ваш кошик порожній.")
        return redirect("shop:product_list")

    profile, _ = UserProfile.objects.get_or_create(user=request.user)
    initial_data = {
        "full_name": request.user.get_full_name() or request.user.username,
        "email": request.user.email,
        "phone": request.user.phone,
        "city": profile.city,
        "street": profile.street,
        "postal_code": profile.postal_code,
    }

    if request.method == "POST":
        form = OrderCreateForm(request.POST)
        if form.is_valid():
            promo = cart.promo_code
            subtotal = cart.get_subtotal()
            discount = cart.get_discount_amount()
            total = cart.get_total_price()

            try:
                with transaction.atomic():
                    order = form.save(commit=False)
                    order.user = request.user
                    order.promo_code = promo.code if promo else ""
                    order.discount_amount = discount
                    order.total_price = total
                    order.save()

                    for item in items:
                        product = item["product"]
                        qty = item["quantity"]
                        updated = Product.objects.filter(
                            pk=product.pk,
                            is_available=True,
                            stock__gte=qty,
                        ).update(stock=F("stock") - qty)
                        if not updated:
                            raise ValueError(f"Недостатньо товару «{product.name}» на складі.")

                        OrderItem.objects.create(
                            order=order,
                            product=product,
                            product_name=product.name,
                            price=item["price"],
                            quantity=qty,
                        )
            except ValueError as exc:
                messages.error(request, str(exc))
                return redirect("cart:detail")

            cart.clear()

            send_mail(
                subject=f"Підтвердження замовлення #{order.pk} — TechPulse",
                message=(
                    f"Вітаємо, {order.full_name}!\n"
                    f"Ваше замовлення #{order.pk} створено.\n"
                    f"Сума до сплати: {order.total_price} грн.\n"
                    f"Адреса доставки: {order.city}, {order.street}, {order.postal_code}."
                ),
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[order.email],
                fail_silently=True,
            )

            return redirect("orders:success", order_id=order.pk)
    else:
        form = OrderCreateForm(initial=initial_data)

    return render(
        request,
        "orders/checkout.html",
        {
            "form": form,
            "cart": cart,
            "items": items,
        },
    )


@login_required
def order_success(request, order_id):
    order = get_object_or_404(Order, pk=order_id, user=request.user)
    return render(request, "orders/order_success.html", {"order": order})


@login_required
def order_list(request):
    orders = Order.objects.filter(user=request.user).prefetch_related("items")
    return render(request, "orders/order_list.html", {"orders": orders})


@login_required
def order_detail(request, order_id):
    order = get_object_or_404(
        Order.objects.prefetch_related("items__product"),
        pk=order_id,
        user=request.user,
    )
    return render(request, "orders/order_detail.html", {"order": order})


@login_required
@require_POST
def order_cancel(request, order_id):
    order = get_object_or_404(Order.objects.prefetch_related("items__product"), pk=order_id, user=request.user)
    if not order.can_cancel():
        messages.error(request, "Це замовлення вже неможливо скасувати.")
        return redirect("orders:detail", order_id=order.pk)

    with transaction.atomic():
        order.status = Order.STATUS_CANCELED
        order.save(update_fields=["status", "updated_at"])
        for item in order.items.all():
            if item.product_id:
                Product.objects.filter(pk=item.product_id).update(stock=F("stock") + item.quantity)

    messages.success(request, f"Замовлення #{order.pk} скасовано.")
    return redirect("orders:detail", order_id=order.pk)