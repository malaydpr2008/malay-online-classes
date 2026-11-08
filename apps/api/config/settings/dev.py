from .base import *  # noqa: F403
from .base import env

DEBUG = env.bool("DJANGO_DEBUG", default=True)
# Without a key, dev syncs read the recorded responses in ytsync/fixtures (007a R2).
YOUTUBE_FIXTURES = env.bool("YOUTUBE_FIXTURES", default=not env("YOUTUBE_API_KEY", default=""))
