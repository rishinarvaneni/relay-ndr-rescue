"""Set offline defaults before any test imports the ASGI app."""

import os

os.environ.update(
    ENABLE_EVAL="true",
    TMS_API_KEY="",
    OPS_PASSWORD="",
    DATA_KEY="",
    VOICE_MODE="preview",
    ISOLATE_DEMO="false",
)
os.environ["RECOVERY_URL"] = ""
