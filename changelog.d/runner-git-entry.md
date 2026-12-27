## Git calls made through the shared runner have one entry point, `run_git`

CHANGED (new required runner, #1526). `lib/subprocess_runner.py` has `run_git`, which
drops every inherited `GIT_*` variable except those the call names. Refresh it together
with `archive_plan_sessions.py`, `kit_doctor.py`, `panel_prompt.py`, `review_eval.py`,
`session_cleanup.py`, `sweep_scratch.py` and `lib/triage/`: they import `run_git`, so an
older runner beside them fails at import. `run_stdout`, `run_result`, `run_bytes` and
`without_git_environment` are unchanged. Refresh `tests/test_subprocess_runner.py`,
`tests/test_kit_doctor.py` and `tests/test_kit_doctor_upgrade_lite.py` with them where
you carry them.

- `kit_doctor.py`'s `--upgrade-lite`, `--verify-lite` and `--check-upgrade`, which the
  full upgrade runs too, now pass Git a named list of inherited variables. They dropped
  a named list before and passed the rest. Still passed: `GIT_CONFIG_GLOBAL`, `GIT_CONFIG_SYSTEM`,
  `GIT_CONFIG_NOSYSTEM`, `GIT_EXEC_PATH`, `GIT_ASKPASS`, `GIT_SSH`, `GIT_SSH_COMMAND`,
  `GIT_SSH_VARIANT`, `GIT_ALLOW_PROTOCOL`, `GIT_PROTOCOL_FROM_USER`, `GIT_HTTP_*`,
  `GIT_SSL_*` and `GIT_PROXY_*`. Any other, such as `GIT_TRACE`, `GIT_NAMESPACE` or
  `GIT_CEILING_DIRECTORIES`, no longer reaches it.
- The other engines' Git calls get the environment they got before. Calls that start Git
  without the shared runner, `pr_watch.py`'s among them, are not changed: they still
  inherit `GIT_*` unless they clear it themselves (#1633).
- If a test or script of yours used `kit_doctor.py`'s `_git_env` or `_GIT_LOCAL_ENV`,
  they are gone.
