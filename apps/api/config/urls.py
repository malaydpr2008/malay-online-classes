from django.conf import settings
from django.contrib import admin
from django.urls import include, path
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView
from wagtail.admin import urls as wagtailadmin_urls

api_v1 = [
    path("", include("core.urls")),
    path("me/", include("accounts.urls")),
    path("me/", include("learning.urls")),
    path("me/telegram/", include("telegram.me_urls")),
    path("cms/", include("cms.urls")),
    path("", include("courses.urls")),
    path("", include("videos.urls")),
    path("", include("engagement.urls")),
    path("", include("qa.urls")),
    path("", include("search.urls")),
    path("", include("sharing.urls")),
    path("donations/", include("donations.urls")),
    path("blog/", include("blog.urls")),
    path("telegram/", include("telegram.urls")),
    path("setu/", include("setu.urls")),
]

urlpatterns = [
    path("api/v1/", include(api_v1)),
    # Preview cards (slice 008): /og/{kind}/{key}/{locale}-{version}.jpg, cached on the media volume
    path("og/", include("sharing.og_urls")),
    path("api/schema/", SpectacularAPIView.as_view(), name="schema"),
    # allauth headless: /_allauth/browser/v1/... (web) and /_allauth/app/v1/... (mobile)
    path("_allauth/", include("accounts.headless_views")),  # stricter overrides first
    path("_allauth/", include("allauth.headless.urls")),
    # provider login/callback URLs only (HEADLESS_ONLY): e.g. /accounts/google/login/callback/
    path("accounts/", include("allauth.urls")),
    # 2FA-enforced admin (accounts.admin_site.SecureAdminSite) — available in every environment
    path("admin/", admin.site.urls),
    # Wagtail admin (slice 002), behind cms.admin_policy (same staff 2FA policy). No Wagtail page
    # serving:
    # the website renders pages from /api/v1/cms/.
    path("cms-admin/", include(wagtailadmin_urls)),
]

if settings.DEBUG:
    urlpatterns += [
        path("api/docs/", SpectacularSwaggerView.as_view(url_name="schema"), name="swagger-ui"),
    ]
