# Book Review Platform (Backend)

A simplified Book Review Platform built with Django and Django REST Framework. Focus areas:

- Database design with constraints
- ORM usage with complex queries
- REST APIs with pagination and Swagger documentation

## Tech Stack

- Django 6.0.1
- Django REST Framework (DRF)
- drf-yasg (Swagger/OpenAPI docs)
- PostgreSQL (primary) with SQLite fallback for quickstart

## Setup

1. Create and activate a virtual environment (optional if using the included `venv/`):

```bash
python3 -m venv .venv
source .venv/bin/activate
```

2. Install dependencies:

```bash
pip install -r requirements.txt
```

3. Configure database (PostgreSQL recommended). Set environment variables (example):

```bash
export DB_ENGINE=django.db.backends.postgresql
export DB_NAME=bookreview
export DB_USER=postgres
export DB_PASSWORD=postgres
export DB_HOST=127.0.0.1
export DB_PORT=5432
```


4. Apply migrations:

```bash
python manage.py makemigrations
python manage.py migrate
```

5. Create a superuser (optional, for admin):

```bash
python manage.py createsuperuser
```

6. Run development server:

```bash
python manage.py runserver
```

## API Documentation

- Swagger UI: `/swagger/`
- Redoc: `/redoc/`
- OpenAPI JSON/YAML: `/swagger.json`, `/swagger.yaml`

## Entities (Schema)

We leverage Django's built-in `auth_user` model as the User entity.

- User (Django auth user)
  - id (PK)
  - username, first_name, last_name, email
- Book
  - id (PK)
  - title (string, max 255)
  - author (string, max 255)
  - published_date (date, nullable)
  - isbn (string, unique)
- Review
  - id (PK)
  - user (FK -> auth_user)
  - book (FK -> Book)
  - rating (int, 1–5)
  - review_text (text)
  - created_at (datetime, auto)

### Constraints

- A user can review multiple books (many reviews per user)
- A book can have multiple reviews (many reviews per book)
- A user cannot review the same book more than once: enforced with a unique constraint on `(user, book)`

See model definitions at `reviews/models.py`.

### Database Diagram

A simple ER diagram:

```
+-----------+       +---------+        +---------+
|   User    |1     n| Review  |n      1|  Book   |
|-----------|-------|---------|--------|---------|
| id (PK)   |       | id (PK) |       | id (PK) |
| email     |       | user_id |----+  | title   |
| name(*)   |       | book_id |<---+  | author  |
| ...       |       | rating  |       | isbn(U) |
+-----------+       | text    |       | pubdate |
                    | created |       +---------+
                    +---------+
```
(*) Using Django's `username`/`first_name`/`last_name` fields; `email` available.

You can re-create a diagram in tools like dbdiagram.io with the above or from the Django models.

## REST API Endpoints

Base path: `/api/`

- Books
  - `POST /api/books/` — Create a book
  - `GET /api/books/` — List books
  - `GET /api/books/{id}/` — Retrieve a specific book

- Reviews
  - `POST /api/books/{book_id}/reviews/add/` — Add a review to a book (no auth required; only once per user per book)
  - `GET /api/books/{book_id}/reviews/` — List reviews for a book (paginated, highest rating first)

- Analytics
  - `GET /api/books/top-rated/` — Top 3 highest-rated books (title, average rating, count)
  - `GET /api/reviewers/active/` — Users with more than 5 reviews (id, name, email, count)
  - `GET /api/reviewers/most-active/` — The single most active reviewer (id, name, email, count)

Swagger provides request/response schemas and allows trying endpoints interactively.

### Request/Response Examples

- Create Book

```http
POST /api/books/
Content-Type: application/json

{
  "title": "Clean Code",
  "author": "Robert C. Martin",
  "published_date": "2008-08-01",
  "isbn": "9780132350884"
}
```

- Add Review (by email & name; unique per user+book)

```http
POST /api/books/1/reviews/add/
Content-Type: application/json

{
  "email": "user@example.com",
  "name": "John Doe",
  "rating": 5,
  "review_text": "Excellent!"
}

201 Created
{
  "success": true,
  "message": "Review added successfully.",
  "data": {
    "id": 12,
    "user": 4,
    "user_email": "user@example.com",
    "reviewer_name": "John Doe",
    "book": 1,
    "rating": 5,
    "review_text": "Excellent!",
    "created_at": "2026-01-20T16:45:00.000Z"
  }
}

400 Bad Request (example)
{
  "success": false,
  "message": "Failed to add review.",
  "errors": {
    "email": "This field is required.",
    "name": "This field is required.",
    "rating": "This field is required.",
    "review_text": "This field is required."
  }
}

400 Bad Request (duplicate)
{
  "success": false,
  "message": "Failed to add review.",
  "errors": "You have already reviewed this book."
}
```

- List Reviews for a Book (paginated)

```http
GET /api/books/1/reviews/?page=1
```

- Top Rated Books

```http
GET /api/books/top-rated/
```

- Active Reviewers (> 5 reviews)

```http
GET /api/reviewers/active/

200 OK
[
  {
    "user_id": 4,
    "user_name": "jane.doe",
    "user_email": "jane@example.com",
    "reviews_count": 9
  },
  {
    "user_id": 2,
    "user_name": "john",
    "user_email": "john@example.com",
    "reviews_count": 7
  }
]
```

- Most Active Reviewer

```http
GET /api/reviewers/most-active/

200 OK
{
  "user_id": 4,
  "user_name": "jane.doe",
  "user_email": "jane@example.com",
  "reviews_count": 9
}
```

## ORM Queries (Code)

1. Top 3 books with highest average rating (title, avg, count)

```python
from django.db.models import Avg, Count
from reviews.models import Book

qs = (
    Book.objects.annotate(
        average_rating=Avg('reviews__rating'),
        reviews_count=Count('reviews')
    )
    .filter(reviews_count__gt=0)
    .order_by('-average_rating', '-reviews_count', 'title')[:3]
)
for b in qs:
    print(b.title, round(b.average_rating or 0, 2), b.reviews_count)
```

2. Users who reviewed more than 5 books (name and count)

```python
from django.contrib.auth import get_user_model
from django.db.models import Count

User = get_user_model()
qs = (
    User.objects.annotate(reviews_count=Count('reviews'))
    .filter(reviews_count__gt=5)
    .order_by('-reviews_count', 'id')
)
for u in qs:
    print(u.username, u.reviews_count)
```

3. Most active reviewer (max number of reviews)

```python
from django.contrib.auth import get_user_model
from django.db.models import Count

User = get_user_model()
u = (
    User.objects.annotate(reviews_count=Count('reviews'))
    .order_by('-reviews_count', 'id')
    .first()
)
print(u.username, u.reviews_count)
```

4. For a given book, fetch all reviews with reviewer name, rating, review text, sorted by highest rating

```python
from reviews.models import Review

qs = (
    Review.objects.filter(book_id=1)
    .select_related('user', 'book')
    .order_by('-rating', '-created_at')
)
for r in qs:
    print(r.user.username, r.rating, r.review_text)
```

## Design Notes

- Using Django's `AUTH_USER_MODEL` keeps auth robust and standard while satisfying the requirement for a `User` entity with `id` and `email`. Display names can be derived from `first_name`/`last_name`/`username`.
- Unique reviews per user per book enforced at the DB level via `UniqueConstraint` and at the serializer level for friendly errors.
- Pagination and ordering are implemented using DRF defaults and queryset `order_by`.
- Swagger documentation is provided via `drf-yasg` for easy exploration and sharing.

## Task Submission

- Public GitHub repository containing this codebase
- Include this README
- Include a schema diagram (ASCII above or export from your tool)
- Swagger docs available at `/swagger/`
