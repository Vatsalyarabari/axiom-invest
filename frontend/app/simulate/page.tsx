"use client";
import { useState } from "react";
import { useAuth } from "@/hooks/useAuth";
import { api, ApiError } from "@/lib/api";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";

interface SimResult {
  ticker: string; amount_cad: number; shares_bought: number; price_used: number;
  allocation_before: { sector: string; pct: number }[];
  allocation_after: { sector: string; pct: number }[];
  risk_score_before: number; risk_score_after: number;
  diversification_before: number; diversification_after: number;
  concentration_after: string[];
  historical_backtest_3mo: { hypothetical_return_pct: number; hypothetical_value: number } | null;
  projected_annual_dividend_cad: number | null;
}

export default function SimulatePage() {
  useAuth();
  const [ticker, setTicker] = useState("");
  const [amount, setAmount] = useState("");
  const [result, setResult] = useState<SimResult | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  async function run(e: React.FormEvent) {
    e.preventDefault();
    setLoading(true);
    setError(null);
    try {
      const r = await api.post<SimResult>("/simulate", { ticker: ticker.toUpperCase(), amount_cad: parseFloat(amount) });
      setResult(r);
    } catch (e) {
      setError(e instanceof ApiError ? e.message : "Simulation failed.");
    }
    setLoading(false);
  }

  return (
    <div className="flex flex-col gap-6">
      <h1 className="text-2xl font-semibold tracking-tight">Portfolio simulation</h1>
      <Card>
        <CardContent className="pt-5">
          <form onSubmit={run} className="flex gap-2 items-end flex-wrap">
            <div>
              <label className="text-xs text-neutral-500">Ticker</label>
              <Input value={ticker} onChange={(e) => setTicker(e.target.value.toUpperCase())} className="w-28" required />
            </div>
            <div>
              <label className="text-xs text-neutral-500">Amount (CAD)</label>
              <Input type="number" value={amount} onChange={(e) => setAmount(e.target.value)} className="w-32" required />
            </div>
            <Button type="submit" disabled={loading}>{loading ? "Simulating..." : "Simulate"}</Button>
          </form>
          {error && <p className="text-sm text-red-600 mt-2">{error}</p>}
        </CardContent>
      </Card>

      {result && (
        <Card>
          <CardHeader><CardTitle>If you put ${result.amount_cad} into {result.ticker}</CardTitle></CardHeader>
          <CardContent className="flex flex-col gap-4">
            <p className="text-sm text-neutral-600">
              That buys ~{result.shares_bought.toFixed(4)} shares at ${result.price_used.toFixed(2)}.
            </p>
            <div className="grid sm:grid-cols-2 gap-4 text-sm">
              <div>Risk score: {result.risk_score_before} → <strong>{result.risk_score_after}</strong></div>
              <div>Diversification: {result.diversification_before} → <strong>{result.diversification_after}</strong></div>
            </div>
            {result.concentration_after.length > 0 && (
              <div className="text-sm text-amber-700">
                {result.concentration_after.map((c, i) => <p key={i}>{c}</p>)}
              </div>
            )}
            {result.historical_backtest_3mo && (
              <p className="text-sm text-neutral-600">
                Historical 3-month backtest: this amount would have {result.historical_backtest_3mo.hypothetical_return_pct >= 0 ? "gained" : "lost"}{" "}
                {Math.abs(result.historical_backtest_3mo.hypothetical_return_pct)}% (${result.historical_backtest_3mo.hypothetical_value.toLocaleString()}).
              </p>
            )}
            {result.projected_annual_dividend_cad != null && result.projected_annual_dividend_cad > 0 && (
              <p className="text-sm text-neutral-600">Projected annual dividend: ${result.projected_annual_dividend_cad.toFixed(2)}</p>
            )}
            <p className="text-xs text-neutral-400">Illustrative only, based on historical data. Not a projection of future performance.</p>
          </CardContent>
        </Card>
      )}
    </div>
  );
}
