from django.contrib import admin

from .models import Country, Favorite, Mountain, Org, Route, Stop, Trip


admin.site.register([Country, Mountain, Route, Stop, Org, Trip, Favorite])