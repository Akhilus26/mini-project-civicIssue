from django.contrib import admin
from .models import UserProfile, IssueCategory, Issue, Vote, Comment, CreditScoreHistory, Notification, BlockedContact, UserFeedback

@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    list_display = ('user', 'credit_score', 'is_verified', 'created_at')
    list_filter = ('is_verified', 'created_at')
    search_fields = ('user__username', 'user__email')
    readonly_fields = ('created_at',)

@admin.register(IssueCategory)
class IssueCategoryAdmin(admin.ModelAdmin):
    list_display = ('name', 'priority_multiplier', 'description')
    search_fields = ('name',)

@admin.register(Issue)
class IssueAdmin(admin.ModelAdmin):
    # list_display = ('title', 'category', 'severity', 'status', 'reporter', 'vote_count', 'priority_score', 'created_at')  # Severity removed
    list_display = ('title', 'category', 'status', 'reporter', 'vote_count', 'priority_score', 'created_at')
    # list_filter = ('status', 'severity', 'category', 'created_at')  # Severity removed
    list_filter = ('status', 'category', 'created_at')
    search_fields = ('title', 'description', 'reporter__username')
    readonly_fields = ('created_at', 'updated_at', 'priority_score', 'upvotes', 'downvotes')
    fieldsets = (
        ('Basic Information', {
            # 'fields': ('title', 'description', 'category', 'severity', 'status')  # Severity removed
            'fields': ('title', 'description', 'category', 'status')
        }),
        ('Location', {
            'fields': ('latitude', 'longitude', 'address')
        }),
        ('Media', {
            'fields': ('image',)
        }),
        ('User Info', {
            'fields': ('reporter',)
        }),
        ('Voting & Priority', {
            'fields': ('upvotes', 'downvotes', 'priority_score'),
            'classes': ('collapse',)
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        })
    )
    
    def vote_count(self, obj):
        return obj.vote_count
    vote_count.short_description = 'Net Votes'

@admin.register(Vote)
class VoteAdmin(admin.ModelAdmin):
    list_display = ('user', 'issue', 'vote_type', 'created_at')
    list_filter = ('vote_type', 'created_at')
    search_fields = ('user__username', 'issue__title')
    readonly_fields = ('created_at',)

@admin.register(Comment)
class CommentAdmin(admin.ModelAdmin):
    list_display = ('user', 'issue', 'content_preview', 'created_at')
    list_filter = ('created_at',)
    search_fields = ('user__username', 'issue__title', 'content')
    readonly_fields = ('created_at',)
    
    def content_preview(self, obj):
        return obj.content[:50] + '...' if len(obj.content) > 50 else obj.content
    content_preview.short_description = 'Content Preview'

@admin.register(CreditScoreHistory)
class CreditScoreHistoryAdmin(admin.ModelAdmin):
    list_display = ('user', 'action', 'score_change', 'issue', 'created_at')
    list_filter = ('action', 'created_at')
    search_fields = ('user__username', 'action', 'reason')
    readonly_fields = ('created_at',)

@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = ('user', 'title', 'notification_type', 'is_read', 'created_at')
    list_filter = ('notification_type', 'is_read', 'created_at')
    search_fields = ('user__username', 'title', 'message')
    readonly_fields = ('created_at',)

@admin.register(BlockedContact)
class BlockedContactAdmin(admin.ModelAdmin):
    list_display = ('email', 'phone_number', 'reason', 'blocked_by', 'created_at')
    list_filter = ('created_at',)
    search_fields = ('email', 'phone_number', 'reason')
    readonly_fields = ('created_at',)

@admin.register(UserFeedback)
class UserFeedbackAdmin(admin.ModelAdmin):
    list_display = ('user', 'issue', 'feedback_type', 'admin_action', 'created_at')
    list_filter = ('feedback_type', 'admin_action', 'created_at')
    search_fields = ('user__username', 'issue__title', 'description')
    readonly_fields = ('created_at',)
    
    def get_queryset(self, request):
        return super().get_queryset(request).select_related('user', 'issue')
