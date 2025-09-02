from decimal import Decimal

from rest_framework import generics, status
from rest_framework.exceptions import ValidationError
from rest_framework.permissions import IsAdminUser, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from users.models import User
from users.serializers import AddFundsSerializer, UserProfileSerializer, UserSerializer, WithdrawFundsSerializer


class UserCreateAPIView(generics.CreateAPIView):
    queryset = User.objects.all()
    serializer_class = UserSerializer


class UserListAPIView(generics.ListAPIView):
    queryset = User.objects.all()
    serializer_class = UserSerializer
    permission_classes = [IsAdminUser]


class UserDestroyAPIView(generics.DestroyAPIView):
    queryset = User.objects.all()
    serializer_class = UserSerializer
    permission_classes = [IsAdminUser]


class UserRetrieveAPIView(generics.RetrieveAPIView):
    queryset = User.objects.all()
    serializer_class = UserSerializer
    permission_classes = [IsAuthenticated, IsAdminUser]


class UserUpdateAPIView(generics.UpdateAPIView):
    queryset = User.objects.all()
    serializer_class = UserSerializer
    permission_classes = [IsAuthenticated, IsAdminUser]


class UserProfileView(generics.RetrieveAPIView):
    serializer_class = UserProfileSerializer
    permission_classes = [IsAuthenticated]

    def get_object(self):
        # Возвращаем профиль текущего пользователя
        return self.request.user.profile


class AddFundsView(APIView):
    permission_classes = [IsAuthenticated]
    serializer_class = AddFundsSerializer

    def post(self, request):
        serializer = self.serializer_class(data=request.data)
        if serializer.is_valid():
            profile = request.user.profile
            amount = serializer.validated_data['amount']
            profile.balance += amount
            profile.save()
            return Response({
                'detail': 'Баланс успешно пополнен',
                'new_balance': str(profile.balance)
            })
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class WithdrawFundsView(generics.GenericAPIView):
    serializer_class = WithdrawFundsSerializer
    permission_classes = [IsAuthenticated]

    def post(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        profile = request.user.profile
        amount = serializer.validated_data['amount']

        # Проверка суммы
        if amount <= Decimal('0.00'):
            return Response({"amount": "Сумма списания должна быть положительной."},
                            status=status.HTTP_400_BAD_REQUEST)

        # Тут добавьте логику списания средств с профиля
        # например:
        if profile.balance < amount:
            return Response({"detail": "Недостаточно средств."}, status=status.HTTP_400_BAD_REQUEST)

        profile.balance -= amount
        profile.save()

        return Response({"detail": "Средства успешно списаны."}, status=status.HTTP_200_OK)
        # Проверка достаточности средств
        if profile.balance < amount:
            raise ValidationError({"amount": "Недостаточно средств на балансе."})

        # Списание средств
        profile.balance -= amount
        profile.save()

        # Обновляем сериализатор, например, возвращая обновленный профиль или статус
        serializer.instance = profile
