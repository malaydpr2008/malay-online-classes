# Data Model: Production Ops (Slice 014)

**No database schema change.** No model, migration or API field is added. The shapes below are files and command
outputs.

## Production variables file

Lives only in the apps VM (`/etc/moc/prod.env` by default, mode 600, owner root). Its keys are listed in
[contracts/env-prod.md](contracts/env-prod.md). The repo has only `infra/docker/.env.prod.example`, which holds names,
purposes and secret sources, never values.

Validation at start: Django's production guard (`config/settings/guards.py`) and Compose's required-variable syntax
(`${VAR:?message}`). Either one stops the stack and names the variable.

## Image tag

| Field | Rule |
|---|---|
| commit | full 40-char SHA of the tested commit; also a tag `moc-*:{sha}` |
| date tag | `vYYYY.MM.DD`, then `vYYYY.MM.DD-2`, `-3`, … for later builds the same day (IST date) |
| images | `moc-api`, `moc-api-video`, `moc-web` (same tag on all three) |

Rollback picks a tag and runs those three images. It is refused if any image is missing, or if the database has
migrations the tag doesn't contain (`migration_state`).

## Gate summary (stdout, last lines of `just gate`)

```
GATE <sha> <PASS|FAIL>  total 38m12s
  PASS  parity            0m02s
  PASS  api-lint          0m15s
  FAIL  api-tests        16m40s   (see .gate/api-tests.log)
  ...
```

Every step runs even after a failure (except E2E, which is skipped when the build step failed). Exit code 0 only if
every step passed. Logs go to `.gate/<step>.log` in the scratch copy, which is printed as a path.

## Restore check report

Per table: `table`, `live`, `restored`, `result` (`ok` | `missing` | `short` | `extra`). Global: `migrations`
(`ok` | list of differences), `content` (`ok` | failed reads), `problems` (count), `result` (`PASS` | `FAIL`).
`--json` prints the same as one JSON object. No field values from any row are read or printed.
