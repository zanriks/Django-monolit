from django import forms
from django.contrib.auth.models import User
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth import password_validation
from django.core.exceptions import ValidationError
from .models import AdvUser, user_registrated, Profile, Question, Choice

class ChangeUserInfoForm(forms.ModelForm):
    email = forms.EmailField(required=True, label='Адрес электронной почты')
    avatar = forms.ImageField(label='Аватарка')

    class Meta:
        model = AdvUser
        fields = ('username', 'email', 'first_name', 'last_name', 'send_messages')

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance and hasattr(self.instance, 'profile'):
            self.fields['avatar'].initial = self.instance.profile.avatar

class AdvUserCreationForm(UserCreationForm):
    email = forms.EmailField(required=True, label='Email')
    avatar = forms.ImageField(required=True, label='Аватарка')

    def clean_password1(self):
        password1 = self.cleaned_data.get('password1')
        if password1:
            password_validation.validate_password(password1)
        return password1

    def clean(self):
        super().clean()
        password1 = self.cleaned_data.get('password1')
        password2 = self.cleaned_data.get('password2')
        if password1 and password2 and password1 != password2:
            errors = {'password2': ValidationError('Введенные пароли не совпадают', code='password_mismatch')}
            raise ValidationError(errors)

    def save(self, commit=True):
        user = super().save(commit=False)
        user.email = self.cleaned_data['email']
        if commit:
            user.save()
            avatar = self.cleaned_data.get('avatar')
            Profile.objects.create(user=user, avatar=avatar)
        return user

    class Meta:
        model = AdvUser
        fields = ('username', 'email', 'password1', 'password2', 'first_name', 'last_name', 'avatar')

class ChoiceForm(forms.ModelForm):
    class Meta:
        model = Choice
        fields = ['choice_text']
        widgets = {
            'choice_text': forms.TextInput(attrs={'placeholder': 'Введите вариант ответа...'}),
        }
        labels = {
            'choice_text': 'Вариант ответа',
        }

class QuestionForm(forms.ModelForm):
    class Meta:
        model = Question
        fields = ['question_text','description', 'image', 'end_date']
        widgets = {
            'description': forms.Textarea(attrs={'rows': 3, 'placeholder': 'Полное описание вопроса...'}),
            'end_date': forms.DateTimeInput(attrs={'type': 'datetime-local'}),
            'question_text': forms.TextInput(attrs={'placeholder': 'Введите текст вопроса...'}),
        }
        labels = {
            'question_text': 'Текст вопроса',
            'description': 'Полное описание',
            'end_date': 'Дата окончания голосования',
        }

class PostForm(forms.ModelForm):
    class Meta:
        model = Question
        fields = ['question_text', 'image', 'description', 'end_date']
        widgets = {
            'description': forms.Textarea(attrs={'rows': 3, 'placeholder': 'Полное описание вопроса...'}),
            'end_date': forms.DateTimeInput(attrs={'type': 'datetime-local'}),
            'question_text': forms.TextInput(attrs={'placeholder': 'Введите текст вопроса...'}),
        }
        labels = {
            'image': 'Изображение к посту',
            'question_text': 'Текст вопроса',
            'description': 'Полное описание',
            'end_date': 'Дата окончания голосования',
        }