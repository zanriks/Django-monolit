from django.contrib import admin
from .models import AdvUser, Profile, Question, Choice, Vote

@admin.register(AdvUser)
class AdvUserAdmin(admin.ModelAdmin):
    list_display = ['username', 'email', 'first_name', 'last_name', 'is_activated', 'send_messages']
    list_filter = ['is_activated', 'send_messages']
    search_fields = ['username', 'email', 'first_name', 'last_name']

@admin.register(Profile)
class ProfileAdmin(admin.ModelAdmin):
    list_display = ['user', 'phone']
    search_fields = ['user__username', 'phone']

@admin.register(Question)
class QuestionAdmin(admin.ModelAdmin):
    list_display = ['question_text', 'get_author', 'pub_date', 'end_date', 'is_published', 'can_vote']
    list_filter = ['pub_date', 'end_date']
    search_fields = ['question_text', 'description']
    date_hierarchy = 'pub_date'
    
    def get_author(self, obj):
        return obj.author.username
    get_author.short_description = 'Автор'  # Заголовок колонки
    
    def is_published(self, obj):
        # Проверяет, опубликован ли вопрос
        from django.utils import timezone
        return obj.pub_date <= timezone.now()
    is_published.boolean = True  # Отображать как иконку
    is_published.short_description = 'Опубликован'
    
    def can_vote(self, obj):
        # Проверяет, можно ли голосовать
        from django.utils import timezone
        now = timezone.now()
        if obj.end_date:
            return obj.pub_date <= now <= obj.end_date
        return obj.pub_date <= now
    can_vote.boolean = True
    can_vote.short_description = 'Можно голосовать'

@admin.register(Choice)
class ChoiceAdmin(admin.ModelAdmin):
    list_display = ['question', 'choice_text', 'votes', 'get_votes_percentage']
    list_filter = ['question']
    search_fields = ['choice_text']
    
    def get_votes_percentage(self, obj):
        # Отображает процент голосов
        return f"{obj.votes_percentage():.1f}%"
    get_votes_percentage.short_description = 'Процент голосов'

@admin.register(Vote)
class VoteAdmin(admin.ModelAdmin):
    list_display = ['user', 'question', 'choice', 'voted_at']
    list_filter = ['voted_at', 'question']
    search_fields = ['user__username', 'question__question_text']