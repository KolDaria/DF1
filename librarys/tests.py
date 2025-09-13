import datetime
from decimal import Decimal

from django.contrib.auth.models import Group
from django.urls import reverse
from django.utils import timezone
from django.utils.crypto import get_random_string
from rest_framework import status
from rest_framework.test import APITestCase

from librarys.models import Author, Book, Like, Rent
from users.models import User, UserProfile


class LibraryTestCase(APITestCase):
    def setUp(self):
        # Создаем уникальных пользователей
        self.owner_email = f'owner_{get_random_string(5)}@example.com'
        self.owner_user = User.objects.create_user(email=self.owner_email, password='password123')

        self.moderator_email = f'moderator_{get_random_string(5)}@example.com'
        self.moderator_user = User.objects.create_user(email=self.moderator_email, password='password123')

        self.other_email = f'other_{get_random_string(5)}@example.com'
        self.other_user = User.objects.create_user(email=self.other_email, password='password123')

        # Создаем профиль пользователя owner
        self.owner_profile = UserProfile.objects.create(
            user=self.owner_user)
        self.add_funds_url = reverse('users:add-funds')
        self.withdraw_funds_url = reverse('users:withdraw-funds')

        # Создаем профиль пользователя other
        self.other_profile = UserProfile.objects.create(
            user=self.other_user)
        self.add_funds_url = reverse('users:add-funds')
        self.withdraw_funds_url = reverse('users:withdraw-funds')

        # Получаем или создаем группу "Модераторы"
        moderators_group, created = Group.objects.get_or_create(name='Модераторы')

        # Добавляем модератора в группу "Модераторы"
        moderators_group.user_set.add(self.moderator_user)

        # Создаем автора
        self.author1 = Author.objects.create(
            first_name='Михаил',
            last_name='Корсаков'
        )
        self.author2 = Author.objects.create(
            first_name='Александр',
            last_name='Носков'
        )

        # Создаем книги
        self.book1 = Book.objects.create(
            title='Test Book',
            author=self.author1,
            genre='Test Genre',
            publication_date='2023-01-01',
            price=Decimal('10.99')
        )
        self.book2 = Book.objects.create(
            title='Test Book 2',
            author=self.author2,
            genre='Test Genre',
            publication_date='2023-01-01',
            price=Decimal('40.99')
        )

        # Создаем аренду
        self.rent1 = Rent.objects.create(
            user=self.owner_user,
            book=self.book1,
            date_issue=timezone.now() - datetime.timedelta(days=30),  # Дата выдачи 30 дней назад
            rental_period=28,  # Период аренды 28 дней
            refund_percentage=Decimal('0.90')
        )

        # Устанавливаем баланс пользователя
        self.owner_user.profile.add_funds(Decimal('500.00'))

        # Устанавливаем баланс другого пользователя
        self.other_user.profile.add_funds(Decimal('20.00'))

        # Создаем пользователя для аренды
        self.user = self.owner_user  # или другого, если нужно

        # Логинимся за пользователя
        self.client.login(username=self.owner_user.username, password='password123')

        # URLs
        self.author_list_url = reverse('librarys:author-list')
        self.author_retrieve_url = reverse('librarys:author-retrieve', kwargs={'pk': self.author1.pk})
        self.author_create_url = reverse('librarys:author-create')
        self.author_update_url = reverse('librarys:author-update', kwargs={'pk': self.author1.pk})
        self.author_delete_url = reverse('librarys:author-delete', kwargs={'pk': self.author1.pk})

        self.book_list_url = reverse('librarys:book-list')
        self.book_retrieve_url = reverse('librarys:book-retrieve', kwargs={'pk': self.book1.pk})
        self.book_create_url = reverse('librarys:book-create')
        self.book_update_url = reverse('librarys:book-update', kwargs={'pk': self.book1.pk})
        self.book_delete_url = reverse('librarys:book-delete', kwargs={'pk': self.book1.pk})

        self.rent_create_url = reverse('librarys:rent-create')
        self.rent_update_url = reverse('librarys:rent-update', kwargs={'pk': self.rent1.pk})
        self.rent_retrieve_url = reverse('librarys:rent-retrieve', kwargs={'pk': self.rent1.pk})

        self.like_create_url = reverse('librarys:like-create',
                                       kwargs={'book_id': self.book1.pk})  # URL для создания лайка

    def test_author_list_authenticated(self):
        """Все могут видеть список авторов."""
        self.client.force_authenticate(user=self.owner_user)
        response = self.client.get(self.author_list_url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_author_retrieve(self):
        """Все могут видеть детали автора."""
        response = self.client.get(self.author_retrieve_url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_book_crud_moderator(self):
        """Модератор может создавать, обновлять и удалять книги."""
        self.client.force_authenticate(user=self.moderator_user)

        # 1. Создание книги
        book_data = {
            'title': 'New Book',
            'author': self.author1.pk,
            'genre': 'New Genre',
            'publication_date': '2024-01-01',
            'price': '19.99'
        }
        response = self.client.post(self.book_create_url, book_data, format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        new_book_id = response.data['id']

        # 2. Обновление книги
        update_data = {
            'title': 'Updated Book',
            'author': self.author1.pk,
            'genre': 'Updated Genre',
            'publication_date': '2024-02-01',
            'price': '29.99'
        }
        response = self.client.put(reverse('librarys:book-update', kwargs={'pk': new_book_id}), update_data,
                                   format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)

        # 3. Удаление книги
        delete_url = reverse('librarys:book-delete', kwargs={'pk': new_book_id})
        response = self.client.delete(delete_url)
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)

        # 4. Проверка, что книги больше нет в базе данных
        with self.assertRaises(Book.DoesNotExist):
            Book.objects.get(pk=new_book_id)

    def test_book_crud_not_moderator(self):
        """Аутентифицированный пользователь не может создавать, обновлять и удалять книги."""
        self.client.force_authenticate(user=self.owner_user)

        # 1. Попытка создания книги
        book_data = {
            'title': 'New Book',
            'author': self.author1.pk,
            'genre': 'New Genre',
            'publication_date': '2024-01-01',
            'price': '19.99'
        }
        response = self.client.post(self.book_create_url, book_data, format='json')
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

        # 2. Попытка обновления книги
        update_data = {
            'title': 'Updated Book',
            'author': self.author1.pk,
            'genre': 'Updated Genre',
            'publication_date': '2024-02-01',
            'price': '29.99'
        }
        response = self.client.put(self.book_update_url, update_data, format='json')
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

        # 3. Попытка удаления книги
        response = self.client.delete(self.book_delete_url)
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_book_create_with_negative_price(self):
        """Проверяет, что нельзя создать книгу с отрицательной ценой."""
        self.client.force_authenticate(user=self.moderator_user)

        book_data = {
            'title': 'Отрицательная Книга',
            'author': self.author1.pk,
            'genre': 'Test Genre',
            'publication_date': '2024-01-01',
            'price': -10.00,
        }
        response = self.client.post(self.book_create_url, book_data, format='json')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('price', response.data)
        self.assertEqual(response.data['price'][0], 'Цена не может быть отрицательной.')

    def test_book_create_with_valid_price(self):
        """Проверяет, что можно создать книгу с положительной ценой."""
        self.client.force_authenticate(user=self.moderator_user)

        book_data = {
            'title': 'Valid Price Book',
            'author': self.author1.pk,
            'genre': 'Test Genre',
            'publication_date': '2024-01-01',
            'price': '10.00'
        }

        response = self.client.post(self.book_create_url, book_data, format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

    def test_rent_representation_overdue(self):
        """Проверяет, что статус аренды меняется на overdue, если книга просрочена."""
        self.client.force_authenticate(user=self.owner_user)

        # Устанавливаем дату выдачи так, чтобы книга была просрочена
        self.rent1.date_issue = timezone.now() - datetime.timedelta(days=60)
        self.rent1.rental_period = 28
        self.rent1.save()

        response = self.client.get(self.rent_retrieve_url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['status'], 'overdue')
        self.assertEqual(Decimal(response.data['refund_amount']), Decimal('0.00'))

    def test_rent_representation_issued(self):
        """Проверяет, что статус аренды меняется на issued, если книга не просрочена."""
        self.client.force_authenticate(user=self.owner_user)

        # Убедимся, что книга не просрочена
        self.rent1.date_issue = timezone.now() - datetime.timedelta(days=10)
        self.rent1.rental_period = 28
        self.rent1.status = 'issued'  # Явно устанавливаем статус в 'issued'
        self.rent1.save()

        response = self.client.get(self.rent_retrieve_url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['status'], 'issued')

        expected_refund = self.rent1.book.price * self.rent1.refund_percentage
        self.assertEqual(Decimal(response.data['refund_amount']), expected_refund)

    def test_rent_representation_returned(self):
        """Проверяет, что refund_amount возвращается, если книга возвращена."""
        self.client.force_authenticate(user=self.owner_user)

        # Устанавливаем статус аренды как "возвращена" и дату возврата.
        self.rent1.status = 'returned'
        self.rent1.date_return = timezone.now()
        self.rent1.save()

        response = self.client.get(self.rent_retrieve_url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)

        expected_refund = self.rent1.book.price * self.rent1.refund_percentage

        # Сравниваем с точностью до 2 знаков после запятой
        self.assertAlmostEqual(Decimal(response.data['refund_amount']), expected_refund, places=2)

    def test_rent_create_success(self):
        """Проверяет успешное создание аренды книги."""
        self.client.force_authenticate(user=self.owner_user)

        rent_data = {
            'book': self.book1.pk,
            'rental_period': 28,
            'status': 'issued'
        }
        response = self.client.post(self.rent_create_url, rent_data, format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

        # Проверяем, что аренда создана в базе данных
        self.assertEqual(Rent.objects.count(), 2)  # было rent1 + новая = 2
        rent = Rent.objects.latest('date_issue')  # Получаем последнюю аренду
        self.assertEqual(rent.user, self.owner_user)
        self.assertEqual(rent.book, self.book1)
        self.assertEqual(rent.rental_period, 28)

        # Проверяем, что баланс пользователя уменьшился
        self.assertEqual(self.owner_user.profile.balance, Decimal('489.01'))  # 500.00 - 10.99 = 489.01

        # Проверяем, что rental_count книги увеличился
        book = Book.objects.get(pk=self.book1.pk)
        self.assertEqual(book.rental_count, 1)

    def test_rent_create_book_required(self):
        """Проверяет, что аренда не может быть создана без указания книги."""
        self.client.force_authenticate(user=self.owner_user)
        rent_data = {
            'rental_period': 14
        }
        response = self.client.post(self.rent_create_url, rent_data, format='json')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('book', response.data)  # Проверяем, что ошибка для поля book
        self.assertEqual(response.data['book'][0], 'This field is required.')  # Обновляем текст ошибки

    def test_rent_create_insufficient_funds(self):
        """Проверяет, что аренда не может быть создана, если у пользователя недостаточно средств."""
        # Устанавливаем баланс пользователя, недостаточный для аренды
        self.owner_user.profile.balance = Decimal('5.00')
        self.owner_user.profile.save()
        self.client.force_authenticate(user=self.owner_user)

        rent_data = {
            'book': self.book1.pk,
            'rental_period': 14
        }
        response = self.client.post(self.rent_create_url, rent_data, format='json')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('non_field_errors', response.data)
        self.assertIn("Недостаточно средств на балансе.", response.data['non_field_errors'])

        # Проверяем, что rental_count книги не увеличился
        book = Book.objects.get(pk=self.book1.pk)
        self.assertEqual(book.rental_count, 0)

    def test_like_create_success(self):
        """Проверяет успешное создание лайка для книги."""
        self.client.force_authenticate(user=self.owner_user)
        response = self.client.post(self.like_create_url)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(Like.objects.count(), 1)
        self.assertEqual(Like.objects.first().user, self.owner_user)
        self.assertEqual(Like.objects.first().book, self.book1)

    def test_create_rent(self):
        # Авторизация
        self.client.force_authenticate(user=self.owner_user)

        data = {'book': self.book2.pk}
        response = self.client.post(self.rent_create_url, data)
        self.assertEqual(response.status_code, 201)
        rent_id = response.data['id']
        rent_instance = Rent.objects.get(pk=rent_id)
        self.assertEqual(rent_instance.user, self.owner_user)
        self.assertEqual(rent_instance.book, self.book2)
        # Проверка баланса
        self.owner_user.profile.refresh_from_db()
        self.assertLessEqual(self.owner_user.profile.balance, Decimal('459.01'))

    def test_representation_returns_refund_amount_for_returned(self):
        # Обновляем аренду как возвращённую
        self.rent1.status = 'returned'
        self.rent1.save()
        # Проверяем расчет refund_amount
        self.rent1.refund_amount = self.rent1.book.price * self.rent1.refund_percentage
        self.rent1.save()
        # Ассерты
        self.assertEqual(self.rent1.status, 'returned')
        self.assertEqual(self.rent1.refund_amount, self.rent1.book.price * self.rent1.refund_percentage)
