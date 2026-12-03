from datetime import date, timedelta
from urllib.parse import urljoin

from django.core.management.base import BaseCommand
from django.db import transaction
from django.templatetags.static import static
from django.utils import timezone

from catalog.models import Country, Mountain, Org, Route, Stop, Trip


def add_route(mountain, name, description, difficulty, days, stops, source=None):
    route, _ = Route.objects.get_or_create(
        mountain=mountain, name=name,
        defaults=dict(description=description, difficult=difficulty, duration=days, source=source),
    )
    for position, (stop_name, altitude, note) in enumerate(stops, start=1):
        Stop.objects.get_or_create(
            route=route, position=position,
            defaults=dict(name=stop_name, altitude=altitude, description=note),
        )
    return route


def add_trip(route, organizer, title, month, day, **details):
    today = timezone.localdate()
    start = date(today.year, month, day)
    if start <= today:
        start = start.replace(year=start.year + 1)
    Trip.objects.get_or_create(
        route=route, organizer=organizer, title=title,
        defaults=dict(start_date=start, end_date=start + timedelta(days=route.duration - 1), **details),
    )


class Command(BaseCommand):
    help = "Додати навчальні маршрути та пропозиції для Говерли й Пун-Гіла."

    def add_arguments(self, parser):
        parser.add_argument("--origin", default="http://127.0.0.1:8000", help="Адреса сервера зі статичними фото.")

    @transaction.atomic
    def handle(self, *args, **options):
        def photo(filename):
            return urljoin(options["origin"], static(f"catalog/demo/{filename}"))

        ukraine, _ = Country.objects.get_or_create(name="Україна", defaults={"description": "Українські Карпати."})
        nepal, _ = Country.objects.get_or_create(name="Непал", defaults={"description": "Гімалайські вершини та передгір’я."})
        hoverla, _ = Mountain.objects.update_or_create(
            country=ukraine, name="Говерла",
            defaults=dict(height=2061, latitude=48.1602, longitude=24.5000, image=photo("hoverla.jpg"), summit_view=photo("hoverla-view.jpg"),
                          description="Найвища вершина України лежить на межі Івано-Франківської та Закарпатської "
                                      "областей. З вершини відкривається вид на Чорногору й сусідній Петрос."),
        )
        poon_hill, _ = Mountain.objects.update_or_create(
            country=nepal, name="Пун-Гіл",
            defaults=dict(height=3210, latitude=28.4000, longitude=83.6895, image=photo("poon-hill.png"), summit_view=photo("poon-hill-view.jpg"),
                          description="Пагорб над селищем Горепані в природоохоронній зоні Аннапурни. "
                                      "З оглядової вежі видно масиви Аннапурни й Дхаулагірі."),
        )

        ridge_club, _ = Org.objects.get_or_create(
            name="Клуб «Полонина»",
            defaults=dict(description="Навчальний організатор одноденних і дводенних походів Чорногорою.",
                          email="polonyna@example.org", phone="+1 202-555-0142"),
        )
        sunrise_club, _ = Org.objects.get_or_create(
            name="Стежки світанку",
            defaults=dict(description="Навчальний клуб малих груп для тих, хто любить зустрічати світанок у горах.",
                          email="svitanok@example.org", phone="+1 202-555-0143"),
        )

        zarosliak = add_route(
            hoverla, "Говерла від Заросляка", "Від смерекового лісу біля бази до відкритих схилів Говерли.",
            "hard", 1, [
                ("Заросляк", 1330, "Збір групи біля спортивної бази."),
                ("Край смерекового лісу", 1450, "Зупинка для перепочинку та групового фото."),
                ("Вершина Говерли", 2061, "Огляд Чорногірського хребта перед поверненням."),
            ], source="https://karpatskyi-park.in.ua/route/na-horu-hoverla/",
        )
        meadow = add_route(
            hoverla, "Говерла з ночівлею біля підніжжя",
            "Перший день група проводить біля підніжжя, другий присвячує сходженню.", "medium", 2, [
                ("Лісова галявина", 1250, "Знайомство з групою та розподіл спорядження."),
                ("Базовий табір", 1300, "Ночівля та ранковий сніданок."),
                ("Вершина Говерли", 2061, "Спільне фото учасників другого дня."),
            ],
        )
        poon_route = add_route(
            poon_hill, "Через Горепані до Пун-Гіла",
            "Похід із ночівлею в Горепані та ранковим виходом до оглядової вежі.", "medium", 3, [
                ("Уллері", 2050, "Знайомство з провідником і початок переходу."),
                ("Горепані", 2850, "Вечеря та ночівля в гостьовому будинку."),
                ("Оглядова вежа Пун-Гіла", 3210, "Зустріч світанку з видом на Гімалаї."),
            ], source="https://visit.annapurnamunkaski.org/activities/ghodepani-trek/",
        )

        add_trip(zarosliak, ridge_club, "Говерла за день", 6, 12, price=1400, capacity=6,
                 support="Гід клубу", services="Трансфер до старту й чай.", requirements="Трекінгове взуття.")
        add_trip(zarosliak, sunrise_club, "Говерла з фотогідом", 6, 19, price=1950, capacity=1,
                 rent=True, rent_detail="Трекінгові палиці за попереднім запитом.",
                 support="Гід-фотограф", services="Фотографії походу.", requirements="Трекінгове взуття й дощовик.")
        add_trip(meadow, ridge_club, "Два дні на Чорногорі", 7, 10, price=2800, capacity=4, status="closed",
                 rent=True, rent_detail="Намети та килимки.", support="Інструктор клубу",
                 services="Ночівля та сніданок.", requirements="Власний спальник.")
        add_trip(poon_route, sunrise_club, "Світанок над Аннапурною", 4, 10, price=9800, capacity=8,
                 sherpa=True, support="Місцевий провідник і шерпа.", services="Дві ночівлі й сніданки.",
                 requirements="Теплий одяг та налобний ліхтарик.")
        add_trip(poon_route, sunrise_club, "Пун-Гіл восени", 10, 10, price=9200, capacity=5, status="cancelled",
                 support="Місцевий провідник.", services="Дві ночівлі.", requirements="Теплий одяг.")
        self.stdout.write("Дані Говерли й Пун-Гіла готові.")
