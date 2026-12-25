# svcpanel custom component

Home Assistant custom integration for the svcpanel host exporter, with optional
authenticated start/stop/restart controls and service alert state.

## HACS / Marketplace

This repository uses the `custom_components/svcpanel/` layout required by
HACS/Marketplace. Home Assistant 2026.11 and later includes the Marketplace
(HACS successor); a separate HACS integration is not required.

The repository must be published as a **public GitHub repository** before it can
be added through HACS/Marketplace. Add the repository URL under
**Custom repositories**, choose type **Integration**, install `svcpanel`, and
restart Home Assistant Core. The version in `manifest.json` must match the
published release tag (for example `1.2.0` / `v1.2.0`).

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

For an existing entry, use **Configure** to enable controls after the host has
been updated to the Phase 4 API. The integration checks the snapshot's
`capabilities.control` flag before saving the option.

## Entities

57 entities when controls are enabled:

- One device: the svcpanel host (`host.id`, usually `intel2018`).
- 19 host/service sensors: CPU, memory/disk used and total, CPU cores,
  temperature, fan, uptime, load, SMART, service counts, **Last Alert**.
- 14 binary sensors: one per managed service (on = running and not unhealthy)
  plus the `Services OK` summary.
- 12 switches: start/stop for managed services (the panel itself and agent
  services are excluded).
- 12 buttons: restart for the same managed services.

The read path uses `GET /api/v1/snapshot` with a Bearer token. Control actions
use `POST /api/v1/services/<id>/<action>` with the same token; the server
requires the `control` scope. The integration never calls the unauthenticated
legacy `/api/action` endpoint.

## Alerts and push

The `Last Alert` sensor shows the latest service alert recorded by svcpanel and
exposes `alert_count`, `alert_count_24h`, `latest_name`, `latest_kind`, and
`latest_timestamp` attributes.

For mobile push, svcpanel can POST its existing service alerts to an HA webhook.
Enable `alerts.enabled` on the svcpanel host and configure `alerts.webhook` as
`http://<home-assistant>:8123/api/webhook/<webhook_id>`, then add a webhook
automation that calls `notify.mobile_app_...`. The server-side alert cooldown and
maintenance mode remain in effect. An example automation is in
`examples/svcpanel_alert_automation.yaml` in the repository; replace the
webhook ID and notification service before use.

The HA automation used by this installation also has a connectivity watchdog:
it notifies when `binary_sensor.intel2018_services_ok` is unavailable for five
minutes and when it recovers.

## Options

- Polling interval: 10–300 seconds.
- Enable start/stop/restart controls.

## Current limitations

- The service list is read from the first snapshot and fixed for that config
  entry. After adding or removing a managed service, reload the integration (or
  restart Home Assistant) to create the new service entity.
- Stop/restart calls are immediate and have no extra confirmation in Home
  Assistant. The svcpanel server still applies its maintenance lock, operation
  lock, audit log and self-protection checks.
- Data services such as MySQL and Redis are controllable because they are
  managed services. Stopping them can interrupt the application services that
  depend on them; use those controls deliberately.
- The legacy panel UI remains independent of this integration and its
  unauthenticated `/api/action` route. Phase 4 only protects the integration
  control API.
