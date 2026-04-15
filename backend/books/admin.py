from django.contrib import admin

from .models import Book


@admin.register(Book)
class BookAdmin(admin.ModelAdmin):
    list_display = ("id", "title", "author", "genre", "rating", "price", "created_at")
    list_filter = ("genre", "sentiment", "rating")
    search_fields = ("title", "author", "description")
    readonly_fields = ("created_at", "updated_at")
