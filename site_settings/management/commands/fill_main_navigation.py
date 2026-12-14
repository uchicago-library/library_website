"""
Fill the Main navigation setting (#1131).

Without options, sites that don't have a navigation yet get one: the public
(default) site the header's original dropdowns, and the Loop site (its root
is an IntranetHomePage) its five sections. The data migration does this for
the sites that exist when it runs; a dev database whose sites come from a
fixture loaded after migrating (docker-setup.sh) needs this. Sites that
already have a navigation are left alone.

--layout replaces the public site's navigation, to switch between the
redesigned information architecture and the current one when testing
(site_settings/nav_layouts.py). Loop isn't touched. Saving clears the page
cache, so the change shows at once.

    ./manage.py fill_main_navigation
    ./manage.py fill_main_navigation --layout new
    ./manage.py fill_main_navigation --layout current
"""

import importlib

from django.apps import apps
from django.core.management.base import BaseCommand
from wagtail.models import Site

from site_settings import nav_layouts
from site_settings.models import MainNavigation


def migration():
    return importlib.import_module("site_settings.migrations.0008_fill_main_navigation")


class Command(BaseCommand):
    help = "Fill the Main navigation (#1131), or switch the public site's layout."

    def add_arguments(self, parser):
        parser.add_argument(
            "--layout",
            choices=["new", "current"],
            help="Replace the public site's navigation with this layout.",
        )

    def handle(self, *args, **options):
        if not options["layout"]:
            before = MainNavigation.objects.count()
            migration().fill(apps, None)
            self.stdout.write(
                f"Filled {MainNavigation.objects.count() - before} site(s)."
            )
            return

        m = migration()
        dropdowns = (
            nav_layouts.NEW_DROPDOWNS
            if options["layout"] == "new"
            else m.PUBLIC_DROPDOWNS
        )
        site = Site.objects.get(is_default_site=True)
        nav = MainNavigation.for_site(site)
        nav.items = [m.dropdown(d) for d in dropdowns]
        nav.save()
        self.stdout.write(
            f"The public site's navigation now uses the {options['layout']} "
            f"layout: {len(dropdowns)} dropdowns."
        )
        if options["layout"] == "new":
            for text, why in nav_layouts.NEW_INTERIM_LINKS:
                self.stdout.write(f"  Interim link: {text} ({why}).")
            for text, where in nav_layouts.NEW_LEFT_OUT:
                self.stdout.write(f"  Left out: {text} in {where} (no address).")
