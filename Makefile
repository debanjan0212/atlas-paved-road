# The same commands run on a laptop and in CI.
.PHONY: install lint test lock template-locks sample check

SAMPLE ?= /tmp/atlas-sample

install:  ## everything the checks need, by exact version and checksum
	pip install --require-hashes -r requirements.lock
	pip install --no-deps --no-build-isolation -e .

lint:
	ruff check .
	ruff format --check .

test:
	pytest -q

lock:  ## after changing the dev tools in pyproject.toml (needs uv)
	uv pip compile pyproject.toml --extra dev --universal --generate-hashes --python-version 3.11 -o requirements.lock

template-locks:  ## after changing dependencies in the template's pyproject.toml (needs uv): rebuild the two lock files a new service starts with
	rm -rf $(SAMPLE) && atlas new sample-service --port 8090 --about "A sample." --into $(SAMPLE)
	$(MAKE) -C $(SAMPLE) lock
	for lock in requirements.lock requirements-run.lock; do sed 's/sample-service/__NAME__/g' $(SAMPLE)/$$lock > atlas_road/template/$$lock; done

sample:  ## the proof: a new service passes its own checks. Its own virtual environment, so nothing leaks from this one
	rm -rf $(SAMPLE) && atlas new sample-service --port 8090 --about "A sample." --into $(SAMPLE)
	atlas check $(SAMPLE)
	cd $(SAMPLE) && python3 -m venv .venv && . .venv/bin/activate && $(MAKE) install check

check: lint test
