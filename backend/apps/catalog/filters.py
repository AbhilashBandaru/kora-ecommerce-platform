import django_filters
from django.db.models import Q
from .models import Product


class ProductFilter(django_filters.FilterSet):
    category = django_filters.CharFilter(method="filter_category")
    min_price = django_filters.NumberFilter(field_name="base_price", lookup_expr="gte")
    max_price = django_filters.NumberFilter(field_name="base_price", lookup_expr="lte")
    min_rating = django_filters.NumberFilter(field_name="average_rating", lookup_expr="gte")
    brand = django_filters.CharFilter(field_name="brand", lookup_expr="iexact")
    in_stock = django_filters.BooleanFilter(method="filter_in_stock")
    featured = django_filters.BooleanFilter(field_name="is_featured")
    new_arrival = django_filters.BooleanFilter(field_name="is_new_arrival")
    bestseller = django_filters.BooleanFilter(field_name="is_bestseller")

    class Meta:
        model = Product
        fields = ["category", "min_price", "max_price", "min_rating", "brand", "in_stock"]

    def filter_category(self, queryset, name, value):
        return queryset.filter(
            Q(category__slug=value) | Q(category__parent__slug=value)
        )

    def filter_in_stock(self, queryset, name, value):
        if value:
            return queryset.filter(
                variants__is_active=True,
                variants__inventory__quantity_on_hand__gt=0,
            ).distinct()
        return queryset
