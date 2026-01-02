from django import forms
from .models import Post
from .models import ServiceRequest, DataAccessRequest, DataDeletionRequest

class DataAccessForm(forms.ModelForm):
    class Meta:
        model = DataAccessRequest
        fields = ['name', 'email', 'reason']


class DataDeletionForm(forms.ModelForm):
    class Meta:
        model = DataDeletionRequest
        fields = ['name', 'email', 'reason']


class PostForm(forms.ModelForm):
    class Meta:
        model = Post
        fields = ['title', 'content', 'image', 'video', 'document']
        
class ServiceRequestForm(forms.ModelForm):
    class Meta:
        model = ServiceRequest
        fields = ['name', 'email', 'description', 'budget', 'file']
        widgets = {
            'description': forms.Textarea(attrs={'rows':4}),
            'budget': forms.NumberInput(attrs={'step':'0.01'}),
        }
