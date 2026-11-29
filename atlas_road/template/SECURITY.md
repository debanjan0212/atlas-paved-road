# Security

## What it defends, and how it is tested

| Threat | The rule | Tested with |
|---|---|---|
| Someone without a sign-in calls the API | Every route except `/healthz` goes through the shared front door from aegis-contracts | no token, a broken token, a token for another API, a person in no group |
| A person reads another tenant's data | A person's tenant comes from their token. Only a listed service may name one in a header | a person sending the header |
| A service that is not on the list acts as one | Only the client ids in `AEGIS_SERVICES` get the `service` role | an unlisted client id |
| Run on a laptop with no sign-in, reachable from the network | With no identity provider it listens on `127.0.0.1` and answers this machine only | a call from another address |
| A compromised container | The image has no shell and no package manager, runs as user 65532 and is started with read-only files in CI | the image job |
| A changed dependency | Every package is installed by exact version and checksum. Base images and actions are pinned to exact builds | `pip --require-hashes`, zizmor, Trivy |

## What it does not cover

Write here what this service does not defend against. An honest gap is more useful than a missing line.

## Reporting a problem

Open a private report under the repository's **Security** tab, "Report a vulnerability". Do not open a public issue.
