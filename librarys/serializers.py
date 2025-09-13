from decimal import Decimal

from django.contrib.auth import get_user_model
from django.utils import timezone
from rest_framework import serializers
from rest_framework.exceptions import ValidationError

from librarys.models import Author, Book, Rent

User = get_user_model()


class AuthorSerializer(serializers.ModelSerializer):
    class Meta:
        model = Author
        fields = '__all__'


class BookSerializer(serializers.ModelSerializer):
    author_full_name = serializers.CharField(source='author.get_full_name', read_only=True)

    class Meta:
        model = Book
        fields = '__all__'

    def validate(self, data):
        """
        Проверяем, что цена не отрицательная.
        """
        price = data.get('price')
        if price is not None and price < 0:
            raise serializers.ValidationError({'price': "Цена не может быть отрицательной."})
        return data

    def to_representation(self, instance):
        representation = super().to_representation(instance)
        # Скрываем rental_count, если пользователь не является менеджером
        request = self.context.get('request')  # Получаем request из context
        if request and not request.user.is_staff:  # Проверяем, что request существует и пользователь не staff
            representation.pop('rental_count', None)  # Удаляем поле из представления
        return representation


class RentSerializer(serializers.ModelSerializer):
    book_title = serializers.CharField(source='book.title', read_only=True)
    book_author = serializers.CharField(source='book.author.get_full_name', read_only=True,
                                        default='')  # Для отображения имени автора
    user_username = serializers.CharField(source='user.username', read_only=True)

    user = serializers.PrimaryKeyRelatedField(queryset=User.objects.all(), write_only=True, required=False)
    book = serializers.PrimaryKeyRelatedField(queryset=Book.objects.all(), write_only=True, required=True)

    class Meta:
        model = Rent
        fields = [
            'id', 'user', 'user_username', 'book', 'book_title', 'book_author',
            'date_issue', 'date_return', 'refund_percentage',
            'refund_amount', 'status'
        ]
        read_only_fields = ['id', 'user_username', 'book_title', 'book_author',
                            'date_issue', 'refund_amount', 'date_return']
        extra_kwargs = {
            'status': {'choices': [('issued', 'Выдана'), ('returned', 'Возвращена'), ('overdue', 'Просрочена')]}
        }

    def validate_book_returned(self, data):
        status = data.get('status')
        if self.instance and status == 'returned' and self.instance.status == 'returned':
            raise serializers.ValidationError({"status": "Нельзя вернуть книгу, которая уже возвращена."})
        return data

    def validate_book(self, value):
        """Проверяем, что книга существует."""
        try:
            Book.objects.get(pk=value.pk)  # Попытка получить книгу по pk
        except Book.DoesNotExist:
            raise serializers.ValidationError("Указанная книга не существует.")
        return value

    def validate(self, data):
        """Проверяем, что возвращается именно та книга, которая была взята в аренду."""
        status = data.get('status')
        if self.instance and status == 'returned':
            book = data.get('book')
            if book and self.instance.book != book:
                raise serializers.ValidationError({"book": "Вы пытаетесь вернуть не ту книгу."})
            if self.instance.status != 'issued':
                raise serializers.ValidationError({"status": "Нельзя вернуть книгу, которая не была выдана."})
        return data

    def to_representation(self, instance):
        """
        Изменяем статус на основе дат и вычисляем refund_amount.
        """
        representation = super().to_representation(instance)
        now = timezone.now()
        expected_return_date = instance.date_issue + timezone.timedelta(days=instance.rental_period)

        # Пересчитываем статус, только если статус не был установлен явно
        if representation['status'] != 'returned':  # Проверяем, что книга еще не возвращена
            if now > expected_return_date:
                representation['status'] = 'overdue'
            else:
                representation['status'] = 'issued'  # Книга все еще выдана
                # Рассчитываем refund_amount если книга не просрочена и не возвращена
                book_price = Decimal(str(instance.book.price))
                refund_percentage = Decimal(str(instance.refund_percentage))
                representation['refund_amount'] = book_price * refund_percentage
                return representation

        # Возврат refund_amount только если книга возвращена
        if representation['status'] == 'returned':
            book_price = Decimal(str(instance.book.price))  # Явное преобразование
            refund_percentage = Decimal(str(instance.refund_percentage))
            refund_to_user = book_price * refund_percentage
            representation['refund_amount'] = refund_to_user
        else:
            representation['refund_amount'] = Decimal('0.00')
        return representation

    def create(self, validated_data):
        """Создаем объект аренды."""
        user = self.context['request'].user
        book = validated_data['book']
        rental_cost = book.price  # Цена аренды = цена книги
        if user.profile.balance < rental_cost:
            raise serializers.ValidationError({"non_field_errors": ["Недостаточно средств на балансе."]})

        user.profile.balance -= rental_cost
        user.profile.save()
        book.rental_count += 1
        book.save()

        #  Устанавливаем rental_period (например, на 28 дней). Это значение нельзя будет изменить через API.
        validated_data['rental_period'] = 28  # Значение по умолчанию

        rent = Rent.objects.create(user=user, book=book, rental_period=validated_data['rental_period'])
        return rent

    def update(self, instance, validated_data):
        """Обновляем статус только если его устанавливает пользователь в 'returned'."""
        user = self.context['request'].user
        status = validated_data.get('status')
        if instance.user != user:
            raise ValidationError({"detail": "Вы не можете вернуть эту книгу."})

        if status == 'returned':  # Проверяем, что статус меняется на 'returned'

            if instance.status == 'returned':
                raise ValidationError({"status": "Книга уже была возвращена."})
            if instance.status != 'issued':
                raise ValidationError({"status": "Нельзя вернуть книгу, которая не была выдана."})

            instance.date_return = timezone.now()
            refund_to_user = instance.book.price * instance.refund_percentage
            instance.refund_amount = refund_to_user
            instance.user.profile.add_funds(refund_to_user)  # Добавляем refund пользователю

        instance.status = status
        instance.save()
        return instance
