# Changelog

## 1.3.0

- Service entities now follow snapshot changes dynamically; add or remove a
  managed service without reloading the integration.
- Added a selectable control-service scope. MySQL/Redis are excluded from the
  default selection and must be opted in.
- Added a `Maintenance Mode` sensor backed by the svcpanel v16 snapshot.
- Server-side host threshold alerts now use the webhook/Last Alert path.
- Updated HACS validation and tag-triggered release workflows.

## 1.2.1

- Updated HACS/Marketplace install instructions for the published repository.
- Added HACS and hassfest validation plus tag-triggered release workflows.
- Added manifest documentation, issue tracker, and codeowner metadata.
- Added an MIT license and HACS information file.

## 1.2.0

- Added a `Last Alert` sensor and alert metadata in the API snapshot.
- Added an authenticated service-control API and HA switch/button entities.
- Added alert push and persistent-notification automation examples.
- Added HACS/Marketplace packaging and brand icons.

## 1.1.0

- Added opt-in start/stop/restart controls for managed services.

## 1.0.0

- Initial read-only host and service integration.
