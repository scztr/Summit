from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated

from django.core.mail import send_mail
from django.db import transaction
from .models import Country, Mountain, Route, Stop, Org, Trip
from .serializers import CountrySerializer, MountainSerializer, RouteSerializer, StopSerializer, OrgSerializer, TripSerializer
from django.db.models.deletion import ProtectedError
from acc.permissions import ADorReadO
from drf_spectacular.utils import extend_schema
import logging

logger = logging.getLogger(__name__)

class CountryList(APIView):
    permission_classes = [ADorReadO]

    @extend_schema(
        summary="Отримати список країн",
        description="Публічний список. Недійсний JWT — 401.",
        auth=[],
        responses={200: CountrySerializer(many=True), 401: dict},
    )
    def get(self, request):
        country = Country.objects.all()
        serializer = CountrySerializer(country, many=True)

        return Response(serializer.data)

    @extend_schema(
        summary="Створити країну",
        description=(
            "Потрібен JWT адміністратора. Назва має бути унікальною. "
            '400: `{"errors": {"name": ["..."]}`}.'
        ),
        request=CountrySerializer,
        responses={201: CountrySerializer, 400: dict, 401: dict, 403: dict},
    )
    def post(self, request):
        serializer = CountrySerializer(data=request.data)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data, status=201)
        else:
            return Response({"errors": serializer.errors},status=400)
    
class CountryDetail(APIView):
    permission_classes = [ADorReadO]

    @extend_schema(
        summary="Отримати країну за ID",
        description='Публічний перегляд. 404: `{"errors": "Країну не знайдено"}`.',
        auth=[],
        responses={200: CountrySerializer, 401: dict, 404: dict},
    )
    def get(self, request, id):
        try:
            country =Country.objects.get(id=id)
        except Country.DoesNotExist:
            return Response({"errors": "Країну не знайдено"}, status=404)
        serializer = CountrySerializer(country)

        return Response(serializer.data)

    @extend_schema(
        summary="Редагувати країну",
        description=(
            "Потрібен JWT адміністратора. Передай лише змінені поля, "
            'наприклад `{"description": "Новий опис"}`.'
        ),
        request=CountrySerializer,
        responses={200: CountrySerializer, 400: dict, 401: dict, 403: dict, 404: dict},
    )
    def patch(self, request, id):
        try:
            country =Country.objects.get(id=id)
        except Country.DoesNotExist:
            return Response({"errors": "Країну не знайдено"}, status=404)
        serializer = CountrySerializer(country, data=request.data, partial=True)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data, status=200)
        else:
            return Response({"errors": serializer.errors},status=400)

    @extend_schema(
        summary="Видалити країну",
        description="Потрібен JWT. 403 — бракує прав адміністратора, 409 — до країни прив’язані гори.",
        responses={204: None, 401: dict, 403: dict, 404: dict, 409: dict},
    )
    def delete(self, request, id):
        try:
            country = Country.objects.get(id=id)
        except Country.DoesNotExist:
            return Response({"errors": "Країну не знайдено"}, status=404)
        try:
            country.delete()
        except ProtectedError:
            logger.warning(f"Не вдалося видалити країну id={id}: до неї прив’язані гори.")
            return Response({"errors": "Неможливо видалити країну, поки до неї прив’язані гори. Спочатку видаліть або перенесіть їх."}, status = 409)
        logger.info(f"Країну id={id} видалено.")
        return Response(status=204) 


class MountainList(APIView):
    permission_classes = [ADorReadO]
    def get(self, request):
        mountain = Mountain.objects.all()
        serializer = MountainSerializer(mountain, many=True)

        return Response(serializer.data)

    def post(self, request):
        serializer = MountainSerializer(data=request.data)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data, status=201)
        else:
            return Response({"errors": serializer.errors},status=400)
    
class MountainDetail(APIView):
    permission_classes = [ADorReadO]
    def get(self, request, id):
        try:
            mountain =Mountain.objects.get(id=id)
        except Mountain.DoesNotExist:
            return Response({"errors": "Гору не знайдено"}, status=404)
        serializer = MountainSerializer(mountain)

        return Response(serializer.data)
    
    def patch(self, request, id):
        try:
            mountain =Mountain.objects.get(id=id)
        except Mountain.DoesNotExist:
            return Response({"errors": "Гору не знайдено"}, status=404)
        serializer = MountainSerializer(mountain, data=request.data, partial=True)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data, status=200)
        else:
            return Response({"errors": serializer.errors},status=400)

    def delete(self, request, id):
        try:
            mountain = Mountain.objects.get(id=id)
        except Mountain.DoesNotExist:
            return Response({"errors": "Гору не знайдено"}, status=404)
        try:
            mountain.delete()
        except ProtectedError:
            return Response({"errors": "Неможливо видалити гору, поки до неї прив’язані маршрути. Спочатку видаліть або перенесіть їх."}, status = 409)
        
        return Response(status=204) 
        

class RouteList(APIView):
    permission_classes = [ADorReadO]
    def get(self, request):
        route = Route.objects.all()
        serializer = RouteSerializer(route, many=True)
        return Response(serializer.data)

    def post(self, request):
        serializer = RouteSerializer(data=request.data)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data, status=201)
        else:
            return Response({"errors": serializer.errors},status=400)


class RouteDetail(APIView):
    permission_classes = [ADorReadO]
    def get(self, request, id):
        try:
            route =Route.objects.get(id=id)
        except Route.DoesNotExist:
            return Response({"errors": "Шлях не знайдено"}, status=404)
        serializer = RouteSerializer(route)

        return Response(serializer.data)
    
    def patch(self, request, id):
        try:
            route =Route.objects.get(id=id)
        except Route.DoesNotExist:
            return Response({"errors": "Шлях не знайдено"}, status=404)
        serializer = RouteSerializer(route, data=request.data, partial=True)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data, status=200)
        else:
            return Response({"errors": serializer.errors},status=400)

    def delete(self, request, id):
        try:
            route = Route.objects.get(id=id)
        except Route.DoesNotExist:
            return Response({"errors": "Шлях не знайдено"}, status=404)
        try:
            route.delete()
        except ProtectedError:
            return Response({"errors": "Неможливо видалити маршрут, поки до нього прив’язані сходження."},status=409)

        return Response(status=204)

class StopList(APIView):
    permission_classes = [ADorReadO]
    def get(self, request, route_id):
        try:
            Route.objects.get(id=route_id)
        except Route.DoesNotExist:
            return Response({"errors": "Маршрут не знайдено"}, status=404)
        stops = Stop.objects.filter(route_id=route_id).order_by("position")
        serializer = StopSerializer(stops, many=True)
        return Response(serializer.data)

    def post(self, request, route_id):
        try:
           route = Route.objects.get(id=route_id)
        except Route.DoesNotExist:
            return Response({"errors": "Маршрут не знайдено"}, status=404)
        serializer = StopSerializer(data=request.data)
        if serializer.is_valid():
            position = serializer.validated_data["position"]
            
            if Stop.objects.filter(route=route, position=position).exists():
                 return Response({"errors": "Зупинка з таким номером уже існує в цьому маршруті."},status=409)

            serializer.save(route=route)
            return Response(serializer.data, status=201)
        else:
            return Response({"errors": serializer.errors},status=400)


class StopDetail(APIView):
    permission_classes = [ADorReadO]
    def get(self, request, route_id, id):
        try:
            stop = Stop.objects.get(id=id, route_id=route_id)
        except Stop.DoesNotExist:
            return Response({"errors": "Зупинку не знайдено"}, status=404)
        serializer = StopSerializer(stop)
        return Response(serializer.data)
    
    def patch(self, request, route_id, id):
        try:
            stop = Stop.objects.get(id=id, route_id=route_id)
        except Stop.DoesNotExist:
            return Response({"errors": "Зупинку не знайдено"}, status=404)
        serializer = StopSerializer(stop, data=request.data, partial=True)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data, status=200)
        else:
            return Response({"errors": serializer.errors},status=400)

    def delete(self, request, route_id, id):
        try:
            stop = Stop.objects.get(id=id, route_id=route_id)
        except Stop.DoesNotExist:
            return Response({"errors": "Зупинку не знайдено"}, status=404)
        stop.delete()
        return Response(status=204)

class OrgList(APIView):
    permission_classes = [ADorReadO]
    def get(self, request):
        org = Org.objects.all()
        serializer = OrgSerializer(org, many=True)
        return Response(serializer.data)

    def post(self, request):
        serializer = OrgSerializer(data=request.data)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data, status=201)
        else:
            return Response({"errors": serializer.errors},status=400)

class OrgDetail(APIView):
    permission_classes = [ADorReadO]
    def get(self, request, id):
        try:
            org = Org.objects.get(id=id)
        except Org.DoesNotExist:
            return Response({"errors": "Організатора не знайдено"}, status=404)
        serializer = OrgSerializer(org)
        return Response(serializer.data)

    def patch(self, request, id):
        try:
            org = Org.objects.get(id=id)
        except Org.DoesNotExist:
            return Response({"errors": "Організатора не знайдено"}, status=404)
        serializer = OrgSerializer(org, data=request.data, partial=True)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data, status=200)
        else:
            return Response({"errors": serializer.errors},status=400)

    def delete(self, request, id):
        try:
            org = Org.objects.get(id=id)
        except Org.DoesNotExist:
            return Response({"errors": "Організатора не знайдено"}, status=404)
        try:
            org.delete()
        except ProtectedError:
            return Response({"errors": "Неможливо видалити організатора, поки до нього прив’язані сходження."},status=409)

        return Response(status=204)

class TripList(APIView):
    permission_classes = [ADorReadO]
    def get(self, request):
        trip = Trip.objects.all()
        serializer = TripSerializer(trip, many=True)
        return Response(serializer.data)

    def post(self, request):
        
        serializer = TripSerializer(data=request.data)
        if serializer.is_valid():
            data = serializer.validated_data
            if data["end_date"] < data["start_date"]:
                return Response({"errors": "Дата завершення не може бути раніше дати початку."},status=400)
            serializer.save()
            return Response(serializer.data, status=201)
        else:
            return Response({"errors": serializer.errors},status=400)

class TripDetail(APIView):
    permission_classes = [ADorReadO]
    def get(self, request, id):
        try:
            trip = Trip.objects.get(id=id)
        except Trip.DoesNotExist:
            return Response({"errors": "Сходження не знайдено"}, status=404)
        serializer = TripSerializer(trip)
        return Response(serializer.data)

    def patch(self, request, id):
        try:
            trip = Trip.objects.get(id=id)
        except Trip.DoesNotExist:
            return Response({"errors": "Сходження не знайдено"}, status=404)
        serializer = TripSerializer(trip, data=request.data, partial=True)
        if serializer.is_valid():
            data = serializer.validated_data
            start_date = data.get("start_date", trip.start_date)
            end_date = data.get("end_date", trip.end_date)

            if end_date < start_date:
                return Response({"errors": "Дата завершення не може бути раніше дати початку."},status=400)
            serializer.save()
            return Response(serializer.data, status=200)
        else:
            return Response({"errors": serializer.errors}, status=400)

    def delete(self, request, id):
        try:
            trip = Trip.objects.get(id=id)
        except Trip.DoesNotExist:
            return Response({"errors": "Сходження не знайдено"}, status=404)
        trip.delete()
        return Response(status=204)    

def send_booking_confirmation(booking):
    trip = booking.trip
    email = booking.user.email
    send_mail(subject="Підтвердження запису на сходження",message=(
            f"Ви записані на сходження «{trip.title}». "
            f"Дата початку: {trip.start_date:%d.%m.%Y}."),
            from_email=None,
            recipient_list=[email])


class TripBookingCreate(APIView):
    permission_classes = [IsAuthenticated]

    @transaction.atomic
    def post(self, request, id):
        try:
            trip = Trip.objects.select_for_update().get(id=id)
        except Trip.DoesNotExist:
            return Response({"errors": "Сходження не знайдено"}, status=404)
        if trip.booking.filter(user=request.user).exists():
            return Response("Ви вже записані", status = 200)
        if trip.status != "open":
            return Response({"errors": "Запис на сходження закрито"}, status=409)
        remaining = trip.capacity - trip.booking.count()
        if remaining <= 0:
            return Response({"errors": "Місць немає"}, status=409)

        booking = trip.booking.create(user=request.user)
        if remaining == 1:
            trip.status = "closed"
            trip.save(update_fields=["status"])

        transaction.on_commit(lambda: send_booking_confirmation(booking), robust=True)
        return Response({"id": booking.id, "trip_status": trip.status}, status=201)