from django.db import models
from django.conf import settings
from django.core.validators import MinValueValidator, MaxValueValidator


class Book(models.Model):
    title = models.CharField(max_length=255)
    author = models.CharField(max_length=255)
    published_date = models.DateField(null=True, blank=True)
    isbn = models.CharField(max_length=20, unique=True)

    def __str__(self) -> str:
        return f"{self.title} by {self.author}"


class Review(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='reviews')
    book = models.ForeignKey(Book, on_delete=models.CASCADE, related_name='reviews')
    rating = models.IntegerField(validators=[MinValueValidator(1), MaxValueValidator(5)])
    review_text = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=['user', 'book'], name='unique_user_book_review'),
        ]
        ordering = ['-created_at']

    def __str__(self) -> str:
        return f"Review({self.user_id} -> {self.book_id}): {self.rating}"

    @property
    def user_name(self) -> str:
        # Convenience accessor; prefers first+last if present
        user = self.user
        full = f"{getattr(user, 'first_name', '')} {getattr(user, 'last_name', '')}".strip()
        return full or getattr(user, 'username', '') or getattr(user, 'email', '')
