from django.db import models
from django.conf import settings


# Create your models here.


from django.contrib.auth.models import AbstractBaseUser, PermissionsMixin , BaseUserManager
from django.utils import timezone

class CustomUserManager(BaseUserManager):
    def create_user(self, username, email, password=None, **extra_fields):
        if not email:
            raise ValueError("Users must have an email address")
        email = self.normalize_email(email)
        user = self.model(username=username, email=email, **extra_fields)
        user.set_password(password)  # hashes password properly
        user.save(using=self._db)
        return user

    def create_superuser(self, username, email, password=None, **extra_fields):
        extra_fields.setdefault('is_staff', True)
        extra_fields.setdefault('is_superuser', True)
        extra_fields.setdefault('is_active', True)
        return self.create_user(username, email, password, **extra_fields)


class CustomUser(AbstractBaseUser, PermissionsMixin):
    ROLE_CHOICES = [
        ('admin', 'Admin'),
        ('finance', 'Finance'),
        ('staff', 'Staff'),
    ]

    id = models.AutoField(primary_key=True)
    username = models.CharField(max_length=150, unique=True)
    email = models.EmailField(max_length=150, unique=True)
    password = models.CharField(max_length=128)  # Django expects this field name
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default='staff')

    is_staff = models.BooleanField(default=False)       # needed for Django admin
    is_superuser = models.BooleanField(default=False)   # full access
    is_active = models.BooleanField(default=True)       # account enabled/disabled
    last_login = models.DateTimeField(null=True, blank=True)
    date_joined = models.DateTimeField(default=timezone.now)

    USERNAME_FIELD = 'username'
    REQUIRED_FIELDS = ['email']

    objects = CustomUserManager()

    class Meta:
        db_table = 'users'   # points to your existing table
        managed = True       # let Django manage this table

    def __str__(self):
        return self.username


class Organization(models.Model):
    id = models.AutoField(primary_key=True)
    contact_email = models.TextField(blank=True, null=True)
    verified = models.BooleanField(default=False)
    password = models.TextField(blank=True, null=True)
    name = models.TextField(blank=True, null=True)
    subscribed = models.BooleanField(default=False)
    num_of_compaign = models.BigIntegerField(blank=True, null=True)
    org_type = models.TextField(blank=True, null=True)
    website_url = models.TextField(blank=True, null=True)
    about = models.TextField(blank=True, null=True)
    country = models.TextField(blank=True, null=True)
    phone_number = models.TextField(blank=True, null=True)
    office_address = models.TextField(blank=True, null=True)
    serial_no = models.TextField(blank=True, null=True)

    class Meta:
        db_table = 'organizations'

    def __str__(self):
        return self.name



class Campaign(models.Model):
    id = models.AutoField(primary_key=True)
    organization = models.ForeignKey(Organization, on_delete=models.CASCADE)
    name = models.CharField(max_length=150)
    purpose = models.CharField(max_length=255, blank=True, null=True)
    description = models.TextField(blank=True, null=True)
    target_amount = models.DecimalField(max_digits=12, decimal_places=2, blank=True, null=True)
    start_date = models.DateField(blank=True, null=True)
    end_date = models.DateField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    status = models.CharField(max_length=50, blank=True, null=True)
    admin = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, blank=True, null=True,editable=False)
    banner = models.TextField(blank=True, null=True)
    collected_amount = models.BigIntegerField(blank=True, null=True)  # Supabase uses int8
    emergency = models.BooleanField(default=False)
    has_requested = models.BooleanField(default=False)

    

    class Meta:
        db_table = 'campaigns'

    def __str__(self):
        return self.name


class Donor(models.Model):
    id = models.AutoField(primary_key=True)
    name = models.CharField(max_length=150, blank=True, null=True)
    email = models.CharField(max_length=150, blank=True, null=True)
    country = models.CharField(max_length=100, blank=True, null=True)

    class Meta:
        db_table = 'donors'
       
        

    def __str__(self):
        return self.name or f"Donor {self.id}"


class Donation(models.Model):
    id = models.AutoField(primary_key=True)
    campaign = models.ForeignKey(Campaign, on_delete=models.CASCADE)
    donor = models.ForeignKey(Donor, on_delete=models.CASCADE)
    amount_donated = models.DecimalField(max_digits=12, decimal_places=2)
    donated_at = models.DateTimeField(auto_now_add=True)
    payment_method = models.CharField(max_length=50, blank=True, null=True)
    payment_status = models.CharField(max_length=50, blank=True, null=True)
    transaction_id = models.IntegerField(blank=True, null=True)

    class Meta:
        db_table = 'donations'
        
        

    def __str__(self):
        return f"{self.donor} donated {self.amount_donated}"


class PaymentTransaction(models.Model):
    id = models.AutoField(primary_key=True)
    donation = models.ForeignKey(Donation, on_delete=models.CASCADE)
    status = models.CharField(max_length=50, blank=True, null=True)
    transactioned_at = models.DateTimeField(auto_now_add=True)
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    currency = models.TextField(blank=True, null=True)
    payment_method = models.CharField(max_length=50, blank=True, null=True)

    class Meta:
        db_table = 'payment_transactions'

    def __str__(self):
        return f"Transaction {self.id} - {self.status}"



class FundAllocationRequest(models.Model):
    id = models.AutoField(primary_key=True)
    requested_at = models.DateTimeField(auto_now_add=True)
    campaign = models.ForeignKey(Campaign, on_delete=models.CASCADE)
    reviewed_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, blank=True, null=True)
    review_status = models.CharField(max_length=50, blank=True, null=True)
    reviewed_at = models.DateTimeField(blank=True, null=True)

    class Meta:
        db_table = 'fund_allocation_request'
    
    def __str__(self):
        return f"Fund Allocation for {self.campaign.name} ({self.review_status})"




class FundsAllocation(models.Model):
    id = models.AutoField(primary_key=True)
    campaign = models.ForeignKey(Campaign, on_delete=models.CASCADE)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    allocated_at = models.DateTimeField(auto_now_add=True)
    amount = models.DecimalField(max_digits=12, decimal_places=2)

    class Meta:
        db_table = 'funds_allocation'
      


class CampaignCreationRequest(models.Model):
    id = models.AutoField(primary_key=True)
    organization = models.ForeignKey(Organization, on_delete=models.CASCADE, db_column='organization_id')
    reviewed_at = models.DateTimeField(blank=True, null=True)
    reviewed_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, blank=True, null=True, db_column='reviewed_by_id')
    name = models.CharField(max_length=150)
    purpose = models.CharField(max_length=300)
    description = models.TextField(blank=True, null=True)
    target_amount = models.DecimalField(max_digits=12, decimal_places=2)
    start_date = models.DateField(blank=True, null=True)       # Supabase: date
    end_date = models.DateField(blank=True, null=True)         # Supabase: date
    created_at = models.DateTimeField(blank=True, null=True)   # Supabase: timestamp
    status = models.TextField(blank=True, null=True)
    banner = models.TextField(blank=True, null=True)           # Supabase: text

    class Meta:
        db_table = 'campaign_creation_request'
    
    

class AuditLog(models.Model):
    ACTION_CHOICES = [
        ('campaign_created', 'Campaign Created'),
        ('campaign_approved', 'Campaign Approved'),
        ('fund_allocated', 'Fund Allocated'),
        ('fund_request_approved', 'Fund Request Approved'),
    ]

    action_type = models.CharField(max_length=50, choices=ACTION_CHOICES)
    entity_id = models.IntegerField()
    performed_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, db_column='performed_by_id')
    performed_at = models.DateTimeField(auto_now_add=True)
    notes = models.TextField(blank=True, null=True)

    class Meta:
        db_table = 'auditlogs'  # match Supabase table name
    
    def __str__(self):
        actor = self.performed_by.username if self.performed_by else "Unknown"
        return f"{self.action_type} by {actor}: {self.notes}"
    






