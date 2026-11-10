# Contract: `manage.py restore_check`

```
python manage.py restore_check --target postgres://…/moc_restore_test [--json] [--tolerance 0.02] [--min-diff 5]
```

- **Live** = the `default` database (`DATABASE_URL`). **Restored** = `--target`. Both connections are read-only
  (`default_transaction_read_only=on`). The command writes nothing.
- **Checks:** migrations equal (or the live side is ahead only by migrations newer than the restored copy's newest,
  which gives a warning); per-model row counts within `max(min-diff, tolerance × live)`; an empty restored table with
  live rows always fails; a published course, lesson and Question (if any) and the site settings load from the
  restored copy.
- **Output:** a table `table live restored result`, then `RESTORE CHECK: PASS` or `RESTORE CHECK: FAIL (n problems)`
  and one line per problem. `--json` prints `{"result", "problems", "migrations", "tables": [...], "content"}`.
- **Exit:** 0 pass, 1 fail, 2 cannot connect.
- **Privacy:** prints only table names and counts, never row data or connection passwords.

The server agent runs it after restoring into `moc_restore_test` (Contract Backups row):
`just restore-check postgres://…/moc_restore_test`.
