from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import UserCreationForm

from .models import Book, Review, Tag, BookFile

User = get_user_model()


class BookForm(forms.ModelForm):
    """
    Форма для создания и редактирования книг.
    """

    class Meta:
        model = Book
        fields = [
            "title",
            "author",
            "genre",
            "pages",
            "description",
            "is_public",
            "cover_image",
            "isbn",
            "started_reading",
            "finished_reading",
            "tags",
        ]
        widgets = {
            "title": forms.TextInput(attrs={"class": "form-control", "placeholder": "Введите название книги"}),
            "author": forms.TextInput(attrs={"class": "form-control", "placeholder": "Введите имя автора"}),
            "genre": forms.TextInput(attrs={"class": "form-control", "placeholder": "Например: Фантастика"}),
            "pages": forms.NumberInput(attrs={"class": "form-control", "placeholder": "Количество страниц"}),
            "description": forms.Textarea(attrs={"class": "form-control", "rows": 5, "placeholder": "Описание книги"}),
            "is_public": forms.CheckboxInput(attrs={"class": "form-check-input"}),
            "cover_image": forms.FileInput(attrs={"class": "form-control", "accept": "image/*"}),
            "isbn": forms.TextInput(attrs={"class": "form-control", "placeholder": "ISBN (необязательно)"}),
            "started_reading": forms.DateInput(attrs={"class": "form-control", "type": "date"}),
            "finished_reading": forms.DateInput(attrs={"class": "form-control", "type": "date"}),
            "tags": forms.SelectMultiple(attrs={"class": "form-select"}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["tags"].queryset = Tag.objects.all().order_by("name")
        self.fields["tags"].required = False


class BookFileForm(forms.ModelForm):
    """
    Форма для добавления дополнительных файлов книги.
    """

    class Meta:
        model = BookFile
        fields = ["name", "file"]
        widgets = {
            "name": forms.TextInput(attrs={"class": "form-control", "placeholder": "Например: Основной PDF, Черновик"}),
            "file": forms.FileInput(attrs={"class": "form-control"}),
        }


class ReviewForm(forms.ModelForm):
    """
    Форма для добавления отзыва к книге.
    """

    RATING_CHOICES = [
        (1, "1 - Очень плохо"),
        (2, "2 - Плохо"),
        (3, "3 - Нормально"),
        (4, "4 - Хорошо"),
        (5, "5 - Отлично"),
    ]

    rating = forms.ChoiceField(
        label="Оценка",
        choices=RATING_CHOICES,
        widget=forms.Select(attrs={"class": "form-select"}),
    )

    class Meta:
        model = Review
        fields = ["rating", "text"]
        widgets = {
            "text": forms.Textarea(attrs={"class": "form-control", "rows": 4, "placeholder": "Ваш отзыв о книге"}),
        }


class TagForm(forms.ModelForm):
    """
    Форма для создания тегов.
    """

    class Meta:
        model = Tag
        fields = ["name", "color"]
        widgets = {
            "name": forms.TextInput(attrs={"class": "form-control", "placeholder": "Название тега"}),
            "color": forms.TextInput(attrs={"class": "form-control", "type": "color"}),
        }


class CustomUserCreationForm(UserCreationForm):
    """
    Расширенная форма регистрации с обязательным email.
    """

    email = forms.EmailField(
        required=True,
        label="Email",
        widget=forms.EmailInput(attrs={"class": "form-control", "placeholder": "you@example.com"}),
    )

    class Meta(UserCreationForm.Meta):
        model = User
        fields = ("username", "email", "password1", "password2")

    def clean_email(self):
        email = self.cleaned_data.get("email")
        if email and User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError("Пользователь с таким email уже существует.")
        return email


