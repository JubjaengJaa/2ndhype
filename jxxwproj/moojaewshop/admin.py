from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import User , Product , Collection 
from .models import ProductImage

# Register your models here.
admin.site.register(User,UserAdmin)
admin.site.register(Product)
admin.site.register(Collection)
admin.site.register(ProductImage)