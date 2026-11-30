from decimal import Decimal
from django.conf import settings
from shop.models import Product
from .models import PromoCode


class Cart:
    def __init__(self, request):
        self.session = request.session
        cart = self.session.get(settings.CART_SESSION_ID)
        if cart is None:
            cart = {}
            self.session[settings.CART_SESSION_ID] = cart
        self.cart = cart
        self.promo_code_id = self.session.get("promo_code_id")

    def add(self, product, quantity=1, override_quantity=False):
        product_id = str(product.id)
        quantity = max(1, int(quantity))
        max_stock = max(0, int(product.stock))

        if max_stock == 0:
            self.remove(product)
            return

        if product_id not in self.cart:
            self.cart[product_id] = {
                "quantity": min(quantity, max_stock),
                "price": str(product.price),
            }
        else:
            if override_quantity:
                new_qty = min(quantity, max_stock)
            else:
                new_qty = min(self.cart[product_id]["quantity"] + quantity, max_stock)
            self.cart[product_id]["quantity"] = new_qty
            self.cart[product_id]["price"] = str(product.price)

        self.save()

    def remove(self, product):
        product_id = str(product.id)
        if product_id in self.cart:
            del self.cart[product_id]
            self.save()

    def clear(self):
        if settings.CART_SESSION_ID in self.session:
            del self.session[settings.CART_SESSION_ID]
        if "promo_code_id" in self.session:
            del self.session["promo_code_id"]
        self.cart = {}
        self.promo_code_id = None
        self.session.modified = True

    def set_promo_code(self, promo_code):
        if promo_code:
            self.session["promo_code_id"] = promo_code.id
            self.promo_code_id = promo_code.id
        else:
            self.session.pop("promo_code_id", None)
            self.promo_code_id = None
        self.session.modified = True

    @property
    def promo_code(self):
        if not self.promo_code_id:
            return None
        promo = PromoCode.objects.filter(pk=self.promo_code_id).first()
        if promo and promo.is_valid_now():
            return promo
        self.set_promo_code(None)
        return None

    def save(self):
        self.session[settings.CART_SESSION_ID] = self.cart
        self.session.modified = True

    def __iter__(self):
        product_ids = [int(pid) for pid in self.cart.keys()]
        products = Product.objects.filter(id__in=product_ids, is_available=True).select_related("category")
        product_map = {p.id: p for p in products}

        stale_ids = []
        for pid_str, item in self.cart.items():
            pid = int(pid_str)
            product = product_map.get(pid)
            if not product or product.stock <= 0:
                stale_ids.append(pid_str)
                continue

            qty = min(item["quantity"], product.stock)
            if qty != item["quantity"]:
                item["quantity"] = qty
                self.save()

            price = Decimal(str(product.price))
            yield {
                "product": product,
                "price": price,
                "quantity": qty,
                "total_price": price * qty,
            }

        if stale_ids:
            for pid_str in stale_ids:
                del self.cart[pid_str]
            self.save()

    def __len__(self):
        return sum(item["quantity"] for item in self.cart.values())

    def get_subtotal(self):
        return sum((Decimal(str(item["price"])) * item["quantity"] for item in self.cart.values()), Decimal("0.00"))

    def get_discount_amount(self):
        promo = self.promo_code
        if not promo:
            return Decimal("0.00")
        subtotal = self.get_subtotal()
        discount = (subtotal * Decimal(promo.discount_percent)) / Decimal("100")
        return discount.quantize(Decimal("0.01"))

    def get_total_price(self):
        total = self.get_subtotal() - self.get_discount_amount()
        return max(total, Decimal("0.00"))