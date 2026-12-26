# svcpanel custom component

Home Assistant custom integration for the svcpanel host exporter. It exposes
host metrics, per-service status, optional authenticated start/stop/restart
controls, dynamically added/removed service entities, the current maintenance
mode, and the latest svcpanel alert.

## HACS / Marketplace

This repository uses the `custom_components/svcpanel/` layout required by
HACS/Marketplace. Home Assistant 2026.12 and later includes the Marketplace
(HACS successor); a separate HACS integration is not required.

The public repository is <https://github.com/tbc3697/ha-svcpn>. Add it under
**Custom repositories** with type **Integration** if it is not already listed,
install `svcpanel`, and restart Home Assistant Core. The version in
`manifest.json` must match the published release tag (for example `1.3.0` /
`v1.3.0`).

## Manual install

Copy this directory to the Home Assistant config volume:

```text
/config/custom_components/svcpanel/
```

Restart Home Assistant Core once to load the custom component, then:

```text
Settings → Devices & Services → Add Integration → svcpanel
```

Enter the svcpanel URL and the API token from `/opt/svcpanel/ha-api-token` on
the svcpanel host. The token must have the `read` scope. To enable controls, it
must also have the `control` scope, and **Enable start/stop/restart controls**
must be turned on in the integration options.

## Entities

With controls enabled and the default control selection:

- One device: the svcpanel host (`host.id`, usually `intel2018`).
- 20 sensors: CPU, memory/disk used and total, CPU cores, temperature, fan,
  uptime, load, SMART, service counts, **Last Alert**, and **Maintenance Mode**.
- 14 binary sensors: one per managed service (on = running and not unhealthy)
  plus the `Services OK` summary.
- 10 switches and 10 buttons for the currently selected services. MySQL/Redis
  are excluded from the default selection.

The exact counts depend on the server's managed-service list. If MySQL/Redis
are explicitly selected, the current installation creates up to 12 switches
and 12 buttons (58 entities in total).

Service entities follow the snapshot dynamically. Adding a managed service
creates its status entity and, when selected, its control entities without a
manual reload. Removing a service removes its state and entity-registry entry.
The `Services OK` and host-metric entities stay stable.

The **Last Alert** sensor shows the latest alert text recorded by svcpanel. Its
attributes include `alert_count`, `alert_count_24h`, `latest_name`,
`latest_kind`, `latest_text`, and `latest_timestamp`.

The **Maintenance Mode** sensor is a string sensor with states `normal`,
`maintenance`, `locked`, or `unknown`; its attributes expose `until` and
`reason`. It requires an svcpanel server that includes maintenance state in the
API snapshot (v16 and later).

## Options

- Polling interval: 10–300 seconds.
- Enable start/stop/restart controls.
- Services allowed to expose controls: a multi-select of controllable services.
  The default selection excludes the `数据` group (MySQL/Redis). When upgrading
  from 1.2.x with controls enabled and no saved selection, MySQL/Redis are
  excluded until explicitly selected.

## Alerts and push

The read path uses `GET /api/v1/snapshot` with a Bearer token. Control actions
use `POST /api/v1/services/<id>/<action>` with the same token; the server
requires the `control` scope. The integration never calls the unauthenticated
legacy `/api/action` endpoint.

For mobile push, svcpanel can POST its service alerts to an HA webhook. Enable
`alerts.enabled` on the svcpanel host and configure `alerts.webhook` as
`http://<home-assistant>:8123/api/webhook/<webhook_id>`, then add the webhook
automation from `examples/svcpanel_alert_automation.yaml`. The server-side
alert cooldown and maintenance mode remain in effect.

svcpanel v16 can also evaluate host thresholds (CPU temperature, memory, root
filesystem, failed systemd units, NVMe temperature/wear/health) and sends them
through the same webhook. The alert payload includes `title`, `text`, `name`,
and `kind`; host alerts use `host-*` names and are shown by **Last Alert** too.
The default thresholds live under `alerts.host` in
`/opt/svcpanel/services.json`. Host alerts are suppressed by the server while
the panel is in `maintenance` mode.

The HA-side connectivity watchdog in the example notifies when
`binary_sensor.intel2018_services_ok` is unavailable for five minutes and when
it recovers. It uses the helper `input_boolean.svcpanel_connectivity_alerted`
to avoid false recovery notifications; create that helper once in Home
Assistant. The example file contains the helper note and the guarded recovery
automation.

## Current limitations

- Stop/restart calls are immediate and have no extra confirmation in Home
  Assistant. The svcpanel server still applies its maintenance lock, operation
  lock, audit log and self-protection checks.
- Data services such as MySQL and Redis are excluded by default. Selecting them
  allows stopping them, which can interrupt dependent application services; use
  those controls deliberately.
- The legacy panel UI remains independent of this integration and still has its
  own unauthenticated `/api/action` route. This integration does not use it.
