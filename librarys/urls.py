from django.urls import path

from librarys.apps import LibrarysConfig
from librarys.views import (AuthorCreateAPIView, AuthorDestroyAPIView, AuthorListAPIView, AuthorRetrieveAPIView,
                            AuthorUpdateAPIView, BookCreateAPIView, BookDestroyAPIView, BookListAPIView,
                            BookRetrieveAPIView, BookUpdateAPIView, LikeCreateView, RentCreateAPIView, RentListAPIView,
                            RentRetrieveAPIView, RentUpdateAPIView)

app_name = LibrarysConfig.name


urlpatterns = [
    # CRUD для автора
    path('authors/', AuthorListAPIView.as_view(), name='author-list'),
    path('authors/create/', AuthorCreateAPIView.as_view(), name='author-create'),
    path('authors/<int:pk>/', AuthorRetrieveAPIView.as_view(), name='author-retrieve'),
    path('authors/<int:pk>/edit/', AuthorUpdateAPIView.as_view(), name='author-update'),
    path('authors/<int:pk>/delete/', AuthorDestroyAPIView.as_view(), name='author-delete'),

    # CRUD для книг
    path('books/', BookListAPIView.as_view(), name='book-list'),
    path('books/create/', BookCreateAPIView.as_view(), name='book-create'),
    path('books/<int:pk>/', BookRetrieveAPIView.as_view(), name='book-retrieve'),
    path('books/<int:pk>/edit/', BookUpdateAPIView.as_view(), name='book-update'),
    path('books/<int:pk>/delete/', BookDestroyAPIView.as_view(), name='book-delete'),
    path('books/<int:book_id>/like/', LikeCreateView.as_view(), name='like-create'),

    # CRUD для аренды
    path('rents/', RentListAPIView.as_view(), name='rent-list'),
    path('rents/retrieve/<int:pk>/', RentRetrieveAPIView.as_view(), name='rent-retrieve'),
    path('rents/create/', RentCreateAPIView.as_view(), name='rent-create'),
    path('rents/update/<int:pk>/', RentUpdateAPIView.as_view(), name='rent-update'),
]
