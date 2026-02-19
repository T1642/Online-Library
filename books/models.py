from django.db import models
from django.contrib.auth import get_user_model
from django.urls import reverse

User = get_user_model()


class Tag(models.Model):
    """
    Тег для категоризации книг.
    """
    name = models.CharField("Название", max_length=50, unique=True)
    color = models.CharField(
        "Цвет",
        max_length=7,
        default="#007bff",
        help_text="HEX цвет (например, #007bff)",
    )
    created_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="created_tags",
        verbose_name="Создатель",
    )

    class Meta:
        ordering = ["name"]
        verbose_name = "Тег"
        verbose_name_plural = "Теги"

    def __str__(self) -> str:
        return self.name


class Book(models.Model):
    """
    Книга в личной библиотеке пользователя.
    """

    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="books",
        verbose_name="Владелец",
    )
    title = models.CharField("Название", max_length=255)
    author = models.CharField("Автор", max_length=255)
    genre = models.CharField("Жанр", max_length=100, blank=True)
    pages = models.PositiveIntegerField("Количество страниц", null=True, blank=True)
    description = models.TextField("Описание", blank=True)
    is_public = models.BooleanField(
        "Видна всем пользователям",
        default=True,
        help_text="Если выключено, книгу видите только вы",
    )
    # Новые поля для расширенного функционала
    cover_image = models.ImageField(
        "Обложка",
        upload_to="book_covers/",
        null=True,
        blank=True,
        help_text="Загрузите изображение обложки книги",
    )
    started_reading = models.DateField("Начало чтения", null=True, blank=True)
    finished_reading = models.DateField("Окончание чтения", null=True, blank=True)
    isbn = models.CharField("ISBN", max_length=20, blank=True, help_text="Международный стандартный номер книги")
    tags = models.ManyToManyField(Tag, related_name="books", blank=True, verbose_name="Теги")
    created_at = models.DateTimeField("Добавлена", auto_now_add=True)
    updated_at = models.DateTimeField("Обновлена", auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "Книга"
        verbose_name_plural = "Книги"

    def __str__(self) -> str:
        return f"{self.title} ({self.author})"

    def get_absolute_url(self):
        return reverse("books:book_detail", kwargs={"pk": self.pk})

    @property
    def reading_duration_days(self):
        """Вычисляет количество дней чтения книги."""
        if self.started_reading and self.finished_reading:
            return (self.finished_reading - self.started_reading).days
        return None


class Review(models.Model):
    """
    Отзыв пользователя на книгу.
    """

    RATING_CHOICES = [
        (1, "1 - Очень плохо"),
        (2, "2 - Плохо"),
        (3, "3 - Нормально"),
        (4, "4 - Хорошо"),
        (5, "5 - Отлично"),
    ]

    book = models.ForeignKey(
        Book,
        on_delete=models.CASCADE,
        related_name="reviews",
        verbose_name="Книга",
    )
    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="reviews",
        verbose_name="Автор отзыва",
    )
    rating = models.PositiveSmallIntegerField("Оценка", choices=RATING_CHOICES, default=5)
    text = models.TextField("Текст отзыва", blank=True)
    created_at = models.DateTimeField("Создан", auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "Отзыв"
        verbose_name_plural = "Отзывы"
        unique_together = [["book", "user"]]  # Один пользователь может оставить только один отзыв на книгу

    def __str__(self) -> str:
        return f"Отзыв на «{self.book}» от {self.user}"


class ReadingStatus(models.Model):
    """
    Статус чтения книги для конкретного пользователя.
    Один и тот же экземпляр книги может иметь разный статус для разных пользователей.
    """

    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="reading_statuses",
        verbose_name="Пользователь",
    )
    book = models.ForeignKey(
        Book,
        on_delete=models.CASCADE,
        related_name="reading_statuses",
        verbose_name="Книга",
    )
    is_read = models.BooleanField("Прочитана", default=False)
    created_at = models.DateTimeField("Создано", auto_now_add=True)
    updated_at = models.DateTimeField("Обновлено", auto_now=True)

    class Meta:
        unique_together = [["user", "book"]]
        verbose_name = "Статус чтения"
        verbose_name_plural = "Статусы чтения"

    def __str__(self) -> str:
        return f"{self.user} — {self.book} ({'прочитана' if self.is_read else 'не прочитана'})"


class BookFile(models.Model):
    """
    Дополнительный файл книги (например, PDF), который пользователь может загрузить и назвать.
    """

    book = models.ForeignKey(
        Book,
        on_delete=models.CASCADE,
        related_name="files",
        verbose_name="Книга",
    )
    name = models.CharField("Название файла", max_length=255)
    file = models.FileField(
        "Файл",
        upload_to="book_files/",
    )
    created_at = models.DateTimeField("Добавлен", auto_now_add=True)

    class Meta:
        ordering = ["created_at"]
        verbose_name = "Файл книги"
        verbose_name_plural = "Файлы книги"

    def __str__(self) -> str:
        return f"{self.name} ({self.book})"
