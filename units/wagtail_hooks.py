from django.urls import re_path, reverse
from wagtail import hooks
from wagtail.admin.menu import MenuItem

from .views import unit_reporting_admin_view


@hooks.register("register_admin_urls")
def urlconf_time():
    return [
        re_path(
            r"^list_units_wagtail/$",
            unit_reporting_admin_view,
            name="list_units_wagtail",
        )
    ]


@hooks.register("register_reports_menu_item")
def register_unit_reporting_menu_item():
    return MenuItem(
        "Unit Reporting",
        reverse("list_units_wagtail"),
        icon_name="group",
        order=1020,
    )
