from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from django import forms
from enterprise_app.models import CustomUser
from enterprise_app.utils.audit import log_action
from django.utils import timezone


from .models import (
    Organization,
    CustomUser,
    Campaign,
    Donor,
    Donation,
    PaymentTransaction,
    FundAllocationRequest,
    FundsAllocation,
    CampaignCreationRequest,
    AuditLog,
)

class OrganizationAdmin(admin.ModelAdmin):
    list_display = ('name', 'org_type', 'country', 'verified', 'subscribed')
    fields = (
        'name', 'serial_no', 'website_url', 'contact_email', 'office_address',
        'verified', 'password', 'subscribed',
        'num_of_compaign', 'org_type', 'about', 'country', 'phone_number'
    )
    search_fields = ('name', 'org_type', 'country', 'contact_email')

admin.site.register(Organization, OrganizationAdmin)

# Form for creating users (handles password hashing)
class CustomUserCreationForm(forms.ModelForm):
    class Meta:
        model = CustomUser
        fields = ('username', 'email', 'role', 'password')

    def save(self, commit=True):
        user = super().save(commit=False)
        user.set_password(self.cleaned_data["password"])  # ✅ hashes password
        if commit:
            user.save()
        return user

# Form for updating users
class CustomUserChangeForm(forms.ModelForm):
    class Meta:
        model = CustomUser
        fields = ('username', 'email', 'role', 'is_active', 'is_staff', 'is_superuser')

class CustomUserAdmin(UserAdmin):
    add_form = CustomUserCreationForm
    form = CustomUserChangeForm
    model = CustomUser

    list_display = ('username', 'email', 'role', 'is_staff', 'is_active')
    list_filter = ('role', 'is_staff', 'is_active')
    fieldsets = (
        (None, {'fields': ('username', 'email', 'password', 'role')}),
        ('Permissions', {'fields': ('is_staff', 'is_active', 'is_superuser', 'groups', 'user_permissions')}),
        ('Important dates', {'fields': ('last_login', 'date_joined')}),
    )
    add_fieldsets = (
        (None, {
            'classes': ('wide',),
            'fields': ('username', 'email', 'role', 'password', 'is_staff', 'is_active')}
        ),
    )
    search_fields = ('username', 'email')
    ordering = ('username',)


@admin.register(CampaignCreationRequest)
class CampaignCreationRequestAdmin(admin.ModelAdmin):
    list_display = [
        'id', 'organization', 'reviewed_by', 'reviewed_at',
        'name', 'purpose', 'description', 'target_amount',
        'start_date', 'end_date', 'created_at', 'status', 'banner'
    ]

    # Exclude both fields from the form
    exclude = ('reviewed_by', 'reviewed_at')
    readonly_fields = ('created_at',)

    def has_add_permission(self, request):
        return False  # disables manual creation

    def has_change_permission(self, request, obj=None):
        return True  # allow review/edit if needed

    def has_delete_permission(self, request, obj=None):
        return False  #  disable deletion

    def save_model(self, request, obj, form, change):
        previous_status = None
        if change:
            previous_status = CampaignCreationRequest.objects.get(pk=obj.pk).status

        super().save_model(request, obj, form, change)

        # Only act if status changed to "approved"
        if change and previous_status != 'approved' and obj.status == 'approved':
            obj.reviewed_by = request.user
            obj.reviewed_at = timezone.now()
            obj.save(update_fields=['reviewed_by', 'reviewed_at'])

            # ✅ Create Campaign from request
            campaign = Campaign.objects.create(
                organization=obj.organization,
                name=obj.name,
                purpose=obj.purpose,
                description=obj.description,
                target_amount=obj.target_amount,
                start_date=obj.start_date,
                end_date=obj.end_date,
                status='active',  # or whatever default you use
                banner=obj.banner,
                admin=request.user,
                created_at=timezone.now(),
                collected_amount=0,
                emergency=False  # or pull from request if you add this field
            )

            # Log campaign creation
            log_action(
                user=request.user,
                action_type='campaign_created',
                entity_id=campaign.id,
                notes=f"{request.user.username} created campaign '{campaign.name}' from approved request"
            )

            # Log approval
            log_action(
                user=request.user,
                action_type='campaign_approved',
                entity_id=obj.id,
                notes=f"{request.user.username} approved campaign request '{obj.name}'"
            )

            # Delete the request
            obj.delete()


# @admin.register(FundAllocationRequest)

# class FundAllocationRequestAdmin(admin.ModelAdmin):
#     list_display = ['__str__']

@admin.register(FundAllocationRequest)
class FundAllocationRequestAdmin(admin.ModelAdmin):
    list_display = [
        'id', 'get_campaign_name', 'review_status',
        'get_reviewer_username', 'reviewed_at', 'requested_at'
    ]
    readonly_fields = ('requested_at',)
    exclude = ('reviewed_by', 'reviewed_at')

    def get_campaign_name(self, obj):
        return obj.campaign.name if obj.campaign else '—'
    get_campaign_name.short_description = 'Campaign'

    def get_reviewer_username(self, obj):
        return obj.reviewed_by.username if obj.reviewed_by else '—'
    get_reviewer_username.short_description = 'Reviewed By'

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False

    def save_model(self, request, obj, form, change):
        previous_status = None
        if change:
            previous_status = FundAllocationRequest.objects.get(pk=obj.pk).review_status

        super().save_model(request, obj, form, change)

        if change and previous_status != 'approved' and obj.review_status == 'approved':
            obj.reviewed_by = request.user
            obj.reviewed_at = timezone.now()
            obj.save(update_fields=['reviewed_by', 'reviewed_at'])

            campaign = obj.campaign
            campaign_name = campaign.name
            entity_id = obj.id
            allocated_amount = campaign.collected_amount or 0

            # ✅ Log the approval
            log_action(
                user=request.user,
                action_type='fund_allocated',
                entity_id=entity_id,
                notes=f"{request.user.username} approved fund allocation request for campaign '{campaign_name}' with amount {allocated_amount}"
            )

            # ✅ Create FundAllocation entry
            FundsAllocation.objects.create(
                campaign_id=campaign.id,
                user_id=request.user.id,
                allocated_at=timezone.now(),
                amount=allocated_amount
            )

            # ✅ Close the campaign
            campaign.status = 'closed'
            campaign.save(update_fields=['status'])

            # ✅ Delete the request
            obj.delete()


@admin.register(AuditLog)
class AuditLogAdmin(admin.ModelAdmin):
    list_display = ['action_type', 'performed_by', 'entity_id', 'notes', 'performed_at']
    search_fields = ['performed_by__username', 'notes']
    list_filter = ['action_type', 'performed_at']

    def has_change_permission(self, request, obj=None):
        return False  #  disables editing

    def has_delete_permission(self, request, obj=None):
        return False  # disables deletion

    def has_add_permission(self, request):
        return False  # disables manual creation

# admin.site.register(CampaignCreationRequest, CampaignCreationRequestAdmin)
admin.site.register(CustomUser, CustomUserAdmin)


@admin.register(Campaign)
class CampaignAdmin(admin.ModelAdmin):
    list_per_page = 100

    list_display = [
        'id',
        'get_organization_name',
        'name',
        'purpose',
        'description',
        'target_amount',
        'collected_amount',
        'start_date',
        'end_date',
        'created_at',
        'status',
        'emergency',
        'banner',
        'get_admin_username',
    ]

    exclude = ('admin',)  # hide admin from form — we auto-set it

    def get_admin_username(self, obj):
        return obj.admin.username if obj.admin else '—'
    get_admin_username.short_description = 'Admin'

    def get_organization_name(self, obj):
        return obj.organization.name if obj.organization else '—'
    get_organization_name.short_description = 'Organization'

    def save_model(self, request, obj, form, change):
        is_new = obj.pk is None

        # Capture previous status before saving
        previous_status = None
        if not is_new:
            try:
                previous_obj = self.model.objects.get(pk=obj.pk)
                previous_status = previous_obj.status
            except self.model.DoesNotExist:
                pass

        # Auto-set admin and created_at for new campaigns
        if is_new:
            obj.admin = request.user
            obj.created_at = timezone.now()

        # If status changed to 'closed', set end_date
        if not is_new and obj.status == 'closed' and previous_status != 'closed':
            obj.end_date = timezone.now()

        super().save_model(request, obj, form, change)

        if is_new:
            log_action(
                user=request.user,
                action_type='campaign_created',
                entity_id=obj.id,
                notes=f"{request.user.username} created campaign '{obj.name}'"
            )
# Register your models here.
# Register CustomUser with Django's built-in UserAdmin
# admin.site.register(CustomUser, UserAdmin)

admin.site.register(Donor)
admin.site.register(Donation)
admin.site.register(PaymentTransaction)
admin.site.register(FundsAllocation)








