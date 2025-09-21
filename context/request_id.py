import contextvars

_request_id_ctx = contextvars.ContextVar("request_id", default=None)


def set_request_id(request_id: str):
    _request_id_ctx.set(request_id)


def get_request_id() -> str | None:
    return _request_id_ctx.get()
