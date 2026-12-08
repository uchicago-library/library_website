"""
Show the pages below a page in menus, in one go (review round 5 of #1109):
ticks "Show in menus" and "Show the sidebar menu on this page" on a page's
children, or on every page below it, from the page's "…" menu or the link
in its Menus panel. Optionally starts a sidebar menu on the page itself.
"""

from django.contrib import messages
from django.core.exceptions import PermissionDenied
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils.functional import cached_property
from wagtail.admin.widgets import PageListingButton
from wagtail.log_actions import log
from wagtail.models import Page

CHILDREN = "children"
DESCENDANTS = "descendants"


def target_pages(page, scope):
    pages = page.get_descendants() if scope == DESCENDANTS else page.get_children()
    return pages.specific()


def show_in_menus(page, user):
    """
    Ticks the two menu settings on a page, live and in its latest draft, so
    publishing a draft later doesn't untick them. Returns whether it
    changed anything.
    """
    fields = {"show_in_menus": True}
    if hasattr(page, "show_sidebar"):
        fields["show_sidebar"] = True
    changed = [name for name, value in fields.items() if getattr(page, name) != value]
    revision = page.latest_revision if page.has_unpublished_changes else None
    stale = revision and any(revision.content.get(n) is not True for n in fields)
    if not changed and not stale:
        return False
    for name in changed:
        setattr(page, name, True)
    if changed:
        page.save(update_fields=changed, clean=False)
    if stale:
        revision.content.update(fields)
        revision.save(update_fields=["content"])
    log(instance=page, action="wagtail.edit", user=user)
    return True


def child_menus_view(request, page_id):
    page = get_object_or_404(Page, id=page_id).specific
    if not page.permissions_for_user(request.user).can_edit():
        raise PermissionDenied
    counts = {
        CHILDREN: page.get_children().count(),
        DESCENDANTS: page.get_descendants().count(),
    }
    if request.method == "POST":
        scope = request.POST.get("scope", CHILDREN)
        changed = skipped = 0
        for target in target_pages(page, scope):
            if not target.permissions_for_user(request.user).can_edit():
                skipped += 1
                continue
            changed += show_in_menus(target, request.user)
        if request.POST.get("start_here") and hasattr(page, "start_sidebar_from_here"):
            if not page.start_sidebar_from_here:
                page.start_sidebar_from_here = True
                page.save(update_fields=["start_sidebar_from_here"], clean=False)
                log(instance=page, action="wagtail.edit", user=request.user)
        from wagtailcache.cache import clear_cache

        clear_cache()
        text = f"Updated the menu settings of {changed} page(s)."
        if skipped:
            text += f" Skipped {skipped} you can't edit."
        messages.success(request, text)
        return redirect("wagtailadmin_pages:edit", page.id)
    return render(
        request,
        "base/admin/child_menus.html",
        {"page": page, "counts": counts},
    )


class ChildMenusButton(PageListingButton):
    """The action in a page's "…" menu, for a page with child pages."""

    label = "Show child pages in menus"
    icon_name = "list-ul"
    aria_label_format = "Show the pages below '%(title)s' in menus"

    @property
    def show(self):
        return (
            self.page.get_children_count() > 0
            and self.page.permissions_for_user(self.user).can_edit()
        )

    @cached_property
    def url(self):
        return reverse("child_menus", args=[self.page.id])
