# atlas-paved-road

The paved road for Aegis services. Two commands:

| Command | What it does |
|---|---|
| `atlas new` | Writes a new service that already has the shared sign-in, tests, hashed lock files, a non-root image and the `ci`, `security` and `publish` workflows |
| `atlas check` | Says where an existing Python repository has left the road: a missing file, an action or base image on an old pin, a README that is not a runbook |

The road is one folder, [`atlas_road/template/`](atlas_road/template). It is a small, complete service. `atlas new`
copies it under a new name. `atlas check` compares a repository with it. There is no second list of versions to keep
in step.

Part of the Aegis family. The services built this way so far:
[aegis-agents](https://github.com/debanjan0212/aegis-agents),
[aegis-connectors](https://github.com/debanjan0212/aegis-connectors),
[clio-flight-recorder](https://github.com/debanjan0212/clio-flight-recorder) and
[iris-model-router](https://github.com/debanjan0212/iris-model-router).

## Start a new service

### Before you start

- Python 3.11 or newer.
- A name for the repository, a port no other service uses, and one plain line that says what the service is for.
  Ports taken so far: 8080 iris, 8081 clio, 8082 connectors, 8083 agents.
- An empty repository on GitHub with that name, if you want CI to run.

### Do it

1. Install Atlas.

   ```bash
   python3 -m venv .venv && . .venv/bin/activate
   pip install "atlas-paved-road @ https://github.com/debanjan0212/atlas-paved-road/archive/<commit>.tar.gz"
   ```

2. Write the service.

   ```bash
   atlas new aegis-notifier --port 8084 --about "Sends a message when a run needs a person."
   ```

3. Run its own checks. It has its own virtual environment.

   ```bash
   cd aegis-notifier
   python3 -m venv .venv && . .venv/bin/activate
   make install
   make check
   make run
   ```

4. Push it to the empty repository on a branch and open a pull request.

### After

- `make check` passes: lint and six tests of the front door.
- `curl http://127.0.0.1:8084/healthz` answers `{"status":"ok"}`.
- On the pull request, `ci` builds the image, scans it and starts it read-only, and `security` runs the shared scans.
- Add your routes next to `whoami` in `app.py`. Give each one `caller: Caller = Depends(caller_of)`.
- Write what the service does not defend against into its `SECURITY.md`. The template leaves that part to you.

## Check that repositories are still on the road

### Before you start

Each repository checked out on your machine. Atlas reads files. It does not need the network.

### Do it

```bash
atlas check ../aegis-agents ../clio-flight-recorder ../aegis-guard
```

```text
aegis-agents: on the road (49 checks)
clio-flight-recorder: 1 of 50 checks are off the road
  - LICENSE is missing
aegis-guard: 1 of 32 checks are off the road
  - requirements-aegis.txt has aegis-contracts at ac8dfe1, the road has d67d4bc
```

### After

- The exit code is 1 when any repository has left the road, so it can stop a pipeline.
- A repository without a `Dockerfile` is checked as a library: no image, no `publish` workflow, no `run` target.
- Fix what it names, or change the road if the repository is right and the road is behind.

## Change the road

1. Edit the files under `atlas_road/template/`. `__NAME__`, `__PACKAGE__`, `__PORT__`, `__ABOUT__` and `__ENV__` are
   filled in by `atlas new`. A folder or file that starts with `dot_` is written with a `.`.
2. If you changed dependencies in the template's `pyproject.toml`: `make template-locks` (needs
   [uv](https://docs.astral.sh/uv/)).
3. `make check`, then `make sample`. `make sample` writes a new service into `/tmp/atlas-sample` and runs that
   service's own install, lint and tests.

Keep lines that hold a placeholder short. A 40-letter name must still fit in 130 characters, and a test checks it.

## Work on this package

```bash
python3 -m venv .venv && . .venv/bin/activate
make install     # exact versions, checked against their checksums
make check       # lint and the tests
```

## If something goes wrong

| What you see | Why | What to do |
|---|---|---|
| `atlas: ... already has something in it` | The target folder is not empty. Atlas never writes over files | Pick another folder with `--into`, or empty this one yourself |
| `atlas: ... is not a service name` | Capitals, underscores, a leading digit or a double dash | Lower-case letters, digits and single dashes, starting with a letter |
| `atlas: the one-line description may hold ...` | A quote, a backslash, `$` or a new line in `--about` | One plain sentence. Put the detail in the README afterwards |
| `atlas: ... has no pyproject.toml` | The folder is not a Python repository | Atlas checks Python services and libraries only |
| `uses ...@abc1234, the road has @def5678` | The repository pins an older or newer build than the template | Take the Dependabot pull request there, or move the road |
| `make sample` fails on `ruff format --check` | A template line became too long once a name was filled in | Shorten or split that line in the template |
| `make install` in the new service says `DO NOT MATCH THE HASHES` | The template's lock files are out of step with its `pyproject.toml` | `make template-locks` here, or `make lock` in the service |

## What is not here yet

- One template: a Python service. A library like aegis-guard is checked but cannot be started with `atlas new`.
- `atlas check` is run by hand. No pipeline runs it across the family yet.
- A new service is not added to aegis-deploy for you. Its manifests are still written by hand.

Security notes are in [SECURITY.md](SECURITY.md).
