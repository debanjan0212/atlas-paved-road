# __NAME__

__ABOUT__

Part of the Aegis family. It came off the [paved road](https://github.com/debanjan0212/atlas-paved-road), so it starts
with the same sign-in, checks, image and pipeline as every other Aegis service.

| Route | What it does | Who may call it |
|---|---|---|
| `GET /healthz` | Says the service is up | anyone |
| `GET /v1/whoami` | Says who the front door thinks is calling | anyone it lets in |

## Run it on your machine

### Before you start

- Python 3.11 or newer.
- Docker, only if you want to build the image.

### Do it

```bash
python3 -m venv .venv && . .venv/bin/activate
make install     # exact versions, checked against their checksums, then aegis-contracts at its pinned commit
make check       # lint and the tests
make run         # the service on port __PORT__
```

### After

- `curl http://127.0.0.1:__PORT__/healthz` answers `{"status":"ok"}`.
- `curl http://127.0.0.1:__PORT__/v1/whoami` answers with the role `service`. No sign-in is set, so the service
  listens on this machine only and treats this machine as a service.

## Run it with sign-in

### Before you start

- An identity provider that speaks OpenID Connect. The family uses Keycloak from
  [aegis-deploy](https://github.com/debanjan0212/aegis-deploy).
- People in the `admin` or `read` group, with the audience `aegis-api` in their tokens.

### Do it

| Setting | What it is | Default |
|---|---|---|
| `AEGIS_ISSUER` | The identity provider's address. Leave empty for no sign-in, this machine only | empty |
| `AEGIS_AUDIENCE` | The audience a token must carry | `aegis-api` |
| `AEGIS_SERVICES` | Client ids that count as services, comma separated | `aegis-agents` |
| `AEGIS_JWKS_URL` | Where to fetch the signing keys, when that differs from what the issuer says | empty |
| `__ENV___LISTEN_PORT` | The port. It is not called `__ENV___PORT`, because Kubernetes sets that name to an address in every pod next to a Service called `__NAME__` | `__PORT__` |

```bash
AEGIS_ISSUER=https://keycloak.example/realms/aegis python -m __PACKAGE__
```

### After

- A call with no token gets `401` and `not_signed_in`.
- A call with an admin's token to `/v1/whoami` answers with the role `admin` and the tenant from the token.
- The service now listens on every address, because it can tell callers apart.

## Build the image

```bash
make image       # builds __NAME__:local
```

Merging to `main` publishes `ghcr.io/debanjan0212/__NAME__:<version>`, once per version. To publish a new image,
raise the version in `pyproject.toml`.

## Change dependencies

Edit `pyproject.toml`, then `make lock` (needs [uv](https://docs.astral.sh/uv/)). Commit both lock files.

## If something goes wrong

| What you see | Why | What to do |
|---|---|---|
| `401 not_signed_in` on every call | No token, the wrong audience, or the person is in neither group | Check the token carries `aegis-api` and the `admin` or `read` group |
| `401` from another machine with no `AEGIS_ISSUER` | With no sign-in only this machine is answered | Set `AEGIS_ISSUER`, or call from the same machine |
| `400 bad_tenant` | A service sent an `X-Aegis-Tenant` that is not a tenant name | Lower-case letters, digits and `-` only |
| `THESE PACKAGES DO NOT MATCH THE HASHES` | A lock file is out of step with `pyproject.toml` | `make lock`, commit both files |
| The image job fails on the scan | A base image or a package has a known problem | Take the Dependabot pull request for the base image, or `make lock` |

Security notes are in [SECURITY.md](SECURITY.md).
