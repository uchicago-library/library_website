"""
Fill each site's main navigation with the links its header had when the
setting was added (#1131), so nothing changes on the day it ships: the
public site's seven dropdowns, from base/includes/bs5/header.html, and
Loop's five sections. Tracking labels keep the header's data-ga-label
values where they differed from the link text.
"""

import uuid

from django.db import migrations

PUBLIC_DROPDOWNS = [
    {
        "label": "Search",
        "short_label": "",
        "full_label_from": "lg",
        "groups": [
            {
                "title": "Catalogs",
                "links": [
                    {
                        "text": "Library Catalog",
                        "page": None,
                        "url": "/h/3",
                        "tracking_label": "",
                    },
                    {
                        "text": "BorrowDirect",
                        "page": None,
                        "url": "/h/borrowdirect",
                        "tracking_label": "",
                    },
                    {
                        "text": "WorldCat",
                        "page": None,
                        "url": "https://www.lib.uchicago.edu/h/worldcat",
                        "tracking_label": "",
                    },
                    {
                        "text": "Other Catalogs",
                        "page": None,
                        "url": "/search/catalogs/other",
                        "tracking_label": "",
                    },
                ],
            },
            {
                "title": "Other Search Tools",
                "links": [
                    {
                        "text": "Articles Plus",
                        "page": None,
                        "url": "https://www.lib.uchicago.edu/h/articlesplus",
                        "tracking_label": "",
                    },
                    {
                        "text": "Database Finder",
                        "page": None,
                        "url": "/h/atoz",
                        "tracking_label": "",
                    },
                    {
                        "text": "Database Trials",
                        "page": None,
                        "url": "https://guides.lib.uchicago.edu/az.php?t=41934",
                        "tracking_label": "",
                    },
                    {
                        "text": "Ejournals",
                        "page": None,
                        "url": "/ejournals",
                        "tracking_label": "",
                    },
                    {
                        "text": "Knowledge@UChicago",
                        "page": None,
                        "url": "https://knowledge.uchicago.edu/",
                        "tracking_label": "KnowledgeUChicago",
                    },
                    {
                        "text": "Proxy & Off-Campus Access",
                        "page": None,
                        "url": "https://guides.lib.uchicago.edu/off-campus",
                        "tracking_label": "",
                    },
                    {
                        "text": "Website Search",
                        "page": None,
                        "url": "/#tab-3",
                        "tracking_label": "",
                    },
                ],
            },
        ],
    },
    {
        "label": "Borrow & Request",
        "short_label": "Borrow",
        "full_label_from": "lg",
        "groups": [
            {
                "title": "Borrow",
                "links": [
                    {
                        "text": "Due Dates & Loan Periods",
                        "page": None,
                        "url": "/borrow/borrowing/due-dates-and-loan-periods/",
                        "tracking_label": "",
                    },
                    {
                        "text": "Renewing & Returning Items",
                        "page": None,
                        "url": "/borrow/borrowing/renewing-and-returning-items/",
                        "tracking_label": "",
                    },
                    {
                        "text": "Fines & Lost Items",
                        "page": None,
                        "url": "/borrow/borrowing/fines-and-lost-items/",
                        "tracking_label": "",
                    },
                    {
                        "text": "Course Reserves",
                        "page": None,
                        "url": "/borrow/borrowing/course-reserves",
                        "tracking_label": "",
                    },
                    {
                        "text": "Checkout UChicago",
                        "page": None,
                        "url": "/borrow/borrowing/checkout",
                        "tracking_label": "",
                    },
                    {
                        "text": "My Library Account",
                        "page": None,
                        "url": "https://www.lib.uchicago.edu/myaccount",
                        "tracking_label": "",
                    },
                    {
                        "text": "MyLib Dashboard",
                        "page": None,
                        "url": "https://www.lib.uchicago.edu/mylib-dashboard/",
                        "tracking_label": "",
                    },
                    {
                        "text": "Who Can Borrow",
                        "page": None,
                        "url": "https://www.lib.uchicago.edu/borrow/borrowing/who-can-borrow/",
                        "tracking_label": "",
                    },
                ],
            },
            {
                "title": "Request",
                "links": [
                    {
                        "text": "Interlibrary Loan",
                        "page": None,
                        "url": "/borrow/requesting/interlibrary-loan/",
                        "tracking_label": "",
                    },
                    {
                        "text": "Paging & Pickup",
                        "page": None,
                        "url": "/borrow/borrowing/paging/",
                        "tracking_label": "",
                    },
                    {
                        "text": "Scan & Deliver",
                        "page": None,
                        "url": "/borrow/requesting/scan-deliver/",
                        "tracking_label": "",
                    },
                    {
                        "text": "Suggest a Purchase",
                        "page": None,
                        "url": "/borrow/requesting/suggest-purchase/",
                        "tracking_label": "",
                    },
                    {
                        "text": "Digitization Services",
                        "page": None,
                        "url": "https://www.lib.uchicago.edu/about/directory/departments/pres/digitization-services-for-general-collections/",
                        "tracking_label": "",
                    },
                ],
            },
        ],
    },
    {
        "label": "Research & Teaching",
        "short_label": "Research",
        "full_label_from": "lg",
        "groups": [
            {
                "title": "Research Help & Tools",
                "links": [
                    {
                        "text": "Ask a Librarian",
                        "page": None,
                        "url": "/research/help/ask-librarian/",
                        "tracking_label": "",
                    },
                    {
                        "text": "Subject Specialists",
                        "page": None,
                        "url": "/about/directory/?view=staff&subject=All+Subject+Specialists",
                        "tracking_label": "",
                    },
                    {
                        "text": "Citation Management",
                        "page": None,
                        "url": "http://guides.lib.uchicago.edu/citation_management",
                        "tracking_label": "",
                    },
                    {
                        "text": "Help Guides",
                        "page": None,
                        "url": "http://guides.lib.uchicago.edu/subjectguides/helpguides",
                        "tracking_label": "",
                    },
                    {
                        "text": "Subject Guides",
                        "page": None,
                        "url": "http://guides.lib.uchicago.edu/subjectguides",
                        "tracking_label": "",
                    },
                ],
            },
            {
                "title": "Programs",
                "links": [
                    {
                        "text": "Kim-Park Program for the Study of the Book",
                        "page": None,
                        "url": "/research/kim-park-program-for-the-study-of-the-book/",
                        "tracking_label": "Programs",
                    }
                ],
            },
            {
                "title": "Teaching Support",
                "links": [
                    {
                        "text": "Course Reserves Setup",
                        "page": None,
                        "url": "/research/teaching/course-reserves-setup/",
                        "tracking_label": "",
                    },
                    {
                        "text": "Instruction for Courses",
                        "page": None,
                        "url": "/research/teaching/research-instruction-courses/",
                        "tracking_label": "",
                    },
                    {
                        "text": "Teaching & Learning Services",
                        "page": None,
                        "url": "/research/teaching/",
                        "tracking_label": "",
                    },
                ],
            },
            {
                "title": "Digital Scholarship",
                "links": [
                    {
                        "text": "Center for Digital Scholarship",
                        "page": None,
                        "url": "/research/scholar/",
                        "tracking_label": "Digital Scholarship",
                    },
                    {
                        "text": "Dissertation Office",
                        "page": None,
                        "url": "/research/scholar/phd",
                        "tracking_label": "",
                    },
                    {
                        "text": "Knowledge@UChicago",
                        "page": None,
                        "url": "https://knowledge.uchicago.edu/",
                        "tracking_label": "KnowledgeUChicago",
                    },
                    {
                        "text": "Copyright Info",
                        "page": None,
                        "url": "https://www.lib.uchicago.edu/copyrightinfo/",
                        "tracking_label": "",
                    },
                ],
            },
        ],
    },
    {
        "label": "Collections & Exhibits",
        "short_label": "Collections",
        "full_label_from": "xl",
        "groups": [
            {
                "title": "Collections",
                "links": [
                    {
                        "text": "Notable Collections",
                        "page": None,
                        "url": "/collex/",
                        "tracking_label": "",
                    },
                    {
                        "text": "Digital Collections",
                        "page": None,
                        "url": "/collex/?digital=on&view=collections",
                        "tracking_label": "",
                    },
                    {
                        "text": "Collecting Areas by Subject",
                        "page": None,
                        "url": "/collex/?view=subjects",
                        "tracking_label": "",
                    },
                    {
                        "text": "Other Local Collections",
                        "page": None,
                        "url": "/collex/collections/other-local-collections/",
                        "tracking_label": "",
                    },
                ],
            },
            {
                "title": "Exhibits",
                "links": [
                    {
                        "text": "All Exhibits",
                        "page": None,
                        "url": "/collex/?view=exhibits",
                        "tracking_label": "",
                    },
                    {
                        "text": "Web Exhibits",
                        "page": None,
                        "url": "/collex/?digital=on&view=exhibits",
                        "tracking_label": "",
                    },
                ],
            },
            {
                "title": "Research Centers",
                "links": [
                    {
                        "text": "East Asian Collection",
                        "page": None,
                        "url": "/about/directory/departments/eastasia/",
                        "tracking_label": "East Asian Collections",
                    },
                    {
                        "text": "Map Collection",
                        "page": None,
                        "url": "/about/directory/departments/map-collection/",
                        "tracking_label": "",
                    },
                    {
                        "text": "Southern Asia Collection",
                        "page": None,
                        "url": "/about/directory/departments/southasia/",
                        "tracking_label": "",
                    },
                    {
                        "text": "Special Collections",
                        "page": None,
                        "url": "/scrc/",
                        "tracking_label": "",
                    },
                ],
            },
        ],
    },
    {
        "label": "Visit & Study",
        "short_label": "Visit",
        "full_label_from": "xl",
        "groups": [
            {
                "title": "Visiting the Library",
                "links": [
                    {
                        "text": "Visitor Information",
                        "page": None,
                        "url": "/borrow/access-privileges/visitors/",
                        "tracking_label": "",
                    },
                    {
                        "text": "Visiting Special Collections",
                        "page": None,
                        "url": "/scrc/visiting/reading-room-access/",
                        "tracking_label": "",
                    },
                ],
            },
            {
                "title": "Using Our Spaces",
                "links": [
                    {
                        "text": "Book a Room",
                        "page": None,
                        "url": "https://rooms.lib.uchicago.edu/r/search/seats#s-lc-public-pt",
                        "tracking_label": "",
                    },
                    {
                        "text": "Places to Study",
                        "page": None,
                        "url": "/spaces/",
                        "tracking_label": "",
                    },
                    {
                        "text": "Copy, Print & Scan",
                        "page": None,
                        "url": "https://printing.uchicago.edu/",
                        "tracking_label": "",
                    },
                    {
                        "text": "Computers & Wireless",
                        "page": None,
                        "url": "/thelibrary/computers-and-wireless/",
                        "tracking_label": "",
                    },
                    {
                        "text": "Lockers",
                        "page": None,
                        "url": "/spaces/joseph-regenstein-library/regenstein-lockers/",
                        "tracking_label": "",
                    },
                    {
                        "text": "TechBar",
                        "page": None,
                        "url": "/thelibrary/techbar/",
                        "tracking_label": "",
                    },
                ],
            },
        ],
    },
    {
        "label": "Libraries",
        "short_label": "",
        "full_label_from": "lg",
        "groups": [
            {
                "title": "Our Locations",
                "links": [
                    {
                        "text": "Crerar",
                        "page": None,
                        "url": "/crerar/",
                        "tracking_label": "",
                    },
                    {
                        "text": "D'Angelo Law",
                        "page": None,
                        "url": "/law/",
                        "tracking_label": "",
                    },
                    {
                        "text": "Eckhart",
                        "page": None,
                        "url": "/eck/",
                        "tracking_label": "",
                    },
                    {
                        "text": "Mansueto",
                        "page": None,
                        "url": "/mansueto/",
                        "tracking_label": "",
                    },
                    {
                        "text": "Regenstein",
                        "page": None,
                        "url": "/spaces/joseph-regenstein-library/",
                        "tracking_label": "",
                    },
                    {
                        "text": "Social Work",
                        "page": None,
                        "url": "/swl/",
                        "tracking_label": "",
                    },
                    {
                        "text": "Special Collections",
                        "page": None,
                        "url": "/scrc/",
                        "tracking_label": "",
                    },
                    {
                        "text": "Hours",
                        "page": None,
                        "url": "/libraries/libraries-hours/",
                        "tracking_label": "",
                    },
                ],
            }
        ],
    },
    {
        "label": "About",
        "short_label": "",
        "full_label_from": "lg",
        "groups": [
            {
                "title": "The Library",
                "links": [
                    {
                        "text": "About the Library",
                        "page": None,
                        "url": "/about/thelibrary/",
                        "tracking_label": "Facts",
                    },
                    {
                        "text": "Mission & Strategic Plan",
                        "page": None,
                        "url": "/about/thelibrary/mission/",
                        "tracking_label": "",
                    },
                    {
                        "text": "DEI Vision Statement",
                        "page": None,
                        "url": "/about/thelibrary/library-diversity-equity-and-inclusion-vision-statement/",
                        "tracking_label": "DEI",
                    },
                    {
                        "text": "Departments & Staff",
                        "page": None,
                        "url": "/about/directory/",
                        "tracking_label": "",
                    },
                    {
                        "text": "Employment",
                        "page": None,
                        "url": "/about/thelibrary/employment/",
                        "tracking_label": "",
                    },
                    {
                        "text": "Library Policies",
                        "page": None,
                        "url": "/about/thelibrary/policies/",
                        "tracking_label": "",
                    },
                    {
                        "text": "Library Boards & Committees",
                        "page": None,
                        "url": "/about/thelibrary/committees/",
                        "tracking_label": "",
                    },
                    {
                        "text": "Support the Library",
                        "page": None,
                        "url": "/about/thelibrary/supportus/",
                        "tracking_label": "",
                    },
                ],
            },
            {
                "title": "News & Events",
                "links": [
                    {
                        "text": "News",
                        "page": None,
                        "url": "/about/news/",
                        "tracking_label": "",
                    },
                    {
                        "text": "Workshops & Events",
                        "page": None,
                        "url": "/about/news-events/events/",
                        "tracking_label": "",
                    },
                    {
                        "text": "Conferences",
                        "page": None,
                        "url": "/about/thelibrary/conferences/",
                        "tracking_label": "",
                    },
                    {
                        "text": "Libra Newsletter",
                        "page": None,
                        "url": "/about/news-events/libra",
                        "tracking_label": "Libra (newsletter)",
                    },
                    {
                        "text": "Social Media Directory",
                        "page": None,
                        "url": "/about/news-events/social-media/",
                        "tracking_label": "",
                    },
                ],
            },
        ],
    },
]

LOOP_LINKS = [
    ("Human Resources", "/human-resources/"),
    ("Departments", "/departments/"),
    ("Committees & Groups", "/groups/"),
    ("Documents & Policies", "/documentation/"),
    ("Technical Support", "/technical-support/"),
]


def link(item):
    return {"type": "item", "value": item, "id": str(uuid.uuid4())}


def dropdown(d):
    return {
        "type": "dropdown",
        "value": {
            "label": d["label"],
            "short_label": d["short_label"],
            "full_label_from": d["full_label_from"],
            "groups": [
                {
                    "type": "item",
                    "value": {
                        "title": g["title"],
                        "links": [link(lk) for lk in g["links"]],
                    },
                    "id": str(uuid.uuid4()),
                }
                for g in d["groups"]
            ],
        },
        "id": str(uuid.uuid4()),
    }


def top_link(text, url):
    return {
        "type": "link",
        "value": {"text": text, "page": None, "url": url, "tracking_label": ""},
        "id": str(uuid.uuid4()),
    }


def fill(apps, schema_editor):
    Site = apps.get_model("wagtailcore", "Site")
    MainNavigation = apps.get_model("site_settings", "MainNavigation")
    for site in Site.objects.select_related("root_page__content_type"):
        if MainNavigation.objects.filter(site=site).exists():
            continue
        if site.root_page.content_type.model == "intranethomepage":
            items = [top_link(text, url) for text, url in LOOP_LINKS]
        elif site.is_default_site:
            items = [dropdown(d) for d in PUBLIC_DROPDOWNS]
        else:
            continue
        MainNavigation.objects.create(site=site, items=items)


def empty(apps, schema_editor):
    apps.get_model("site_settings", "MainNavigation").objects.all().delete()


class Migration(migrations.Migration):
    dependencies = [
        ("site_settings", "0007_main_navigation"),
        ("wagtailcore", "0094_alter_page_locale"),
    ]

    operations = [migrations.RunPython(fill, empty)]
