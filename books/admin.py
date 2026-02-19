from django.contrib import admin

from .models import Book, Review, Tag


@admin.register(Tag)
class TagAdmin(admin.ModelAdmin):
    list_display = ["name", "color"]
    search_fields = ["name"]
    ordering = ["name"]


@admin.register(Book)
class BookAdmin(admin.ModelAdmin):
    list_display = ["title", "author", "user", "genre", "created_at"]
    list_filter = ["genre", "created_at", "user"]
    search_fields = ["title", "author", "description", "isbn"]
    readonly_fields = ["created_at", "updated_at"]
    filter_horizontal = ["tags"]
    fieldsets = (
        ("Основная информация", {
            "fields": ("user", "title", "author", "genre", "pages", "description")
        }),
        ("Дополнительно", {
            "fields": ("isbn", "cover_image", "tags")
        }),
        ("Даты чтения", {
            "fields": ("started_reading", "finished_reading")
        }),
        ("Системная информация", {
            "fields": ("created_at", "updated_at"),
            "classes": ("collapse",)
        }),
    )


@admin.register(Review)
class ReviewAdmin(admin.ModelAdmin):
    list_display = ["book", "user", "rating", "created_at"]
    list_filter = ["rating", "created_at"]
    search_fields = ["book__title", "user__username", "text"]
    readonly_fields = ["created_at"]
    ordering = ["-created_at"]
