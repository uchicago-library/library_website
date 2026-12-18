import json

from django.core.validators import RegexValidator
from django.db import models
from django.db.models.fields import BooleanField, CharField, IntegerField
from modelcluster.fields import ParentalKey
from rest_framework import serializers
from wagtail.admin.forms.pages import WagtailAdminPageForm
from wagtail.admin.panels import (
    FieldPanel,
    HelpPanel,
    InlinePanel,
    MultiFieldPanel,
    ObjectList,
    PageChooserPanel,
    TabbedInterface,
)
from wagtail.api import APIField
from wagtail.fields import RichTextField, StreamField
from wagtail.models import Orderable, Page, PageManager
from wagtail.search import index
from wagtail.snippets.models import register_snippet

from base.models import BasePage, BasePageWithoutStaffPageForeignKeys, DefaultBodyFields
from group.models import GroupIndexPage
from library_website.settings.base import (
    ORCID_ERROR_MSG,
    ORCID_FORMAT,
    PHONE_ERROR_MSG,
    PHONE_FORMAT,
)
from subjects.models import Subject
from units.models import BUILDINGS

EMPLOYEE_TYPES = (
    (1, "Clerical"),
    (2, "Exempt"),
    (3, "IT"),
    (4, "Librarian"),
    (5, "Non-exempt"),
)


class StaffPageSubjectPlacement(Orderable, models.Model):
    """
    Through table for linking Subject snippets to StaffPages.
    """

    page = ParentalKey(
        "staff.StaffPage",
        on_delete=models.CASCADE,
        related_name="staff_subject_placements",
    )
    subject = models.ForeignKey(
        "subjects.Subject", on_delete=models.CASCADE, related_name="+"
    )

    class Meta:
        verbose_name = "Subject Placement"
        verbose_name_plural = "Subject Placements"

    panels = [
        FieldPanel("subject"),
    ]

    def __str__(self):
        return self.page.title + " -> " + self.subject.name


class StaffPageEmailAddresses(Orderable, models.Model):
    page = ParentalKey(
        "staff.StaffPage", on_delete=models.CASCADE, related_name="staff_page_email"
    )
    email = models.EmailField(max_length=254, blank=True)

    panels = [FieldPanel("email")]


class StaffPageLibraryUnits(Orderable, models.Model):
    page = ParentalKey(
        "staff.StaffPage", on_delete=models.CASCADE, related_name="staff_page_units"
    )
    library_unit = models.ForeignKey(
        "units.UnitPage",
        blank=True,
        null=True,
        on_delete=models.CASCADE,
        related_name="%(app_label)s_%(class)s_related",
    )

    panels = [PageChooserPanel("library_unit")]


class StaffPagePhoneFacultyExchange(Orderable, models.Model):
    phone_regex = RegexValidator(regex=PHONE_FORMAT, message=PHONE_ERROR_MSG)
    page = ParentalKey(
        "staff.StaffPage",
        on_delete=models.CASCADE,
        related_name="staff_page_phone_faculty_exchange",
    )
    phone_number = models.CharField(validators=[phone_regex], max_length=12, blank=True)
    faculty_exchange = models.CharField(max_length=255, blank=True)

    panels = [FieldPanel("phone_number"), FieldPanel("faculty_exchange")]


class StaffPageForm(WagtailAdminPageForm):
    """
    Custom form for StaffPage that handles formset validation when
    HR panels are hidden due to lack of permissions.
    """

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        # If user doesn't have HR permission, remove HR fields from the form
        user = kwargs.get("for_user")
        if user and not user.has_perm("staff.change_staff_hr_info"):
            hr_field_names = self._get_hr_field_names()
            for field_name in hr_field_names:
                if field_name in self.fields:
                    del self.fields[field_name]

    def _get_hr_field_names(self):
        """
        Extract all field names from the human_resources_panels.
        Returns a set of field names that should be excluded when user
        doesn't have HR permissions.
        """
        field_names = set()

        def extract_fields_from_panel(panel):
            """Recursively extract field names from a panel structure."""
            # If it has a field_name, it's a field panel - add it
            if hasattr(panel, "field_name"):
                field_names.add(panel.field_name)
            # If it has children, recurse into them
            if hasattr(panel, "children"):
                for child in panel.children:
                    extract_fields_from_panel(child)

        # Process all panels in human_resources_panels
        for panel in self.instance.__class__.human_resources_panels:
            extract_fields_from_panel(panel)

        return field_names

    def is_valid(self):
        """
        Override to remove hidden formsets before validation.

        When the HR tab is hidden due to lack of permissions, the InlinePanels
        (formsets) aren't rendered, so their management forms aren't in POST data.
        This method removes those formsets before validation to prevent errors.
        """
        if not self.is_bound:
            return False

        # Run the form's own validation
        self.full_clean()

        # Remove formsets that don't have their management form in POST data
        # (they're hidden due to permission restrictions)
        formsets_to_remove = []
        for formset_name, formset in self.formsets.items():
            if formset.prefix + "-TOTAL_FORMS" not in self.data:
                formsets_to_remove.append(formset_name)

        for formset_name in formsets_to_remove:
            del self.formsets[formset_name]

        # Now validate remaining formsets normally
        return not self.errors and all(
            formset.is_valid() for formset in self.formsets.values()
        )


class StaffPageManager(PageManager):

    def get_queryset(self):
        return (
            super(StaffPageManager, self)
            .get_queryset()
            .order_by("last_name", "first_name")
        )


class StaffPage(BasePageWithoutStaffPageForeignKeys):
    """
    Staff profile content type.
    """

    # Kept out of menus by default, unlike other pages (review round 5):
    # there are hundreds, and section menus would list them all.
    show_in_menus_default = False

    base_form_class = StaffPageForm
    subpage_types = ["base.IntranetPlainPage"]
    # editable by HR.
    cnetid = CharField(
        blank=False,
        help_text="Campus-wide unique identifier which links this record to the campus directory.",
        max_length=255,
    )
    chicago_id = CharField(
        blank=True, help_text="Campus-wide unique identifier", max_length=9
    )
    display_name = CharField(
        blank=True,
        help_text="Version of this staff person's name to display.",
        max_length=255,
        null=True,
    )
    official_name = CharField(
        blank=True,
        help_text="Official version of this staff person's name.",
        max_length=255,
        null=True,
    )
    first_name = CharField(
        blank=True, help_text="First name, for sorting.", max_length=255, null=True
    )
    middle_name = CharField(
        blank=True, help_text="Middle name, for sorting.", max_length=255, null=True
    )
    last_name = CharField(
        blank=True, help_text="Last name, for sorting.", max_length=255, null=True
    )
    position_title = CharField(
        blank=True, help_text="Position title.", max_length=255, null=True
    )
    employee_type = IntegerField(
        choices=EMPLOYEE_TYPES,
        default=1,
        help_text="Clerical, exempt, non-exempt, IT or Librarian.",
    )
    position_eliminated = BooleanField(
        default=False, help_text="Position will not be refilled."
    )
    supervisor_override = models.ForeignKey(
        "staff.StaffPage",
        blank=True,
        help_text="If supervisor cannot be determined by the staff person's unit, specify supervisor here.",
        null=True,
        on_delete=models.SET_NULL,
        related_name="supervisor_override_for",
    )
    supervises_students = BooleanField(default=False, help_text="For HR reporting.")
    profile_picture = models.ForeignKey(
        "wagtailimages.Image",
        blank=True,
        help_text="Profile pictures should be frontal headshots, preferrably on a gray background.",
        null=True,
        on_delete=models.SET_NULL,
        related_name="+",
    )
    pronouns = CharField(
        blank=True,
        help_text="Your pronouns, example: (they/them/theirs)",
        max_length=255,
        null=True,
    )
    libguide_url = models.URLField(
        blank=True,
        help_text="Your profile page on guides.lib.uchicago.edu.",
        max_length=255,
        null=True,
    )
    bio = StreamField(
        DefaultBodyFields(),
        blank=True,
        help_text="A brief bio highlighting what you offer to Library users.",
        null=True,
    )
    cv = models.ForeignKey(
        "wagtaildocs.Document",
        blank=True,
        help_text="Your CV or resume.",
        null=True,
        on_delete=models.SET_NULL,
        related_name="+",
    )
    is_public_persona = BooleanField(
        default=False, help_text="(display changes not yet implemented)"
    )
    orcid_regex = RegexValidator(regex=ORCID_FORMAT, message=ORCID_ERROR_MSG)
    orcid = CharField(
        blank=True,
        help_text="See https://orcid.org for more information.",
        max_length=255,
        null=True,
        validators=[orcid_regex],
    )

    objects = StaffPageManager()

    def get_employee_type(self):
        """
        Get the serialized employee type for display
        in the api. Converts the integer representation
        from the database to a human readable string.

        Returns:
            String
        """
        try:
            return EMPLOYEE_TYPES[0][self.employee_type]
        except IndexError:
            return ""

    def get_serialized_units(self):
        """
        Return a serialized list of library units assigned to
        the staff member.

        Returns:
            List
        """
        return [
            str(Page.objects.get(id=u["library_unit_id"]))
            for u in self.staff_page_units.values()
        ]

    def get_serialized_supervisors(self):
        """
        Return a detailed list of supervisors for this staff member.

        Returns:
            List of dicts containing supervisor information
        """
        return [
            {
                "name": s.title,
                "cnetid": s.cnetid,
                "position_title": s.position_title or "",
            }
            for s in self.get_supervisors
        ]

    api_fields = [
        APIField("cnetid"),
        APIField(
            "employee_type",
            serializer=serializers.CharField(source="get_employee_type"),
        ),
        APIField("position_title"),
        APIField("position_eliminated"),
        APIField("supervises_students"),
        APIField(
            "library_units",
            serializer=serializers.ListField(source="get_serialized_units"),
        ),
        APIField(
            "supervisors",
            serializer=serializers.ListField(source="get_serialized_supervisors"),
        ),
    ]

    @property
    def get_staff_subjects(self):
        """
        Get the subjects beloning to the staff member - UNTESTED
        """
        # MT note: get_public_profile is an undefined value; this
        # should be fixed
        pass
        # return get_public_profile('elong')

    @property
    def is_subject_specialist(self):
        """
        See if the staff member is a subject
        specialist - PLACEHOLDER
        """
        return self.get_subjects() != ""

    @property
    def public_page(self):
        """
        Get a public staff profile page for the
        library expert if one exists.
        """
        from public.models import StaffPublicPage  # Should try to do better

        try:
            return StaffPublicPage.objects.get(cnetid=self.cnetid)
        except IndexError:
            return None

    @property
    def get_supervisors(self):
        if self.supervisor_override:
            return [self.supervisor_override]
        else:
            supervisors = []
            for u in self.staff_page_units.all():
                try:
                    if u.library_unit.department_head.cnetid == self.cnetid:
                        p = u.library_unit.get_parent().specific
                        if p.department_head:
                            supervisors.append(p.department_head)
                    else:
                        supervisors.append(u.library_unit.department_head)
                except AttributeError:
                    continue
            return supervisors

    def get_subjects(self):
        """
        Get all the subjects for a staff member.
        Must return a string for elasticsearch.

        Returns:
            String, concatenated list of subjects.
        """
        subject_list = self.staff_subject_placements.values_list("subject", flat=True)
        return "\n".join(
            Subject.objects.get(id=subject).name for subject in subject_list
        )

    def get_subject_objects(self):
        """
        Get all the subject objects for a staff member.

        Returns:
            Set of subjects for a staff member.
        """
        subject_ids = (
            Subject.objects.get(id=sid)
            for sid in self.staff_subject_placements.values_list(
                "subject_id", flat=True
            )
        )
        return set(subject_ids)

    def get_staff(self):
        """
        Get a queryset of the staff members this
        person supervises.

        TO DO: include a parameter that controls whether this is
        recursive or not. If it's recursive it should look into the
        heirarchy of UnitPages to get sub-staff.

        Returns:
            a queryset of StaffPage objects.
        """

        cnetids = set()
        for s in StaffPage.objects.all():
            if not s == self:
                if s.supervisor_override:
                    cnetids.add(s.cnetid)
                else:
                    for u in s.staff_page_units.filter(
                        library_unit__department_head=self
                    ):
                        try:
                            cnetids.add(u.page.cnetid)
                        except:  # noqa: E722
                            continue

        return StaffPage.objects.filter(cnetid__in=list(cnetids))

    @staticmethod
    def get_staff_by_building(building_str):
        building = 0
        for b in BUILDINGS:
            if b[1] == building_str:
                building = b[0]
        if building > 0:
            return (
                StaffPage.objects.live()
                .filter(staff_page_units__library_unit__building=building)
                .distinct()
            )
        else:
            return StaffPage.objects.none()

    content_panels = (
        Page.content_panels
        + [
            HelpPanel(
                content='<div class="help-block help-info"><p><strong>Note</strong>: Your contact information '
                "(name, job title, email address, etc) in the Library's directory comes from the "
                '<a href="https://directory.uchicago.edu/"">University\'s directory</a>. '
                'See <a href="https://loop.lib.uchicago.edu/documentation/edit-staff-profile/managing-your-directory-information/">'
                "Managing Your Directory Information</a> to learn how to make changes.</p></div>",
            ),
            FieldPanel("profile_picture"),
            FieldPanel("pronouns"),
            FieldPanel("bio"),
            FieldPanel("cv"),
            FieldPanel("libguide_url"),
            FieldPanel("is_public_persona"),
            InlinePanel("staff_subject_placements", label="Subject Specialties"),
            InlinePanel("expertise_placements", label="Expertise"),
            FieldPanel("orcid"),
        ]
        + BasePageWithoutStaffPageForeignKeys.content_panels
    )

    # for a thread about upcoming support for read-only fields,
    # see: https://github.com/wagtail/wagtail/issues/2893
    human_resources_panels = [
        FieldPanel("cnetid"),
        MultiFieldPanel(
            [
                FieldPanel("display_name"),
                FieldPanel("official_name"),
                FieldPanel("first_name"),
                FieldPanel("middle_name"),
                FieldPanel("last_name"),
                FieldPanel("position_title"),
                InlinePanel("staff_page_email", label="Email Addresses"),
                InlinePanel(
                    "staff_page_phone_faculty_exchange",
                    label="Phone Number and Faculty Exchange",
                ),
                InlinePanel("staff_page_units", label="Library Units"),
                FieldPanel("employee_type"),
                FieldPanel("position_eliminated"),
                FieldPanel("supervises_students"),
                PageChooserPanel("supervisor_override"),
            ],
            heading="Human-resources editable fields. These fields will push to the campus directory (where appropriate).",
        ),
        MultiFieldPanel(
            [
                FieldPanel("chicago_id"),
            ],
            heading="Read-only fields. These values are pulled from the campus directory.",
        ),
    ]

    search_fields = BasePageWithoutStaffPageForeignKeys.search_fields + [
        index.SearchField("profile_picture"),
        index.SearchField("cv"),
        index.SearchField("libguide_url"),
        index.SearchField("orcid"),
        index.SearchField("position_title"),
    ]

    edit_handler = TabbedInterface(
        [
            ObjectList(content_panels, heading="Content"),
            ObjectList(Page.promote_panels, heading="Promote"),
            ObjectList(Page.settings_panels, heading="Settings", classname="settings"),
            ObjectList(
                human_resources_panels,
                heading="Human Resources Info",
                permission="staff.change_staff_hr_info",
            ),
        ]
    )

    class Meta:
        ordering = ["last_name", "first_name"]
        permissions = [
            ("change_staff_hr_info", "Can edit Human Resources Info for staff pages"),
        ]

    def get_context(self, request):
        position_title = self.position_title
        emails = self.staff_page_email.all().values_list("email", flat=True)

        units = set()
        for staff_page_unit in self.staff_page_units.all():
            try:
                unit_title = staff_page_unit.library_unit.get_full_name()
            except:  # noqa: E722
                unit_title = None
            try:
                unit_url = staff_page_unit.library_unit.intranet_unit_page.first().url
            except:  # noqa: E722
                unit_url = None
            units.add(json.dumps({"title": unit_title, "url": unit_url}))
        units = list(map(json.loads, list(units)))

        subjects = []
        for subject in self.staff_subject_placements.all():
            subjects.append({"name": subject.subject.name, "url": ""})

        grouped_memberships = {}

        for group_membership in self.member.all():
            group_page = group_membership.parent

            # Find the closest GroupIndexPage ancestor
            group_index_ancestors = (
                group_page.get_ancestors().type(GroupIndexPage).specific()
            )

            # Get the closest one (last in the queryset, which is closest to the group_page)
            group_index_ancestor = (
                group_index_ancestors.last() if group_index_ancestors.exists() else None
            )

            # Group under the GroupIndexPage ancestor
            if group_index_ancestor:
                index_id = group_index_ancestor.id

                if index_id not in grouped_memberships:
                    grouped_memberships[index_id] = {
                        "index_page": {
                            "title": group_index_ancestor.title,
                            "url": group_index_ancestor.url,
                        },
                        "groups": [],
                    }

                grouped_memberships[index_id]["groups"].append(
                    {
                        "title": group_page.title,
                        "url": group_page.url,
                        "role": group_membership.role,
                    }
                )

        # Sort groups within each section alphabetically
        for group_data in grouped_memberships.values():
            group_data["groups"].sort(key=lambda x: x["title"])

        # Convert dict to list for template and sort by index page title
        hierarchical_group_memberships = sorted(
            grouped_memberships.values(), key=lambda x: x["index_page"]["title"]
        )

        context = super(StaffPage, self).get_context(request)
        context["position_title"] = position_title
        context["emails"] = emails
        context["units"] = units
        context["subjects"] = subjects
        context["hierarchical_group_memberships"] = hierarchical_group_memberships
        return context


class StaffIndexPage(BasePage):

    max_count = 1
    subpage_types = ["staff.StaffPage"]
    """
    Staff index page content type.
    """
    intro = RichTextField()
    content_panels = (
        Page.content_panels + [FieldPanel("intro")] + BasePage.content_panels
    )

    search_fields = Page.search_fields + [  # Inherit search_fields from Page
        index.SearchField("intro"),
    ]

    search_fields = BasePage.search_fields + [
        index.SearchField("intro"),
    ]

    def get_context(self, request):
        staff_pages = []
        for s in StaffPage.objects.live():
            staff_pages.append({"title": s.title, "url": s.url})

        context = super(StaffIndexPage, self).get_context(request)
        context["staff_pages"] = staff_pages
        return context


@register_snippet
class Expertise(models.Model, index.Indexed):
    text = models.CharField(max_length=255, blank=False)

    panels = [
        FieldPanel("text"),
    ]

    def __str__(self):
        return self.text

    search_fields = [
        index.AutocompleteField("text"),
    ]


# Interstitial model for linking the Expertise model to the StaffPage
class StaffPageExpertisePlacement(Orderable, models.Model):
    page = ParentalKey(
        "staff.StaffPage", on_delete=models.CASCADE, related_name="expertise_placements"
    )
    expertise = models.ForeignKey(
        "staff.Expertise", on_delete=models.CASCADE, related_name="+"
    )

    class Meta:
        verbose_name = "Expertise Placement"
        verbose_name_plural = "Expertise Placements"

    panels = [
        FieldPanel("expertise"),
    ]

    def __str__(self):
        return self.page.title + " -> " + self.expertise.text
