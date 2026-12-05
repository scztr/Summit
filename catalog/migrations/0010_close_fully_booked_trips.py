from django.db import migrations
from django.db.models import Count, F


def close_fully_booked_trips(apps, schema_editor):
    Trip = apps.get_model("catalog", "Trip")
    trips = Trip.objects.using(schema_editor.connection.alias)
    full = (
        trips.filter(status="open")
        .annotate(booking_count=Count("booking"))
        .filter(booking_count__gte=F("capacity"))
        .values("pk")
    )
    trips.filter(pk__in=full).update(status="closed")


class Migration(migrations.Migration):
    dependencies = [("catalog", "0009_merge_0007_favorite_0008_merge_20261203_2239")]

    operations = [migrations.RunPython(close_fully_booked_trips, migrations.RunPython.noop)]
