from rest_framework import serializers

from .models import Book


class BookListSerializer(serializers.ModelSerializer):
    """Thin payload for list views — no heavy text fields."""

    class Meta:
        model = Book
        fields = [
            "id",
            "title",
            "author",
            "genre",
            "rating",
            "price",
            "cover_url",
            "sentiment",
            "created_at",
        ]


class BookDetailSerializer(serializers.ModelSerializer):
    """Full payload for detail views — includes description, body text, summary."""

    class Meta:
        model = Book
        fields = "__all__"
