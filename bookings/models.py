from django.db import models
import uuid

# Create your models here.

class Parent(models.Model):
    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False,
    )
    name = models.CharField(max_length=100)
    email = models.EmailField(unique=True)
    phone = models.CharField(max_length=20)
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return self.name
    
class Skill(models.Model):
    id = models.UUIDField(
        primary_key=True,
        default = uuid.uuid4,
        editable=False,
    )
    name = models.CharField(max_length=100,unique=True)
    
    def __str__(self):
        return self.name

class LSAProfile(models.Model):
    id = models.UUIDField(
        primary_key=True,
        default = uuid.uuid4,
        editable=False,
    )
    name = models.CharField(max_length=100)
    email = models.EmailField(unique=True)
    bio = models.TextField(blank=True)
    hourly_rate = models.DecimalField(
        max_digits=10,
        decimal_places=2
    )
    is_active = models.BooleanField(default=True)
    skills = models.ManyToManyField(
        Skill,
        related_name="lsas"
    )
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return self.name
    
class BookingRequest(models.Model):
    class BookingStatus(models.TextChoices):
        PENDING_PAYMENT = "PENDING_PAYMENT","Pending Payment"
        CONFIRMED = "CONFIRMED","Confirmed"
        CANCELLED = "CANCELLED","Cancelled"
        
    id = models.UUIDField(
        primary_key = True,
        default = uuid.uuid4,
        editable = False
    )
    parent = models.ForeignKey(
        Parent,
        on_delete = models.PROTECT,
        related_name = "bookings"
    )
    lsa = models.ForeignKey(
        LSAProfile,
        on_delete = models.PROTECT,
        related_name="bookings"
    )
    start_time = models.DateTimeField()
    end_time = models.DateTimeField()
    status = models.CharField(
        max_length=20,
        choices = BookingStatus.choices,
        default = BookingStatus.PENDING_PAYMENT
    )
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        indexes = [
            models.Index(
                fields=["lsa", "start_time", "end_time"]
            ),
            models.Index(
                fields=["status"]
            ),
        ]
        
    def __str__ (self):
        return f"{self.parent.name} - {self.lsa.name}"
    
class Payment(models.Model):
    class PaymentStatus(models.TextChoices):
        PENDING = "PENDING","Pending",
        SUCCESS = "SUCCESS","Success",
        FAILED = "FAILED","Failed"
    
    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False,
    )
    booking = models.OneToOneField(
        BookingRequest,
        on_delete=models.PROTECT,
        related_name="payment",
    )
    payment_reference = models.CharField(
        max_length=100,
        unique=True,
    )
    amount = models.DecimalField(
        max_digits=10,
        decimal_places=2,
    )
    status = models.CharField(
        max_length=10,
        choices = PaymentStatus.choices,
        default=PaymentStatus.PENDING,
    )
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return self.payment_reference