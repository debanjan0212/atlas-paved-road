# Changelog

## 0.1.1

- A new service reads its port from `<NAME>_LISTEN_PORT`, not `<NAME>_PORT`. Kubernetes sets `<NAME>_PORT` to an
  address in every pod next to a Service with that name, and the service then stopped at start. The first real cluster
  run of the agent services found this. The image job now starts the container with that variable set.

## 0.1.0

- The template: one small Aegis service with the shared sign-in, tests, hashed lock files, the image, and the `ci`,
  `security` and `publish` workflows.
- `atlas new`: writes that service under a new name. It never writes over existing files.
- `atlas check`: says where a Python repository has left the road. The expected pins are read from the template.
