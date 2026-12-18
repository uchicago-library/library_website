"""
The most active page editors per page type (review round 16 of #1109), to
know who to ask about each page type, for example for the departmental
review.

An edit is a saved revision: every save in the editor, draft or published,
counts once (publishing straight from the editor saves one revision). Saves
by no user, such as data migrations and scripts, aren't counted. Each page
type lists its top editors with their number of edits, and the type's total
edits and editors. Then the top editors overall, across all page types
(review round 17). A page counts as the type it is now; deleted pages are
left out. Read-only.

    ./manage.py report_page_editors
    ./manage.py report_page_editors --days 365 --top 3 --overall 5 --csv editors.csv
"""

import csv
from collections import Counter, defaultdict
from datetime import timedelta

from django.contrib.auth import get_user_model
from django.contrib.contenttypes.models import ContentType
from django.core.management.base import BaseCommand
from django.db.models import Count
from django.utils import timezone
from wagtail.models import Page, Revision


def editor_name(user):
    return user.get_full_name() or user.get_username()


class Command(BaseCommand):
    help = "The most active page editors per page type over a period. Read-only."

    def add_arguments(self, parser):
        parser.add_argument(
            "--days", type=int, default=365, help="How far back (default 365)."
        )
        parser.add_argument(
            "--top", type=int, default=3, help="Editors per page type (default 3)."
        )
        parser.add_argument(
            "--overall",
            type=int,
            default=5,
            help="Editors in the overall list (default 5).",
        )
        parser.add_argument("--csv", help="Also write the rows to this CSV file.")

    def handle(self, *args, **options):
        since = timezone.now() - timedelta(days=options["days"])
        page_type = ContentType.objects.get_for_model(Page)
        counts = (
            Revision.objects.filter(
                base_content_type=page_type,
                created_at__gte=since,
                user__isnull=False,
            )
            .values("object_id", "user")
            .annotate(edits=Count("id"))
        )
        # Each page's type comes from the page itself, not the revision.
        page_types = dict(
            Page.objects.filter(
                id__in={int(row["object_id"]) for row in counts}
            ).values_list("id", "content_type")
        )
        by_type = defaultdict(Counter)
        for row in counts:
            ct_id = page_types.get(int(row["object_id"]))
            if ct_id:  # Deleted pages are left out.
                by_type[ct_id][row["user"]] += row["edits"]

        types = ContentType.objects.in_bulk(list(by_type))
        users = get_user_model().objects.in_bulk(
            {user for editors in by_type.values() for user in editors}
        )

        def type_name(ct_id):
            model = types[ct_id].model_class()
            return model._meta.verbose_name.title() if model else types[ct_id].model

        rows = []
        ordered = sorted(by_type.items(), key=lambda kv: -sum(kv[1].values()))
        for ct_id, editors in ordered:
            name = type_name(ct_id)
            total = sum(editors.values())
            self.stdout.write(
                f"{name}: {total} edits by {len(editors)} editor"
                f"{'' if len(editors) == 1 else 's'}"
            )
            for rank, (user_id, edits) in enumerate(
                editors.most_common(options["top"]), 1
            ):
                user = users[user_id]
                self.stdout.write(f"  {rank}. {editor_name(user)}: {edits}")
                rows.append(
                    {
                        "page_type": name,
                        "rank": rank,
                        "editor": editor_name(user),
                        "username": user.get_username(),
                        "edits": edits,
                        "type_edits": total,
                        "type_editors": len(editors),
                    }
                )
        overall = Counter()
        for editors in by_type.values():
            overall.update(editors)
        grand_total = sum(overall.values())
        self.stdout.write(
            f"\nAll page types: {grand_total} edits by {len(overall)} editor"
            f"{'' if len(overall) == 1 else 's'}"
        )
        for rank, (user_id, edits) in enumerate(
            overall.most_common(options["overall"]), 1
        ):
            user = users[user_id]
            types_edited = sum(1 for editors in by_type.values() if user_id in editors)
            self.stdout.write(
                f"  {rank}. {editor_name(user)}: {edits} "
                f"({types_edited} page type{'' if types_edited == 1 else 's'})"
            )
            rows.append(
                {
                    "page_type": "All page types",
                    "rank": rank,
                    "editor": editor_name(user),
                    "username": user.get_username(),
                    "edits": edits,
                    "type_edits": grand_total,
                    "type_editors": len(overall),
                }
            )
        self.stdout.write(
            f"\n{len(ordered)} page types edited in the last {options['days']} "
            f"days (since {since:%Y-%m-%d}). Saves without a user aren't counted."
        )
        if options["csv"]:
            with open(options["csv"], "w", newline="", encoding="utf-8") as f:
                writer = csv.DictWriter(
                    f,
                    fieldnames=[
                        "page_type",
                        "rank",
                        "editor",
                        "username",
                        "edits",
                        "type_edits",
                        "type_editors",
                    ],
                )
                writer.writeheader()
                writer.writerows(rows)
            self.stdout.write(f"Wrote {len(rows)} rows to {options['csv']}.")
