"""The admin form for pages with page owners (review round 6 of #1109)."""

from wagtail.admin.forms import WagtailAdminPageForm

PEOPLE_FIELDS = ("page_maintainer", "editor", "content_specialist")


class PageOwnersPageForm(WagtailAdminPageForm):
    """
    A new page starts with the person creating it as its page maintainer,
    editor and content specialist, where the page type has those fields:
    the staff profile whose CNetID is the user's username. Editors change
    them as needed; existing pages are untouched.
    """

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        user = kwargs.get("for_user")
        if self.instance.pk or self.is_bound or not user:
            return
        fields = [
            name
            for name in PEOPLE_FIELDS
            if name in self.fields and not getattr(self.instance, f"{name}_id", None)
        ]
        if not fields:
            return
        from staff.models import StaffPage

        staff = StaffPage.objects.filter(cnetid=user.get_username()).first()
        if staff:
            for name in fields:
                self.initial[name] = staff.pk
