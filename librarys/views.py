from django.db.models import Count
from django.utils import timezone
from rest_framework import exceptions, generics, status
from rest_framework.exceptions import ValidationError
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from librarys.models import Author, Book, Like, Rent
from librarys.permissions import IsModerator, IsOwnerOrReadOnly
from librarys.serializers import AuthorSerializer, BookSerializer, RentSerializer


class AuthorCreateAPIView(generics.CreateAPIView):
    queryset = Author.objects.all()
    serializer_class = AuthorSerializer
    permission_classes = [IsAuthenticated, IsModerator]


class AuthorListAPIView(generics.ListAPIView):
    queryset = Author.objects.all()
    serializer_class = AuthorSerializer
    permission_classes = [AllowAny]


class AuthorDestroyAPIView(generics.DestroyAPIView):
    queryset = Author.objects.all()
    serializer_class = AuthorSerializer
    permission_classes = [IsAuthenticated, IsModerator]


class AuthorRetrieveAPIView(generics.RetrieveAPIView):
    queryset = Author.objects.all()
    serializer_class = AuthorSerializer
    permission_classes = [AllowAny]


class AuthorUpdateAPIView(generics.UpdateAPIView):
    queryset = Author.objects.all()
    serializer_class = AuthorSerializer
    permission_classes = [IsAuthenticated, IsModerator]


class BookCreateAPIView(generics.CreateAPIView):
    queryset = Book.objects.all()
    serializer_class = BookSerializer
    permission_classes = [IsAuthenticated, IsModerator]


class BookListAPIView(generics.ListAPIView):
    queryset = Book.objects.all()
    serializer_class = BookSerializer
    permission_classes = [AllowAny]

    def get_queryset(self):
        """ Возвращает список книг, отфильтрованных по количеству лайков и автору."""
        queryset = Book.objects.all()  # Начальный queryset
        # 1. Фильтрация по автору:
        author_name = self.request.query_params.get('author')  # Получаем параметр 'author' из URL
        if author_name:
            # Используем icontains для поиска по части имени
            queryset = queryset.filter(author__first_name__icontains=author_name)

        # 2. Сортировка по количеству лайков:
        order_by_likes = self.request.query_params.get('order_by_likes')  # Получаем параметр 'order_by_likes' из URL

        if order_by_likes:
            if order_by_likes.lower() == 'asc':
                # Сортировка по возрастанию
                queryset = queryset.annotate(like_count=Count('likes')).order_by('like_count')
            elif order_by_likes.lower() == 'desc':
                # Сортировка по убыванию
                queryset = queryset.annotate(like_count=Count('likes')).order_by('-like_count')
            else:
                # Если указано некорректное значение order_by_likes, можно вернуть
                # ошибку или просто игнорировать параметр
                pass  # игнорируем параметр

        return queryset

    def get_serializer_context(self):
        # Добавляем request в контекст сериализатора
        return {'request': self.request}


class BookDestroyAPIView(generics.DestroyAPIView):
    queryset = Book.objects.all()
    serializer_class = BookSerializer
    permission_classes = [IsAuthenticated, IsModerator]


class BookRetrieveAPIView(generics.RetrieveAPIView):
    queryset = Book.objects.all()
    serializer_class = BookSerializer
    permission_classes = [AllowAny]

    def get_queryset(self):
        return Book.objects.all()

    def get_serializer_context(self):
        # Добавляем request в контекст сериализатора
        return {'request': self.request}


class BookUpdateAPIView(generics.UpdateAPIView):
    queryset = Book.objects.all()
    serializer_class = BookSerializer
    permission_classes = [IsAuthenticated, IsModerator]


class RentListAPIView(generics.ListAPIView):
    queryset = Rent.objects.all()
    serializer_class = RentSerializer
    permission_classes = [IsAuthenticated | IsModerator]

    def get_queryset(self):
        user = self.request.user
        if user.is_staff:
            return Rent.objects.all()
        return Rent.objects.filter(user=user)


class RentRetrieveAPIView(generics.RetrieveAPIView):
    queryset = Rent.objects.all()
    serializer_class = RentSerializer
    permission_classes = [IsAuthenticated | IsModerator]

    def get_queryset(self):
        user = self.request.user
        if user.is_staff:
            return Rent.objects.all()
        return Rent.objects.filter(user=user)


class RentCreateAPIView(generics.CreateAPIView):
    queryset = Rent.objects.all()
    serializer_class = RentSerializer
    permission_classes = [IsAuthenticated]

    def perform_create(self, serializer):
        serializer.save(user=self.request.user, rental_period=28,
                        date_return=timezone.now() + timezone.timedelta(days=28))


class RentUpdateAPIView(generics.RetrieveUpdateAPIView):
    queryset = Rent.objects.all()
    serializer_class = RentSerializer
    permission_classes = [IsAuthenticated, IsOwnerOrReadOnly]

    def get_queryset(self):
        user = self.request.user
        if user.is_staff:
            return Rent.objects.all()
        return Rent.objects.filter(user=user)

    def perform_update(self, serializer):
        instance = self.get_object()  # Получаем текущий объект аренды
        if instance.status == 'returned':
            raise ValidationError("Нельзя вернуть книгу, которая уже возвращена.")  # Проверка перед обновлением

        try:
            serializer.save()
        except ValidationError as e:
            raise ValidationError(str(e))

    def get_object(self):
        """
        Получаем объект аренды и проверяем, что аренда принадлежит указанному пользователю.
        """
        rent_id = self.kwargs['pk']  # Получаем ID аренды из URL
        try:
            rent = Rent.objects.get(pk=rent_id)  # Получаем объект Rent
        except Rent.DoesNotExist:
            raise exceptions.NotFound("Аренда не найдена.")

        user = self.request.user  # Получаем текущего пользователя

        if rent.user != user:
            # Если это не тот пользователь, который взял книгу, возврат ошибки
            raise exceptions.PermissionDenied("Вы не можете изменять эту аренду.")

        return rent  # Возвращаем объект Rent


class LikeCreateView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, book_id):
        """
        Создает лайк для указанной книги от текущего пользователя.
        """
        try:
            book = Book.objects.get(pk=book_id)
        except Book.DoesNotExist:
            return Response({"detail": "Книга не найдена."}, status=status.HTTP_404_NOT_FOUND)

        user = request.user

        # Проверяем, не лайкнул ли пользователь уже эту книгу
        if Like.objects.filter(user=user, book=book).exists():
            return Response({"detail": "Вы уже поставили лайк этой книге."}, status=status.HTTP_400_BAD_REQUEST)

        # Создаем лайк
        Like.objects.create(user=user, book=book)

        return Response({"detail": "Лайк успешно поставлен."}, status=status.HTTP_201_CREATED)
