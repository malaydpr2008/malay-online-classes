"""“Partner institute” in the admin's Settings menu (research R2).

Text is translated with wagtail-localize like the footer; the number, phone and hours are
synchronised from English (`PartnerInstitute.override_translatable_fields`).
"""

from __future__ import annotations

from wagtail.admin.panels import FieldPanel, MultiFieldPanel, ObjectList
from wagtail.snippets.models import register_snippet
from wagtail.snippets.views.snippets import SnippetViewSet

from .forms import PartnerInstituteForm
from .models import PartnerInstitute


class PartnerInstituteViewSet(SnippetViewSet):
    model = PartnerInstitute
    icon = "site"
    menu_label = "Partner institute"
    menu_name = "partner-institute"
    add_to_settings_menu = True
    list_display = ["name", "locale"]
    search_fields = ["name"]
    search_backend_name = None  # a plain database filter: the model is not in the search index
    edit_handler = ObjectList(
        [
            MultiFieldPanel(
                [FieldPanel("name"), FieldPanel("address"), FieldPanel("map_link")],
                heading="Institute",
            ),
            MultiFieldPanel([FieldPanel("whatsapp"), FieldPanel("phone")], heading="Contact"),
            MultiFieldPanel(
                [FieldPanel("opens_at"), FieldPanel("closes_at"), FieldPanel("open_days")],
                heading="Opening hours",
            ),
            MultiFieldPanel([FieldPanel("whatsapp_message")], heading="WhatsApp message"),
        ],
        base_form_class=PartnerInstituteForm,
    )


register_snippet(PartnerInstituteViewSet)
