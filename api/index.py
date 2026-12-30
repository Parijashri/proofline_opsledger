"""Vercel ASGI entrypoint. Accept either the original or rewritten request path."""

from urllib.parse import parse_qs
from app.main import app as service


async def app(scope, receive, send):
    if scope["type"] == "http" and scope["path"] in {
        "/api",
        "/api/",
        "/api/index",
        "/",
    }:
        endpoint = parse_qs(scope["query_string"].decode()).get("endpoint", [""])[0]
        if endpoint:
            path = "/api/" + endpoint
            scope = {**scope, "path": path, "raw_path": path.encode()}
    await service(scope, receive, send)
