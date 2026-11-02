#!/usr/bin/env bash
# Backups (Postgres dump + media volume via restic) are implemented in slice 014 (Production ops).
# Plan: docs/09-ops.md#backups-3-2-1. Until then this exits non-zero so it is never mistaken for a backup.
echo "backup: not implemented yet (slice 014). See docs/09-ops.md" >&2
exit 1
