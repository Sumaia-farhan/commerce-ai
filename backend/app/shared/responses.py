from fastapi import Request


def ok(request: Request, data, meta: dict | None = None) -> dict:
    body = {"data": data, "requestId": request.state.request_id}
    if meta is not None:
        body["meta"] = meta
    return body
