"""One console line per sign-in outcome for another site (FR-013, research R8).

Never a code, token, secret, email or address: only the site's id, the account number and a word.
"""

from __future__ import annotations

import logging

logger = logging.getLogger("accounts.oidc")


def outcome(site: str | None, user_id: int | None, result: str, reason: str = "") -> None:
    site_word = "".join(c for c in (site or "-") if c.isalnum() or c in "-_")[:100] or "-"
    reason_word = "".join(c for c in reason if c.isalnum() or c in "-_")[:60]
    line = f"oidc site={site_word} user={user_id if user_id else '-'} result={result}"
    if reason_word:
        line += f" reason={reason_word}"
    (logger.info if result == "ok" else logger.warning)(line)
