from django.urls import path
from .views import (
    BookListCreateView,
    BookRetrieveView,
    ReviewCreateView,
    BookReviewListView,
    TopRatedBooksView,
    ActiveReviewersView,
    MostActiveReviewerView,
)

urlpatterns = [
    # Books
    path("books/", BookListCreateView.as_view(), name="book-list-create"),
    path("books/<int:pk>/", BookRetrieveView.as_view(), name="book-detail"),

    # Reviews for a book
    path("books/<int:book_id>/reviews/", BookReviewListView.as_view(), name="book-reviews"),
    path("books/<int:book_id>/reviews/add/", ReviewCreateView.as_view(), name="book-review-add"),

    # Top rated books
    path("books/top-rated/", TopRatedBooksView.as_view(), name="top-rated-books"),
    path("reviewers/active/", ActiveReviewersView.as_view(), name="active-reviewers"),
    path("reviewers/most-active/", MostActiveReviewerView.as_view(), name="most-active-reviewer"),
]
