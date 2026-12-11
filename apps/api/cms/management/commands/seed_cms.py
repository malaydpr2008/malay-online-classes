"""Seed the default CMS content (FR-026). Idempotent: existing content is left alone."""

from __future__ import annotations

from typing import Any

from django.core.management.base import BaseCommand, CommandParser
from django.db import transaction
from django.utils import timezone
from wagtail.models import Locale

from cms import seed_content as content
from cms.models import Footer, HomePage, LegalPage, NavigationMenu, StandardPage
from cms.paths import find_live_page
from cms.site_setup import ensure_home, ensure_saved_block_review, ensure_translation


def edited_by_a_person(*pages: Any) -> bool:
    """True when any person ever saved one of the pages (setup revisions have no user)."""
    from wagtail.models import Revision

    return Revision.page_revisions.filter(
        object_id__in=[str(page.pk) for page in pages], user__isnull=False
    ).exists()


def _without_ids(value: Any) -> Any:
    if isinstance(value, dict):
        return {key: _without_ids(item) for key, item in value.items() if key != "id"}
    if isinstance(value, list):
        return [_without_ids(item) for item in value]
    return value


def same_body(page: Any, raw: list[Any]) -> bool:
    """The page's body equals `raw` once both are normalised by the block library (ids aside)."""
    block = page.body.stream_block

    def normalised(data: Any) -> Any:
        return _without_ids(block.get_prep_value(block.to_python(data)))

    return normalised(page.body.raw_data) == normalised(raw)


class Command(BaseCommand):
    help = "Create the home page (en+hi), legal pages, navigation and footer if they don't exist."

    def add_arguments(self, parser: CommandParser) -> None:
        parser.add_argument(
            "--force",
            action="store_true",
            help="Reset the home, donate and institute page bodies to the default",
        )
        parser.add_argument(
            "--gallery-sample",
            action="store_true",
            help="Dev/CI only: fill and publish /institute/gallery with generated sample photos",
        )
        parser.add_argument(
            "--layout-sample",
            action="store_true",
            help="Dev/CI only: publish /landing-sample, built from every layout tool (slice 018a)",
        )

    @transaction.atomic
    def handle(
        self,
        *args: Any,
        force: bool = False,
        gallery_sample: bool = False,
        layout_sample: bool = False,
        **options: Any,
    ) -> None:
        from core.seeding import refuse_in_production

        if gallery_sample:
            refuse_in_production("seed_cms --gallery-sample")
        if layout_sample:
            refuse_in_production("seed_cms --layout-sample")
        home = self.seed_home(force)
        self.seed_legal(home)
        self.seed_donate(force)
        self.seed_about(home)
        self.seed_contact(home)
        self.seed_chrome()
        if gallery_sample:
            from institute.samples import publish_gallery_sample

            publish_gallery_sample()
            self.stdout.write("Gallery sample published at /institute/gallery.")
        if layout_sample:
            from cms.layout_sample import publish_layout_sample

            publish_layout_sample()
            self.stdout.write("Layout sample published at /landing-sample.")
        self.stdout.write(self.style.SUCCESS("CMS seed complete."))

    def seed_home(self, force: bool) -> HomePage:
        from institute import content as institute

        en, hi = content.HOME["en"], content.HOME["hi"]
        existed = HomePage.objects.filter(locale__language_code="en").exists()
        home = ensure_home(
            en["title"],
            [],  # the default body links to the institute page, created under home below
            seo_title=en["seo_title"],
            search_description=en["search_description"],
        )
        # the owner's facts (016 research R9): partner record, the two teachers, /institute draft
        institute.ensure_partner()
        teachers = [person.pk for person in institute.ensure_teachers()]
        page = institute.ensure_institute_page().pk
        home.refresh_from_db()  # the new child changed the tree fields (numchild)

        def body(texts: dict[str, Any]) -> list[Any]:
            return content.home_body(texts, institute_page=page, teachers=teachers)

        if not existed:
            home.body = body(en)
            home.save_revision().publish()
        hi_home = ensure_translation(
            home,
            "hi",
            title=hi["title"],
            body=body(hi),
            seo_title=hi["seo_title"],
            search_description=hi["search_description"],
        )
        # /institute live once with its default composition (017 research R8); after the Hindi
        # home, which its Hindi translation goes under
        institute.ensure_institute_pages(teachers, reset=force)
        # /blog en + hi as drafts the Owner publishes (018 research R13)
        from blog.content import ensure_blog_pages

        ensure_blog_pages()
        ensure_saved_block_review()  # slice 018a: saved blocks are reviewed like pages
        if existed and force:
            for translated, texts in ((home, en), (hi_home, hi)):
                translated.body = body(texts)
                translated.save_revision().publish()
            self.stdout.write("Home page reset to the default composition.")
        elif existed and not edited_by_a_person(home, hi_home):
            # a home only the setup ever saved follows the current default (017 FR-003a, R10)
            upgraded = False
            for translated, texts in ((home, en), (hi_home, hi)):
                default = body(texts)
                if not same_body(translated, default):
                    translated.body = default
                    translated.save_revision().publish()
                    upgraded = True
            if upgraded:
                self.stdout.write("Home page upgraded to the current default composition.")
        return home

    def seed_donate(self, force: bool) -> None:
        from donations.models import DonatePage
        from donations.site_setup import ensure_donate_page

        bodies = {
            language: content.donate_body(texts) for language, texts in content.DONATE.items()
        }
        existed = DonatePage.objects.exists()
        page = ensure_donate_page(bodies)
        if existed and force:
            for translation in DonatePage.objects.filter(translation_key=page.translation_key):
                translation.body = bodies[translation.locale.language_code]
                translation.save_revision().publish()
            self.stdout.write("Donate page reset to the default composition.")

    def seed_about(self, home: HomePage) -> None:
        if find_live_page("/about") is not None:
            return
        en, hi = content.ABOUT["en"], content.ABOUT["hi"]
        page = StandardPage(title=en["title"], slug="about", body=content.about_body(en))
        home.add_child(instance=page)
        page.save_revision().publish()
        ensure_translation(page, "hi", title=hi["title"], body=content.about_body(hi))

    def seed_contact(self, home: HomePage) -> None:
        """/contact, which the Privacy notice leads to; once, also in the footers made before."""
        if find_live_page(content.CONTACT_URL) is not None:
            return
        en, hi = content.CONTACT["en"], content.CONTACT["hi"]
        page = StandardPage(
            title=en["title"], slug="contact", body=content.plain_body(en["paragraphs"])
        )
        home.add_child(instance=page)
        page.save_revision().publish()
        ensure_translation(page, "hi", title=hi["title"], body=content.plain_body(hi["paragraphs"]))
        for footer in Footer.objects.select_related("locale"):
            raw = [dict(column) for column in footer.columns.raw_data]
            lists = [column["value"].get("links", []) for column in raw]
            urls = [[link.get("url") for link in links] for links in lists]
            legal = next((i for i, found in enumerate(urls) if "/legal/privacy" in found), None)
            if legal is None or any(content.CONTACT_URL in found for found in urls):
                continue  # an Editor arranged it
            label = content.CONTACT[footer.locale.language_code]["label"]
            lists[legal].append(content.link(label, content.CONTACT_URL))
            footer.columns = raw
            footer.save()

    def upgrade_legal(self) -> None:
        """Publish the current texts over those of an older version (`LEGAL_REPLACED`)."""
        for page in LegalPage.objects.filter(
            slug__in=("terms", "privacy"), version__in=content.LEGAL_REPLACED
        ).select_related("locale"):
            title, paragraphs = content.LEGAL[page.locale.language_code][page.slug]
            page.title = title
            page.version, page.last_updated = content.LEGAL_VERSION, timezone.localdate()
            page.body = content.plain_body(paragraphs)
            page.save_revision().publish()
            self.stdout.write(f"{title}: version {page.version} published.")

    def seed_legal(self, home: HomePage) -> None:
        if find_live_page("/legal") is not None:
            self.upgrade_legal()
            return
        en, hi = content.LEGAL["en"], content.LEGAL["hi"]
        container = StandardPage(title=en["container"], slug="legal")
        home.add_child(instance=container)
        container.save_revision().publish()
        ensure_translation(container, "hi", title=hi["container"])
        for slug in ("terms", "privacy"):
            title, paragraphs = en[slug]
            page = LegalPage(
                title=title,
                slug=slug,
                version=content.LEGAL_VERSION,
                last_updated=timezone.localdate(),
                body=content.plain_body(paragraphs),
            )
            container.add_child(instance=page)
            page.save_revision().publish()
            hi_title, hi_paragraphs = hi[slug]
            ensure_translation(page, "hi", title=hi_title, body=content.plain_body(hi_paragraphs))

    def seed_chrome(self) -> None:
        from blog.content import blog_page_id
        from institute.content import ensure_institute_page

        page = ensure_institute_page().pk
        blog = blog_page_id()
        en, hi = Locale.objects.get(language_code="en"), Locale.objects.get(language_code="hi")
        menu, _ = NavigationMenu.objects.get_or_create(
            key=NavigationMenu.Key.HEADER,
            locale=en,
            defaults={"items": content.nav_items("en", page, blog)},
        )
        self.translate(menu, hi, items=content.nav_items("hi", page, blog))
        footer, _ = Footer.objects.get_or_create(
            locale=en, defaults=self.footer_fields("en", page, blog)
        )
        self.translate(footer, hi, **self.footer_fields("hi", page, blog))
        self.upgrade_institute_links(page)
        if blog:
            self.add_blog_links(blog)

    def add_blog_links(self, blog: int) -> None:
        """Add the Blog page link after "Answers" to menus and footers that have no blog link
        (slice 018). Idempotent; a menu an Editor already gave a blog link is left alone."""
        labels = {
            language: next(label for label, url in items if url == content.BLOG)
            for language, items in content.NAVIGATION.items()
        }

        def has_blog(links: list[dict[str, Any]]) -> bool:
            return any(
                link.get("page") == blog or link.get("url") == content.BLOG for link in links
            )

        def insert(links: list[Any], language: str, wrap: bool) -> bool:
            values = [item["value"] if wrap else item for item in links]
            if has_blog(values):
                return False
            at = next(
                (i + 1 for i, value in enumerate(values) if value.get("url") == "/answers"),
                None,
            )
            if at is None:
                return False  # not a menu the setup made: an Editor arranges it
            value = content.page_link(labels.get(language, "Blog"), blog)
            links.insert(at, {"type": "link", "value": value} if wrap else value)
            return True

        changed = 0
        for menu in NavigationMenu.objects.select_related("locale"):
            raw = [dict(item) for item in menu.items.raw_data]
            if insert(raw, menu.locale.language_code, wrap=True):
                menu.items = raw
                menu.save()
                changed += 1
        for footer in Footer.objects.select_related("locale"):
            raw = [dict(column) for column in footer.columns.raw_data]
            hits = sum(
                insert(column["value"].setdefault("links", []), footer.locale.language_code, False)
                for column in raw
            )
            if hits:
                footer.columns = raw
                footer.save()
                changed += 1
        if changed:
            self.stdout.write(f"Linked the blog in {changed} menu(s) and footer(s).")

    def upgrade_institute_links(self, page: int) -> None:
        """Turn the URL `/institute` in older menus and footers into a page link (slice 016).

        That URL is a 404 until the institute page is published; a page link hides itself until
        then. Idempotent; every other link an Editor made is left alone.
        """
        labels = {
            language: next(label for label, url in items if url == content.INSTITUTE)
            for language, items in content.NAVIGATION.items()
        }

        def upgrade(value: dict[str, Any], language: str) -> bool:
            if value.get("url") != content.INSTITUTE or value.get("page") or value.get("whatsapp"):
                return False
            value.update(page=page, url="", label=labels.get(language, value.get("label")))
            return True

        changed = 0
        for menu in NavigationMenu.objects.select_related("locale"):
            raw = [dict(item) for item in menu.items.raw_data]
            if sum(upgrade(item["value"], menu.locale.language_code) for item in raw):
                menu.items = raw
                menu.save()
                changed += 1
        for footer in Footer.objects.select_related("locale"):
            raw = [dict(column) for column in footer.columns.raw_data]
            hits = sum(
                upgrade(link, footer.locale.language_code)
                for column in raw
                for link in column["value"].get("links", [])
            )
            if hits:
                footer.columns = raw
                footer.save()
                changed += 1
        if changed:
            self.stdout.write(f"Linked the institute page in {changed} menu(s) and footer(s).")

    @staticmethod
    def footer_fields(
        language: str, institute_page: int | None = None, blog_page: int | None = None
    ) -> dict[str, Any]:
        footer = content.FOOTER[language]
        return {
            "about": footer["about"],
            "copyright": footer["copyright"],
            "columns": content.footer_columns(language, institute_page, blog_page),
        }

    @staticmethod
    def translate(source: Any, locale: Locale, **fields: Any) -> None:
        """A translation sharing the source's translation key (so wagtail-localize links them)."""
        if source.get_translation_or_none(locale) is not None:
            return
        translation = source.copy_for_translation(locale)
        for name, value in fields.items():
            setattr(translation, name, value)
        translation.save()
