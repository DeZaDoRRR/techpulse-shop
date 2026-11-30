from decimal import Decimal
from django.conf import settings
from django.db import models
from shop.models import Product


class Order(models.Model):
    STATUS_PENDING = "pending"
    STATUS_PAID = "paid"
    STATUS_SHIPPED = "shipped"
    STATUS_COMPLETED = "completed"
    STATUS_CANCELED = "canceled"

    STATUS_CHOICES = [
        (STATUS_PENDING, "Очікує підтвердження"),
        (STATUS_PAID, "Оплачено"),
        (STATUS_SHIPPED, "Відправлено"),
        (STATUS_COMPLETED, "Виконано"),
        (STATUS_CANCELED, "Скасовано"),
    ]

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        verbose_name="Користувач",
        on_delete=models.CASCADE,
        related_name="orders",
    )
    full_name = models.CharField("ПІБ отримувача", max_length=150)
    email = models.EmailField("Email")
    phone = models.CharField("Телефон", max_length=20)
    city = models.CharField("Місто", max_length=100)
    street = models.CharField("Вулиця, будинок, квартира", max_length=200)
    postal_code = models.CharField("Поштовий індекс", max_length=20)
    comment = models.TextField("Коментар до замовлення", blank=True)

    promo_code = models.CharField("Промокод", max_length=32, blank=True)
    discount_amount = models.DecimalField("Сума знижки", max_digits=10, decimal_places=2, default=Decimal("0.00"))
    total_price = models.DecimalField("Разом до сплати", max_digits=10, decimal_places=2, default=Decimal("0.00"))

    status = models.CharField("Статус", max_length=20, choices=STATUS_CHOICES, default=STATUS_PENDING)
    created_at = models.DateTimeField("Створено", auto_now_add=True)
    updated_at = models.DateTimeField("Оновлено", auto_now=True)

    class Meta:
        verbose_name = "Замовлення"
        verbose_name_plural = "Замовлення"
        ordering = ["-created_at"]

    def __str__(self):
        return f"Замовлення #{self.pk} ({self.user.username})"

    def can_cancel(self):
        return self.status in (self.STATUS_PENDING, self.STATUS_PAID)


class OrderItem(models.Model):
    order = models.ForeignKey(
        Order,
        verbose_name="Замовлення",
        on_delete=models.CASCADE,
        related_name="items",
    )
    product = models.ForeignKey(
        Product,
        verbose_name="Товар",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="order_items",
    )
    product_name = models.CharField("Назва товару", max_length=200)
    price = models.DecimalField("Ціна за одиницю", max_digits=10, decimal_places=2)
    quantity = models.PositiveIntegerField("Кількість", default=1)

    class Meta:
        verbose_name = "Позиція замовлення"
        verbose_name_plural = "Позиції замовлення"

    def __str__(self):
        return f"{self.product_name} x{self.quantity}"

    def get_total_price(self):
        return self.price * self.quantity