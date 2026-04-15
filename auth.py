"""
Minimal in-memory OAuth 2.0 Authorization Server for demo purposes.

Auto-approves all authorization requests — no real user login required.
Implements OAuthAuthorizationServerProvider from the MCP Python SDK.
"""

import secrets
import time
from dataclasses import dataclass, field
from typing import Optional

from mcp.server.auth.provider import AuthorizationParams, OAuthAuthorizationServerProvider
from mcp.shared.auth import OAuthClientInformationFull, OAuthToken


# ── Data models ───────────────────────────────────────────────────────────────

@dataclass
class AuthCode:
    code: str
    client_id: str
    redirect_uri: str
    state: Optional[str]
    code_challenge: Optional[str]
    code_challenge_method: str = "S256"
    expires_at: float = field(default_factory=lambda: time.time() + 600)


@dataclass
class AccessToken:
    token: str
    client_id: str
    scopes: list = field(default_factory=list)
    expires_at: float = field(default_factory=lambda: time.time() + 3600)


# ── Provider ──────────────────────────────────────────────────────────────────

class DemoOAuthProvider(OAuthAuthorizationServerProvider):
    """
    Demo OAuth AS: auto-approves every authorization request.
    All state is in-memory — restarting the server clears all tokens.
    """

    def __init__(self, server_url: str):
        self.server_url = server_url.rstrip("/")
        self._clients: dict[str, OAuthClientInformationFull] = {}
        self._auth_codes: dict[str, AuthCode] = {}
        self._access_tokens: dict[str, AccessToken] = {}

    async def register_client(self, client_info: OAuthClientInformationFull) -> None:
        self._clients[client_info.client_id] = client_info

    async def get_client(self, client_id: str) -> Optional[OAuthClientInformationFull]:
        return self._clients.get(client_id)

    async def authorize(
        self, client: OAuthClientInformationFull, params: AuthorizationParams
    ) -> str:
        """Generate an auth code and return the auto-approve URL."""
        code = secrets.token_urlsafe(32)
        self._auth_codes[code] = AuthCode(
            code=code,
            client_id=client.client_id,
            redirect_uri=str(params.redirect_uri),
            state=params.state,
            code_challenge=params.code_challenge,
        )
        return f"{self.server_url}/oauth/approve?code={code}"

    async def load_authorization_code(
        self, client: OAuthClientInformationFull, authorization_code: str
    ) -> Optional[AuthCode]:
        auth = self._auth_codes.get(authorization_code)
        if not auth or time.time() > auth.expires_at:
            return None
        return auth

    async def exchange_authorization_code(
        self, client: OAuthClientInformationFull, authorization_code: AuthCode
    ) -> OAuthToken:
        self._auth_codes.pop(authorization_code.code, None)
        token = secrets.token_urlsafe(32)
        self._access_tokens[token] = AccessToken(
            token=token, client_id=client.client_id
        )
        return OAuthToken(
            access_token=token,
            token_type="bearer",
            expires_in=3600,
            scope="mcp",
        )

    async def load_access_token(self, token: str) -> Optional[AccessToken]:
        at = self._access_tokens.get(token)
        if not at or time.time() > at.expires_at:
            return None
        return at

    async def load_refresh_token(
        self, client: OAuthClientInformationFull, refresh_token: str
    ) -> None:
        return None  # refresh tokens not supported in demo

    async def exchange_refresh_token(
        self, client: OAuthClientInformationFull, refresh_token, scopes: list
    ) -> OAuthToken:
        raise NotImplementedError("Refresh tokens not supported in this demo")

    async def revoke_token(self, token) -> None:
        if isinstance(token, AccessToken):
            self._access_tokens.pop(token.token, None)
