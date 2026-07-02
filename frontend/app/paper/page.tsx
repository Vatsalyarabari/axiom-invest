"use client";
import { useEffect, useState } from "react";
import { useAuth } from "@/hooks/useAuth";
import { api, ApiError } from "@/lib/api";
import type { PaperPortfolio } from "@/lib/types";
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Select } from "@/components/ui/select";

export default function PaperTradingPage() {
  const { loading } = useAuth();
  const [dash, setDash] = useState<PaperPortfolio | null>(null);
  const [ticker, setTicker] = useState("");
  const [quantity, setQuantity] = useState("");
  const [action, setAction] = useState<"buy" | "sell">("buy");
  const [error, setError] = useState<string | null>(null);

  async function refresh() { setDash(await api.get<PaperPortfolio>("/paper/portfolio")); }
  useEffect(() => { if (!loading) refresh().catch(() => {}); }, [loading]);

  async function trade(e: React.FormEvent) {
    e.preventDefault();
    setError(null);
    try {
      await api.post("/paper/trades", { ticker: ticker.toUpperCase(), action, quantity: parseInt(quantity, 10) });
      setTicker(""); setQuantity("");
      refresh();
    } catch (e) {
      setError(e instanceof ApiError ? e.message : "Trade failed.");
    }
  }

  async function reset() {
    if (!confirm("Reset paper trading account to $100,000? This clears all positions and trade history.")) return;
    await api.post("/paper/reset");
    refresh();
  }

  return (
    <div className="flex flex-col gap-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-semibold tracking-tight">Paper trading</h1>
          <p className="text-neutral-500 text-sm">Simulated only — real money never moves here.</p>
        </div>
        <Button variant="outline" size="sm" onClick={reset}>Reset to $100,000</Button>
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
        <Card><CardHeader><CardDescription>Cash</CardDescription><CardTitle className="text-2xl">${dash?.virtual_cash_cad?.toLocaleString() ?? "—"}</CardTitle></CardHeader></Card>
        <Card><CardHeader><CardDescription>Total value</CardDescription><CardTitle className="text-2xl">${dash?.total_value?.toLocaleString() ?? "—"}</CardTitle></CardHeader></Card>
        <Card><CardHeader><CardDescription>Total return</CardDescription>
          <CardTitle className={`text-2xl ${dash && dash.total_return_pct >= 0 ? "text-emerald-600" : "text-red-600"}`}>
            {dash ? `${dash.total_return_pct >= 0 ? "+" : ""}${dash.total_return_pct}%` : "—"}
          </CardTitle>
        </CardHeader></Card>
      </div>

      <Card>
        <CardHeader><CardTitle>Place a trade</CardTitle></CardHeader>
        <CardContent>
          <form onSubmit={trade} className="flex gap-2 flex-wrap items-center">
            <Select value={action} onChange={(e) => setAction(e.target.value as "buy" | "sell")} className="w-28">
              <option value="buy">Buy</option><option value="sell">Sell</option>
            </Select>
            <Input placeholder="Ticker" value={ticker} onChange={(e) => setTicker(e.target.value.toUpperCase())} className="w-28" required />
            <Input placeholder="Quantity" type="number" value={quantity} onChange={(e) => setQuantity(e.target.value)} className="w-28" required />
            <Button type="submit">Execute</Button>
          </form>
          {error && <p className="text-sm text-red-600 mt-2">{error}</p>}
        </CardContent>
      </Card>

      <Card>
        <CardHeader><CardTitle>Positions</CardTitle></CardHeader>
        <CardContent className="flex flex-col divide-y divide-neutral-100">
          {dash?.positions.map((p) => (
            <div key={p.id} className="flex items-center justify-between py-3">
              <div>
                <span className="font-medium">{p.ticker}</span>
                <p className="text-xs text-neutral-500">{p.quantity_held} shares @ ${p.avg_cost}</p>
              </div>
              <div className="text-right">
                <p className="text-sm">${p.market_value.toLocaleString()}</p>
                <p className={`text-xs ${p.unrealized_gain_pct >= 0 ? "text-emerald-600" : "text-red-600"}`}>
                  {p.unrealized_gain_pct >= 0 ? "+" : ""}{p.unrealized_gain_pct}%
                </p>
              </div>
            </div>
          ))}
          {(!dash || dash.positions.length === 0) && <p className="text-sm text-neutral-400 py-3">No open positions.</p>}
        </CardContent>
      </Card>
    </div>
  );
}
