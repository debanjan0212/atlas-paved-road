# Security

Every new Aegis service starts as a copy of the template in this repository. A weakness here is copied into each one,
so treat every change to the template as a security change.

## What it defends, and how it is tested

| Threat | The rule | Tested with |
|---|---|---|
| A new service starts without the guard rails | The template has the shared sign-in on every route but `/healthz`, hashed lock files, pinned actions and base images, a non-root image with no shell, and the shared security workflow | CI writes a new service, runs its tests, builds and scans its image and starts it read-only |
| `atlas new` writes over someone's work | It refuses a folder that has anything in it | a folder with files, and a file in place of the folder |
| A name or description that breaks out of the file it is written into (a path, a quote, a workflow expression) | The name is lower-case letters, digits and dashes. The description is one plain line with no quotes, backslashes, `$`, `{` or new lines | ten bad names, seven bad descriptions |
| A service drifts onto old pins and nobody notices | `atlas check` compares actions, base images, the lint tool and the shared package pin with the template | each one moved, and an action pinned to a tag |
| The road itself goes stale | Dependabot watches the pins inside the template. The weekly security run audits the lock files a new service starts with | the `security` workflow |

## What it does not cover

- **`atlas check` reads files.** It does not run a service or its tests. A repository can be on the road and still be wrong.
- **It checks Python repositories only.** aegis-web (Node), aegis-deploy and aegis-infra are out of its reach.
- **What you add after `atlas new`.** The template gives one guarded route. A route added later without
  `Depends(caller_of)` is open, and nothing here will tell you.
- **The lock files age.** A service made from an old checkout of Atlas starts with old packages. Run `make lock` in it.

## Dependencies

None when it runs. `pytest`, `ruff` and `setuptools` for the checks, by exact version and checksum in `requirements.lock`.

## Reporting a problem

Open a private report under the repository's **Security** tab, "Report a vulnerability". Do not open a public issue.
