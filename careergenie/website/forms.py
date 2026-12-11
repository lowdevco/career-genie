from django import forms

from .models import StudentProfile

TEXTAREA = forms.Textarea(attrs={'rows': 3})


class ProfileForm(forms.ModelForm):
    class Meta:
        model = StudentProfile
        fields = [
            'full_name', 'phone', 'location', 'college', 'education', 'year',
            'career_goal', 'interests', 'skills', 'dislikes', 'accessibility_needs',
        ]
        widgets = {'interests': TEXTAREA, 'skills': TEXTAREA, 'dislikes': TEXTAREA}


class CareerSearchForm(forms.ModelForm):
    class Meta:
        model = StudentProfile
        fields = ['interests', 'skills', 'education', 'dislikes', 'accessibility_needs']
        widgets = {
            'interests': forms.Textarea(attrs={'rows': 3, 'placeholder': 'Coding, design, helping people, finance, writing'}),
            'skills': forms.Textarea(attrs={'rows': 3, 'placeholder': 'Python, Excel, communication, Photoshop'}),
            'education': forms.TextInput(attrs={'placeholder': 'BCA, B.Tech Computer Science, B.Com, Class 12'}),
            'dislikes': forms.Textarea(attrs={'rows': 2, 'placeholder': 'Sales, heavy travel, public speaking'}),
            'accessibility_needs': forms.TextInput(attrs={'placeholder': 'Remote work, flexible hours, screen-reader friendly'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['interests'].required = True
        self.fields['skills'].required = True
        self.fields['education'].required = True
