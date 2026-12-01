"""
Request body size limit (SEC-18).

A request whose body is bigger than MAX_REQUEST_BYTES is refused with `413 PAYLOAD_TOO_LARGE`, before the endpoint reads it.
Two checks: the Content-Length the caller declares, and a running count for bodies sent in pieces (no Content-Length).
Plain ASGI (not BaseHTTPMiddleware), so uploads are not copied into memory by the middleware.
"""

from starlette.responses import JSONResponse


class _TooLarge(Exception):
    pass


class BodySizeLimitMiddleware:
    def __init__(self, app, max_bytes: int) -> None:
        self.app = app
        self.max_bytes = max_bytes

    async def _refuse(self, scope, receive, send) -> None:
        body = {"error": {"code": "PAYLOAD_TOO_LARGE", "message": "The request is too large.", "details": {"max_bytes": self.max_bytes}}}
        await JSONResponse(body, status_code=413)(scope, receive, send)

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http" or self.max_bytes <= 0:
            return await self.app(scope, receive, send)

        for name, value in scope.get("headers", []):
            if name == b"content-length":
                try:
                    declared = int(value)
                except ValueError:
                    declared = 0
                if declared > self.max_bytes:
                    return await self._refuse(scope, receive, send)

        seen = 0
        started = False

        async def counting_receive():
            nonlocal seen
            message = await receive()
            if message["type"] == "http.request":
                seen += len(message.get("body", b""))
                if seen > self.max_bytes:
                    raise _TooLarge()
            return message

        async def tracking_send(message):
            nonlocal started
            if message["type"] == "http.response.start":
                started = True
            await send(message)

        try:
            await self.app(scope, counting_receive, tracking_send)
        except _TooLarge:
            if not started:
                await self._refuse(scope, receive, send)
