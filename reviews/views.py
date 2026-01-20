from django.db.models import Avg, Count
from django.shortcuts import get_object_or_404
from rest_framework import generics, permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView
from django.conf import settings
from django.contrib.auth import get_user_model

from .models import Book, Review
from .serializers import BookSerializer, ReviewSerializer, TopBookSerializer
from .serializers import ActiveReviewerSerializer


class BookListCreateView(generics.ListCreateAPIView):
    """Create and list books."""
    queryset = Book.objects.all().order_by('id')
    serializer_class = BookSerializer
    permission_classes = [permissions.AllowAny]


class BookRetrieveView(generics.RetrieveAPIView):
    """Retrieve a single book by ID."""
    queryset = Book.objects.all()
    serializer_class = BookSerializer
    permission_classes = [permissions.AllowAny]


class ReviewCreateView(generics.CreateAPIView):
    """Add a review for a given book (at most once per user)."""
    serializer_class = ReviewSerializer
    permission_classes = [permissions.AllowAny]

    def create(self, request, *args, **kwargs):
        book_id = self.kwargs.get('book_id')
        book = get_object_or_404(Book, pk=book_id)
        serializer = self.get_serializer(data=request.data)
        try:
            serializer.is_valid(raise_exception=True)
            serializer.save(book=book)
        except Exception as exc:
            from rest_framework.exceptions import ValidationError
            if isinstance(exc, ValidationError):
                detail = getattr(exc, 'detail', {"non_field_errors": [str(exc)]})
                return Response(
                    {"success": False, "message": "Failed to add review.", "errors": detail},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            # Unexpected error fallback
            payload = {"success": False, "message": "An unexpected error occurred while adding the review."}
            if getattr(settings, 'DEBUG', False):
                payload["error"] = str(exc)
            return Response(payload, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

        headers = self.get_success_headers(serializer.data)
        return Response(
            {"success": True, "message": "Review added successfully.", "data": serializer.data},
            status=status.HTTP_201_CREATED,
            headers=headers,
        )

    def perform_create(self, serializer):
        book_id = self.kwargs.get('book_id')
        book = get_object_or_404(Book, pk=book_id)
        # The serializer will use the provided email to find/create a user and
        # also enforce uniqueness of review per user per book.
        serializer.save(book=book)


class BookReviewListView(generics.ListAPIView):
    """List reviews for a given book, paginated and ordered by highest rating first."""
    serializer_class = ReviewSerializer
    permission_classes = [permissions.AllowAny]

    def get_queryset(self):
        book_id = self.kwargs.get('book_id')
        return (
            Review.objects.filter(book_id=book_id)
            .select_related('user', 'book')
            .order_by('-rating', '-created_at')
        )


class TopRatedBooksView(APIView):
    """Return top 3 books with highest average rating including title, average rating, and review count."""
    permission_classes = [permissions.AllowAny]

    def get(self, request, *args, **kwargs):
        qs = (
            Book.objects.annotate(
                average_rating=Avg('reviews__rating'),
                reviews_count=Count('reviews'),
            )
            .filter(reviews_count__gt=0)
            .order_by('-average_rating', '-reviews_count', 'title')[:3]
        )
        data = [
            {
                'title': b.title,
                'average_rating': round(b.average_rating or 0, 2),
                'reviews_count': b.reviews_count,
            }
            for b in qs
        ]
        serializer = TopBookSerializer(data, many=True)
        return Response(serializer.data)


class ActiveReviewersView(APIView):
    """Return users who reviewed more than 5 books, with their email and reviews count."""
    permission_classes = [permissions.AllowAny]

    def get(self, request, *args, **kwargs):
        User = get_user_model()
        qs = (
            User.objects.annotate(reviews_count=Count('reviews'))
            .filter(reviews_count__gt=5)
            .order_by('-reviews_count', 'id')
        )
        data = [
            {
                'user_id': u.id,
                'user_name': (getattr(u, 'first_name', '') + ' ' + getattr(u, 'last_name', '')).strip() or getattr(u, 'username', ''),
                'user_email': getattr(u, 'email', ''),
                'reviews_count': u.reviews_count,
            }
            for u in qs
        ]
        serializer = ActiveReviewerSerializer(data, many=True)
        return Response(serializer.data)


class MostActiveReviewerView(APIView):
    """Return the single most active reviewer (max number of reviews)."""
    permission_classes = [permissions.AllowAny]

    def get(self, request, *args, **kwargs):
        User = get_user_model()
        u = (
            User.objects.annotate(reviews_count=Count('reviews'))
            .order_by('-reviews_count', 'id')
            .first()
        )
        if not u or getattr(u, 'reviews_count', 0) == 0:
            return Response({})
        data = {
            'user_id': u.id,
            'user_name': (getattr(u, 'first_name', '') + ' ' + getattr(u, 'last_name', '')).strip() or getattr(u, 'username', ''),
            'user_email': getattr(u, 'email', ''),
            'reviews_count': u.reviews_count,
        }
        serializer = ActiveReviewerSerializer(data)
        return Response(serializer.data)

