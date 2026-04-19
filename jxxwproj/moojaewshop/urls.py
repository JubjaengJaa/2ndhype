# moojaewshop/urls.py
from django.urls import path
from . import views
from django.contrib.auth.views import LogoutView

urlpatterns = [
    path('', views.Showpages, name='Showpage'), 
    path('showpage/', views.Showpages, name='showpage'),
    path('register/', views.register, name='register'),
    path('login/', views.my_login_view, name='login'),
    path('logout/', LogoutView.as_view(next_page="/"), name='logout'),
    path('search/', views.search_products, name='search_products'),
    path('add-product/', views.add_product, name='add_product'),
    path('delete/<int:pk>/', views.delete_product, name='delete_product'),
    path('product/<int:pk>/', views.product_detail, name='product_detail'),
    path('profile/', views.profile_view, name='Userprofile'),  # ชื่อ URL ให้ตรงกับ template
    path('get_product_data/<int:pk>/', views.get_product_data, name='get_product_data'),
    path('update_product/<int:pk>/', views.update_product, name='update_product'),
    path('random/', views.Showpages, {'shuffle_mode': True}, name='Showpage_random'),

]
