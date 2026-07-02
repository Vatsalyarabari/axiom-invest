"""Interactive Brokers — Client Portal Web API adapter.

SETUP (required before this adapter can be used — see backend/README.md):
1. Download & run the IBKR Client Portal Gateway on the SAME machine that
   runs this backend (requires a JRE). Download from IBKR's API page.
2. Log in through the browser at https://localhost:5000 (the gateway's
   local HTTPS port) with your IBKR Pro account credentials. The session
   this creates is what authenticates every call below — there is no API
   key/secret to configure.
3. Leave the gateway running; sessions expire and need periodic re-login.

This talks to the gateway over localhost, which is why IBKR_GATEWAY_URL
defaults to https://localhost:5000/v1/api and TLS verification is disabled
(the gateway uses a self-signed local cert).
"""
import httpx

from app.brokerages.base import BrokerageAdapter, SyncedPosition

IBKR_GATEWAY_URL = "https://localhost:5000/v1/api"


class IBKRAdapter(BrokerageAdapter):
    def __init__(self, gateway_url: str = IBKR_GATEWAY_URL):
        self.gateway_url = gateway_url

    async def get_positions(self) -> list[SyncedPosition]:
        async with httpx.AsyncClient(verify=False, timeout=15) as client:
            accounts_resp = await client.get(f"{self.gateway_url}/iserver/accounts")
            accounts_resp.raise_for_status()
            accounts = accounts_resp.json().get("accounts", [])
            if not accounts:
                return []
            account_id = accounts[0]

            positions: list[SyncedPosition] = []
            page = 0
            while True:
                resp = await client.get(f"{self.gateway_url}/portfolio/{account_id}/positions/{page}")
                if resp.status_code != 200:
                    break
                rows = resp.json()
                if not rows:
                    break
                for row in rows:
                    qty = row.get("position", 0)
                    if not qty:
                        continue
                    positions.append(SyncedPosition(
                        ticker=row.get("ticker") or row.get("contractDesc", ""),
                        quantity=float(qty),
                        avg_price=float(row.get("avgCost", 0) or 0),
                    ))
                page += 1
            return positions
