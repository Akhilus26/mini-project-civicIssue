from django.urls import path
from . import views

urlpatterns = [
    path('', views.home, name='home'),
    path('login/', views.login_view, name='login'),
    path('signup/', views.signup_view, name='signup'),
    path('issue/<int:issue_id>/', views.issue_detail, name='issue_detail'),
    path('issue/<int:issue_id>/delete/', views.delete_issue, name='delete_issue'),
    path('create/', views.create_issue, name='create_issue'),
    path('vote/<int:issue_id>/', views.vote_issue, name='vote_issue'),
    path('admin-dashboard/', views.admin_dashboard, name='admin_dashboard'),
    path('issue/<int:issue_id>/verify/', views.verify_issue, name='verify_issue'),
    path('issue/<int:issue_id>/update-status/', views.update_issue_status, name='update_issue_status'),
    path('issue/<int:issue_id>/override-severity/', views.override_severity, name='override_severity'),
    path('admin/delete-user/<int:user_id>/', views.delete_user_account, name='delete_user_account'),
    path('profile/', views.user_profile, name='user_profile'),
    path('map/', views.issue_map, name='issue_map'),
    path('logout/', views.logout_view, name='logout'),
    path('issue/<int:issue_id>/feedback/', views.submit_feedback, name='submit_feedback'),
] 