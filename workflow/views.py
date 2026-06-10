# workflow/views.py
from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.utils import timezone
from .models import DocumentRequest, Approver


@login_required
def request_list(request):
    requests = DocumentRequest.objects.all().prefetch_related('approvers__approver_user')
    return render(request, 'workflow/request_list.html', {'requests': requests})

@login_required
def submit_request(request, pk):
    doc_req = get_object_or_404(DocumentRequest, pk=pk, requested_by=request.user)
    
    if doc_req.status != 'Draft':
        messages.error(request, "Only draft requests can be submitted.")
        return redirect('request_list')
        
    if not doc_req.pdf_attachment:
        messages.error(request, "Validation Error: A PDF file attachment is mandatory before submission.")
        return redirect('request_list')
        
    if not doc_req.approvers.exists():
        messages.error(request, "Validation Error: You must assign at least one approver to the sequence.")
        return redirect('request_list')

    doc_req.status = 'Pending Approval'
    doc_req.approvers.update(status='Pending', action_date=None, comments='')
    doc_req.save()
    
    messages.success(request, f"Document '{doc_req.title}' successfully submitted into active sequential review.")
    return redirect('request_list')

@login_required
def process_approval(request, pk):
    """Requirement 6, 7, 8, & 9: Dynamic state logic engine for accepting/rejecting requests."""
    doc_req = get_object_or_404(DocumentRequest, pk=pk)
    
    # Requirement 7: Get current active target block
    current_active_approver = doc_req.get_current_approver()

    # Access Authorization checks
    if not current_active_approver or current_active_approver.approver_user != request.user:
        messages.error(request, "Transaction Denied: You are not the authorized active pending approver at this stage.")
        return redirect('request_list')

    if request.method == 'POST':
        action = request.POST.get('action') # "Approved" or "Rejected"
        user_comments = request.POST.get('comments', '')

        if action not in ['Approved', 'Rejected']:
            messages.error(request, "Invalid submission parameters.")
            return redirect('request_list')

        # Update specific row context parameters
        current_active_approver.status = action
        current_active_approver.comments = user_comments
        current_active_approver.action_date = timezone.now()
        current_active_approver.save()

        # Requirement 8: If a single approver rejects, terminate the root document execution immediately
        if action == 'Rejected':
            doc_req.status = 'Rejected'
            doc_req.save()
            messages.warning(request, f"Document Request '{doc_req.title}' has been rejected.")
            
        # Requirement 6 & 9: Handle approval sequencing updates
        elif action == 'Approved':
            # Look for subsequent users next down the pipeline line
            next_inline = doc_req.approvers.filter(status='Pending').order_by('sequence').first()
            
            if not next_inline:
                # Requirement 9: No subsequent records found means everyone has signed off
                doc_req.status = 'Approved'
                messages.success(request, f"Document Request '{doc_req.title}' has been universally approved!")
            else:
                # Step forward to next step down pipeline structure chain path
                messages.info(request, f"Approval saved. Forwarded to next reviewer: {next_inline.approver_user.username}")
                
            doc_req.save()

    return redirect('request_list')