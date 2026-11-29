# The same commands run on a laptop and in CI.
.PHONY: install lint test run image lock check

PORT ?= __PORT__
IMAGE ?= __NAME__:local

install:  ## everything the checks need, by exact version and checksum, then the Aegis packages by commit
	pip install --require-hashes -r requirements.lock
	pip install --no-deps --no-build-isolation -r requirements-aegis.txt
	pip install --no-deps --no-build-isolation -e .

lint:
	ruff check .
	ruff format --check .

test:
	pytest -q

run:  ## the service on this machine. No sign-in, and it answers this machine only
	__ENV___LISTEN_PORT=$(PORT) python -m __PACKAGE__

image:  ## build the container image (needs Docker)
	docker build --tag $(IMAGE) .

lock:  ## after changing dependencies in pyproject.toml (needs uv). One file for the checks, one for the image
	uv pip compile pyproject.toml --extra dev --universal --generate-hashes --python-version 3.11 -o requirements.lock
	uv pip compile pyproject.toml --universal --generate-hashes --python-version 3.11 -o requirements-run.lock

check: lint test
