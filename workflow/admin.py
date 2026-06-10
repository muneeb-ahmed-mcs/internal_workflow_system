from django import forms
from django.contrib import admin
from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from .models import DocumentRequest, Approver
import datetime
from django.utils import timezone

class ApproverInlineFormSet(forms.models.BaseInlineFormSet):

    def clean(self):
        
        super().clean()

        if self.request and self.request.user.groups.filter(name='Approvers Group').exists():
            return
        
        active_approvers = 0
        assigned_sequences = []  
        
        for form in self.forms:
            if form.is_valid() and not form.cleaned_data.get('DELETE', False):
                approver_user = form.cleaned_data.get('approver_user')
                sequence = form.cleaned_data.get('sequence')

                if approver_user:
                    active_approvers += 1
                    
                    if sequence is not None:
                        if sequence in assigned_sequences:
                            raise ValidationError(
                                f"Validation Error: The sequence number '{sequence}' has been assigned multiple times. "
                                "Each approver must have a unique sequence number defining their order."
                            )
                        assigned_sequences.append(sequence)

        if active_approvers == 0:
            raise ValidationError(
                "Validation Error: You must assign at least one active approver user to the sequence chain."
            )
        
class DocumentRequestAdminForm(forms.ModelForm):
    class Meta:
        model = DocumentRequest
        fields = '__all__'

    def __init__(self, *args, **kwargs):
        
        self.request = kwargs.pop('request', None)
        super().__init__(*args, **kwargs)

    def clean(self):
        cleaned_data = super().clean()
        
        if self.request and self.request.user.groups.filter(name='Approvers Group').exists():
            return cleaned_data


        pdf_attachment = cleaned_data.get('pdf_attachment')

        if not self.instance.pk: 
            if not pdf_attachment:
                raise ValidationError("Validation Error: A PDF file attachment is mandatory for new requests.")
            if pdf_attachment and not pdf_attachment.name.lower().endswith('.pdf'):
                raise ValidationError("Validation Error: Only PDF documents are allowed.")
        
        return cleaned_data

class ApproverInline(admin.TabularInline):
    model = Approver
    extra = 0
    formset = ApproverInlineFormSet

    def has_view_permission(self, request, obj=None): return True
    def has_add_permission(self, request, obj=None): 
        if obj:
            return False
        return True
    def has_change_permission(self, request, obj=None): return True

    def get_formset(self, request, obj=None, **kwargs):
        
        formset = super().get_formset(request, obj, **kwargs)
        formset.request = request
        if request.user.is_superuser:
            return formset
            
        if request.user.groups.filter(name='Approvers Group').exists() and obj is not None:
            formset.queryset = obj.approvers.filter(approver_user=request.user)
            
        return formset
    
    def get_queryset(self, request):
        
        qs = super().get_queryset(request)
        if request.user.is_superuser:
            return qs
        if request.user.groups.filter(name='Approvers Group').exists():
            return qs.filter(approver_user=request.user)
        return qs

    def get_fields(self, request, obj=None):
        if request.user.is_superuser or request.user.groups.filter(name='Approvers Group').exists():
            return ['approver_user', 'role', 'sequence', 'status', 'comments', 'action_date']
        return ['approver_user', 'role', 'sequence']

    def formfield_for_foreignkey(self, db_field, request, **kwargs):
        if db_field.name == "approver_user":
            kwargs["queryset"] = User.objects.filter(groups__name="Approvers Group")
        return super().formfield_for_foreignkey(db_field, request, **kwargs)

    def get_readonly_fields(self, request, obj=None):

        if obj is None:
            return []

        if request.user.is_superuser:
            return []

        current_active_approver_record = obj.get_current_approver()

        if (
            current_active_approver_record and
            current_active_approver_record.approver_user == request.user
        ):
            return [
                'approver_user',
                'role',
                'sequence',
                'action_date',
            ]

        return [
            'approver_user',
            'role',
            'sequence',
            'status',
            'comments',
            'action_date',
        ]

@admin.register(DocumentRequest)
class DocumentRequestAdmin(admin.ModelAdmin):
    form = DocumentRequestAdminForm
    list_display = ('title', 'requested_by', 'department', 'status','current_pending_approver','due_date','aging_days')
    inlines = [ApproverInline]

    def current_pending_approver(self, obj):
        approver = obj.get_current_approver()
        return approver.approver_user.username if approver else "-"
    
    def aging_days(self, obj):
        days = obj.get_aging_days
        return days if days else "-"
    
    def get_queryset(self, request):

        qs = super().get_queryset(request)
        
        if request.user.is_superuser:
            return qs
            
        if request.user.groups.filter(name='Approvers Group').exists():
            pending_requests = qs.filter(status='Pending Approval')
            
            actionable_ids = []
            for doc in pending_requests:
                current_approver_record = doc.get_current_approver()
                if current_approver_record and current_approver_record.approver_user == request.user:
                    actionable_ids.append(doc.id)
            
            return qs.filter(id__in=actionable_ids)
        
        return qs.filter(requested_by=request.user)
    
    def get_readonly_fields(self, request, obj=None):
        
        if obj is None:
            return []
        
        if request.user.is_superuser:
            return []

        if request.user.groups.filter(name='Approvers Group').exists():
            return [f.name for f in self.model._meta.fields]

        return []
    
    def save_formset(self, request, form, formsets, change):
       
        if formsets.model == Approver:
            instances = formsets.save(commit=False)
            for instance in instances:
                if instance.status in ['Approved', 'Rejected'] and not instance.action_date:
                    instance.action_date = datetime.datetime.now()
                instance.save()
            formsets.save_m2m()
       
            document = form.instance
            
            if any(inst.status == 'Rejected' for inst in instances):
                document.status = 'Rejected'
                document.save()
            else:
                next_in_line = document.get_current_approver()
                if not next_in_line:
                    document.status = 'Approved'
                    document.save()
                
        else:
            super().save_formset(request, form, formsets, change)

    def get_fields(self, request, obj=None):
        fields = ['title', 'request_type', 'department', 'priority', 'due_date', 'pdf_attachment', 'remarks', 'status']
        if not request.user.is_superuser and not request.user.groups.filter(name='Approvers Group').exists():
            if 'status' in fields:
                fields.remove('status')
        return fields

    def get_form_kwargs(self, request, obj=None, **kwargs):
        
        form_kwargs = super().get_form_kwargs(request, obj, **kwargs)
        if request.method == 'POST':
            
            form_kwargs['admin_instance'] = self
        else:
            form_kwargs['request'] = request
        return form_kwargs

    def get_form(self, request, obj=None, change=False, **kwargs):
        """
        Hooks the admin instance directly to the form wrapper class context.
        """
        form = super().get_form(request, obj, change, **kwargs)
        form.inline_formsets = []
        return form

    def save_related(self, request, form, formsets, change):
        
        form.inline_formsets = formsets
        super().save_related(request, form, formsets, change)

    def save_model(self, request, obj, form, change):
        if not change:
            obj.requested_by = request.user
            obj.status = 'Pending Approval'
        super().save_model(request, obj, form, change)