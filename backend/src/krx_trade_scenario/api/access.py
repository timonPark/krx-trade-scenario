"""같은 네트워크 밖에서 온 요청을 막는다.

보낸 주소는 연결의 상대 주소로만 판단한다. X-Forwarded-For 같은 머리말은 믿지 않는다.
"""

from ipaddress import IPv4Address, IPv4Network, IPv6Address, IPv6Network, ip_address

from starlette.responses import PlainTextResponse
from starlette.types import ASGIApp, Receive, Scope, Send

ALLOWED_NETWORKS: tuple[IPv4Network | IPv6Network, ...] = (
    IPv4Network("10.0.0.0/8"),
    IPv4Network("172.16.0.0/12"),
    IPv4Network("192.168.0.0/16"),
    IPv4Network("127.0.0.0/8"),
    IPv6Network("::1/128"),
)


def parse_client_address(host: str | None) -> IPv4Address | IPv6Address | None:
    """보낸 주소를 IP 로 읽는다. IPv6 로 감싼 IPv4 는 안의 IPv4 로 읽는다. IP 가 아니면 None."""
    if host is None:
        return None
    try:
        address: IPv4Address | IPv6Address = ip_address(host)
    except ValueError:
        return None
    if isinstance(address, IPv6Address) and address.ipv4_mapped is not None:
        return address.ipv4_mapped
    return address


def is_allowed_client(host: str | None) -> bool:
    address: IPv4Address | IPv6Address | None = parse_client_address(host)
    if address is None:
        return False
    return any(address in network for network in ALLOWED_NETWORKS)


class SameNetworkOnly:
    """HTTP 와 웹소켓 요청 모두, 허용된 주소가 아니면 403 으로 끝낸다."""

    def __init__(self, app: ASGIApp) -> None:
        self.app: ASGIApp = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] in ("http", "websocket") and not is_allowed_client(client_host(scope)):
            await refuse(scope, receive, send)
            return
        await self.app(scope, receive, send)


def client_host(scope: Scope) -> str | None:
    client: tuple[str, int] | None = scope.get("client")
    return client[0] if client else None


async def refuse(scope: Scope, receive: Receive, send: Send) -> None:
    if scope["type"] == "websocket":
        await send({"type": "websocket.close", "code": 1008})
        return
    response: PlainTextResponse = PlainTextResponse("같은 네트워크에서만 접속할 수 있습니다.", 403)
    await response(scope, receive, send)
