import datetime
from django.conf import settings
from django.db import models
from django.utils import timezone
from django.contrib.auth.models import User, AbstractUser
from django.dispatch import Signal
from .utilities import send_activation_notification

user_registrated = Signal(['instance'])

def user_registrated_dispatcher(sender, **kwargs):
    send_activation_notification(user_registrated, **kwargs)

class AdvUser(AbstractUser):
    is_activated = models.BooleanField(default=True, db_index=True, verbose_name='Прошёл активацию')
    send_messages = models.BooleanField(default=True, verbose_name='Оповещать при новых комментариях')

    class Meta:
        pass

class Question(models.Model):
    question_text = models.CharField(max_length=100, verbose_name='Текст вопроса')
    description = models.TextField(verbose_name='Полное описание вопроса', blank=True, null=True)
    image = models.ImageField(verbose_name='Изображение', blank=True, null=True)
    pub_date = models.DateTimeField('date published')  # Убрали позиционный аргумент
    end_date = models.DateTimeField('end date', null=True, blank=True)  # Убрали позиционный аргумент
    author = models.ForeignKey(
        AdvUser,
        on_delete=models.CASCADE,
        verbose_name='Автор',
        null=True,
        blank=True
    )

    def is_published(self):
        """Проверяет, опубликован ли вопрос"""
        return self.pub_date <= timezone.now()

    def can_vote(self):
        """Проверяет, можно ли голосовать"""
        now = timezone.now()
        if self.end_date:
            return self.pub_date <= now <= self.end_date
        return self.pub_date <= now

    def is_expired(self):
        """Проверяет, истек ли срок жизни вопроса"""
        if self.end_date:
            return timezone.now() > self.end_date
        return False  # Если дата не установлена, вопрос не истекает

    def is_visible_to_public(self):
        """Проверяет, виден ли вопрос обычным пользователям"""
        return self.is_published() and not self.is_expired()

    def was_published_recently(self):
        """Проверяет, был ли вопрос опубликован недавно"""
        return self.pub_date >= timezone.now() - datetime.timedelta(days=1)

    def __str__(self):
        status = ""
        if self.is_expired():
            status = " [ИСТЕК]"
        elif not self.is_published():
            status = " [НЕ ОПУБЛИКОВАН]"
        return f"{self.question_text}{status}"

    class Meta:
        verbose_name = 'Вопрос'
        verbose_name_plural = 'Вопросы'
        ordering = ['-pub_date']

class Choice(models.Model):
    question = models.ForeignKey(Question, on_delete=models.CASCADE)
    choice_text = models.CharField(max_length=200)
    votes = models.IntegerField(default=0)

    def __str__(self):
        return self.choice_text

    def votes_percentage(self):
        # Возвращает процент голосов для этого варианта
        total_votes = self.question.choice_set.aggregate(total=models.Sum('votes'))['total']
        if total_votes and total_votes > 0:
            return (self.votes / total_votes) * 100
        return 0

    def __str__(self):
        return self.choice_text

    class Meta:
        verbose_name = 'Вариант ответа'
        verbose_name_plural = 'Варианты ответов'

class Vote(models.Model):
    # Модель для отслеживания голосов пользователей
    user = models.ForeignKey(AdvUser, on_delete=models.CASCADE, verbose_name='Пользователь')
    question = models.ForeignKey(Question, on_delete=models.CASCADE, verbose_name='Вопрос')
    choice = models.ForeignKey(Choice, on_delete=models.CASCADE, verbose_name='Выбранный вариант')
    voted_at = models.DateTimeField(auto_now_add=True, verbose_name='Время голосования')

    class Meta:
        unique_together = ['user', 'question']  # Один пользователь - один голос на вопрос
        verbose_name = 'Голос'
        verbose_name_plural = 'Голоса'

    def __str__(self):
        return f'{self.user.username} - {self.question.question_text}'

class Profile(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    avatar = models.ImageField(upload_to='avatars/', verbose_name='Аватар', blank=False)
    bio = models.TextField(max_length=500, blank=True, verbose_name='О себе')
    phone = models.CharField(max_length=20, blank=True, verbose_name='Телефон')

    def __str__(self):
        return f'{self.user.username} Profile'

class Post(models.Model):
    title = models.CharField(max_length=200, verbose_name='Заголовок')
    content = models.TextField(verbose_name='Текст поста')
    image = models.ImageField(upload_to='posts/', verbose_name='Изображение', blank=True, null=True)
    author = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, verbose_name='Автор')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='Дата создания')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='Последнее обновление')

    class Meta:
        verbose_name = 'Пост'
        verbose_name_plural = 'Посты'
        ordering = ['-created_at']

    def __str__(self):
        return self.title