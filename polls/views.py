from django.shortcuts import render, get_object_or_404, redirect
from django.http import HttpResponseRedirect
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import LoginView
from django.template.context_processors import request
from django import forms
from .models import Question, Choice, Vote, AdvUser, Profile, Post
from .forms import ChangeUserInfoForm, AdvUserCreationForm, QuestionForm, PostForm
from django.urls import reverse
from django.views import generic
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.messages.views import SuccessMessageMixin
from django.views.generic import ListView, DetailView, CreateView, UpdateView, DeleteView
from django.contrib.auth.views import PasswordChangeView
from .forms import ChangeUserInfoForm, AdvUserCreationForm, QuestionForm
from django.urls import reverse_lazy
from django.contrib import messages
from django.utils import timezone
from django.contrib.auth import logout
from django.views.generic.base import TemplateView


class IndexView(generic.ListView):
    template_name = 'polls/index.html'
    context_object_name = 'latest_question_list'
    paginate_by = 10

    def get_queryset(self):
        """Показываем только активные вопросы для обычных пользователей"""
        if self.request.user.is_staff:
            # Администраторы видят все вопросы
            return Question.objects.order_by('-pub_date')
        else:
            # Обычные пользователи видят только активные вопросы
            now = timezone.now()
            return Question.objects.filter(
                pub_date__lte=now
            ).order_by('-pub_date')

    def get_context_data(self, **kwargs):
        """Добавляем посты в контекст"""
        context = super().get_context_data(**kwargs)

        # Просто показываем все посты, если нет поля is_published
        context['post_list'] = Post.objects.all().order_by('-created_at')

        return context

class DetailView(generic.DetailView):
    model = Question
    template_name = 'polls/detail.html'

    def get_queryset(self):
        if self.request.user.is_staff:
            return Question.objects.all()
        else:
            now = timezone.now()
            return Question.objects.filter(pub_date__lte=now)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        question = self.get_object()

        # Проверяем, голосовал ли пользователь
        user_vote = None
        if self.request.user.is_authenticated:
            try:
                user_vote = Vote.objects.get(user=self.request.user, question=question)
                context['user_choice'] = user_vote.choice
            except Vote.DoesNotExist:
                pass

        # Определяем, может ли пользователь голосовать
        context['user_vote'] = user_vote
        context['can_vote'] = (
                self.request.user.is_authenticated and
                question.can_vote() and
                not user_vote
        )

        return context

class ResultsView(generic.DetailView):
    model = Question
    template_name = 'polls/results.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        question = self.get_object()

        # Получаем все варианты ответов
        choices = question.choice_set.all()

        # Вычисляем общее количество голосов
        total_votes = sum(choice.votes for choice in choices)

        # Добавляем проценты для каждого варианта
        for choice in choices:
            if total_votes > 0:
                choice.percentage = round((choice.votes / total_votes) * 100, 1)
            else:
                choice.percentage = 0

        context['choices'] = choices
        context['total_votes'] = total_votes
        context['question'] = question

        return context

@login_required
def vote(request, question_id):
    question = get_object_or_404(Question, pk=question_id)

    # Проверяем, можно ли голосовать по времени
    if not question.can_vote():
        messages.error(request, "Голосование для этого вопроса завершено.")
        return HttpResponseRedirect(reverse('polls:detail', args=(question.id,)))

    # Проверяем, не голосовал ли пользователь уже
    try:
        existing_vote = Vote.objects.get(user=request.user, question=question)
        messages.error(request, "Вы уже голосовали по этому вопросу.")
        return HttpResponseRedirect(reverse('polls:detail', args=(question.id,)))
    except Vote.DoesNotExist:
        pass

    try:
        selected_choice = question.choice_set.get(pk=request.POST['choice'])
    except (KeyError, Choice.DoesNotExist):
        # Показываем форму с ошибкой
        return render(request, 'polls/detail.html', {
            'question': question,
            'error_message': 'Вы не сделали выбор. Пожалуйста, выберите вариант ответа.'
        })
    else:
        # Увеличиваем счетчик голосов
        selected_choice.votes += 1
        selected_choice.save()

        # Сохраняем информацию о голосовании
        Vote.objects.create(
            user=request.user,
            question=question,
            choice=selected_choice
        )

        messages.success(request, "Ваш голос учтен!")
        return HttpResponseRedirect(reverse('polls:results', args=(question.id,)))

class BBLoginView(LoginView):
    template_name = 'polls/login.html'

@login_required
def profile(request):
    return render(request, 'polls/profile.html')

def logout_view(request):
    logout(request)
    messages.success(request, "Вы успешно вышли из системы.")
    return redirect('polls:index')

class ChangeUserInfoView(SuccessMessageMixin, LoginRequiredMixin, UpdateView):
    model = AdvUser
    template_name = 'polls/change_user_info.html'
    form_class = ChangeUserInfoForm
    success_url = reverse_lazy('polls:profile')
    success_message = 'Личные данные пользователя изменены'

    def dispatch(self, request, *args, **kwargs):
        self.user_id = request.user.pk
        return super().dispatch(request, *args, **kwargs)

    def get_object(self, queryset=None):
        if not queryset:
            queryset = self.get_queryset()
        return get_object_or_404(queryset, pk=self.user_id)

    def form_valid(self, form):
        # Сохраняем пользователя
        response = super().form_valid(form)

        # Обрабатываем аватарку
        avatar = form.cleaned_data.get('avatar')
        profile, created = Profile.objects.get_or_create(user=self.object)
        if avatar:
            # Обновляем аватар в профиле
            profile.avatar = avatar
            profile.save()
        elif avatar is False:
            # Если аватар удален
            profile.avatar = None
            profile.save()

        return response

class BBPasswordChangeView(SuccessMessageMixin, LoginRequiredMixin, PasswordChangeView):
    template_name = 'polls/change_password.html'
    success_url = reverse_lazy('polls:profile')
    success_message = 'Пароль пользователя изменён'

class RegisterUserView(generic.CreateView):
    model = AdvUser
    template_name = 'polls/register.html'
    form_class = AdvUserCreationForm
    success_url = reverse_lazy('polls:register_done')

class RegisterDoneView(TemplateView):
    template_name = 'polls/register_done.html'

class DeleteUserView(LoginRequiredMixin, DeleteView):
    model = AdvUser
    template_name = 'polls/delete_user.html'
    success_url = reverse_lazy('polls:index')

    def dispatch(self, request, *args, **kwargs):
        self.user_id = request.user.pk
        return super().dispatch(request, *args, **kwargs)

    def delete(self, request, *args, **kwargs):
        user = self.get_object()
        logout(request)
        messages.add_message(request, messages.SUCCESS, 'Пользователь удалён')
        return super().delete(request, *args, **kwargs)

    def get_object(self, queryset=None):
        if not queryset:
            queryset = self.get_queryset()
        return get_object_or_404(queryset, pk=self.user_id)

@login_required
def create_question(request):
    ChoiceFormSet = forms.inlineformset_factory(
        Question,
        Choice,
        fields=('choice_text',),
        extra=3,
        can_delete=True,
        min_num=2,
        validate_min=True,
        widgets={
            'choice_text': forms.TextInput(attrs={'placeholder': 'Введите вариант ответа...'})
        }
    )

    if request.method == 'POST':
        form = QuestionForm(request.POST, request.FILES)
        if form.is_valid():
            question = form.save(commit=False)
            question.author = request.user
            question.pub_date = timezone.now()
            question.save()

            # Создаем FormSet для вариантов ответов
            choice_formset = ChoiceFormSet(request.POST, instance=question)
            if choice_formset.is_valid():
                choice_formset.save()
                messages.success(request, "Вопрос успешно создан!")
                return redirect('polls:detail', pk=question.pk)
            else:
                # Если FormSet невалиден, удаляем вопрос и показываем ошибки
                question.delete()
                messages.error(request, "Ошибка в вариантах ответов. Пожалуйста, проверьте введенные данные.")
        else:
            messages.error(request, "Ошибка в форме вопроса. Пожалуйста, проверьте введенные данные.")
    else:
        form = QuestionForm()
        choice_formset = ChoiceFormSet()  # Пустой FormSet для GET-запроса

    return render(request, 'polls/create_question.html', {
        'form': form,
        'choice_formset': choice_formset
    })

class PostListView(ListView):
    model = Post
    template_name = 'polls/post_list.html'
    context_object_name = 'posts'
    paginate_by = 10

    def get_queryset(self):
        return Post.objects.select_related('author').order_by('-created_at')

class PostDetailView(DetailView):
    model = Post
    template_name = 'polls/post_detail.html'
    context_object_name = 'post'

    def get_queryset(self):
        return Post.objects.select_related('author')

class PostCreateView(LoginRequiredMixin, CreateView):
    model = Post
    form_class = PostForm
    template_name = 'polls/post_form.html'
    success_url = reverse_lazy('polls:post_list')

    def form_valid(self, form):
        form.instance.author = self.request.user
        return super().form_valid(form)

class PostUpdateView(LoginRequiredMixin, UpdateView):
    model = Post
    form_class = PostForm
    template_name = 'polls/post_form.html'
    success_url = reverse_lazy('polls:post_list')

    def get_queryset(self):
        return self.model.objects.filter(author=self.request.user)

class PostDeleteView(LoginRequiredMixin, DeleteView):
    model = Post
    template_name = 'polls/post_confirm_delete.html'
    success_url = reverse_lazy('polls:post_list')

    def get_queryset(self):
        return self.model.objects.filter(author=self.request.user)