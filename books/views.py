from django.contrib import messages
from django.contrib.auth import login, logout, get_user_model
from django.contrib.auth.decorators import login_required
from django.db.models import Q, Count, Avg
from django.core.paginator import Paginator
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse

from .forms import BookForm, ReviewForm, TagForm, BookFileForm, CustomUserCreationForm
from .models import Book, Review, Tag, BookFile, ReadingStatus

User = get_user_model()


def register(request):
    """
    Регистрация нового пользователя с указанием email.
    """
    if request.user.is_authenticated:
        return redirect("books:book_list")

    if request.method == "POST":
        form = CustomUserCreationForm(request.POST)
        if form.is_valid():
            user = form.save()
            # Автоматически логиним пользователя после успешной регистрации
            login(request, user)
            messages.success(request, "Аккаунт успешно создан, вы вошли в систему.")
            return redirect("books:book_list")
    else:
        form = CustomUserCreationForm()

    return render(request, "registration/register.html", {"form": form})


def logout_view(request):
    """
    Кастомная view для выхода из системы с явным редиректом на страницу входа.
    """
    logout(request)
    messages.success(request, "Вы успешно вышли из системы.")
    return redirect("login")


@login_required
def book_list(request):
    """
    Список книг текущего пользователя с поиском и простыми фильтрами.
    """
    q = request.GET.get("q", "").strip()
    genre = request.GET.get("genre", "").strip()
    status = request.GET.get("status", "").strip()
    tag_id = request.GET.get("tag", "").strip()

    books_qs = Book.objects.filter(user=request.user).prefetch_related("tags")

    if q:
        books_qs = books_qs.filter(
            Q(title__icontains=q)
            | Q(author__icontains=q)
            | Q(description__icontains=q)
            | Q(isbn__icontains=q)
        )

    if genre:
        books_qs = books_qs.filter(genre__icontains=genre)

    if status == "read":
        books_qs = books_qs.filter(
            reading_statuses__user=request.user,
            reading_statuses__is_read=True,
        )
    elif status == "unread":
        books_qs = books_qs.exclude(
            reading_statuses__user=request.user,
            reading_statuses__is_read=True,
        )

    if tag_id:
        books_qs = books_qs.filter(tags__id=tag_id)

    paginator = Paginator(books_qs, 10)
    page_number = request.GET.get("page")
    page_obj = paginator.get_page(page_number)

    # Получаем все теги пользователя для фильтра
    user_tags = Tag.objects.filter(books__user=request.user).distinct().order_by("name")

    # Получаем статусы чтения для книг на текущей странице
    statuses = {
        s.book_id: s.is_read
        for s in ReadingStatus.objects.filter(
            user=request.user,
            book__in=page_obj.object_list,
        )
    }
    for book in page_obj.object_list:
        book.is_read_for_user = statuses.get(book.id, False)

    context = {
        "page_obj": page_obj,
        "q": q,
        "genre": genre,
        "status": status,
        "tag_id": tag_id,
        "tags": user_tags,
    }
    return render(request, "books/book_list.html", context)


@login_required
def book_all_list(request):
    """
    Список всех книг, добавленных любыми пользователями (для просмотра и поиска).
    """
    q = request.GET.get("q", "").strip()
    genre = request.GET.get("genre", "").strip()
    tag_id = request.GET.get("tag", "").strip()

    # В общем списке по умолчанию показываем только публичные книги.
    # Администратор (is_staff) видит все книги.
    if request.user.is_staff:
        books_qs = Book.objects.all().select_related("user").prefetch_related("tags")
    else:
        books_qs = Book.objects.filter(is_public=True).select_related("user").prefetch_related("tags")

    if q:
        books_qs = books_qs.filter(
            Q(title__icontains=q)
            | Q(author__icontains=q)
            | Q(description__icontains=q)
            | Q(isbn__icontains=q)
        )

    if genre:
        books_qs = books_qs.filter(genre__icontains=genre)

    if tag_id:
        books_qs = books_qs.filter(tags__id=tag_id)

    paginator = Paginator(books_qs, 12)
    page_number = request.GET.get("page")
    page_obj = paginator.get_page(page_number)

    all_tags = Tag.objects.all().order_by("name")

    # Статусы чтения для книг на текущей странице
    statuses = {
        s.book_id: s.is_read
        for s in ReadingStatus.objects.filter(
            user=request.user,
            book__in=page_obj.object_list,
        )
    }
    for book in page_obj.object_list:
        book.is_read_for_user = statuses.get(book.id, False)

    context = {
        "page_obj": page_obj,
        "q": q,
        "genre": genre,
        "tag_id": tag_id,
        "tags": all_tags,
        "show_all_users": True,
    }
    return render(request, "books/book_list.html", context)


@login_required
def book_detail(request, pk):
    """
    Детальная информация о книге с отзывами.
    """
    book = get_object_or_404(Book, pk=pk)

    # Если книга приватная, её может смотреть только владелец или администратор
    if not book.is_public and not (book.user == request.user or request.user.is_staff):
        messages.error(request, "Эта книга доступна только её владельцу.")
        return redirect("books:book_list")
    reviews = book.reviews.select_related("user")
    review_form = ReviewForm()

    status = ReadingStatus.objects.filter(user=request.user, book=book).first()
    is_read_for_user = status.is_read if status else False

    return render(
        request,
        "books/book_detail.html",
        {
            "book": book,
            "reviews": reviews,
            "review_form": review_form,
            "is_read_for_user": is_read_for_user,
        },
    )


@login_required
def book_create(request):
    """
    Создание новой книги.
    """
    if request.method == "POST":
        form = BookForm(request.POST, request.FILES)
        if form.is_valid():
            book = form.save(commit=False)
            book.user = request.user
            book.save()

            # Сохраняем many-to-many связи (теги) вручную, без использования save_m2m
            tags = form.cleaned_data.get("tags")
            if tags is not None:
                book.tags.set(tags)

            messages.success(request, "Книга успешно добавлена.")
            return redirect("books:book_list")
    else:
        form = BookForm()

    return render(request, "books/book_form.html", {"form": form, "object": None})


@login_required
def book_update(request, pk):
    """
    Редактирование существующей книги.
    """
    book = get_object_or_404(Book, pk=pk, user=request.user)

    if request.method == "POST":
        form = BookForm(request.POST, request.FILES, instance=book)
        if form.is_valid():
            book = form.save()

            # Обновляем many-to-many связи (теги) вручную, без использования save_m2m
            tags = form.cleaned_data.get("tags")
            if tags is not None:
                book.tags.set(tags)

            messages.success(request, "Книга обновлена.")
            return redirect("books:book_detail", pk=book.pk)
    else:
        form = BookForm(instance=book)

    return render(request, "books/book_form.html", {"form": form, "object": book})


@login_required
def book_delete(request, pk):
    """
    Удаление книги (с подтверждением).
    """
    if request.user.is_staff:
        book = get_object_or_404(Book, pk=pk)
    else:
        book = get_object_or_404(Book, pk=pk, user=request.user)

    if request.method == "POST":
        book.delete()
        messages.success(request, "Книга удалена.")
        return redirect("books:book_list")

    return render(request, "books/book_confirm_delete.html", {"book": book})


@login_required
def book_toggle_read(request, pk):
    """
    Отметить книгу как прочитанную / непрочитанную.
    """
    book = get_object_or_404(Book, pk=pk)
    if request.method == "POST":
        status, _ = ReadingStatus.objects.get_or_create(user=request.user, book=book)
        status.is_read = not status.is_read
        status.save(update_fields=["is_read", "updated_at"])
        messages.info(
            request,
            "Статус книги обновлён: прочитана." if status.is_read else "Статус книги обновлён: не прочитана.",
        )
    return redirect("books:book_detail", pk=book.pk)


@login_required
def book_remove_tag(request, pk, tag_pk):
    """
    Удаление отдельного тега у конкретной книги.
    """
    book = get_object_or_404(Book, pk=pk, user=request.user)
    tag = get_object_or_404(Tag, pk=tag_pk)

    if request.method == "POST":
        book.tags.remove(tag)
        messages.success(request, f"Тег «{tag.name}» удалён из вашей книги.")

    return redirect("books:book_detail", pk=book.pk)


@login_required
def review_create(request, pk):
    """
    Добавление отзыва к книге.
    """
    book = get_object_or_404(Book, pk=pk, user=request.user)
    if request.method == "POST":
        # Проверяем, не существует ли уже отзыв от этого пользователя
        existing_review = Review.objects.filter(book=book, user=request.user).first()
        if existing_review:
            messages.warning(request, "Вы уже оставили отзыв на эту книгу. Вы можете удалить его и создать новый.")
            return redirect("books:book_detail", pk=book.pk)
        
        form = ReviewForm(request.POST)
        if form.is_valid():
            review = form.save(commit=False)
            review.book = book
            review.user = request.user
            review.save()
            messages.success(request, "Отзыв добавлен.")
    return redirect("books:book_detail", pk=book.pk)


@login_required
def review_delete(request, pk):
    """
    Удаление собственного отзыва.
    """
    review = get_object_or_404(Review, pk=pk, user=request.user)
    book_id = review.book_id
    if request.method == "POST":
        review.delete()
        messages.success(request, "Отзыв удалён.")
    return redirect("books:book_detail", pk=book_id)


@login_required
def stats(request):
    """
    Статистика по книгам текущего пользователя:
    - общее количество
    - прочитанные / непрочитанные
    - любимые жанры
    - статистика по тегам
    """
    user_books = Book.objects.filter(user=request.user)

    total_books = user_books.count()
    read_statuses = ReadingStatus.objects.filter(user=request.user, book__in=user_books, is_read=True)
    read_books = read_statuses.count()
    unread_books = total_books - read_books

    genres_stats = (
        user_books.exclude(genre="")
        .values("genre")
        .annotate(count=Count("id"))
        .order_by("-count")[:10]
    )

    # Статистика по тегам
    tags_stats = (
        Tag.objects.filter(books__user=request.user)
        .annotate(count=Count("books"))
        .order_by("-count")[:10]
    )

    # Средняя оценка прочитанных книг (учитываем только книги, отмеченные как прочитанные этим пользователем)
    avg_rating = (
        Review.objects.filter(
            book__user=request.user,
            book__reading_statuses__user=request.user,
            book__reading_statuses__is_read=True,
        ).aggregate(avg=Avg("rating"))["avg"]
        or 0
    )

    context = {
        "total_books": total_books,
        "read_books": read_books,
        "unread_books": unread_books,
        "genres_stats": genres_stats,
        "tags_stats": tags_stats,
        "avg_rating": avg_rating,
    }
    return render(request, "books/stats.html", context)


@login_required
def tag_create(request):
    """
    Создание нового тега.
    """
    if request.method == "POST":
        form = TagForm(request.POST)
        if form.is_valid():
            tag = form.save(commit=False)
            tag.created_by = request.user
            tag.save()
            messages.success(request, f"Тег «{tag.name}» создан.")
            return redirect("books:tag_list")
    else:
        form = TagForm()

    return render(request, "books/tag_form.html", {"form": form})


@login_required
def tag_list(request):
    """
    Список тегов текущего пользователя (администратор видит все теги).
    """
    if request.user.is_staff:
        tags = Tag.objects.all().order_by("name")
    else:
        tags = Tag.objects.filter(created_by=request.user).order_by("name")
    return render(request, "books/tag_list.html", {"tags": tags})


@login_required
def tag_update(request, pk):
    """
    Редактирование существующего тега.
    """
    if request.user.is_staff:
        tag = get_object_or_404(Tag, pk=pk)
    else:
        tag = get_object_or_404(Tag, pk=pk, created_by=request.user)
    if request.method == "POST":
        form = TagForm(request.POST, instance=tag)
        if form.is_valid():
            form.save()
            messages.success(request, f"Тег «{tag.name}» обновлён.")
            return redirect("books:tag_list")
    else:
        form = TagForm(instance=tag)

    return render(request, "books/tag_form.html", {"form": form})


@login_required
def tag_delete(request, pk):
    """
    Удаление тега (он также будет убран из всех книг).
    Обычный пользователь может удалять только свои теги, администратор — любые.
    """
    if request.user.is_staff:
        tag = get_object_or_404(Tag, pk=pk)
    else:
        tag = get_object_or_404(Tag, pk=pk, created_by=request.user)
    if request.method == "POST":
        tag_name = tag.name
        tag.delete()
        messages.success(request, f"Тег «{tag_name}» удалён.")
        return redirect("books:tag_list")

    return render(request, "books/tag_confirm_delete.html", {"tag": tag})


@login_required
def book_file_add(request, pk):
    """
    Добавление дополнительного файла к книге (например, PDF) с произвольным названием.
    """
    if request.user.is_staff:
        book = get_object_or_404(Book, pk=pk)
    else:
        book = get_object_or_404(Book, pk=pk, user=request.user)

    if request.method == "POST":
        form = BookFileForm(request.POST, request.FILES)
        if form.is_valid():
            book_file = form.save(commit=False)
            book_file.book = book
            book_file.save()
            messages.success(request, "Файл книги добавлен.")
            return redirect("books:book_detail", pk=book.pk)
    else:
        form = BookFileForm()

    return render(
        request,
        "books/book_file_form.html",
        {
            "form": form,
            "book": book,
        },
    )


@login_required
def book_file_delete(request, pk, file_pk):
    """
    Удаление файла книги. Может выполнить только владелец книги.
    """
    if request.user.is_staff:
        book = get_object_or_404(Book, pk=pk)
    else:
        book = get_object_or_404(Book, pk=pk, user=request.user)
    book_file = get_object_or_404(BookFile, pk=file_pk, book=book)


@login_required
def reset_data(request):
    """
    Полная очистка данных. Доступно только суперпользователю.
    Удаляет все книги, файлы книг, отзывы, теги и всех обычных пользователей.
    """
    if not request.user.is_superuser:
        messages.error(request, "Доступ запрещён.")
        return redirect("books:book_list")

    if request.method == "POST":
        # Удаляем связанные данные
        BookFile.objects.all().delete()
        Review.objects.all().delete()
        Book.objects.all().delete()
        Tag.objects.all().delete()
        # Удаляем всех пользователей, кроме суперпользователей
        User.objects.filter(is_superuser=False).delete()

        messages.success(request, "Все данные (книги, теги, файлы, отзывы и обычные пользователи) были удалены.")
        return redirect("books:book_list")

    return render(request, "books/reset_data.html")

    if request.method == "POST":
        book_file.delete()
        messages.success(request, "Файл книги удалён.")

    return redirect("books:book_detail", pk=book.pk)
