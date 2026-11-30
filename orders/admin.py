from django.contrib import admin
from .models import Order, OrderItem


class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0
    readonly_fields = ["product", "product_name", "price", "quantity", "line_total"]
    can_delete = False

    def line_total(self, obj):
        return obj.get_total_price()

    line_total.short_description = "Сума"


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ["id", "user", "full_name", "status", "promo_code", "discount_amount", "total_price", "created_at"]
    list_filter = ["status", "created_at"]
    list_editable = ["status"]
    search_fields = ["id", "user__username", "full_name", "email", "phone"]
    readonly_fields = ["promo_code", "discount_amount", "total_price", "created_at", "updated_at"]
    inlines = [OrderItemInline]