from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone

class DocumentRequest(models.Model):
    TYPE_CHOICES = [
        ('Internal Approval', 'Internal Approval'),
        ('Client Submission', 'Client Submission'),
        ('Contract Review', 'Contract Review'),
        ('Signature Request', 'Signature Request'),
    ]
    PRIORITY_CHOICES = [('Low', 'Low'), ('Medium', 'Medium'), ('High', 'High')]
    STATUS_CHOICES = [
        ('Draft', 'Draft'),
        ('Pending Approval', 'Pending Approval'),
        ('Approved', 'Approved'),
        ('Rejected', 'Rejected'),
    ] 

    title = models.CharField(max_length=255)
    request_type = models.CharField(max_length=50, choices=TYPE_CHOICES)
    requested_by = models.ForeignKey(User, on_delete=models.PROTECT, related_name='document_requests')
    department = models.CharField(max_length=100)
    priority = models.CharField(max_length=10, choices=PRIORITY_CHOICES, default='Medium')
    due_date = models.DateField()
    external_party_name = models.CharField(max_length=255, blank=True, null=True)
    external_party_contact = models.CharField(max_length=100, blank=True, null=True, help_text="Email/WhatsApp")
    pdf_attachment = models.FileField(upload_to='documents/', blank=True, null=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='Draft')
    remarks = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.title} ({self.status})"
    class Meta:
        db_table = 'document_requests'

    @property
    def get_aging_days(self):
        """Requirement 10.g: Calculates current active aging in days."""
        end_date = timezone.now().date()
        if self.status in ['Approved', 'Rejected']:
            last_action = self.approvers.filter(status__in=['Approved', 'Rejected']).order_by('-action_date').first()
            if last_action and last_action.action_date:
                end_date = last_action.action_date.date()
        return (end_date - self.created_at.date()).days

    def get_current_approver(self):
        """Requirement 7 & 10.e: Fetches the active pending approver in the sequential chain."""
        if self.status != 'Pending Approval':
            return None
        return self.approvers.filter(status='Pending').order_by('sequence').first()


class Approver(models.Model):
    ROLE_CHOICES = [
        ('Reviewer', 'Reviewer'),
        ('Approver', 'Approver'),
        ('Signatory', 'Signatory'),
    ]
    STATUS_CHOICES = [
        ('Pending', 'Pending'),
        ('Approved', 'Approved'),
        ('Rejected', 'Rejected'),
    ]

    document_request = models.ForeignKey(DocumentRequest, on_delete=models.CASCADE, related_name='approvers')
    approver_user = models.ForeignKey(User, on_delete=models.PROTECT, related_name='approvals')
    role = models.CharField(max_length=20, choices=ROLE_CHOICES)
    sequence = models.PositiveIntegerField(default=1, help_text="Order in which this user must approve")
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='Pending')
    comments = models.TextField(blank=True, null=True)
    action_date = models.DateTimeField(blank=True, null=True)

    class Meta:
        ordering = ['sequence']
        db_table = 'approvers'

    def __str__(self):
        return f"{self.approver_user.username} - Sequence {self.sequence}"