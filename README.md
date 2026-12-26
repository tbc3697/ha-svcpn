# svcpanel for Home Assistant

[![Validate](https://github.com/tbc3697/ha-svcpn/actions/workflows/validate.yml/badge.svg)](https://github.com/tbc3697/ha-svcpn/actions/workflows/validate.yml)

Published repository: <https://github.com/tbc3697/ha-svcpn>

Standard local-polling Home Assistant integration for the **svcpanel** server
monitor. It exposes host metrics, per-service status, optional
start/stop/restart controls, a selectable control scope, maintenance mode, and
the latest service or host alert.

## Requirements

- Home Assistant **2026.12 or newer** (the built-in Marketplace/HACS successor
  is available from 2026.11).
- The svcpanel server has the Phase 4 API:
  - `GET /api/v1/snapshot` with an API token containing the `read` scope.
  - `POST /api/v1/services/<id>/<action>` requiring the `control` scope for
    start/stop/restart.
  - `GET /api/v1/snapshot` also returns `capabilities.control` and per-service
    `controllable` flags.
- svcpanel **v16 or newer** for the `Maintenance Mode` sensor and server-side
  host threshold alerts. Older Phase 4 servers still work for the rest of the
  integration; `Maintenance Mode` reports `unknown`.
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
Release tags match the version in `manifest.json` (for example `v1.3.0`).

### Manual

Copy `custom_components/svcpanel/` into `/config/custom_components/svcpanel/`,
restart Home Assistant, then add the integration.

## Configuration

Enter the svcpanel URL and the token from `/opt/svcpanel/ha-api-token`. The token
must include `read`; it needs `control` as well for the controls.

## Entities

With controls enabled and the default control selection, the current
installation creates **54 entities**:

- 20 sensors: host metrics, service counts, **Last Alert**, and
  **Maintenance Mode**.
- 14 binary sensors: 13 managed services plus `Services OK`.
- 10 start/stop switches and 10 restart buttons: all managed services except
  the panel/agent services and the default-excluded `数据` group (MySQL/Redis).

Selecting MySQL/Redis in the options creates 12 switches and 12 buttons, for 58
entities total. Disabling controls removes the switch and button entities while
keeping the status and host sensors. Counts follow the server's managed-service
list.

### Dynamic service entities

Service entities follow the snapshot. Adding a managed service creates its
binary sensor and, when selected, its switch/button entities without reloading
the integration. Removing a service removes its state and entity-registry
entry. The `Services OK` and host-metric entities are stable.

### Control scope

**Settings → Devices & Services → svcpanel → Configure** offers a multi-select
of services that may expose controls. The default selection excludes the `数据`
group (MySQL/Redis); explicitly select MySQL/Redis if those controls are
wanted. On upgrade from 1.2.x with controls enabled and no saved selection, the
safe default applies and those two control entities are removed. If controls
are enabled but no services are selected, no switch/button entities are created.

### Maintenance Mode

`Maintenance Mode` reports `normal`, `maintenance`, `locked`, or `unknown`, with
`until` and `reason` attributes. The server suppresses its own generated alerts
while in `maintenance` mode. Requires svcpanel v16 or newer.

### Last Alert

The `Last Alert` sensor shows the latest service or host alert text recorded by
svcpanel. Its attributes include `alert_count`, `alert_count_24h`,
`latest_name`, `latest_kind`, `latest_text`, and `latest_timestamp`.

## Alerts and push

svcpanel can POST its alerts to an HA webhook. Enable `alerts.enabled` on the
server, set `alerts.webhook` to
`http://<home-assistant>:8123/api/webhook/<webhook_id>`, then use
[`examples/svcpanel_alert_automation.yaml`](examples/svcpanel_alert_automation.yaml)
as a starting point. Replace the webhook id and the `notify.mobile_app_...`
service with your own values.

Service alerts and v16 host alerts share this path. Host alerts use names such
as `host-cpu-temp`, `host-disk`, `host-memory`, `host-systemd`,
`host-smart-temp`, `host-smart-wear`, and `host-smart-health`; their payload
still includes `title`, `text`, `name`, and `kind`. The example creates a
persistent notification for `down`/`unhealthy` alerts and dismisses it on
`up`/`healthy`.

The v16 host thresholds are configured under `alerts.host` in the server's
`services.json`. Current defaults use a 120-second hold and 300-second clear:

- CPU temperature ≥ 85°C, clears ≤ 80°C.
- Memory ≥ 95%, clears ≤ 90%.
- Root filesystem ≥ 90%, clears ≤ 85%.
- Failed systemd units ≥ 1, clears at 0.
- NVMe temperature ≥ 70°C, clears ≤ 65°C.
- NVMe wear ≥ 90%, clears ≤ 85%.
- NVMe health issue when `media_errors > 0` or `critical_warning > 0`.

The example also includes an HA-side connectivity watchdog. It notifies when
`binary_sensor.intel2018_services_ok` is unavailable for five minutes and
notifies recovery. It requires the helper
`input_boolean.svcpanel_connectivity_alerted` so a brief reload cannot generate
a false recovery message. Create that helper once under
**Settings → Devices & services → Helpers** (or add it to `configuration.yaml`):

```yaml
input_boolean:
  svcpanel_connectivity_alerted:
    name: svcpanel 连接中断已告警
    icon: mdi:server-network
```

## Options

- Polling interval: 10–300 seconds.
- Enable start/stop/restart controls.
- Services allowed to expose controls.

## Upgrading from 1.2.x

The entity set changes after installing 1.3.0: the Maintenance Mode sensor is
added, service entities become dynamic, and MySQL/Redis controls are removed
unless selected. Existing `Last Alert` and service status attributes remain
available. Reload or restart Home Assistant after upgrading a manual install.

## Limitations

- Controls execute immediate server actions; the svcpanel server still applies
  maintenance locks, operation locks, audit logging and self-protection.
- MySQL and Redis are excluded by default. Enabling them allows interrupting
  dependent services; use those controls deliberately.
- Host alert thresholds and the source alert history are server-side; this
  integration exposes the latest alert and its summary counts, not the full
  alert history.
- The legacy svcpanel panel UI has its own unauthenticated `/api/action` route.
  This integration does not use it.
- The connectivity watchdog, thresholds and push destination are Home Assistant
  automations, not integration options.

## Validation

GitHub Actions runs HACS validation, `hassfest`, and a tag-triggered release
workflow. Pushing a tag such as `v1.3.0` creates the matching GitHub release.
