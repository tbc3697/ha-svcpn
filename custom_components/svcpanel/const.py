"""Constants for the svcpanel integration."""

DOMAIN = "svcpanel"

CONF_URL = "url"
CONF_TOKEN = "token"
CONF_SCAN_INTERVAL = "scan_interval"
CONF_ENABLE_CONTROL = "enable_control"
CONF_CONTROL_SERVICES = "control_services"

DEFAULT_URL = "http://192.168.31.3:9800"
DEFAULT_SCAN_INTERVAL = 30
DEFAULT_ENABLE_CONTROL = False
MIN_SCAN_INTERVAL = 10
MAX_SCAN_INTERVAL = 300

API_VERSION = 1
API_SNAPSHOT_PATH = "/api/v1/snapshot"
API_SERVICE_ACTION_PATH = "/api/v1/services/{service_id}/{action}"

MANUFACTURER = "svcpanel"
