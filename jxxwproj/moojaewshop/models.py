from django.contrib.auth.models import AbstractUser
from django.db import models

class User(AbstractUser):
    firstname = models.CharField(max_length=70, verbose_name='First Name')
    lastname = models.CharField(max_length=70, verbose_name='Last Name')

class Collection(models.Model):
    name = models.CharField(max_length=100, unique=True)
    description = models.TextField(blank=True, null=True)

    def __str__(self):
        return self.name


class Product(models.Model):
    CONDITION_CHOICES = [
        ('GOOD', 'Good Condition'),      
        ('DEFECTIVE', 'Has Defects'),    
    ]

    name = models.CharField(max_length=70, default="N/A")
    color = models.CharField(max_length=70, default="N/A")
    brand = models.CharField(max_length=70, default="Popmart")
    size = models.CharField(max_length=50)
    image = models.ImageField(upload_to='photos/', null=True)
    price = models.DecimalField(max_digits=10, decimal_places=2, default=0.00)
    quantity = models.PositiveIntegerField(default=0)
    collection = models.ForeignKey(Collection, on_delete=models.CASCADE, related_name='products', null=True)
    description = models.TextField(blank=True, null=True)
    owner = models.ForeignKey(User, on_delete=models.CASCADE, null=True, blank=True)
    views = models.PositiveIntegerField(default=0)    
    clicks = models.PositiveIntegerField(default=0)  
    external_link = models.URLField(blank=True, null=True)

    condition = models.CharField(
        max_length=10,
        choices=CONDITION_CHOICES,
        default='GOOD' 
    )

    def __str__(self):
        return self.name



class ProductImage(models.Model):
    product = models.ForeignKey(
        Product,
        on_delete=models.CASCADE,
        related_name="images"   
    )
    image_path = models.CharField(max_length=255)  
    def __str__(self):
        return f"{self.product.name} - {self.image_path}"
    

