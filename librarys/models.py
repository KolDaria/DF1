from decimal import Decimal

from django.db import models

from users.models import User


class Author(models.Model):
    first_name = models.CharField(max_length=150, verbose_name='Имя')
    last_name = models.CharField(max_length=150, verbose_name='Фамилия')

    def __str__(self):
        return f'{self.first_name} {self.last_name}'

    class Meta:
        verbose_name = 'Автор'
        verbose_name_plural = 'Авторы'
        ordering = ['last_name']


class Book(models.Model):
    title = models.CharField(
        max_length=200,
        verbose_name='Название',
        help_text="Укажите название книги"
    )
    description = models.TextField(
        blank=True,
        null=True,
        verbose_name='Описание',
        help_text="Введите краткое описание книги"
    )
    genre = models.CharField(
        max_length=200,
        verbose_name='Жанр',
        help_text="К какому жанру относится книга"
    )
    publishing_house = models.CharField(
        max_length=200,
        blank=True,
        null=True,
        verbose_name='Издательство',
        help_text="Укажите издательский дом"
    )
    publication_date = models.DateField(
        verbose_name='Дата публикации'
    )
    author = models.ForeignKey(
        Author,
        on_delete=models.CASCADE,
        related_name='books'
    )
    price = models.DecimalField(
        max_digits=10,
        decimal_places=2
    )
    rental_count = models.PositiveIntegerField(
        default=0,
        blank=True,
        null=True,
        verbose_name='Количество аренд'
    )

    def __str__(self):
        return self.title

    class Meta:
        verbose_name = 'Книга'
        verbose_name_plural = 'Книги'
        ordering = ['title']


class Rent(models.Model):
    STATUS_CHOICES = [
        ('issued', 'Выдана'),
        ('returned', 'Возвращена'),
        ('overdue', 'Просрочена'),
    ]
    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='rents'
    )
    book = models.ForeignKey(
        Book,
        on_delete=models.CASCADE
    )
    date_issue = models.DateTimeField(
        auto_now_add=True,
        verbose_name='Дата выдачи'
    )
    date_return = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name='Дата возврата'
    )
    rental_period = models.IntegerField(
        default=28,
        verbose_name='Возврат (в днях)',
        help_text='Срок возврата книги в днях.'
    )
    refund_percentage = models.DecimalField(
        max_digits=4,
        decimal_places=2,
        default=Decimal('0.90'),
        verbose_name='Процент возврата при своевременной сдаче'
    )
    refund_amount = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=Decimal('0.00'),
        verbose_name='Сумма возврата пользователю'
    )
    status = models.CharField(
        verbose_name="Статус",
        max_length=20,
        choices=STATUS_CHOICES,
        default='issued',
    )

    def __str__(self):
        return f"Аренда: {self.book.title} пользователем {self.user.username}"

    class Meta:
        verbose_name = "Аренда"
        verbose_name_plural = "Аренды"
        ordering = ['-date_issue']


class Like(models.Model):
    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
    )
    book = models.ForeignKey(
        Book,
        on_delete=models.CASCADE,
        related_name='likes'
    )

    def __str__(self):
        return f"Пользователь {self.user.username} поставил like книге {self.book.title}"

    class Meta:
        verbose_name = "Like"
        verbose_name_plural = "Likes"
        unique_together = ('user', 'book')
