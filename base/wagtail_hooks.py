import csv

from django.conf import settings
from django.http import StreamingHttpResponse
from django.shortcuts import redirect, render
from django.templatetags.static import static
from django.urls import re_path, reverse
from django.utils.html import format_html
from wagtail import hooks
from wagtail.admin.menu import MenuItem

from base.management.commands.report_page_maintainers_and_editors import Command
from library_website.settings.base import (
    NO_PERMISSIONS_REDIRECT_URL,
    PERMISSIONS_MAPPING,
)


class Echo:
    """An object that implements just the write method of the file-like
    interface.
    """

    def write(self, value):
        """Write the value by returning it, instead of storing in a buffer."""
        return value


def get_required_groups(page):
    """
    Get the required groups necessary for a user
    to see a given page.

    Args:
        page: object

    Returns:
        a set of groups of which the user must be
        a member of in order to see the page.
    """
    perms = []
    if page.id in PERMISSIONS_MAPPING:
        perms += PERMISSIONS_MAPPING[page.id]
    else:
        for ancestor in page.get_ancestors():
            if ancestor.id in PERMISSIONS_MAPPING:
                perms += PERMISSIONS_MAPPING[ancestor.id]

    return set(perms)


def has_permission(user, required_groups):
    """
    Determine if a user is a member of the proper
    groups to see a given page.

    Args:
        user: object

    Returns:
        boolean
    """
    user_groups = set([g.name for g in user.groups.all()])
    return user_groups.issuperset(required_groups)


@hooks.register("insert_global_admin_css")
def editor_css():
    """
    Modify the admin css in order to hide
    option in the rich text editor etc.
    """
    return format_html(
        '<link rel="stylesheet" href="' + settings.STATIC_URL + 'css/editor.css">'
    )


@hooks.register("before_serve_page")
def redirect_users_without_permissions(page, request, serve_args, serve_kwargs):
    """
    Redirect users of a site if they do not have
    group permission to see a given node.
    """
    if not has_permission(request.user, get_required_groups(page)):
        return redirect(NO_PERMISSIONS_REDIRECT_URL)


@hooks.register("insert_global_admin_css")
def global_admin_css():
    """
    Override the main admin css.
    """
    return format_html('<link rel="stylesheet" href="{}">', static("css/admin.css"))


def admin_view(request):
    """
    View for the page owner's report form.
    """
    from base.forms import PageOwnersForm

    if request.method == "POST":
        c = Command()
        form = PageOwnersForm(request.POST)

        options = {
            "cnetid": form.data.get("cnetid", None),
            "site_name": form.data.get("site", None),
            "role": form.data.get("role", None),
        }

        if form.is_valid():
            rows = c._get_pages(**options)
            pseudo_buffer = Echo()
            writer = csv.writer(pseudo_buffer)
            response = StreamingHttpResponse(
                (writer.writerow(row) for row in rows), content_type="text/csv"
            )
            response["Content-Disposition"] = (
                'attachment; filename="page-owners-report.csv"'
            )

            return response

    else:
        form = PageOwnersForm()
        return render(request, "base/page_owners_form.html", {"form": form})


@hooks.register("register_admin_urls")
def urlconf_time():
    return [re_path(r"^page_owners_report/$", admin_view, name="page_owners_report")]


@hooks.register("register_reports_menu_item")
def register_page_owners_report_menu_item():
    return MenuItem(
        "Page Owners Report",
        reverse("page_owners_report"),
        icon_name="download",
        order=1000,
    )


@hooks.register("insert_global_admin_css")
def block_editor_css():
    """
    Collapsed panel headings that keep their icons in place, and the closed
    group for rarely used link fields (review round 3 of #1109).
    """
    return format_html(
        '<link rel="stylesheet" href="{}">', static("base/css/admin/editor.css")
    )


@hooks.register("insert_global_admin_js")
def chooser_focus_js():
    """Chooser modals open with the cursor in their search box."""
    return format_html(
        '<script src="{}" defer></script>', static("base/js/admin/chooser_focus.js")
    )


@hooks.register("insert_global_admin_js")
def tab_links_js():
    """Links to "#tab-promote" and the like switch the editor's tab."""
    return format_html(
        '<script src="{}" defer></script>', static("base/js/admin/tab_links.js")
    )


def warn_about_narrow_banner(request, page):
    """
    A banner image narrower than BANNER_MIN_WIDTH comes out blurry on a
    large screen. A warning after saving, not an error, so the page still
    saves (review round 3 of #1109).
    """
    from django.contrib import messages

    from base.models import BANNER_MIN_WIDTH

    image = getattr(page.specific, "banner_image", None)
    if image and image.width < BANNER_MIN_WIDTH:
        messages.warning(
            request,
            f"The banner image is {image.width} pixels wide, and may look blurry "
            f"on a large screen. Use one at least {BANNER_MIN_WIDTH} pixels wide.",
        )


hooks.register("after_create_page", warn_about_narrow_banner)
hooks.register("after_edit_page", warn_about_narrow_banner)


def warn_about_alt_text(request, page):
    """
    Images whose alt text doesn't describe them (base/alt_text.py): a
    warning after saving, not an error, so old pages still save (review
    round 4 of #1109).
    """
    from django.contrib import messages

    from base.alt_text import page_alt_text_warnings

    warnings = page_alt_text_warnings(page.specific)
    if not warnings:
        return
    shown = warnings[:5]
    more = len(warnings) - len(shown)
    text = "Some images need better alt text. " + " ".join(shown)
    if more:
        text += f" And {more} more."
    messages.warning(request, text)


hooks.register("after_create_page", warn_about_alt_text)
hooks.register("after_edit_page", warn_about_alt_text)


@hooks.register("register_admin_urls")
def child_menus_urls():
    from base.child_menus import child_menus_view

    return [
        re_path(r"^pages/(\d+)/child-menus/$", child_menus_view, name="child_menus")
    ]


@hooks.register("register_page_header_buttons")
def child_menus_header_button(page, user, view_name, next_url=None):
    """ "Show child pages in menus" in the page's "…" menu (review round 5)."""
    from base.child_menus import ChildMenusButton

    yield ChildMenusButton(page=page, user=user, priority=72)
