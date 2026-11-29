"""The front door: who gets an answer, with sign-in on and with it off."""

import pytest
from aegis_contracts.identity import Door
from aegis_contracts.testing import AUDIENCE, Provider
from fastapi.testclient import TestClient

from __PACKAGE__.app import create_app


@pytest.fixture(scope="session")
def keycloak():
    """A small identity provider that really listens on this machine and signs tokens the way Keycloak does."""
    provider = Provider()
    yield provider
    provider.stop()


@pytest.fixture
def service(keycloak):
    """The service with sign-in on, called from another machine, the way it runs on a cluster."""
    with TestClient(create_app(Door(keycloak.issuer, AUDIENCE)), client=("10.0.0.7", 40000)) as client:
        yield client


def test_healthz_needs_no_sign_in(service):
    assert service.get("/healthz").json() == {"status": "ok"}


def test_nobody_gets_in_without_a_valid_token(service, keycloak):
    assert service.get("/v1/whoami").status_code == 401
    assert service.get("/v1/whoami", headers={"Authorization": "Bearer not-a-token"}).status_code == 401
    assert service.get("/v1/whoami", headers=keycloak.bearer(aud="some-other-api", groups=["admin"])).status_code == 401
    assert service.get("/v1/whoami", headers=keycloak.bearer(groups=["visitors"])).status_code == 401
    assert service.get("/v1/whoami").json()["error"] == {"code": "not_signed_in", "message": "a valid sign-in token is required"}


@pytest.mark.parametrize("group", ["admin", "read"])
def test_a_person_gets_the_role_and_the_tenant_from_their_token(service, keycloak, group):
    person = keycloak.bearer(groups=[group], tenant="acme")
    assert service.get("/v1/whoami", headers=person).json() == {"subject": "u-1", "role": group, "tenant": "acme"}
    pretending = person | {"X-Aegis-Tenant": "globex"}
    assert service.get("/v1/whoami", headers=pretending).json()["tenant"] == "acme", "a person cannot pick a tenant with a header"


def test_a_listed_service_names_the_tenant_it_works_for(service, keycloak):
    agents = keycloak.bearer(azp="aegis-agents")
    assert service.get("/v1/whoami", headers=agents | {"X-Aegis-Tenant": "acme"}).json() == {
        "subject": "aegis-agents",
        "role": "service",
        "tenant": "acme",
    }
    assert service.get("/v1/whoami", headers=agents | {"X-Aegis-Tenant": "Not A Tenant"}).json()["error"]["code"] == "bad_tenant"
    assert service.get("/v1/whoami", headers=keycloak.bearer(azp="some-other-service")).status_code == 401


def test_with_no_identity_provider_only_this_machine_is_answered():
    with TestClient(create_app(Door()), client=("127.0.0.1", 40000)) as here:
        assert here.get("/v1/whoami").json()["role"] == "service"
    with TestClient(create_app(Door()), client=("10.0.0.7", 40000)) as elsewhere:
        assert elsewhere.get("/v1/whoami").status_code == 401
        assert elsewhere.get("/healthz").status_code == 200
