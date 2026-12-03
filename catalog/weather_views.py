from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import Mountain
from .weather import WeatherUnavailable, get_mountain_weather


class MountainWeatherView(APIView):
    permission_classes = [AllowAny]

    def get(self, request, id):
        try:
            mountain = Mountain.objects.get(id=id)
        except Mountain.DoesNotExist:
            return Response(
                {"errors": "Гору не знайдено."},
                status=404,
            )

        if mountain.latitude is None or mountain.longitude is None:
            return Response(
                {"errors": "Для цієї гори ще не вказані координати."},
                status=409,
            )

        try:
            forecast = get_mountain_weather(mountain)
        except WeatherUnavailable:
            return Response(
                {"errors": "Прогноз погоди тимчасово недоступний."},
                status=503,
            )

        return Response(forecast)