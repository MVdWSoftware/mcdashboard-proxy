# Changelog

## 1.1.0

### Minor Changes

- Actions that ask the player first: the proxy routes `POST /v1/actions/{id}/prepare`, which answers with a single-use confirmation token, so it is never cached.
- Actions (plugin 1.1.0, buttons and switches that run commands): the proxy routes `GET /v1/actions` and `POST /v1/actions/{id}` (never cached, the run is a write), forwards the app's `X-MCDashboard-Accept` header in one canonical form so dashboards with and without action tiles are cached apart, and reports the `actions` feature so apps behind the proxy see them.

## 1.0.1

### Patch Changes

- 498b5df: Push notifications (plugin 1.0.1, licensed servers): the proxy routes a device's own `GET`, `PUT` and `DELETE /v1/devices/self/push` (never cached) and reports the `push` feature, so apps behind the proxy can switch push on. CORS allows `PUT`.
