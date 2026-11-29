# Contributing

1. Branch from `main`: `feature/<what>` or `fix/<what>`. `main` only changes through a pull request.
2. `make install`, make your change, `make check`.
3. A new route comes with a test for who may call it and who may not.
4. The `ci` and `security` checks must be green.

No secrets in the repository, in tests either, not even made-up ones that look real: the secret scan cannot tell the
difference. Tests make their own keys when they run.
