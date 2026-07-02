"""Questrade — personal API adapter.

SETUP (required before this adapter can be used — see backend/README.md):
1. Log into Questrade IQ, go to API Centre, register a personal app.
2. Generate a manual authorization token (a REFRESH token). It is shown
   ONCE — copy it immediately.
3. Put it in .env as QUESTRADE_REFRESH_TOKEN. Questrade rotates the refresh
   token on every use, so this adapter persists the new one back to .env-
   equivalent storage after each call (kept in-memory here for simplicity;
   wire to a proper secrets store before production use).
"""
import httpx

from app.brokerages.base import BrokerageAdapter, SyncedPosition

QUESTRADE_AUTH_URL = "https://login.questrade.com/oauth2/token"


class QuestradeAdapter(BrokerageAdapter):
    def __init__(self, refresh_token: str):
        self._refresh_token = refresh_token
        self._access_token: str | None = None
        self._api_server: str | None = None

    async def _authenticate(self, client: httpx.AsyncClient):
        resp = await client.get(QUESTRADE_AUTH_URL, params={
            "grant_type": "refresh_token", "refresh_token": self._refresh_token,
        })
        resp.raise_for_status()
        data = resp.json()
        self._access_token = data["access_token"]
        self._api_server = data["api_server"]
        self._refresh_token = data["refresh_token"]  # rotates every call

    async def get_positions(self) -> list[SyncedPosition]:
        async with httpx.AsyncClient(timeout=15) as client:
            await self._authenticate(client)
            headers = {"Authorization": f"Bearer {self._access_token}"}

            accounts_resp = await client.get(f"{self._api_server}v1/accounts", headers=headers)
            accounts_resp.raise_for_status()
            accounts = accounts_resp.json().get("accounts", [])

            positions: list[SyncedPosition] = []
            for account in accounts:
                pos_resp = await client.get(f"{self._api_server}v1/accounts/{account['number']}/positions", headers=headers)
                if pos_resp.status_code != 200:
                    continue
                for p in pos_resp.json().get("positions", []):
                    qty = p.get("openQuantity", 0)
                    if not qty:
                        continue
                    positions.append(SyncedPosition(
                        ticker=p.get("symbol", ""),
                        quantity=float(qty),
                        avg_price=float(p.get("averageEntryPrice", 0) or 0),
                    ))
            return positions
