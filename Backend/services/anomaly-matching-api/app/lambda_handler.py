import os

from mangum import Mangum

from .main import app

_base_path = os.getenv("API_GATEWAY_BASE_PATH", "")
_handler_default = Mangum(app)
_handler_with_base = Mangum(app, api_gateway_base_path=_base_path) if _base_path else None


def handler(event, context):
    raw_path = event.get("rawPath") or event.get("requestContext", {}).get("http", {}).get("path", "")
    if _handler_with_base and isinstance(raw_path, str) and raw_path.startswith(_base_path):
        return _handler_with_base(event, context)
    return _handler_default(event, context)
