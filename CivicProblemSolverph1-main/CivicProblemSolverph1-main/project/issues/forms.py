from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User
from .models import Issue, Comment, IssueCategory, UserProfile, BlockedContact, UserFeedback

class IssueForm(forms.ModelForm):
    class Meta:
        model = Issue
        # fields = ['title', 'description', 'category', 'severity', 'latitude', 'longitude', 'address', 'image']  # Severity removed
        fields = ['title', 'description', 'category', 'latitude', 'longitude', 'address', 'image']
        widgets = {
            'title': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Enter a clear, descriptive title'
            }),
            'description': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 4,
                'placeholder': 'Describe the issue in detail...'
            }),
            'category': forms.Select(attrs={'class': 'form-select'}),
            # 'severity': forms.Select(attrs={'class': 'form-select'}),  # Severity removed
            'latitude': forms.HiddenInput(attrs={'id': 'id_latitude'}),
            'longitude': forms.HiddenInput(attrs={'id': 'id_longitude'}),
            'address': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Location address'
            }),
            'image': forms.FileInput(attrs={
                'class': 'form-control',
                'accept': 'image/*'
            })
        }
    
    def __init__(self, *args, **kwargs):
        user = kwargs.pop('user', None)
        super().__init__(*args, **kwargs)
        self.fields['category'].queryset = IssueCategory.objects.all()
        self.fields['category'].empty_label = "Select a category"
        # Severity functionality removed - can be re-enabled by uncommenting severity field and this code
        # if user is None or not getattr(user, 'is_staff', False):
        #     self.fields['severity'].widget = forms.HiddenInput()
        #     self.fields['severity'].required = False
    
    def clean_latitude(self):
        latitude = self.cleaned_data.get('latitude')
        if latitude is None:
            raise forms.ValidationError('Please select a location on the map (latitude missing).')
        # Kerala latitude bounds: 8.0 to 13.0
        if not (8.0 <= float(latitude) <= 13.0):
            raise forms.ValidationError('Location must be within Kerala state. Please select a location within Kerala on the map.')
        return latitude
    
    def clean_longitude(self):
        longitude = self.cleaned_data.get('longitude')
        if longitude is None:
            raise forms.ValidationError('Please select a location on the map (longitude missing).')
        # Kerala longitude bounds: 74.0 to 78.0
        if not (74.0 <= float(longitude) <= 78.0):
            raise forms.ValidationError('Location must be within Kerala state. Please select a location within Kerala on the map.')
        return longitude

class CommentForm(forms.ModelForm):
    class Meta:
        model = Comment
        fields = ['content']
        widgets = {
            'content': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'placeholder': 'Add your comment...'
            })
        }

class SignupForm(UserCreationForm):
    email = forms.EmailField(required=True, widget=forms.EmailInput(attrs={'class': 'form-control'}))
    phone_number = forms.CharField(max_length=15, required=True, widget=forms.TextInput(attrs={'class': 'form-control'}))
    address = forms.CharField(required=False, widget=forms.Textarea(attrs={'class': 'form-control', 'rows': 3}))
    
    class Meta:
        model = User
        fields = ('username', 'email', 'password1', 'password2', 'phone_number', 'address')
        widgets = {
            'username': forms.TextInput(attrs={'class': 'form-control'}),
        }
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['password1'].widget.attrs.update({'class': 'form-control'})
        self.fields['password2'].widget.attrs.update({'class': 'form-control'})
    
    def clean_email(self):
        email = self.cleaned_data.get('email')
        if email and BlockedContact.objects.filter(email=email).exists():
            raise forms.ValidationError('This email address is blocked and cannot be used for registration.')
        return email
    
    def clean_phone_number(self):
        phone_number = self.cleaned_data.get('phone_number')
        if phone_number and BlockedContact.objects.filter(phone_number=phone_number).exists():
            raise forms.ValidationError('This phone number is blocked and cannot be used for registration.')
        return phone_number
    
    def save(self, commit=True):
        user = super().save(commit=False)
        user.email = self.cleaned_data['email']
        if commit:
            user.save()
            # Create user profile with initial credit score of 100 (only for non-admin users)
            if not user.is_staff:
                UserProfile.objects.create(
                    user=user,
                    credit_score=100,
                    phone_number=self.cleaned_data.get('phone_number', ''),
                    address=self.cleaned_data.get('address', '')
                )
        return user

class UserFeedbackForm(forms.ModelForm):
    class Meta:
        model = UserFeedback
        fields = ['feedback_type', 'description']
        widgets = {
            'feedback_type': forms.Select(attrs={
                'class': 'form-select mb-3'
            }),
            'description': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 4,
                'placeholder': 'Please share your thoughts about the admin\'s decision...'
            })
        }
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['feedback_type'].label = "Your Feedback"
        self.fields['description'].label = "Describe Your Feedback"
