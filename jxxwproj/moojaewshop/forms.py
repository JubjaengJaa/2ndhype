from django import forms
from django.shortcuts import render, redirect
from django.contrib.auth.forms import UserCreationForm
from .models import User , Product

from django.contrib.auth.forms import UserCreationForm
from .models import User

class RegisterForm(UserCreationForm):
    class Meta:
        model = User
        fields = [
            'username',
            'firstname',
            'lastname',
            'email',      # ต้องมีคอมม่า
            'password1',
            'password2'
        ]
def register_view(request):
    if request.method == "POST":
        form = RegisterForm(request.POST)  
        if form.is_valid():
            form.save()
            return redirect("login")
    else:
        form = RegisterForm()              
    return render(request, "register.html", {"form": form})

class AddProductForm(forms.ModelForm):
    class Meta:
        model = Product
        fields = [
            'name', 'color', 'brand', 'size', 'price', 'quantity',
            'collection', 'condition', 'external_link', 'description', 'image'
        ]