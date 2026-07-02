"""Paper trading engine (spec section 7). Instant fill at current market
price, no slippage simulation, whole-share quantities only, $100,000 CAD
starting virtual cash. Real money never moves — there is no code path here
that talks to a real brokerage."""
from app.db.supabase_client import service_client
from app.market_data.base import MarketDataAdapter
from app.errors import ApiError


async def execute_trade(user_id: str, ticker: str, action: str, quantity: int,
                         trade_reason: str | None, adapter: MarketDataAdapter) -> dict:
    svc = service_client()
    account = svc.table("paper_accounts").select("*").eq("user_id", user_id).single().execute().data
    if not account:
        raise ApiError("NOT_FOUND", "No paper trading account found.", 404)

    quote = await adapter.get_quote(ticker)
    if not quote or not quote.price:
        raise ApiError("TICKER_INVALID", f"Could not get a live price for {ticker}.", 422)

    price = quote.price
    total = round(price * quantity, 2)
    cash = float(account["virtual_cash_cad"])

    position = svc.table("paper_positions").select("*").eq("account_id", account["id"]).eq("ticker", ticker).execute().data
    position = position[0] if position else None

    if action == "buy":
        if total > cash:
            raise ApiError("INSUFFICIENT_FUNDS", f"This trade costs ${total:,.2f} but you only have ${cash:,.2f} in virtual cash.", 422)
        new_cash = cash - total
        if position:
            new_qty = position["quantity_held"] + quantity
            new_avg = ((position["avg_cost"] * position["quantity_held"]) + total) / new_qty
            svc.table("paper_positions").update({"quantity_held": new_qty, "avg_cost": new_avg}).eq("id", position["id"]).execute()
        else:
            svc.table("paper_positions").insert({
                "account_id": account["id"], "ticker": ticker, "quantity_held": quantity, "avg_cost": price,
            }).execute()

    else:  # sell
        held = position["quantity_held"] if position else 0
        if quantity > held:
            raise ApiError("INSUFFICIENT_SHARES", f"You only hold {held} shares of {ticker}.", 422)
        new_cash = cash + total
        new_qty = held - quantity
        if new_qty == 0:
            svc.table("paper_positions").delete().eq("id", position["id"]).execute()
        else:
            svc.table("paper_positions").update({"quantity_held": new_qty}).eq("id", position["id"]).execute()

    svc.table("paper_accounts").update({"virtual_cash_cad": new_cash}).eq("id", account["id"]).execute()
    trade = svc.table("paper_trades").insert({
        "account_id": account["id"], "ticker": ticker, "action": action, "quantity": quantity,
        "price_at_trade": price, "total_value": total, "trade_reason": trade_reason,
    }).execute().data[0]

    return {"trade": trade, "virtual_cash_cad": round(new_cash, 2)}


async def get_paper_dashboard(user_id: str, adapter: MarketDataAdapter) -> dict:
    svc = service_client()
    account = svc.table("paper_accounts").select("*").eq("user_id", user_id).single().execute().data
    positions = svc.table("paper_positions").select("*").eq("account_id", account["id"]).execute().data

    enriched = []
    total_positions_value = 0.0
    for p in positions:
        quote = await adapter.get_quote(p["ticker"])
        price = quote.price if quote else p["avg_cost"]
        value = price * p["quantity_held"]
        total_positions_value += value
        gain_pct = ((price - p["avg_cost"]) / p["avg_cost"] * 100) if p["avg_cost"] else 0.0
        enriched.append({**p, "current_price": price, "market_value": round(value, 2), "unrealized_gain_pct": round(gain_pct, 2)})

    cash = float(account["virtual_cash_cad"])
    total_value = cash + total_positions_value
    total_return_pct = round((total_value - 100000) / 100000 * 100, 2)

    best = max(enriched, key=lambda p: p["unrealized_gain_pct"], default=None)
    worst = min(enriched, key=lambda p: p["unrealized_gain_pct"], default=None)

    return {
        "virtual_cash_cad": round(cash, 2),
        "total_value": round(total_value, 2),
        "total_return_pct": total_return_pct,
        "positions": enriched,
        "best_performer": best,
        "worst_performer": worst,
    }


async def reset_paper_account(user_id: str) -> dict:
    svc = service_client()
    account = svc.table("paper_accounts").select("*").eq("user_id", user_id).single().execute().data
    svc.table("paper_positions").delete().eq("account_id", account["id"]).execute()
    svc.table("paper_trades").delete().eq("account_id", account["id"]).execute()
    svc.table("paper_accounts").update({"virtual_cash_cad": 100000.00}).eq("id", account["id"]).execute()
    return {"virtual_cash_cad": 100000.00, "message": "Paper trading account reset."}
