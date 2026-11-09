"""Slice 009: the dev/CI donations seed."""

import pytest
from django.core.management import CommandError, call_command

from cms.models import SiteSettings
from cms.tests.factories import build_site
from donations.models import DonatePage

pytestmark = pytest.mark.django_db


def test_sets_the_test_upi_id_and_the_donate_page():
    build_site()
    call_command("seed_donations")
    call_command("seed_donations", "--prefill")
    site = SiteSettings.load()
    assert site.upi_vpa == "test@upi" and site.upi_prefill_amounts is True
    assert DonatePage.objects.count() == 2
    call_command("seed_donations", "--no-vpa")
    assert SiteSettings.load().upi_vpa == ""


def test_never_runs_in_production(settings):
    settings.MOC_ENFORCE_PROD_CHECKS = True
    with pytest.raises(CommandError):
        call_command("seed_donations")
