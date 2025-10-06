from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.models import User
from django.contrib import messages
from django.db.models import Q, F
from django.http import JsonResponse, HttpResponseForbidden
from django.views.decorators.http import require_POST
from django.core.paginator import Paginator
from .models import Issue, IssueCategory, Vote, Comment, UserProfile, CreditScoreHistory, Notification, BlockedContact, UserFeedback
from .forms import IssueForm, CommentForm, SignupForm, UserFeedbackForm
import json
from django.utils.decorators import method_decorator

def home(request):
    """Home page showing all issues with filtering and sorting options"""
    issues = Issue.objects.filter(status__in=['open', 'in_progress']).select_related('category', 'reporter')
    
    # Filtering
    category_filter = request.GET.get('category')
    # severity_filter = request.GET.get('severity')  # Severity filtering removed
    search_query = request.GET.get('search')
    pincode_query = request.GET.get('pincode')
    
    if category_filter:
        issues = issues.filter(category__name=category_filter)
    
    # if severity_filter:  # Severity filtering removed
    #     issues = issues.filter(severity=severity_filter)
    
    if search_query:
        issues = issues.filter(
            Q(title__icontains=search_query) | 
            Q(description__icontains=search_query) |
            Q(address__icontains=search_query)
        )
    
    # Filter by pincode (simple substring match in address)
    if pincode_query:
        issues = issues.filter(address__icontains=pincode_query)
    
    # Sorting
    sort_by = request.GET.get('sort', 'priority')
    if sort_by == 'priority':
        issues = issues.order_by('-priority_score', '-created_at')
    elif sort_by == 'recent':
        issues = issues.order_by('-created_at')
    elif sort_by == 'votes':
        issues = issues.order_by('-upvotes', '-created_at')
    
    # Pagination
    paginator = Paginator(issues, 10)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    categories = IssueCategory.objects.all()
    
    context = {
        'page_obj': page_obj,
        'categories': categories,
        'current_category': category_filter,
        # 'current_severity': severity_filter,  # Severity filtering removed
        'search_query': search_query,
        'current_sort': sort_by,
        'pincode_query': pincode_query,
    }
    return render(request, 'issues/home.html', context)

def issue_detail(request, issue_id):
    """Detailed view of a specific issue"""
    issue = get_object_or_404(Issue, id=issue_id)
    comments = issue.comments.all().order_by('created_at')
    
    # Check if user has voted
    user_vote = None
    if request.user.is_authenticated:
        try:
            user_vote = Vote.objects.get(user=request.user, issue=issue)
        except Vote.DoesNotExist:
            user_vote = None
    
    if request.method == 'POST' and request.user.is_authenticated:
        # Prevent admin users from commenting
        if request.user.is_staff:
            messages.error(request, 'Admin users cannot comment on issues.')
            return redirect('issue_detail', issue_id=issue.id)
        
        comment_form = CommentForm(request.POST)
        if comment_form.is_valid():
            comment = comment_form.save(commit=False)
            comment.user = request.user
            comment.issue = issue
            comment.save()
            messages.success(request, 'Comment added successfully!')
            return redirect('issue_detail', issue_id=issue.id)
    else:
        comment_form = CommentForm()
    
    context = {
        'issue': issue,
        'comments': comments,
        'comment_form': comment_form,
        'user_vote': user_vote,
    }
    return render(request, 'issues/issue_detail.html', context)

@login_required
def create_issue(request):
    """Create a new civic issue"""
    if request.method == 'POST':
        form = IssueForm(request.POST, request.FILES, user=request.user)
        if form.is_valid():
            issue = form.save(commit=False)
            issue.reporter = request.user
            issue.save()
            
            # Update priority score
            issue.calculate_priority_score()
            
            messages.success(request, 'Issue reported successfully! Awaiting admin verification for credit award.')
            return redirect('issue_detail', issue_id=issue.id)
        else:
            # Debug: Print form errors
            print("Form errors:", form.errors)
            print("Form data:", request.POST)
    else:
        form = IssueForm(user=request.user)
    
    return render(request, 'issues/create_issue.html', {'form': form})


@login_required
@require_POST
def override_severity(request, issue_id):
    """Staff-only: backend placeholder for severity override to avoid NoReverseMatch.

    The severity field is currently disabled in the model; this endpoint will
    simply return a JSON success if the user is staff so templates using
    `{% url 'override_severity' %}` do not break.
    """
    if not request.user.is_staff:
        return JsonResponse({'error': 'Forbidden'}, status=403)
    # No-op because Issue.severity is commented out
    return JsonResponse({'success': True})

@login_required
@require_POST
def delete_issue(request, issue_id):
    """Allow reporter or staff to delete an issue. Redirect or JSON based on request."""
    issue = get_object_or_404(Issue, id=issue_id)
    if not (request.user.is_staff or request.user == issue.reporter):
        if request.headers.get('x-requested-with') == 'XMLHttpRequest':
            return JsonResponse({'error': 'Forbidden'}, status=403)
        return HttpResponseForbidden('Forbidden')

    issue.delete()

    if request.headers.get('x-requested-with') == 'XMLHttpRequest':
        return JsonResponse({'success': True})
    messages.success(request, 'Issue deleted successfully.')
    return redirect('home')

@login_required
@require_POST
def vote_issue(request, issue_id):
    """Handle like-only voting via AJAX (toggle)."""
    # Prevent admin users from voting
    if request.user.is_staff:
        return JsonResponse({'error': 'Admin users cannot vote on issues'}, status=403)
    
    issue = get_object_or_404(Issue, id=issue_id)
    vote_type = int(request.POST.get('vote_type', '1'))

    if vote_type != 1:
        return JsonResponse({'error': 'Invalid vote type'}, status=400)

    # Toggle like
    try:
        vote = Vote.objects.get(user=request.user, issue=issue)
        # If already liked, remove like
        if vote.vote_type == 1:
            vote.delete()
            vote_removed = True
        else:
            # Convert a previous downvote to like
            vote.vote_type = 1
            vote.save()
            vote_removed = False
    except Vote.DoesNotExist:
        Vote.objects.create(user=request.user, issue=issue, vote_type=1)
        vote_removed = False

    # Update counts (likes only)
    upvotes = issue.votes.filter(vote_type=1).count()
    issue.upvotes = upvotes
    issue.downvotes = 0
    issue.save()

    # Recalculate priority score
    issue.calculate_priority_score()

    return JsonResponse({
        'upvotes': upvotes,
        'downvotes': 0,
        'vote_count': upvotes,
        'user_vote': 1 if not vote_removed else None,
        'priority_score': round(issue.priority_score, 2)
    })

@login_required
def admin_dashboard(request):
    """Administrator dashboard with priority queue"""
    if not request.user.is_staff:
        messages.error(request, 'Access denied. Admin privileges required.')
        return redirect('home')
    
    # Get issues ordered by priority
    high_priority_issues = Issue.objects.filter(
        status__in=['open', 'in_progress']
    ).order_by('-priority_score')[:20]
    
    # Get recent activity
    recent_votes = Vote.objects.select_related('user', 'issue').order_by('-created_at')[:10]
    recent_comments = Comment.objects.select_related('user', 'issue').order_by('-created_at')[:10]
    recent_feedback = UserFeedback.objects.select_related('user', 'issue').order_by('-created_at')[:10]
    
    # Get all users with their profiles for admin view
    users = User.objects.filter(is_staff=False).select_related('userprofile').order_by('-date_joined')[:20]
    
    # Statistics
    total_issues = Issue.objects.count()
    open_issues = Issue.objects.filter(status='open').count()
    in_progress_issues = Issue.objects.filter(status='in_progress').count()
    resolved_issues = Issue.objects.filter(status='resolved').count()
    spam_false_issues = Issue.objects.filter(status__in=['spam', 'false']).count()
    total_users = User.objects.filter(is_staff=False).count()
    
    context = {
        'high_priority_issues': high_priority_issues,
        'recent_votes': recent_votes,
        'recent_comments': recent_comments,
        'recent_feedback': recent_feedback,
        'users': users,
        'total_issues': total_issues,
        'open_issues': open_issues,
        'in_progress_issues': in_progress_issues,
        'resolved_issues': resolved_issues,
        'spam_false_issues': spam_false_issues,
        'total_users': total_users,
    }
    return render(request, 'issues/admin_dashboard.html', context)

@login_required
def user_profile(request):
    """User profile page showing credit score and activity"""
    # Admin users don't have credit scores
    if request.user.is_staff:
        user_issues = Issue.objects.filter(reporter=request.user).order_by('-created_at')
        context = {
            'user_profile': None,
            'user_issues': user_issues,
            'credit_history': [],
            'is_admin': True,
            'feedback_needed_issues': [],
        }
    else:
        user_profile, created = UserProfile.objects.get_or_create(user=request.user)
        user_issues = Issue.objects.filter(reporter=request.user).order_by('-created_at')
        credit_history = CreditScoreHistory.objects.filter(user=request.user).order_by('-created_at')[:10]
        
        # Get issues that need user feedback (resolved/spam status and user hasn't provided feedback yet)
        feedback_needed_issues = []
        for issue in user_issues:
            if issue.status in ['resolved', 'spam']:
                # Check if user has already given feedback for this admin action
                existing_feedback = UserFeedback.objects.filter(
                    user=request.user, 
                    issue=issue, 
                    admin_action=issue.status
                ).exists()
                if not existing_feedback:
                    feedback_needed_issues.append(issue)
        
        context = {
            'user_profile': user_profile,
            'user_issues': user_issues,
            'credit_history': credit_history,
            'is_admin': False,
            'feedback_needed_issues': feedback_needed_issues,
        }
    
    return render(request, 'issues/user_profile.html', context)

def issue_map(request):
    """Map view showing all issues with geolocation"""
    from django.conf import settings
    
    issues = Issue.objects.filter(
        latitude__isnull=False,
        longitude__isnull=False,
        status__in=['open', 'in_progress']
    ).select_related('category')
    
    # Convert to JSON for JavaScript
    issues_data = []
    for issue in issues:
        issues_data.append({
            'id': issue.id,
            'title': issue.title,
            'latitude': float(issue.latitude),
            'longitude': float(issue.longitude),
            'category': issue.category.name if issue.category else 'Other',
            'vote_count': issue.vote_count,
            'status': issue.status,
        })
    
    context = {
        'issues_json': json.dumps(issues_data),
        'google_maps_api_key': getattr(settings, 'GOOGLE_MAPS_API_KEY', ''),
    }
    return render(request, 'issues/issue_map.html', context)


def logout_view(request):
    """Log the user out and redirect to home"""
    logout(request)
    messages.success(request, 'You have been logged out successfully.')
    return redirect('home')


def login_view(request):
    """Custom login page. Admins go to admin dashboard, others to home or `next`."""
    if request.user.is_authenticated:
        # Already logged in: route appropriately
        if request.user.is_staff:
            return redirect('admin_dashboard')
        next_url = request.GET.get('next') or request.POST.get('next')
        return redirect(next_url or 'home')

    context = {}
    if request.method == 'POST':
        username = request.POST.get('username', '').strip()
        password = request.POST.get('password', '')
        next_url = request.POST.get('next')

        user = authenticate(request, username=username, password=password)
        if user is not None:
            login(request, user)
            if user.is_staff:
                return redirect('admin_dashboard')
            return redirect(next_url or 'home')
        else:
            messages.error(request, 'Invalid username or password.')
            context['username'] = username
            context['next'] = next_url

    # Capture next from GET if present
    if 'next' not in context:
        context['next'] = request.GET.get('next', '')

    return render(request, 'issues/login.html', context)

def signup_view(request):
    """User registration page."""
    if request.user.is_authenticated:
        return redirect('home')
    
    if request.method == 'POST':
        form = SignupForm(request.POST)
        if form.is_valid():
            user = form.save()
            # Create credit score history entry for signup
            CreditScoreHistory.objects.create(
                user=user,
                action='Account Created',
                score_change=0,
                reason='Initial credit score of 100 awarded upon account creation'
            )
            messages.success(request, 'Account created successfully! You can now sign in.')
            return redirect('login')
    else:
        form = SignupForm()
    
    return render(request, 'issues/signup.html', {'form': form})


@login_required
@require_POST
def verify_issue(request, issue_id):
    """Staff-only: mark an issue as genuine and award reporter credit once."""
    if not request.user.is_staff:
        return JsonResponse({'error': 'Forbidden'}, status=403)
    issue = get_object_or_404(Issue, id=issue_id)
    if not issue.is_genuine:
        issue.is_genuine = True
    if not issue.genuine_credited:
        reporter_profile, _ = UserProfile.objects.get_or_create(user=issue.reporter)
        reporter_profile.credit_score += 10
        reporter_profile.save()
        CreditScoreHistory.objects.create(
            user=issue.reporter,
            action='Issue Verified',
            score_change=10,
            reason='Issue verified as genuine by admin',
            issue=issue
        )
        issue.genuine_credited = True
    issue.save()
    # Recalculate priority to reflect reporter credit
    issue.calculate_priority_score()
    messages.success(request, 'Issue marked as genuine and credit awarded.')
    return JsonResponse({'success': True, 'is_genuine': issue.is_genuine, 'genuine_credited': issue.genuine_credited, 'priority_score': round(issue.priority_score, 2)})

@login_required
@require_POST
def update_issue_status(request, issue_id):
    """Staff-only: update issue status and manage credit scores."""
    if not request.user.is_staff:
        return JsonResponse({'error': 'Forbidden'}, status=403)
    
    issue = get_object_or_404(Issue, id=issue_id)
    new_status = request.POST.get('status')
    
    if new_status not in ['in_progress', 'resolved', 'spam', 'false']:
        return JsonResponse({'error': 'Invalid status'}, status=400)
    
    # Update issue status
    issue.status = new_status
    issue.save()
    
    # Handle credit score changes
    reporter_profile, _ = UserProfile.objects.get_or_create(user=issue.reporter)
    
    if new_status == 'resolved':
        # Award 10 credits for resolved issues
        reporter_profile.credit_score += 10
        reporter_profile.save()
        CreditScoreHistory.objects.create(
            user=issue.reporter,
            action='Issue Resolved',
            score_change=10,
            reason='Issue marked as resolved by admin',
            issue=issue
        )
        
        # Send notifications to users who liked this issue
        voters = Vote.objects.filter(issue=issue, vote_type=1).values_list('user', flat=True)
        for voter_id in voters:
            voter = User.objects.get(id=voter_id)
            Notification.objects.create(
                user=voter,
                notification_type='issue_resolved',
                title='Issue You Supported Has Been Resolved!',
                message=f'Great news! The issue "{issue.title}" that you supported has been resolved. We won that battle!',
                issue=issue
            )
        
        messages.success(request, f'Issue marked as resolved. +10 credits awarded to {issue.reporter.username}. Notifications sent to supporters.')
        
    elif new_status in ['spam', 'false']:
        # Deduct 20 credits for spam/false issues
        reporter_profile.credit_score -= 20
        reporter_profile.save()
        CreditScoreHistory.objects.create(
            user=issue.reporter,
            action=f'Issue Marked as {new_status.title()}',
            score_change=-20,
            reason=f'Issue marked as {new_status} by admin',
            issue=issue
        )
        
        # Check if credit score goes below 0 and deactivate account
        if reporter_profile.credit_score < 0:
            # Delete user account and all related data
            issue.reporter.delete()
            messages.warning(request, f'Account deactivated for {issue.reporter.username} due to negative credit score.')
        else:
            messages.warning(request, f'Issue marked as {new_status}. -20 credits deducted from {issue.reporter.username}.')
    
    else:  # in_progress
        # Mark as verified and award +10 (once)
        if not issue.is_genuine:
            issue.is_genuine = True
        if not issue.genuine_credited:
            reporter_profile.credit_score += 10
            reporter_profile.save()
            CreditScoreHistory.objects.create(
                user=issue.reporter,
                action='Issue Verified (In Progress)',
                score_change=10,
                reason='Issue moved to In Progress by admin; auto-verified',
                issue=issue
            )
            issue.genuine_credited = True
        issue.save()
        # Recalculate priority to reflect reporter credit
        issue.calculate_priority_score()
        messages.success(request, f'Issue marked as in progress and verified. +10 credits awarded to {issue.reporter.username}.')
    
    return JsonResponse({'success': True, 'new_status': new_status})

@login_required
@require_POST
def delete_user_account(request, user_id):
    """Staff-only: delete user account and block their contact information."""
    if not request.user.is_staff:
        return JsonResponse({'error': 'Forbidden'}, status=403)
    
    try:
        user_to_delete = User.objects.get(id=user_id, is_staff=False)
    except User.DoesNotExist:
        return JsonResponse({'error': 'User not found'}, status=404)
    
    # Get user's contact information before deletion
    email = user_to_delete.email
    phone_number = None
    try:
        user_profile = user_to_delete.userprofile
        phone_number = user_profile.phone_number
    except UserProfile.DoesNotExist:
        pass
    
    # Block the email and phone number
    if email:
        BlockedContact.objects.get_or_create(
            email=email,
            defaults={
                'reason': f'Account deleted by admin {request.user.username}',
                'blocked_by': request.user
            }
        )
    
    if phone_number:
        BlockedContact.objects.get_or_create(
            phone_number=phone_number,
            defaults={
                'reason': f'Account deleted by admin {request.user.username}',
                'blocked_by': request.user
            }
        )
    
    # Delete the user account
    username = user_to_delete.username
    user_to_delete.delete()
    
    messages.success(request, f'User account "{username}" has been deleted and contact information blocked.')
    return JsonResponse({'success': True, 'message': f'User {username} deleted successfully'})

@login_required
@require_POST
def submit_feedback(request, issue_id):
    """Allow users to submit feedback on admin decisions"""
    if request.user.is_staff:
        return JsonResponse({'error': 'Admin users cannot submit feedback'}, status=403)
    
    issue = get_object_or_404(Issue, id=issue_id, reporter=request.user)
    
    if issue.status not in ['resolved', 'spam']:
        return JsonResponse({'error': 'Feedback can only be submitted for resolved or spam issues'}, status=400)
    
    admin_action = issue.status
    
    # Check if feedback already exists
    existing_feedback = UserFeedback.objects.filter(
        user=request.user, 
        issue=issue, 
        admin_action=admin_action
    ).exists()
    
    if existing_feedback:
        return JsonResponse({'error': 'You have already submitted feedback for this issue'}, status=400)
    
    form = UserFeedbackForm(request.POST)
    if form.is_valid():
        feedback = form.save(commit=False)
        feedback.user = request.user
        feedback.issue = issue
        feedback.admin_action = admin_action
        feedback.save()
        
        messages.success(request, 'Thank you for your feedback! Your voice helps improve our service.')
        return JsonResponse({'success': True})
    else:
        return JsonResponse({'error': 'Please correct the form errors', 'form_errors': form.errors}, status=400)
