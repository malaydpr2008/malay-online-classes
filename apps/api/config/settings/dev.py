from typing import cast

from .base import *  # noqa: F403
from .base import REST_FRAMEWORK, env

DEBUG = env.bool("DJANGO_DEBUG", default=True)
# Without a key, dev syncs read the recorded responses in ytsync/fixtures (007a R2).
YOUTUBE_FIXTURES = env.bool("YOUTUBE_FIXTURES", default=not env("YOUTUBE_API_KEY", default=""))
# Dev never talks to the real bot: `manage.py telegram_fake` plays Telegram (slice 020 R13).
TELEGRAM_FAKE = True
TELEGRAM_BOT_TOKEN = "0:fake"  # noqa: S105
# The fake requesting site for the shared sign-in, /accounts/test-site/ (slice 026g)
OIDC_TEST_SITE = env.bool("OIDC_TEST_SITE", default=True)

# Local E2E against the dev API posts many donation reports from one IP (slice 009).
REST_FRAMEWORK = {
    **REST_FRAMEWORK,
    "DEFAULT_THROTTLE_RATES": {
        **cast(dict[str, str], REST_FRAMEWORK["DEFAULT_THROTTLE_RATES"]),
        "donation": "500/hour",
        # E2E typing and `just search-load` come from one IP (slice 010); production keeps 120/min
        "search": "6000/min",
        "search_similar": "600/min",
    },
}
