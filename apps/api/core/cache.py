def make_key(key: str, key_prefix: str, version: int) -> str:
    """Readable Redis keys: `moc:<key>` (shared hub, one prefix per app; versions unused)."""
    return f"{key_prefix}:{key}" if key_prefix else key
