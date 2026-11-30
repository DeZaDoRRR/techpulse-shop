from django.core.validators import FileExtensionValidator
from django.db import models
from django.urls import reverse
from django.utils.text import slugify


class Category(models.Model):
    name = models.CharField("Назва", max_length=120)
    slug = models.SlugField("Slug", max_length=140, unique=True, blank=True)
    parent = models.ForeignKey(
        "self",
        verbose_name="Батьківська категорія",
        on_delete=models.CASCADE,
        related_name="children",
        blank=True,
        null=True,
    )
    is_active = models.BooleanField("Активна", default=True)

    class Meta:
        verbose_name = "Категорія"
        verbose_name_plural = "Категорії"
        ordering = ["name"]

    def __str__(self):
        if self.parent:
            return f"{self.parent.name} → {self.name}"
        return self.name

    def get_children(self):
        return self.children.filter(is_active=True)

    def get_absolute_url(self):
        return reverse("shop:product_list_by_category", args=[self.slug])

    def save(self, *args, **kwargs):
        if not self.slug:
            base_slug = slugify(self.name) or "category"
            slug = base_slug
            counter = 1
            while Category.objects.filter(slug=slug).exclude(pk=self.pk).exists():
                slug = f"{base_slug}-{counter}"
                counter += 1
            self.slug = slug
        super().save(*args, **kwargs)


class Product(models.Model):
    category = models.ForeignKey(
        Category,
        verbose_name="Категорія",
        on_delete=models.PROTECT,
        related_name="products",
    )
    name = models.CharField("Назва товару", max_length=200, db_index=True)
    slug = models.SlugField("Slug", max_length=220, unique=True, blank=True)
    description = models.TextField("Опис", blank=True)
    price = models.DecimalField("Ціна", max_digits=10, decimal_places=2)
    stock = models.PositiveIntegerField("Залишок на складі", default=0)
    is_available = models.BooleanField("В наявності", default=True)
    is_featured = models.BooleanField("Хіт продажів", default=False, db_index=True)
    main_image = models.ImageField(
        "Головне фото",
        upload_to="products/%Y/%m/%d/",
        validators=[FileExtensionValidator(["jpg", "jpeg", "png", "webp"])],
        blank=True,
        null=True,
    )
    created_at = models.DateTimeField("Створено", auto_now_add=True)
    updated_at = models.DateTimeField("Оновлено", auto_now=True)

    class Meta:
        verbose_name = "Товар"
        verbose_name_plural = "Товари"
        ordering = ["-created_at"]

    def __str__(self):
        return self.name

    def get_absolute_url(self):
        return reverse("shop:product_detail", args=[self.pk, self.slug])

    def save(self, *args, **kwargs):
        if not self.slug:
            base_slug = slugify(self.name) or "product"
            slug = base_slug
            counter = 1
            while Product.objects.filter(slug=slug).exclude(pk=self.pk).exists():
                slug = f"{base_slug}-{counter}"
                counter += 1
            self.slug = slug
        super().save(*args, **kwargs)


class ProductImage(models.Model):
    product = models.ForeignKey(
        Product,
        verbose_name="Товар",
        on_delete=models.CASCADE,
        related_name="images",
    )
    image = models.ImageField(
        "Зображення",
        upload_to="products/gallery/%Y/%m/%d/",
        validators=[FileExtensionValidator(["jpg", "jpeg", "png", "webp"])],
    )
    alt_text = models.CharField("Alt текст", max_length=150, blank=True)

    class Meta:
        verbose_name = "Додаткове фото"
        verbose_name_plural = "Додаткові фото"

    def __str__(self):
        return f"Фото для {self.product.name}"