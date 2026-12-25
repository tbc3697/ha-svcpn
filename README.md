# svcpanel for Home Assistant

[![Validate](https://github.com/tbc3697/ha-svcpn/actions/workflows/validate.yml/badge.svg)](https://github.com/tbc3697/ha-svcpn/actions/workflows/validate.yml)

Published repository: <https://github.com/tbc3697/ha-svcpn>

Standard local-polling Home Assistant integration for the **svcpanel** server
monitor. It exposes host metrics, per-service status, optional start/stop/restart
controls, and latest service alert information.

## Requirements

- Home Assistant **2026.12 or newer** (the built-in Marketplace/HACS successor is
  available from 2026.11).
- The svcpanel server has the Phase 4 API:
  - `GET /api/v1/snapshot` with an API token containing the `read` scope.
  - `POST /api/v1/services/<id>/<action>` requiring the `control` scope for
    start/stop/restart.
  - `GET /api/v1/snapshot` also returns `capabilities.control` and per-service
    `controllable` flags.
- Token file on the svcpanel host: `/opt/svcpanel/ha-api-token`.

Controls are optional. If the entry was created before controls were enabled,
open the integration **Configure** dialog and enable controls after the server
supports them.

## Install

### HACS / Marketplace

1. Open Home Assistant **Marketplace** (or HACS).
2. If this repository is not already listed, add
   `https://github.com/tbc3697/ha-svcpn` under **Custom repositories** with type
   **Integration**.
3. Install `svcpanel`.
4. Restart Home Assistant Core.
5. Go to **Settings → Devices & Services → Add Integration → svcpanel**.

The repository uses the `custom_components/svcpanel/` layout plus `hacs.json`.
Release tags match the version in `manifest.json` (for example `v1.2.1`).

### Manual

Copy `custom_components/svcpanel/` into `/config/custom_components/svcpanel/`,
restart Home Assistant, then add the integration.

## Configuration

Enter the svcpanel URL and the token from `/opt/svcpanel/ha-api-token`. The token
must include `read`; it needs `control` as well for the controls.

## Entities

With controls enabled, the integration creates 57 entities:

- 19 sensors: host metrics, service counts, and `Last Alert`.
- 14 binary sensors: 13 managed services plus `Services OK`.
- 12 start/stop switches and 12 restart buttons (the panel itself and agent
  services are excluded).

The `Last Alert` sensor shows the most recent service alert recorded by
svcpanel. Its attributes include `alert_count`, `alert_count_24h`,
`latest_name`, `latest_kind`, and `latest_timestamp`.

## Alerts and push

svcpanel can POST its service alerts to an HA webhook. Enable `alerts.enabled`
on the server, set `alerts.webhook` to
`http://<home-assistant>:8123/api/webhook/<webhook_id>`, then use the example in
[`examples/svcpanel_alert_automation.yaml`](examples/svcpanel_alert_automation.yaml)
as a starting point. Replace the webhook id and the `notify.mobile_app_...`
service with your own values.

The example also includes a connectivity watchdog that notifies when
`binary_sensor.intel2018_services_ok` is unavailable for five minutes and when
it recovers.

## Options

- Polling interval: 10–300 seconds.
- Enable start/stop/restart controls.

## Limitations

- Service entities are created from the first snapshot. Adding or removing a
  managed service requires reloading the integration or restarting Home
  Assistant.
- Controls execute immediate server actions; the svcpanel server still applies
  maintenance locks, operation locks, audit logging and self-protection.
- MySQL and Redis are controllable and can interrupt dependent services; use
  deliberately.
- The legacy svcpanel panel UI has its own unauthenticated `/api/action` route.
  This integration does not use it.
