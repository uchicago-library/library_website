"""
Fill the Main navigation setting (#1131) for sites that don't have one yet:
the public (default) site gets the header's original dropdowns, and the
Loop site (its root is an IntranetHomePage) its five sections. The data
migration does this for the sites that exist when it runs; a dev database
whose sites come from a fixture loaded after migrating (docker-setup.sh)
needs this. Sites that already have a navigation are left alone.

    ./manage.py fill_main_navigation
"""

import importlib

from django.apps import apps
from django.core.management.base import BaseCommand

from site_settings.models import MainNavigation


class Command(BaseCommand):
    help = "Fill the Main navigation for sites that have none (#1131)."

    def handle(self, *args, **options):
        migration = importlib.import_module(
            "site_settings.migrations.0008_fill_main_navigation"
        )
        before = MainNavigation.objects.count()
        migration.fill(apps, None)
        self.stdout.write(f"Filled {MainNavigation.objects.count() - before} site(s).")
