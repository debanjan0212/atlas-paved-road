# Contributing

1. Branch from `main`: `feature/<what>` or `fix/<what>`. `main` only changes through a pull request.
2. `make install`, make your change, `make check`.
3. After any change to the template, run `make sample`. It writes a new service and runs that service's own checks.
4. A new thing `atlas check` looks at comes with a test that shows the message it prints.
5. The `ci` and `security` checks must be green.

No secrets in the repository, in tests either, not even made-up ones that look real: the secret scan cannot tell the
difference.
