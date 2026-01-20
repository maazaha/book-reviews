from django.contrib.auth import get_user_model
from rest_framework import serializers
from .models import Book, Review


class BookSerializer(serializers.ModelSerializer):
    class Meta:
        model = Book
        fields = ["id", "title", "author", "published_date", "isbn"]


class ReviewSerializer(serializers.ModelSerializer):
    user = serializers.PrimaryKeyRelatedField(read_only=True)
    user_email = serializers.EmailField(source="user.email", read_only=True)
    reviewer_name = serializers.CharField(source="user_name", read_only=True)
    book = serializers.PrimaryKeyRelatedField(read_only=True)
    email = serializers.EmailField(write_only=True, required=True)
    name = serializers.CharField(write_only=True, required=True, allow_blank=False)
    rating = serializers.IntegerField(min_value=1, max_value=5, required=True)
    review_text = serializers.CharField(required=True, allow_blank=False)

    class Meta:
        model = Review
        fields = ["id", "user", "user_email", "reviewer_name", "book", "rating", "review_text", "created_at", "email", "name"]
        read_only_fields = ["id", "created_at", "user", "book"]

    def validate(self, attrs):
        # book is expected to be injected from the view via serializer.save(book=book)
        errors = {}
        if attrs.get("email") in (None, ""):
            errors["email"] = "This field is required."
        if attrs.get("rating") in (None, ""):
            errors["rating"] = "This field is required."
        if attrs.get("review_text") in (None, ""):
            errors["review_text"] = "This field is required."
        if attrs.get("name") in (None, ""):
            errors["name"] = "This field is required."
        if errors:
            raise serializers.ValidationError(errors)
        return attrs

    def create(self, validated_data):
        from django.contrib.auth import get_user_model

        email = (validated_data.pop("email").strip().lower())
        name = validated_data.pop("name").strip()
        book = validated_data.get("book")
        if book is None:
            # The view must provide the book in save(book=book)
            raise serializers.ValidationError({"book": "Book is required."})

        User = get_user_model()
        # Try to find an existing user by email first
        user = User.objects.filter(email=email).first()
        if user is None:
            # Create a new user with a unique username derived from the email
            base_username = (email.split("@")[0] or email).strip()[:150]  # adhere to default max_length
            username = base_username
            suffix = 1
            while User.objects.filter(username=username).exists():
                username = f"{base_username}{suffix}"
                suffix += 1
            # Create user with an unusable password
            user = User.objects.create_user(username=username, email=email, password=None)
            user.set_unusable_password()
            # Set user's name from provided full name
            if name:
                parts = name.split()
                user.first_name = parts[0][:150]
                user.last_name = " ".join(parts[1:])[:150] if len(parts) > 1 else ""
            user.save()
        else:
            # If user exists but has no name and a name is provided, set it
            if name and not (getattr(user, 'first_name', '') or getattr(user, 'last_name', '')):
                parts = name.split()
                user.first_name = parts[0][:150]
                user.last_name = " ".join(parts[1:])[:150] if len(parts) > 1 else ""
                user.save()

        # Prevent duplicate reviews per user per book
        if Review.objects.filter(user=user, book=book).exists():
            raise serializers.ValidationError("You have already reviewed this book.")

        validated_data["user"] = user
        review = Review.objects.create(**validated_data)
        return review


class TopBookSerializer(serializers.Serializer):
    title = serializers.CharField()
    average_rating = serializers.FloatField()
    reviews_count = serializers.IntegerField()


class ActiveReviewerSerializer(serializers.Serializer):
    user_id = serializers.IntegerField()
    user_name = serializers.CharField()
    user_email = serializers.EmailField()
    reviews_count = serializers.IntegerField()
