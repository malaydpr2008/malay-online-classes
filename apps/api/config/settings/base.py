"""Settings shared by every environment.

Values come from environment variables (specs/000-foundation/contracts/env.md).
"""

from pathlib import Path

import environ
from celery.schedules import crontab

BASE_DIR = Path(__file__).resolve().parent.parent.parent  # apps/api
REPO_ROOT = BASE_DIR.parent.parent
IN_DOCKER = Path("/.dockerenv").exists()

env = environ.Env()
# Outside Docker (host tools, pytest) read the repo-root .env; real env vars always win.
if not IN_DOCKER and (REPO_ROOT / ".env").exists():
    env.read_env(str(REPO_ROOT / ".env"))

SECRET_KEY = env("DJANGO_SECRET_KEY", default="")
DEBUG = env.bool("DJANGO_DEBUG", default=False)
ALLOWED_HOSTS = env.list("DJANGO_ALLOWED_HOSTS", default=[])
# https://<domain> behind the tunnel (slice 014); same-origin dev/CI needs none
CSRF_TRUSTED_ORIGINS = env.list("CSRF_TRUSTED_ORIGINS", default=[])
APP_VERSION = env("APP_VERSION", default="dev")

ENABLE_DUMMY_SOCIAL = env.bool("ENABLE_DUMMY_SOCIAL", default=False)

# Preview cards need Raqm to shape Hindi (slice 008, R1): required in production and CI,
# optional on a dev host
REQUIRE_RAQM = env.bool("REQUIRE_RAQM", default=False)

INSTALLED_APPS = [
    # admin.site is the 2FA-enforcing SecureAdminSite (accounts/admin_site.py)
    "accounts.admin_site.SecureAdminConfig",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "rest_framework",
    "drf_spectacular",
    "auditlog",
    "allauth",
    "allauth.account",
    "allauth.socialaccount",
    "allauth.socialaccount.providers.google",
    "allauth.socialaccount.providers.facebook",
    "allauth.mfa",
    "allauth.headless",
    "allauth.idp.oidc",  # the shared sign-in for the owner's other sites (slice 026g)
    "core",
    "accounts",
    # CMS (slice 002): Wagtail headless — admin at /cms-admin/, content via /api/v1/cms/
    "wagtail_localize",
    "wagtail_localize.locales",  # replaces wagtail.locales
    "wagtail_headless_preview",
    "wagtail.contrib.settings",
    "wagtail.sites",
    "wagtail.users",
    "wagtail.snippets",
    "wagtail.documents",
    "wagtail.images",
    "wagtail.search",
    "workspace",  # slice 015: staff workspace; before wagtail.admin so its admin templates win
    "wagtail.admin",
    "wagtail",
    "modelcluster",
    "taggit",
    "wagtail.contrib.redirects",  # model + admin only; lookups via /api/v1/redirects/ (003 R11)
    "cms",
    "courses",
    "videos",  # slice 004: video library, upload pipeline, playables
    "learning",  # slice 005: learner progress and bookmarks
    "engagement",  # slice 006: likes, comments, moderation
    "qa",  # slice 007: video Q&A and question suggestions
    "ytsync",  # slice 007a: YouTube playlist sync
    "sharing",  # slice 008: preview cards, share events, sitemap data
    "donations",  # slice 009: UPI donations, donation reports, supporters wall
    "search",  # slice 010: hybrid search index, embeddings, related content
    "institute",  # slice 016: partner institute record and page (slice 011 adds the domain)
    "blog",  # slice 018: articles, categories, authors, the Writer role
    "profiles",  # slice 019: member profile questions and answers
    "telegram",  # slice 020: the Telegram bot, member connections and consent
    # slice 024: the institute service of Shreeji Tutorials, formerly Vidya Setu (docs/11)
    "setu",
]
if ENABLE_DUMMY_SOCIAL:  # test-only provider for E2E; rejected by the prod guard
    INSTALLED_APPS.append("allauth.socialaccount.providers.dummy")

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    # serves /static/ (Django + Wagtail admin assets) from the api container (research R15)
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.locale.LocaleMiddleware",  # Accept-Language → emails/sign-up language
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
    "allauth.account.middleware.AccountMiddleware",
    "accounts.middleware.StaffSessionPolicyMiddleware",
    "cms.admin_policy.CmsAdminPolicyMiddleware",  # /cms-admin/: same staff 2FA policy as /admin/
    "auditlog.middleware.AuditlogMiddleware",
]

ROOT_URLCONF = "config.urls"
WSGI_APPLICATION = "config.wsgi.application"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        # project overrides first (bilingual allauth/mfa emails live in accounts/templates)
        "DIRS": [BASE_DIR / "accounts" / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]


def _database_url() -> str:
    # Host tools reach the hub via localhost; containers via the `postgres` hostname.
    host_url = env("DATABASE_URL_HOST", default="")
    if not IN_DOCKER and host_url:
        return host_url
    return env("DATABASE_URL")


DATABASES = {"default": env.db_url_config(_database_url())}
DATABASES["default"]["CONN_MAX_AGE"] = env.int("DB_CONN_MAX_AGE", default=60)
DATABASES["default"]["CONN_HEALTH_CHECKS"] = True
DATABASES["default"].setdefault("OPTIONS", {})["connect_timeout"] = 2

CACHES = {
    "default": {
        "BACKEND": "django_redis.cache.RedisCache",
        "LOCATION": env("CACHE_URL", default="redis://redis:6379/3"),
        "KEY_PREFIX": "moc",
        "KEY_FUNCTION": "core.cache.make_key",
        "OPTIONS": {
            "SOCKET_CONNECT_TIMEOUT": 1,
            "SOCKET_TIMEOUT": 1,
        },
    }
}

AUTH_USER_MODEL = "accounts.User"
PASSWORD_HASHERS = [
    "django.contrib.auth.hashers.Argon2PasswordHasher",
    "django.contrib.auth.hashers.PBKDF2PasswordHasher",
]
AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {
        "NAME": "django.contrib.auth.password_validation.MinimumLengthValidator",
        "OPTIONS": {"min_length": 10},
    },
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

LANGUAGE_CODE = "en"
LANGUAGES = [("en", "English"), ("hi", "हिन्दी")]
TIME_ZONE = "Asia/Kolkata"
USE_I18N = True
USE_TZ = True

STATIC_URL = "/static/"
STATIC_ROOT = BASE_DIR / "staticfiles"
STORAGES = {
    "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
    # compressed, not hashed: no manifest needed, so tests and dev work without collectstatic
    "staticfiles": {"BACKEND": "whitenoise.storage.CompressedStaticFilesStorage"},
}
MEDIA_URL = "/media/"
MEDIA_ROOT = env("MEDIA_ROOT", default=str(BASE_DIR / "media"))

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

REST_FRAMEWORK = {
    # One trusted proxy (Caddy) sets X-Forwarded-For to the visitor's IP, so throttles key on
    # the visitor (slice 014, core/tests/test_client_ip.py)
    "NUM_PROXIES": 1,
    "DEFAULT_SCHEMA_CLASS": "drf_spectacular.openapi.AutoSchema",
    "DEFAULT_RENDERER_CLASSES": ["rest_framework.renderers.JSONRenderer"],
    # JSON only; `?format=` is a catalog filter (003), not a renderer switch
    "URL_FORMAT_OVERRIDE": None,
    "DEFAULT_PERMISSION_CLASSES": ["rest_framework.permissions.IsAuthenticated"],
    # web: session cookie + CSRF; mobile app: allauth's X-Session-Token (same accounts, FR-006)
    "DEFAULT_AUTHENTICATION_CLASSES": [
        "core.authentication.BrowserSessionAuthentication",
        "allauth.headless.contrib.rest_framework.authentication.XSessionTokenAuthentication",
    ],
    "DEFAULT_THROTTLE_RATES": {
        "account_write": "30/min",
        "account_export": "3/day",
        "progress_write": "60/min",
        "progress_merge": "20/hour",
        "comment_write": "5/min",
        "comment_report": "10/hour",
        "like_write": "60/min",
        "suggestion_write": "3/day",
        "share": "30/min",
        "donation": "5/hour",
        "search": "120/min",
        "search_similar": "30/min",
        "edit_link": "60/min",  # 018b: staff only, one per page view
        "telegram_code": "20/hour",  # slice 020: one-time connect links
        "setu_write": "60/min",  # slice 024, per person
        "setu_apply": "20/hour",
        "setu_join": "20/hour",  # looking at a slip and using it: ten slips, or twenty guesses
        "setu_code": "6/hour",  # codes a head may ask for
        "check": "30/hour",  # slice 026: the public check of a paper, by address
        "oidc_site": "60/min",  # slice 026g: the plain screen asks once per sign-in
    },
}

# OpenAPI schema (drf-spectacular) -> packages/api-client via `just gen-client`
SPECTACULAR_SETTINGS = {
    "TITLE": "Malay Online Classes API",
    "DESCRIPTION": "REST API shared by the web app and the future mobile app.",
    # contract version, never the app build version (keeps the generated client deterministic)
    "VERSION": "1.0.0",
    "OAS_VERSION": "3.1.0",
    "SERVE_INCLUDE_SCHEMA": False,
    "SERVE_PERMISSIONS": ["rest_framework.permissions.AllowAny"],
    "COMPONENT_SPLIT_REQUEST": True,
    "SCHEMA_PATH_PREFIX": r"/api/v1",
    # only our REST API (the Wagtail admin has internal DRF views, e.g. wagtail-localize's)
    "PREPROCESSING_HOOKS": ["cms.schema.only_public_api"],
    # block shapes generated from the Wagtail block definitions (cms/schema.py, research R3)
    "POSTPROCESSING_HOOKS": [
        "drf_spectacular.hooks.postprocess_schema_enums",
        "cms.schema.postprocess_schema",
    ],
    # stable enum component names (avoids collisions between the several `status` fields)
    "ENUM_NAME_OVERRIDES": {
        "ServiceStatusEnum": ["ok", "degraded", "down"],
        "CheckStatusEnum": ["ok", "fail"],
        "LivenessStatusEnum": ["ok"],
        "LanguageEnum": "accounts.models.User.Language",
        "ConsentActionEnum": "accounts.models.ConsentRecord.Action",
        "TelegramPhoneEnum": ["verified", "not_shared", "mismatch"],
        "InstituteStatusEnum": "setu.models.Institute.Status",  # slice 024
        "InstituteKindEnum": "setu.models.Institute.Kind",
        "InstituteRoleEnum": "setu.models.Role",
        "InstituteRecordEnum": "setu.models.Record.Action",
        "RegistrationStatusEnum": "setu.models.Registration.Status",  # slice 025
        "StudentStatusEnum": "setu.models.Student.Status",
        "StudentRelationEnum": "setu.models.StudentAccess.Relation",
        "StudentPaperKindEnum": "setu.models.StudentPaper.Kind",
        "StudentLogEnum": "setu.models.StudentLog.Action",
        "PublicPageStateEnum": "setu.models.PublicPage.State",
        "PagePictureKindEnum": "setu.models.PagePicture.Kind",
        "DocumentKindEnum": "setu.models.Kind",  # slice 026
        "PaymentWayEnum": "setu.models.IssuedDocument.Way",
        "FormItemKindEnum": "setu.shapes.KINDS",
        "FormQuestionKindEnum": "setu.shapes.OWN_KINDS",
        "InstituteGateEnum": ["telegram", "code", "open"],
        "DataExportStatusEnum": "accounts.models.DataExport.Status",
        "CourseLevelEnum": "courses.models.Level",
        "CourseFormatEnum": "courses.models.Format",
        "ContentLanguageEnum": "courses.models.ContentLanguage",
        "LessonKindEnum": "courses.models.LessonKind",
        "VideoProviderEnum": "videos.models.Provider",
        "VideoStatusEnum": "videos.models.Status",
        "PlayableProviderEnum": ["self", "youtube"],
        "CourseProgressStatusEnum": ["not_started", "in_progress", "completed"],
        "LearningListStatusEnum": ["in_progress", "completed"],
        "ReportReasonEnum": "engagement.models.Report.Reason",
        "CommentStatusEnum": [
            "visible",
            "held",
            "hidden",
            "placeholder_deleted",
            "placeholder_removed",
        ],
        "SavedItemTypeEnum": ["course", "lesson"],
        "TranscriptKindEnum": ["timed", "plain"],
        "SuggestionStatusEnum": "qa.models.QuestionSuggestion.Status",
        "SearchErrorCodeEnum": ["query_too_short"],
        "DeclineReasonEnum": "qa.models.QuestionSuggestion.DeclineReason",
        "QuestionSortEnum": ["newest", "liked"],
        # course · lesson · question · path · article: sharing and search (slices 010, 018)
        "ContentKindEnum": "search.models.Kind",
        "ShareChannelEnum": "sharing.models.ShareEvent.Channel",
        "SitemapSectionNameEnum": [
            "pages",
            "courses",
            "lessons",
            "paths",
            "subjects",
            "questions",
            "blog",
        ],
    },
}

# Celery (broker = Redis DB 4 on the hub)
CELERY_BROKER_URL = env("CELERY_BROKER_URL", default="redis://redis:6379/4")
CELERY_RESULT_BACKEND = CELERY_BROKER_URL
CELERY_TIMEZONE = "UTC"
CELERY_TASK_DEFAULT_QUEUE = "default"
CELERY_BROKER_CONNECTION_RETRY_ON_STARTUP = True
CELERY_BROKER_TRANSPORT_OPTIONS = {"socket_connect_timeout": 1, "socket_timeout": 2}
CELERY_BEAT_SCHEDULE = {
    "core-heartbeat": {"task": "core.heartbeat", "schedule": 60.0},
    "learning-refresh-course-counts": {
        "task": "learning.refresh_course_counts",
        "schedule": crontab(hour=3, minute=15),  # daily, UTC
    },
    "accounts-purge-expired-exports": {
        "task": "accounts.purge_expired_exports",
        "schedule": crontab(minute=15),  # hourly
    },
    "accounts-purge-unverified-accounts": {
        "task": "accounts.purge_unverified_accounts",
        "schedule": crontab(hour=2, minute=45),  # daily, UTC
    },
    "accounts-purge-deleted-accounts": {
        "task": "accounts.purge_deleted_accounts",
        "schedule": crontab(hour=2, minute=30),  # daily, UTC
    },
    "videos-recover-stale": {"task": "videos.recover_stale", "schedule": 300.0},
    "ytsync-daily": {
        "task": "ytsync.sync_all",
        "schedule": crontab(hour=22, minute=0),  # daily, 03:30 IST (research R14)
    },
    "videos-purge-stale-uploads": {
        "task": "videos.purge_stale_uploads",
        "schedule": crontab(minute=40),  # hourly
    },
    # search (slice 010, R8): embeddings missed while the worker was down; unused lexicon words
    "search-embed-pending": {"task": "search.embed_pending", "schedule": 120.0},
    "search-prune": {"task": "search.prune", "schedule": crontab(hour=3, minute=40)},  # UTC
    # slice 020: expired connect codes, and handled-update rows older than a week
    "telegram-purge": {"task": "telegram.purge", "schedule": crontab(hour=3, minute=50)},  # UTC
    "setu-purge": {"task": "setu.purge", "schedule": crontab(hour=3, minute=20)},  # UTC, slice 024
    # slice 021: scheduled posts and what a stopped worker left; rights and counts of our chats
    "telegram-due": {"task": "telegram.due", "schedule": 60.0},
    "telegram-notice-new": {"task": "telegram.notice_new", "schedule": 60.0},  # slice 023
    "telegram-check-chats": {
        "task": "telegram.check_chats",
        "schedule": crontab(hour=22, minute=20),  # daily, 03:50 IST
    },
    # scheduled go-live and expiry of pages and articles (slice 018, research R11)
    "cms-publish-scheduled": {"task": "cms.publish_scheduled", "schedule": 60.0},
}
# Transcoding runs on its own queue and worker (worker-video, concurrency 1; 004 research R4)
CELERY_TASK_ROUTES = {"videos.process": {"queue": "video"}}

# Search (slice 010, specs/010-search-recommendations/data-model.md § Settings; see search_eval)
SEARCH = {
    "EMBEDDER": env("SEARCH_EMBEDDER", default="onnx"),  # onnx | fake (tests) | off
    "MODEL_DIR": env("SEARCH_MODEL_DIR", default="/opt/models/e5-small"),
    "MODEL_ID": "intfloat/multilingual-e5-small@int8",
    "QUERY_EMBED_BUDGET_MS": 150,
    "TYPO_MIN_SIMILARITY": 0.2,  # trigram pre-filter; the edit distance decides
    # meaning matches only when the best reaches SEMANTIC_MIN, then those within SEMANTIC_MARGIN of
    # it (e5 scores cluster high: nonsense reaches ~0.82, true matches ~0.86; validation.md § US2)
    "SEMANTIC_MIN": 0.83,
    "SEMANTIC_MARGIN": 0.03,
    "RELATED_MIN": 0.82,
    "LESSON_QA_MIN": 0.87,  # measured: a right match 0.888, a wrong one 0.854 (validation.md § US5)
    "SIMILAR_MIN": 0.86,
    "PREVIEW_PER_KIND": 5,
    "PAGE_SIZE": 20,
    "CANDIDATES": 50,
    "MAX_QUERY_CHARS": 200,
    "ON_COMMIT": True,  # index after commit; tests (whose transactions never commit) run at once
}
SEARCH_ALLOW_VOLUME = env.bool("SEARCH_ALLOW_VOLUME", default=False)

# Uploads (tusd) and dev seeding
TUSD_HOOK_SECRET = env("TUSD_HOOK_SECRET", default="")
UPLOADS_ROOT = env("UPLOADS_ROOT", default="/srv/uploads")  # tusd's file store (shared volume)

# Videos (slice 004): limits, private originals, HLS ladder (research R2-R4)
VIDEO_MAX_BYTES = env.int("VIDEO_MAX_BYTES", default=5 * 1024**3)
VIDEO_CHUNK_BYTES = env.int("VIDEO_CHUNK_BYTES", default=50 * 1024**2)  # Cloudflare body limit
VIDEO_UPLOAD_TTL_SECONDS = 24 * 3600
VIDEO_ORIGINALS_ROOT = env("VIDEO_ORIGINALS_ROOT", default="/srv/video-originals")
VIDEO_EXTENSIONS = ("mp4", "mov", "mkv", "webm")
VIDEO_MAX_ATTEMPTS = 3
VIDEO_STALE_SECONDS = 600
VIDEO_FFMPEG_THREADS = env.int("VIDEO_FFMPEG_THREADS", default=6)
VIDEO_FETCH_YOUTUBE_POSTERS = env.bool("VIDEO_FETCH_YOUTUBE_POSTERS", default=True)
SEED_YOUTUBE_ID = env("SEED_YOUTUBE_ID", default="aqz-KE-bpKQ")
# Slice 007a: YouTube playlist sync (read-only Data API v3 with a server key; research R2, R3)
YOUTUBE_API_KEY = env("YOUTUBE_API_KEY", default="")
YOUTUBE_DAILY_UNIT_CEILING = env.int("YOUTUBE_DAILY_UNIT_CEILING", default=2000)
# Recorded responses instead of YouTube (dev, CI and seeds); prod.py forces it off.
YOUTUBE_FIXTURES = env.bool("YOUTUBE_FIXTURES", default=False)
# Slice 020: the Telegram bot. No token: the whole feature is off. The token is a server secret:
# never in git, the database, a page or a log (specs/020-telegram-link/research.md R1, R8).
TELEGRAM_BOT_TOKEN = env("TELEGRAM_BOT_TOKEN", default="")
TELEGRAM_BOT_USERNAME = env("TELEGRAM_BOT_USERNAME", default="MalayOnlineClassesBot")
# Optional: derived from SECRET_KEY and the token when empty (telegram/access.py)
TELEGRAM_WEBHOOK_SECRET = env("TELEGRAM_WEBHOOK_SECRET", default="")
# Records calls instead of sending them (tests, dev, CI); prod.py forces it off.
TELEGRAM_FAKE = False
DEV_ADMIN_EMAIL = env("DEV_ADMIN_EMAIL", default="")
DEV_ADMIN_PASSWORD = env("DEV_ADMIN_PASSWORD", default="")

LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {"plain": {"format": "%(asctime)s %(levelname)s %(name)s: %(message)s"}},
    "handlers": {"console": {"class": "logging.StreamHandler", "formatter": "plain"}},
    "root": {"handlers": ["console"], "level": env("LOG_LEVEL", default="INFO")},
    # urllib3 writes request paths at DEBUG, and Telegram's hold the bot token (slice 020 R1)
    "loggers": {"urllib3": {"level": "WARNING"}},
}


# ── Accounts & authentication (slice 001; specs/001-accounts-auth/research.md) ──────────────
AUTHENTICATION_BACKENDS = [
    "django.contrib.auth.backends.ModelBackend",
    "allauth.account.auth_backends.AuthenticationBackend",
]
SITE_URL = env("NEXT_PUBLIC_SITE_URL", default="http://localhost:8080")

SESSION_ENGINE = "django.contrib.sessions.backends.cached_db"
SESSION_COOKIE_AGE = 60 * 60 * 24 * 30  # learners: 30 days; staff: 12 h idle (middleware)
SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SAMESITE = "Lax"
STAFF_SESSION_IDLE_SECONDS = 60 * 60 * 12

_email = env.email_url("EMAIL_URL", default="consolemail://")
EMAIL_BACKEND = _email["EMAIL_BACKEND"]
EMAIL_HOST = _email.get("EMAIL_HOST") or "localhost"
EMAIL_PORT = _email.get("EMAIL_PORT") or 25
EMAIL_HOST_USER = _email.get("EMAIL_HOST_USER") or ""
EMAIL_HOST_PASSWORD = _email.get("EMAIL_HOST_PASSWORD") or ""
EMAIL_USE_TLS = bool(_email.get("EMAIL_USE_TLS", False))
EMAIL_USE_SSL = bool(_email.get("EMAIL_USE_SSL", False))
EMAIL_TIMEOUT = 10
DEFAULT_FROM_EMAIL = env(
    "DEFAULT_FROM_EMAIL", default="Malay Online Classes <no-reply@malayonlineclasses.local>"
)
LEGAL_TERMS_VERSION = env("LEGAL_TERMS_VERSION", default="1.1")  # = cms.seed_content.LEGAL_VERSION
LEGAL_PRIVACY_VERSION = env("LEGAL_PRIVACY_VERSION", default="1.1")
EXPORTS_ROOT = env("EXPORTS_ROOT", default=str(BASE_DIR / "exports"))
ACCOUNT_DELETION_GRACE_DAYS = 30  # sign in before then to cancel (spec US5)

ACCOUNT_ADAPTER = "accounts.adapters.AccountAdapter"
ACCOUNT_EMAIL_SUBJECT_PREFIX = ""  # subjects already name the brand
ACCOUNT_SIGNUP_FORM_CLASS = "accounts.forms.SignupForm"
ACCOUNT_USER_MODEL_USERNAME_FIELD = None
ACCOUNT_LOGIN_METHODS = {"email"}
# Q4 (slice 026g): the password is optional; members may sign in by an emailed code instead
ACCOUNT_SIGNUP_FIELDS = ["email*", "password1"]
ACCOUNT_LOGIN_BY_CODE_ENABLED = True
ACCOUNT_LOGIN_BY_CODE_TIMEOUT = 15 * 60
ACCOUNT_LOGIN_BY_CODE_MAX_ATTEMPTS = 5
ACCOUNT_EMAIL_VERIFICATION = "mandatory"
ACCOUNT_EMAIL_VERIFICATION_BY_CODE_ENABLED = True
ACCOUNT_EMAIL_VERIFICATION_BY_CODE_TIMEOUT = 15 * 60
ACCOUNT_EMAIL_VERIFICATION_BY_CODE_MAX_ATTEMPTS = 5
ACCOUNT_PASSWORD_RESET_BY_CODE_ENABLED = True
ACCOUNT_PASSWORD_RESET_BY_CODE_TIMEOUT = 15 * 60
ACCOUNT_PASSWORD_RESET_BY_CODE_MAX_ATTEMPTS = 5
ACCOUNT_PREVENT_ENUMERATION = True
ACCOUNT_EMAIL_UNKNOWN_ACCOUNTS = False  # reset for unknown emails: same response, no email
ACCOUNT_LOGIN_ON_PASSWORD_RESET = True  # spec US1-6: reset ends signed in
ACCOUNT_LOGOUT_ON_PASSWORD_CHANGE = False  # keep this device signed in; others are revoked
# Same single trusted proxy for allauth's sign-up/login rate limits (slice 014)
ALLAUTH_TRUSTED_PROXY_COUNT = 1
ACCOUNT_RATE_LIMITS = {
    "login_failed": "10/15m/key,30/15m/ip",
    "confirm_email": "1/1m/key",
    "reset_password": "5/15m/ip,3/15m/key",
    "reset_password_from_key": "20/15m/ip",
    "signup": "20/h/ip",
    "reauthenticate": "10/15m/user",
}

SOCIALACCOUNT_ADAPTER = "accounts.adapters.SocialAccountAdapter"
SOCIALACCOUNT_EMAIL_AUTHENTICATION = True
SOCIALACCOUNT_EMAIL_AUTHENTICATION_AUTO_CONNECT = True
SOCIALACCOUNT_AUTO_SIGNUP = True
SOCIALACCOUNT_STORE_TOKENS = False
SOCIALACCOUNT_PROVIDERS: dict[str, dict] = {}
if env("GOOGLE_CLIENT_ID", default=""):
    SOCIALACCOUNT_PROVIDERS["google"] = {
        "APPS": [{"client_id": env("GOOGLE_CLIENT_ID"), "secret": env("GOOGLE_CLIENT_SECRET")}],
        "SCOPE": ["profile", "email"],
        "EMAIL_AUTHENTICATION": True,
    }
if env("FACEBOOK_APP_ID", default=""):
    SOCIALACCOUNT_PROVIDERS["facebook"] = {
        "APPS": [{"client_id": env("FACEBOOK_APP_ID"), "secret": env("FACEBOOK_APP_SECRET")}],
        "SCOPE": ["email", "public_profile"],
        "FIELDS": ["id", "email", "name", "first_name", "last_name"],
        "VERIFIED_EMAIL": False,  # our own code check verifies Facebook emails (research R4)
    }

MFA_ADAPTER = "accounts.adapters.MFAAdapter"
MFA_SUPPORTED_TYPES = ["totp", "recovery_codes"]
MFA_TOTP_ISSUER = "Malay Online Classes"
MFA_RECOVERY_CODE_COUNT = 10
MFA_ENCRYPTION_KEY = env("MFA_ENCRYPTION_KEY", default="")

HEADLESS_ONLY = True
HEADLESS_SERVE_SPECIFICATION = True
HEADLESS_ADAPTER = "accounts.adapters.HeadlessAdapter"
HEADLESS_FRONTEND_URLS = {
    "account_confirm_email": f"{SITE_URL}/auth/verify",
    "account_reset_password": f"{SITE_URL}/auth/reset",
    "account_reset_password_from_key": f"{SITE_URL}/auth/reset/confirm",
    "account_signup": f"{SITE_URL}/auth/signup",
    "socialaccount_login_error": f"{SITE_URL}/auth/error",
}

AUDITLOG_INCLUDE_TRACKING_MODELS = ({"model": "accounts.User", "m2m_fields": ["groups"]},)

LOGIN_URL = "/auth/login"

# ── Shared sign-in (slice 026g, specs/026g-shared-sign-in/research.md) ──────────────────────
# The main site is the OpenID Connect provider for the owner's other sites. Keys: OIDC_PRIVATE_KEYS
# (base64 of a JSON list, research R9); dev and CI use the TEST-ONLY key, which production refuses.
OIDC_TEST_KEY_FILE = BASE_DIR / "config" / "settings" / "oidc_test_key.pem"
OIDC_PRIVATE_KEYS_RAW = env("OIDC_PRIVATE_KEYS", default="")


def _oidc_keys(raw: str) -> list[dict]:
    import base64
    import json

    if raw:
        return list(json.loads(base64.b64decode(raw)))
    return [{"pem": OIDC_TEST_KEY_FILE.read_text(), "issued_at": "2026-12-18T00:00:00Z"}]


IDP_OIDC_PRIVATE_KEYS = _oidc_keys(OIDC_PRIVATE_KEYS_RAW)
IDP_OIDC_ADAPTER = "accounts.oidc.adapter.OIDCAdapter"
OIDC_TEST_SITE = env.bool("OIDC_TEST_SITE", default=False)  # /accounts/test-site/, dev and CI only
OIDC_TEST_SITE_SECRET = env("OIDC_TEST_SITE_SECRET", default="")
OIDC_TEST_SITE_INTERNAL = env("OIDC_TEST_SITE_INTERNAL", default="http://127.0.0.1:8000")


# ── CMS (slice 002; specs/002-cms-core-home/research.md) ─────────────────────────────────────
WAGTAIL_SITE_NAME = "Malay Online Classes"
WAGTAILADMIN_BASE_URL = SITE_URL
# No Gravatar avatars in the admin: they send a hash of each staff email to a third party, and the
# production CSP allows images from our own origin only (slice 014)
WAGTAIL_GRAVATAR_PROVIDER_URL = None
WAGTAILADMIN_LOGIN_URL = "/auth/login"  # one sign-in UI; cms.admin_policy redirects first anyway
WAGTAIL_I18N_ENABLED = True
WAGTAIL_CONTENT_LANGUAGES = LANGUAGES
WAGTAIL_ENABLE_UPDATE_CHECK = False
WAGTAIL_PASSWORD_MANAGEMENT_ENABLED = False  # passwords are managed on the website (/me/security)
WAGTAIL_PASSWORD_RESET_ENABLED = False
WAGTAILUSERS_PASSWORD_ENABLED = False
WAGTAILIMAGES_EXTENSIONS = ["jpg", "jpeg", "png", "webp", "avif"]
WAGTAILIMAGES_MAX_UPLOAD_SIZE = 10 * 1024 * 1024
# course resources (003 research R13): served only via /api/v1/documents/ for public content
WAGTAILDOCS_EXTENSIONS = ["pdf", "docx", "xlsx", "pptx", "png", "jpg", "jpeg", "zip"]
WAGTAILDOCS_SERVE_METHOD = "direct"  # we mount no Wagtail serve view; the API streams files
WAGTAILDOCS_DOCUMENT_FORM_BASE = "courses.forms.DocumentForm"  # 25 MB limit
COURSES_DOCUMENT_MAX_BYTES = 25 * 1024 * 1024
WAGTAILEMBEDS_FINDERS: list[
    dict
] = []  # no oEmbed calls; the video block parses YouTube URLs itself
WAGTAILSEARCH_BACKENDS = {"default": {"BACKEND": "wagtail.search.backends.database"}}
# research R14: the only rich-text features editors get (output is sanitised again by nh3)
WAGTAILADMIN_RICH_TEXT_EDITORS = {
    "default": {
        "WIDGET": "wagtail.admin.rich_text.DraftailRichTextArea",
        "OPTIONS": {
            "features": ["h2", "h3", "h4", "bold", "italic", "ol", "ul", "link", "hr", "blockquote"]
        },
    }
}
WAGTAIL_HEADLESS_PREVIEW = {
    # cms.models.BasePage.get_preview_url builds the real (locale-aware, relative) URL
    "CLIENT_URLS": {"default": "/cms-preview"},
    "ENFORCE_TRAILING_SLASH": False,
}
# our own handlers create redirects with public paths (003 research R11); Wagtail's use url_paths
WAGTAILREDIRECTS_AUTO_CREATE = False
CMS_PREVIEW_MAX_AGE = 60 * 60  # seconds a preview token stays valid (FR-021)
# the Wagtail preview panel frames the admin's own preview view (same origin)
X_FRAME_OPTIONS = "SAMEORIGIN"

# CMS → web update signal (contracts/revalidation.md)
CMS_REVALIDATE_SECRET = env("CMS_REVALIDATE_SECRET", default="")
WEB_REVALIDATE_URL = env("WEB_REVALIDATE_URL", default="http://web:3000/cms-revalidate")
