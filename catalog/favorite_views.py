from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import Favorite
from .serializers import FavoriteCreateSerializer, FavoriteSerializer


class FavoriteList(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        favorites = (
            Favorite.objects
            .filter(user=request.user)
            .select_related("trip")
        )
        serializer = FavoriteSerializer(favorites, many=True)
        return Response(serializer.data)

    def post(self, request):
        serializer = FavoriteCreateSerializer(data=request.data)

        if not serializer.is_valid():
            return Response(
                {"errors": serializer.errors},
                status=400,
            )

        favorite, created = Favorite.objects.get_or_create(
            user=request.user,
            trip=serializer.validated_data["trip"],
        )

        return Response(
            FavoriteSerializer(favorite).data,
            status=201 if created else 200,
        )


class FavoriteDetail(APIView):
    permission_classes = [IsAuthenticated]

    def delete(self, request, id):
        try:
            favorite = Favorite.objects.get(
                id=id,
                user=request.user,
            )
        except Favorite.DoesNotExist:
            return Response(
                {"errors": "Збереження не знайдено."},
                status=404,
            )

        favorite.delete()
        return Response(status=204)