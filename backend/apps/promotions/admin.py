from django.contrib import admin
from .models import Coupon, CouponUsage, StoreConfig

admin.site.register(Coupon)
admin.site.register(CouponUsage)
admin.site.register(StoreConfig)
