from django.db import models
from django.contrib.auth.models import User
from django.core.validators import MinValueValidator, MaxValueValidator

class UserProfile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    credit_score = models.IntegerField(default=100, validators=[MinValueValidator(0), MaxValueValidator(1000)])
    phone_number = models.CharField(max_length=15, blank=True)
    address = models.TextField(blank=True)
    is_verified = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return f"{self.user.username} - Credit: {self.credit_score}"

class IssueCategory(models.Model):
    name = models.CharField(max_length=100, unique=True)
    description = models.TextField(blank=True)
    priority_multiplier = models.FloatField(default=1.0)
    
    class Meta:
        verbose_name_plural = "Issue Categories"
    
    def __str__(self):
        return self.name

class Issue(models.Model):
    STATUS_CHOICES = [
        ('open', 'Open'),
        ('in_progress', 'In Progress'),
        ('resolved', 'Resolved'),
        ('closed', 'Closed'),
        ('spam', 'Spam'),
    ]
    
    # SEVERITY_CHOICES = [
    #     ('low', 'Low'),
    #     ('medium', 'Medium'),
    #     ('high', 'High'),
    #     ('critical', 'Critical'),
    # ]
    
    title = models.CharField(max_length=200)
    description = models.TextField()
    category = models.ForeignKey(IssueCategory, on_delete=models.SET_NULL, null=True)
    # severity = models.CharField(max_length=10, choices=SEVERITY_CHOICES, default='medium')
    status = models.CharField(max_length=15, choices=STATUS_CHOICES, default='open')
    
    # Location data
    latitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    longitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    address = models.CharField(max_length=300, blank=True)
    
    # Media
    image = models.ImageField(upload_to='issue_images/', null=True, blank=True)
    
    # User and timestamps
    reporter = models.ForeignKey(User, on_delete=models.CASCADE, related_name='reported_issues')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    # Voting and priority
    upvotes = models.IntegerField(default=0)
    downvotes = models.IntegerField(default=0)
    priority_score = models.FloatField(default=0.0)
    # Verification
    is_genuine = models.BooleanField(default=False)
    genuine_credited = models.BooleanField(default=False)
    
    class Meta:
        ordering = ['-priority_score', '-created_at']
    
    def __str__(self):
        return f"{self.title} - {self.category} ({self.status})"
    
    @property
    def vote_count(self):
        # Like-only count
        return self.upvotes
    
    def calculate_priority_score(self):
        # Priority calculation based on votes, reporter credit score, and category
        # Severity removed for now - can be re-enabled by uncommenting severity field and this code
        base_score = self.vote_count
        credit_multiplier = self.reporter.userprofile.credit_score / 100
        # severity_multiplier = {'low': 1, 'medium': 2, 'high': 3, 'critical': 5}[self.severity]
        category_multiplier = self.category.priority_multiplier if self.category else 1
        
        # self.priority_score = base_score * credit_multiplier * severity_multiplier * category_multiplier
        self.priority_score = base_score * credit_multiplier * category_multiplier
        self.save()
        return self.priority_score

class Vote(models.Model):
    VOTE_CHOICES = [
        (1, 'Upvote'),
        (-1, 'Downvote'),
    ]
    
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    issue = models.ForeignKey(Issue, on_delete=models.CASCADE, related_name='votes')
    vote_type = models.SmallIntegerField(choices=VOTE_CHOICES)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        unique_together = ('user', 'issue')
    
    def __str__(self):
        return f"{self.user.username} {'upvoted' if self.vote_type == 1 else 'downvoted'} {self.issue.title}"

class Comment(models.Model):
    issue = models.ForeignKey(Issue, on_delete=models.CASCADE, related_name='comments')
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    content = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['created_at']
    
    def __str__(self):
        return f"Comment by {self.user.username} on {self.issue.title}"

class CreditScoreHistory(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='credit_history')
    action = models.CharField(max_length=100)
    score_change = models.IntegerField()
    reason = models.TextField()
    issue = models.ForeignKey(Issue, on_delete=models.SET_NULL, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.user.username}: {self.action} ({self.score_change:+d})"

class Notification(models.Model):
    NOTIFICATION_TYPES = [
        ('issue_resolved', 'Issue Resolved'),
        ('account_deleted', 'Account Deleted'),
    ]
    
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='notifications')
    notification_type = models.CharField(max_length=20, choices=NOTIFICATION_TYPES)
    title = models.CharField(max_length=200)
    message = models.TextField()
    issue = models.ForeignKey(Issue, on_delete=models.CASCADE, null=True, blank=True)
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.user.username}: {self.title}"

class BlockedContact(models.Model):
    email = models.EmailField(unique=True, null=True, blank=True)
    phone_number = models.CharField(max_length=15, unique=True, null=True, blank=True)
    reason = models.TextField()
    blocked_by = models.ForeignKey(User, on_delete=models.CASCADE, related_name='blocked_contacts')
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-created_at']
    
    def __str__(self):
        return f"Blocked: {self.email or self.phone_number}"

class UserFeedback(models.Model):
    FEEDBACK_TYPES = [
        ('agree', 'I Agree with Admin Decision'),
        ('disagree', 'I Disagree with Admin Decision'),
        ('satisfied', 'I am Satisfied with Resolution'),
        ('unsatisfied', 'I am Not Satisfied with Resolution'),
    ]
    
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='feedback_given')
    issue = models.ForeignKey(Issue, on_delete=models.CASCADE, related_name='user_feedback')
    feedback_type = models.CharField(max_length=20, choices=FEEDBACK_TYPES)
    admin_action = models.CharField(max_length=50)  # Store what admin action this feedback is about
    description = models.TextField(help_text="Describe your feedback about the admin's decision")
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        unique_together = ('user', 'issue', 'admin_action')  # One feedback per user per issue per admin action
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.user.username} - {self.get_feedback_type_display()} on {self.issue.title}"
