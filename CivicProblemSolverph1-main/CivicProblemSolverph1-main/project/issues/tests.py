from django.test import TestCase, Client
from django.contrib.auth.models import User
from django.urls import reverse
from .models import Issue, IssueCategory, UserProfile, CreditScoreHistory, Notification, BlockedContact, Vote

class CreditScoreTestCase(TestCase):
    def setUp(self):
        # Create test user
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpass123'
        )
        self.user_profile = UserProfile.objects.create(
            user=self.user,
            credit_score=100
        )
        
        # Create admin user
        self.admin = User.objects.create_user(
            username='admin',
            email='admin@example.com',
            password='adminpass123',
            is_staff=True
        )
        
        # Create test category
        self.category = IssueCategory.objects.create(
            name='Test Category',
            description='Test description'
        )
        
        # Create test issue
        self.issue = Issue.objects.create(
            title='Test Issue',
            description='Test description',
            category=self.category,
            reporter=self.user,
            status='open'
        )
        
        self.client = Client()
    
    def test_signup_creates_user_profile_with_100_credits(self):
        """Test that signup creates user profile with 100 credits for regular users"""
        response = self.client.post(reverse('signup'), {
            'username': 'newuser',
            'email': 'newuser@example.com',
            'password1': 'newpass123',
            'password2': 'newpass123',
            'phone_number': '1234567890',
            'address': 'Test Address'
        })
        
        self.assertEqual(response.status_code, 302)  # Redirect after successful signup
        
        new_user = User.objects.get(username='newuser')
        new_profile = UserProfile.objects.get(user=new_user)
        self.assertEqual(new_profile.credit_score, 100)
        
        # Check credit history
        history = CreditScoreHistory.objects.filter(user=new_user)
        self.assertEqual(history.count(), 1)
        self.assertEqual(history.first().action, 'Account Created')
    
    def test_admin_signup_does_not_create_user_profile(self):
        """Test that admin signup does not create user profile"""
        # Create admin user directly (since signup form doesn't allow setting is_staff)
        admin_user = User.objects.create_user(
            username='adminuser',
            email='admin@example.com',
            password='adminpass123',
            is_staff=True
        )
        
        # Check that no UserProfile was created
        with self.assertRaises(UserProfile.DoesNotExist):
            UserProfile.objects.get(user=admin_user)
    
    def test_resolved_issue_awards_credits(self):
        """Test that marking issue as resolved awards 10 credits"""
        self.client.login(username='admin', password='adminpass123')
        
        initial_credits = self.user_profile.credit_score
        
        response = self.client.post(reverse('update_issue_status', args=[self.issue.id]), {
            'status': 'resolved'
        })
        
        self.assertEqual(response.status_code, 200)
        
        # Refresh user profile
        self.user_profile.refresh_from_db()
        self.assertEqual(self.user_profile.credit_score, initial_credits + 10)
        
        # Check credit history
        history = CreditScoreHistory.objects.filter(user=self.user, issue=self.issue)
        self.assertEqual(history.count(), 1)
        self.assertEqual(history.first().score_change, 10)
    
    def test_false_issue_deducts_credits(self):
        """Test that marking issue as false deducts 20 credits"""
        self.client.login(username='admin', password='adminpass123')
        
        initial_credits = self.user_profile.credit_score
        
        response = self.client.post(reverse('update_issue_status', args=[self.issue.id]), {
            'status': 'false'
        })
        
        self.assertEqual(response.status_code, 200)
        
        # Refresh user profile
        self.user_profile.refresh_from_db()
        self.assertEqual(self.user_profile.credit_score, initial_credits - 20)
        
        # Check credit history
        history = CreditScoreHistory.objects.filter(user=self.user, issue=self.issue)
        self.assertEqual(history.count(), 1)
        self.assertEqual(history.first().score_change, -20)
    
    def test_negative_credit_score_deactivates_account(self):
        """Test that negative credit score deactivates account"""
        self.client.login(username='admin', password='adminpass123')
        
        # Set user credit to 10 so that -20 will make it negative
        self.user_profile.credit_score = 10
        self.user_profile.save()
        
        response = self.client.post(reverse('update_issue_status', args=[self.issue.id]), {
            'status': 'false'
        })
        
        self.assertEqual(response.status_code, 200)
        
        # Check that user is deleted
        with self.assertRaises(User.DoesNotExist):
            User.objects.get(username='testuser')
    
    def test_verify_issue_awards_credits_once(self):
        """Test that verifying issue awards credits only once"""
        self.client.login(username='admin', password='adminpass123')
        
        initial_credits = self.user_profile.credit_score
        
        # First verification
        response1 = self.client.post(reverse('verify_issue', args=[self.issue.id]))
        self.assertEqual(response1.status_code, 200)
        
        # Second verification (should not award credits again)
        response2 = self.client.post(reverse('verify_issue', args=[self.issue.id]))
        self.assertEqual(response2.status_code, 200)
        
        # Refresh user profile
        self.user_profile.refresh_from_db()
        self.assertEqual(self.user_profile.credit_score, initial_credits + 10)
        
        # Check only one credit history entry
        history = CreditScoreHistory.objects.filter(user=self.user, issue=self.issue)
        self.assertEqual(history.count(), 1)
    
    def test_admin_cannot_vote_on_issues(self):
        """Test that admin users cannot vote on issues"""
        self.client.login(username='admin', password='adminpass123')
        
        response = self.client.post(reverse('vote_issue', args=[self.issue.id]), {
            'vote_type': 1
        })
        
        self.assertEqual(response.status_code, 403)
        self.assertIn('Admin users cannot vote', response.json()['error'])
    
    def test_admin_cannot_comment_on_issues(self):
        """Test that admin users cannot comment on issues"""
        self.client.login(username='admin', password='adminpass123')
        
        response = self.client.post(reverse('issue_detail', args=[self.issue.id]), {
            'content': 'This is a test comment'
        })
        
        # Should redirect back to issue detail with error message
        self.assertEqual(response.status_code, 302)
        # Follow the redirect to check the message
        response = self.client.get(response.url)
        self.assertContains(response, 'Admin users cannot comment')
    
    def test_admin_user_profile_shows_admin_badge(self):
        """Test that admin user profile shows admin badge and no credit info"""
        self.client.login(username='admin', password='adminpass123')
        
        response = self.client.get(reverse('user_profile'))
        
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Admin')
        self.assertNotContains(response, 'Credit score')
    
    def test_resolved_issue_sends_notifications(self):
        """Test that resolving an issue sends notifications to voters"""
        # Create a voter for the issue
        voter = User.objects.create_user(
            username='voter',
            email='voter@example.com',
            password='voterpass123'
        )
        Vote.objects.create(user=voter, issue=self.issue, vote_type=1)
        
        self.client.login(username='admin', password='adminpass123')
        
        response = self.client.post(reverse('update_issue_status', args=[self.issue.id]), {
            'status': 'resolved'
        })
        
        self.assertEqual(response.status_code, 200)
        
        # Check that notification was created for the voter
        notifications = Notification.objects.filter(user=voter)
        self.assertEqual(notifications.count(), 1)
        self.assertEqual(notifications.first().notification_type, 'issue_resolved')
        self.assertIn('resolved', notifications.first().title.lower())
    
    def test_phone_number_required_in_signup(self):
        """Test that phone number is required during signup"""
        response = self.client.post(reverse('signup'), {
            'username': 'newuser',
            'email': 'newuser@example.com',
            'password1': 'newpass123',
            'password2': 'newpass123',
            'phone_number': '',  # Empty phone number
            'address': 'Test Address'
        })
        
        # Should not redirect (form should be invalid)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'This field is required')
    
    def test_blocked_contact_cannot_signup(self):
        """Test that blocked contacts cannot sign up"""
        # Block an email
        BlockedContact.objects.create(
            email='blocked@example.com',
            reason='Test blocking',
            blocked_by=self.admin
        )
        
        response = self.client.post(reverse('signup'), {
            'username': 'blockeduser',
            'email': 'blocked@example.com',
            'password1': 'newpass123',
            'password2': 'newpass123',
            'phone_number': '1234567890',
            'address': 'Test Address'
        })
        
        # Should not redirect (form should be invalid)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'blocked and cannot be used')
