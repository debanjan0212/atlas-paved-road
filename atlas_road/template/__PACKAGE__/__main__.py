"""Start the service: `python -m __PACKAGE__`. Settings come from the environment."""

import logging
import os

import uvicorn
from aegis_contracts.identity import Door

from .app import create_app

if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(name)s %(levelname)s %(message)s")
    door = Door.from_environment()
    # With no identity provider there is no way to tell callers apart, so it listens on this machine only.
    host = "127.0.0.1" if door.this_machine_only else "0.0.0.0"  # noqa: S104  # nosec B104 - only with sign-in switched on
    if door.this_machine_only:
        log = logging.getLogger("__NAME__")
        log.warning("AEGIS_ISSUER is not set: answering this machine only, with no sign-in")
    port = int(os.environ.get("__ENV___PORT", "__PORT__"))
    uvicorn.run(create_app(door=door), host=host, port=port, proxy_headers=False)
