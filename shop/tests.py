from decimal import Decimal
from django.test import TestCase
from django.urls import reverse
from .models import Category, Product


class ShopTests(TestCase):
    def setUp(self):
        self.cat = Category.objects.create(name="Смартфони")
        self.product = Product.objects.create(
            category=self.cat,
            name="Test Phone X",
            price=Decimal("499.00"),
            stock=5,
            is_featured=True,
        )

    def test_slug_generated_uniquely(self):
        p2 = Product.objects.create(
            category=self.cat,
            name="Test Phone X",
            price=Decimal("599.00"),
            stock=3,
        )
        self.assertEqual(self.product.slug, "test-phone-x")
        self.assertNotEqual(self.product.slug, p2.slug)

    def test_home_and_catalog_views(self):
        r_home = self.client.get(reverse("shop:home"))
        self.assertEqual(r_home.status_code, 200)
        r_cat = self.client.get(reverse("shop:product_list"))
        self.assertEqual(r_cat.status_code, 200)
        self.assertContains(r_cat, "Test Phone X")