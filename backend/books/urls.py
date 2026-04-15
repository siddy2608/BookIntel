from django.urls import include, path
from rest_framework.routers import DefaultRouter

from . import views

router = DefaultRouter()
router.register(r"books", views.BookViewSet, basename="book")

# IMPORTANT: custom /books/... paths must come BEFORE the router include,
# otherwise the router's /books/<pk>/ pattern would eat "recommend" as a pk.
urlpatterns = [
    path("health/", views.health, name="health"),
    path("books/recommend/<int:book_id>/", views.recommend_books, name="recommend-books"),
    path("books/<int:book_id>/insights/refresh/", views.refresh_book_insights, name="refresh-insights"),
    path("books/<int:book_id>/reindex/", views.reindex_book, name="reindex-book"),
    path("books/upload/", views.upload_books, name="upload-books"),
    path("books/upload/file/", views.upload_book_file, name="upload-book-file"),
    path("books/ask/", views.ask_books, name="ask-books"),
    path("", include(router.urls)),
]
