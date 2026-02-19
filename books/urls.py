from django.urls import path

from . import views

app_name = "books"

urlpatterns = [
    # Аутентификация
    path("register/", views.register, name="register"),

    # Книги
    path("", views.book_list, name="book_list"),
    path("all/", views.book_all_list, name="book_all_list"),
    path("book/add/", views.book_create, name="book_create"),
    path("book/<int:pk>/", views.book_detail, name="book_detail"),
    path("book/<int:pk>/edit/", views.book_update, name="book_update"),
    path("book/<int:pk>/delete/", views.book_delete, name="book_delete"),
    path("book/<int:pk>/toggle-read/", views.book_toggle_read, name="book_toggle_read"),
    path("book/<int:pk>/tag/<int:tag_pk>/remove/", views.book_remove_tag, name="book_remove_tag"),
    path("book/<int:pk>/file/add/", views.book_file_add, name="book_file_add"),
    path("book/<int:pk>/file/<int:file_pk>/delete/", views.book_file_delete, name="book_file_delete"),

    # Отзывы
    path("book/<int:pk>/review/add/", views.review_create, name="review_create"),
    path("review/<int:pk>/delete/", views.review_delete, name="review_delete"),

    # Теги
    path("tags/", views.tag_list, name="tag_list"),
    path("tag/add/", views.tag_create, name="tag_create"),
    path("tag/<int:pk>/edit/", views.tag_update, name="tag_update"),
    path("tag/<int:pk>/delete/", views.tag_delete, name="tag_delete"),

    # Админ-инструменты (только для администраторов)
    path("admin-tools/reset-data/", views.reset_data, name="reset_data"),

    # Статистика
    path("stats/", views.stats, name="stats"),
]

 