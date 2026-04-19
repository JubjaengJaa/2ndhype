from django.shortcuts import render, redirect
from django.contrib.auth.views import LoginView
from .forms import RegisterForm
from django.contrib.auth.forms import AuthenticationForm
from django.contrib.auth import login
from django.db.models import Q, Avg
from .models import User , Product , Collection ,  ProductImage
import random
from django.core.files.storage import FileSystemStorage
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404
from django.http import HttpResponseForbidden
from .models import Collection
from decimal import Decimal
from .forms import AddProductForm

from django.db.models import Avg, Q

from rank_bm25 import BM25Okapi  # สำหรับการค้นหาแบบ BM25
from fuzzywuzzy import fuzz      # สำหรับการค้นหาแบบ Fuzzy Matching

from rank_bm25 import BM25Okapi  # สำหรับการค้นหาแบบ BM25
from fuzzywuzzy import fuzz      # สำหรับการค้นหาแบบ Fuzzy Matching
from django.http import JsonResponse
from django.contrib import messages
from functools import reduce
import operator

# ตั้งค่าเกณฑ์ความเกี่ยวข้อง
RELEVANCE_THRESHOLD = 0.1 

# กำหนดน้ำหนักให้กับปัจจัย Ranking
WEIGHT_BM25 = 0.5       # ความเกี่ยวข้องของคำ
WEIGHT_FUZZY = 0.3      # ความทนทานต่อการพิมพ์ผิด
WEIGHT_POPULARITY = 0.2 # ความนิยมของสินค้า (ยอดวิว)

def Showpages(request,shuffle_mode=False):
    #  รับค่าพารามิเตอร์จาก URL 
    query = request.GET.get('query', '').strip()
    sort = request.GET.get('sort', '')
    collection_id = request.GET.get('collection', '')
    brand = request.GET.get('brand', '')
    price_min = request.GET.get('price_min', '')
    price_max = request.GET.get('price_max', '')

    # กรองข้อมูลเบื้องต้นผ่าน Database (Filtering) ---
    queryset = Product.objects.all()

    if collection_id:
        queryset = queryset.filter(collection__id=collection_id)
    
    if brand:
        queryset = queryset.filter(brand=brand)

    try:
        if price_min:
            queryset = queryset.filter(price__gte=float(price_min))
        if price_max:
            queryset = queryset.filter(price__lte=float(price_max))
    except (ValueError, TypeError):
        pass

    # การค้นหาและจัดเรียง (Search & Ranking/Sorting)
    if query:
        # ค้นหาแบบกว้าง หาสินค้าทั้งหมดที่มีคำค้นหาอยู่ภายใน
    
        filtered_queryset = queryset.filter(
            Q(name__icontains=query) |
            Q(color__icontains=query) |
            Q(description__icontains=query) |
            Q(description__icontains=query) |
            Q(brand__icontains=query)
        )
        search_results = list(filtered_queryset)

        #จัดอันดับผลลัพธ์ถ้าเจอ
        if search_results:
            docs = [
                f"{p.name} {p.description} {p.brand}" for p in search_results
            ]

            # คำนวณคะแนน BM25
            tokenized_docs = [doc.split() for doc in docs]
            bm25 = BM25Okapi(tokenized_docs)
            query_tokens = query.lower().split()
            bm25_scores = bm25.get_scores(query_tokens)

            # คำนวณคะแนน Fuzzy Matching
            fuzzy_scores = [
                (fuzz.token_set_ratio(query.lower(), doc.lower()) / 100.0) for doc in docs
            ]

            # รวมคะแนนโดยใช้น้ำหนักที่กำหนดไว้
            final_scores = [
                (bm * WEIGHT_BM25) + (fz * WEIGHT_FUZZY)
                for bm, fz in zip(bm25_scores, fuzzy_scores)
            ]
            
            # จับคู่สินค้ากับคะแนน แล้วจัดเรียงจากคะแนนมากไปน้อย
            ranked_results = sorted(
                zip(search_results, final_scores), 
                key=lambda x: x[1], 
                reverse=True
            )
            
            # ดึงเฉพาะรายการสินค้าที่จัดเรียงแล้วออกมา
            products = [p for p, score in ranked_results]
        else:
            products = []
    else:
        # ถ้าไม่มีการค้นหา ให้ใช้การจัดเรียงแบบเดิม
        if sort == 'price_desc':
            queryset = queryset.order_by('-price')
        elif sort == 'price_asc':
            queryset = queryset.order_by('price')
        else: # ค่า default หรือ newest
            queryset = queryset.order_by('-id')
        
        products = list(queryset)
    
    if shuffle_mode and not query and not sort:
        if len(products) > 3:
            # แยก 3 รายการแรกที่เป็นสินค้าใหม่ล่าสุดออกมา
            latest_products = products[:3]
            # นำรายการที่เหลือมาสุ่ม
            remaining_products = products[3:]
            random.shuffle(remaining_products)
            # รวมรายการล่าสุดกับรายการที่สุ่มแล้วเข้าด้วยกัน
            products = latest_products + remaining_products


    # คำนวณราคากลาง (Price Comparison Logic)
    avg_prices_data = Collection.objects.annotate(avg_price=Avg('products__price'))
    avg_price_map = {
        collection.id: collection.avg_price 
        for collection in avg_prices_data if collection.avg_price is not None
    }
    
    for product in products:
        if product.collection and product.collection.id in avg_price_map:
            avg_price = avg_price_map[product.collection.id]
            if avg_price and avg_price > 0:
                price_diff = product.price - avg_price
                product.price_percentage_diff = round((price_diff / avg_price) * 100, 2)
            else:
                product.price_percentage_diff = 0
        else:
            product.price_percentage_diff = None

    # สร้าง Context และ Render Template
    context = {
        'products': products,
        'collections': Collection.objects.all(),
        'brands': Product.objects.values_list('brand', flat=True).distinct(), 
        'query': query,
        'sort': sort,
        'selected_collection': collection_id,
        'selected_brand': brand,
        'price_min': price_min,
        'price_max': price_max,
    }
    
    return render(request, 'Showpage.html', context)

def register(request):
    if request.method == "POST":
        form = RegisterForm(request.POST)
        if form.is_valid():
            form.save()
            return redirect("login")
    else:
        form = RegisterForm()
    return render(request, "register.html", {"form": form})

def my_login_view(request):
    form = AuthenticationForm(request, data=request.POST or None)
    if request.method == "POST" and form.is_valid():
        login(request, form.get_user())
        return redirect("showpage")  
    return render(request, "login.html", {"form": form})  

def home(request):
    sort = request.GET.get('sort', '')
    products = Product.objects.all()

    if sort == 'price_desc':
        products = products.order_by('-price')
    elif sort == 'price_asc':
        products = products.order_by('price')
    elif sort == 'quantity_desc':
        products = products.order_by('-quantity')
    elif sort == 'views_asc':
        products = products.order_by('views')
    elif sort == 'views_desc':
        products = products.order_by('-views')
    else:
        products = products.order_by('-id')  

    return render(request, 'home.html', {'products': products, 'sort': sort})


def search_products(request):
    query = request.GET.get('query', '')
    products = Product.objects.all()
    if query:
        products = products.filter(
            Q(name__icontains=query) |
            Q(description__icontains=query) |
            Q(brand__icontains=query)
        )
    return render(request, 'search_results.html', {'products': products, 'query': query})

@login_required
def add_product(request):
    if request.method == 'POST':
        # สร้าง instance ของฟอร์มจากข้อมูลที่ส่งมา
        form = AddProductForm(request.POST, request.FILES)
        
        # ตรวจสอบว่าข้อมูลถูกต้องหรือไม่
        if form.is_valid():
            # บันทึกข้อมูลลง DB ชั่วคราว (ยังไม่ commit)
            new_product = form.save(commit=False)
            
            # กำหนดให้ owner ของสินค้าคือ user ที่ login อยู่
            new_product.owner = request.user
            
            # บันทึกข้อมูลลงฐานข้อมูลจริงๆ
            new_product.save()
            
            # --- จุดสำคัญที่แก้ไข ---
            # Redirect ไปยังหน้า 'product_detail' ของสินค้าที่เพิ่งสร้างเสร็จ
            # โดยส่งแค่ pk (id) ของสินค้าไปเท่านั้น
            return redirect('Userprofile')
    
    # ถ้าไม่ใช่ POST request (เช่น การเปิดหน้าเว็บครั้งแรก)
    # ให้ส่งฟอร์มเปล่าๆ และข้อมูล collections ไปยังเทมเพลต
    else:
        form = AddProductForm()

    collections = Collection.objects.all()
  
    return render(request, 'Userprofile.html', {
        'form': form,
        'collections': collections
    })
@login_required
def delete_product(request, pk):
    product = get_object_or_404(Product, pk=pk)

    # ✅ ลบได้เฉพาะเจ้าของ
    if product.owner != request.user:
        return HttpResponseForbidden("❌ You are not allowed to delete this product.")

    product.delete()
    return redirect('Userprofile') 



def product_detail(request, pk):
    product = get_object_or_404(Product, id=pk)
    
    product.views += 1
    product.save(update_fields=["views"])

    similar_products = []
    if product:
        price_margin = product.price * Decimal('0.20')
        min_price = product.price - price_margin
        max_price = product.price + price_margin

        # [REVISED] เพิ่มเงื่อนไข Q(color=product.color) เข้าไป
        similar_products = Product.objects.filter(
            Q(collection=product.collection) 
        ).exclude(id=product.id).order_by('?')

    context = {
        "product": product,
        "similar_products": similar_products
    }
    
    return render(request, "product_detail.html", context)



def home_test(request):
    query = request.GET.get('query', '')
    photos = Photo.objects.all()

    if query:
        photos = photos.filter(
            titleicontains=query
        ) | photos.filter(
            ownerusername__icontains=query
        )

    # เปรียบเทียบราคา
    standard_price = 100  # สามารถเปลี่ยนเป็นราคามาตรฐานจริง ๆ
    for photo in photos:
        if standard_price:
            photo.price_diff_percent = ((photo.price - standard_price) / standard_price) * 100
        else:
            photo.price_diff_percent = None

    context = {
        'photos': photos,
        'query': query
    }
    return render(request, 'home_test.html', context)

@login_required
def profile_view(request):
    user = request.user
    
    # --- ส่วนที่เพิ่มเข้ามา ---
    # 1. รับค่า query และ collection_id จาก URL
    query = request.GET.get('query', '')
    collection_id = request.GET.get('collection', None)

    #เริ่มต้น QuerySet ด้วยการกรองเฉพาะสินค้าของ User ที่ login อยู่
    products = Product.objects.filter(owner=user)

    #  กรองข้อมูลตามคำค้นหา 
    if query:
        products = products.filter(
            Q(name__icontains=query) |
            Q(description__icontains=query) |
            Q(brand__icontains=query)
        )

    # กรองข้อมูลตาม Collection 
    if collection_id:
        products = products.filter(collection__id=collection_id)
    # --- สิ้นสุดส่วนที่เพิ่ม ---

    collections = Collection.objects.all()
    
    return render(request, 'UserProfile.html', {
        'user': user, 
        'products': products.order_by('-id'), # จัดเรียงให้สินค้าใหม่สุดขึ้นก่อนเสมอ
        'collections': collections,
        'selected_collection': collection_id, # ส่งค่าที่เลือกไปให้ Template ด้วย
        'query': query # ส่งค่า query กลับไปแสดงในช่องค้นหา
    })

@login_required
def get_product_data(request, pk):
    """
    View นี้ทำหน้าที่ดึงข้อมูลสินค้าแล้วส่งกลับไปเป็น JSON
    เพื่อให้ JavaScript นำไปใส่ในฟอร์ม Popup
    """
    try:
        product = Product.objects.get(pk=pk, owner=request.user)
        data = {
            'name': product.name,
            'color': product.color,
            'brand': product.brand,
            'size': product.size,
            'price': str(product.price),
            'quantity': product.quantity,
            'collection_id': product.collection.id if product.collection else '',
            'description': product.description,
            'condition': product.condition,
            'external_link': product.external_link or '', # เพิ่ม or '' ป้องกันค่า None
        }
        return JsonResponse(data)
    except Product.DoesNotExist:
        return JsonResponse({'error': 'Product not found'}, status=404)

@login_required
def update_product(request, pk):
    product = get_object_or_404(Product, pk=pk, owner=request.user)
    if request.method == 'POST':
        form = AddProductForm(request.POST, request.FILES, instance=product)
        if form.is_valid():
            form.save()
            # ✅ 2. เพิ่มข้อความแจ้งว่า "สำเร็จ"
            messages.success(request, f"อัปเดตข้อมูลสินค้า '{product.name}' เรียบร้อยแล้ว")
        else:
            # ✅ 3. เพิ่มข้อความแจ้ง "Error" พร้อมบอกสาเหตุ
            error_list = form.errors.as_ul()
            messages.error(request, f"เกิดข้อผิดพลาดในการอัปเดตสินค้า: {error_list}")
            
    return redirect('Userprofile')
