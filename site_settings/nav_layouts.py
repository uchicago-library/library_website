"""
The public site's navigation layouts, for fill_main_navigation (#1109).

"current" is the header as it was when the Main navigation setting was added
(the data in migration 0008). "new" is the redesigned information
architecture from the design system repository (ucld, src/_data/globalNav.json),
with addresses filled in from the current navigation and the production site.
A few of its links have no page yet; they point at the closest existing page
and are listed in NEW_INTERIM_LINKS, so they can be replaced when the pages
exist.
"""


def _link(text, url, tracking_label=""):
    return {"text": text, "page": None, "url": url, "tracking_label": tracking_label}


def _group(title, *links):
    return {"title": title, "links": [_link(*lk) for lk in links]}


def _dropdown(label, *groups, short_label="", full_label_from="lg"):
    return {
        "label": label,
        "short_label": short_label,
        "full_label_from": full_label_from,
        "groups": list(groups),
    }


ACCESS = "/borrow/access-privileges/"
PRIZES = "/about/thelibrary/prizes-fellowships/"

NEW_DROPDOWNS = [
    _dropdown(
        "Info/Visit",
        _group(
            "Help",
            ("Ask Us", "/research/help/ask-librarian/"),
            ("Help Guides", "https://guides.lib.uchicago.edu/subjectguides/helpguides"),
            ("Contacts", "/about/directory/"),
        ),
        _group(
            "Visit",
            ("Hours", "/libraries/libraries-hours/"),
            ("Visitor Information", ACCESS + "visitors/"),
            ("Visiting Special Collections", "/scrc/visiting/reading-room-access/"),
            ("Borrowing Policies", "/about/thelibrary/policies/borrowing-policies/"),
        ),
        _group(
            "The Library for",
            ("Students", ACCESS + "uchicago-faculty-students-and-staff/"),
            ("Faculty", ACCESS + "uchicago-faculty-students-and-staff/"),
            ("Staff", ACCESS + "uchicago-faculty-students-and-staff/"),
            ("External Researchers", ACCESS + "alumni-other-researchers/"),
            ("Alumni", ACCESS + "alumni-other-researchers/"),
            ("Community Members", ACCESS + "visitors/"),
        ),
        _group(
            "News & Events",
            ("News", "/about/news/"),
            ("Workshops & Events", "/about/news-events/events/"),
            ("Libra Newsletter", "/about/news-events/libra/"),
        ),
        _group(
            "This website",
            ("My Library Account", "/myaccount"),
            ("Website Search", "/results/"),
        ),
    ),
    _dropdown(
        "Services",
        _group(
            "Borrow & Request",
            ("Self Checkout", "/borrow/borrowing/checkout/"),
            ("Scan & Deliver", "/borrow/requesting/scan-deliver/"),
            ("Paging & Pickup", "/borrow/borrowing/paging/"),
            ("Interlibrary Loan", "/borrow/requesting/interlibrary-loan/"),
            ("Suggest a Purchase", "/borrow/requesting/suggest-purchase/"),
            ("Borrowing information", "/borrow/"),
            (
                "Digitization Services",
                "/about/directory/departments/pres/"
                "digitization-services-for-general-collections/",
            ),
        ),
        _group(
            "Using Our Spaces",
            ("Book a Room", "https://rooms.lib.uchicago.edu/r/search/seats"),
            ("Places to Study", "/spaces/"),
            ("Copy, Print & Scan", "https://printing.uchicago.edu/"),
            ("Computers & Wireless", "/thelibrary/computers-and-wireless/"),
            ("Lockers", "/spaces/joseph-regenstein-library/regenstein-lockers/"),
            ("TechBar: Tech lending and services", "/thelibrary/techbar/"),
        ),
        _group(
            "Digital Research & Scholarship",
            ("Dissertation Office", "/research/scholar/phd/"),
            ("AI in Research", "/research/teaching/ai/"),
            (
                "Publishing, Copyright, and Open Access",
                "/research/scholar/our-services/research-sharing/",
            ),
            ("All Digital Scholarship Services", "/research/scholar/our-services/"),
        ),
        _group(
            "Teaching Support",
            ("Course Reserves Setup", "/research/teaching/course-reserves-setup/"),
            (
                "Instruction for Courses",
                "/research/teaching/research-instruction-courses/",
            ),
            ("Teaching & Learning Services", "/research/teaching/"),
        ),
    ),
    _dropdown(
        "Resources",
        _group(
            "Catalogs",
            ("Library Catalog", "/h/3"),
            ("BorrowDirect", "/h/borrowdirect"),
        ),
        _group(
            "Search Tools",
            ("Other Catalogs", "/search/catalogs/other"),
            ("WorldCat", "/h/worldcat"),
            ("Articles Plus", "/h/articlesplus"),
            ("Database Finder", "/h/atoz"),
            ("Ejournals", "/ejournals"),
            ("Knowledge@UChicago", "https://knowledge.uchicago.edu/"),
            ("Sp. Collections Finding Aids", "/scrc/archives/search-finding-aids/"),
            ("Database Trials", "https://guides.lib.uchicago.edu/az.php?t=41934"),
            ("Proxy & Off-Campus Access", "https://guides.lib.uchicago.edu/off-campus"),
        ),
        _group(
            "Research Help & Tools",
            ("Research Guides", "https://guides.lib.uchicago.edu/subjectguides"),
            ("Ask Us", "/research/help/ask-librarian/"),
            ("Subjects", "/collex/?view=subjects"),
            ("Center for Digital Scholarship", "/research/scholar/"),
            (
                "Citation Management",
                "https://guides.lib.uchicago.edu/citation_management",
            ),
            ("Copyright Info", "/copyrightinfo/"),
            (
                "Subject Specialists",
                "/about/directory/?view=staff&subject=All+Subject+Specialists",
            ),
        ),
        _group(
            "Programs",
            (
                "Kim-Park Program for the Study of the Book",
                "/research/kim-park-program-for-the-study-of-the-book/",
            ),
            ("Brooker Prize for Book Collecting", PRIZES + "brooker/"),
            (
                "Crerar History of Science and Medicine Fellowship",
                PRIZES
                + "john-crerar-foundation-history-science-and-medicine-fellowship/",
            ),
            ("Crerar Prize for Undergraduate Research", PRIZES + "crerar-prize/"),
            (
                "Library Graduate Student Fellowships",
                PRIZES + "hanna-holborn-gray-graduate-student-fellowships/",
            ),
            ("Judith M. Wright Fellowship", PRIZES + "judith-m-wright-fellowship/"),
            ("Platzman Memorial Fellowship", PRIZES + "platzman-memorial-fellowships/"),
            (
                "Somit Preservation Internship",
                PRIZES + "mary-and-samuel-somit-preservation-internship/",
            ),
        ),
    ),
    _dropdown(
        "Collections",
        _group(
            "Exhibits",
            ("Web Exhibits", "/collex/?digital=on&view=exhibits"),
            ("All Exhibits", "/collex/?view=exhibits"),
        ),
        _group(
            "Collections",
            ("Digital Collections", "/collex/?digital=on&view=collections"),
            ("All Collections", "/collex/"),
            (
                "Other Local Collections",
                "/collex/collections/other-local-collections/",
            ),
        ),
        _group(
            "Research Centers",
            ("Special Collections", "/scrc/"),
            ("East Asian Collection", "/about/directory/departments/eastasia/"),
            ("Map Collection", "/about/directory/departments/map-collection/"),
            ("Southern Asia Collection", "/about/directory/departments/southasia/"),
            ("Center for Digital Scholarship", "/research/scholar/"),
        ),
    ),
    _dropdown(
        "About",
        _group(
            "Connect",
            ("Social Media Directory", "/about/news-events/social-media/"),
        ),
        _group(
            "Buildings",
            ("All Locations", "/libraries/"),
            ("Center for Digital Scholarship", "/research/scholar/visit-cds/"),
        ),
        _group(
            "Administrative",
            ("About the Library", "/about/thelibrary/"),
            ("Mission & Strategic Plan", "/about/thelibrary/mission/"),
            (
                "DEI Vision Statement",
                "/about/thelibrary/"
                "library-diversity-equity-and-inclusion-vision-statement/",
            ),
            ("Departments & Staff", "/about/directory/"),
            ("Employment", "/about/thelibrary/employment/"),
            ("Library Boards & Committees", "/about/thelibrary/committees/"),
            ("Support the Library", "/about/thelibrary/supportus/"),
            ("Library Policies", "/about/thelibrary/policies/"),
        ),
    ),
]

# Links of the new layout whose page doesn't exist yet: (text, why).
NEW_INTERIM_LINKS = [
    (
        "Students, Faculty, Staff",
        "no audience pages yet; the access page for all three",
    ),
    ("External Researchers, Alumni", "the alumni and other researchers access page"),
    ("Community Members", "the visitors page"),
    ("Website Search", "the search results page (/results/), not the homepage tab"),
]
# In globalNav.json but left out, because nothing on the site matches.
NEW_LEFT_OUT = [("Node", "Resources › Search Tools")]
