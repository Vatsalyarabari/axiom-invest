"use client";
import { useEffect, useState } from "react";
import { useParams } from "next/navigation";
import { useAuth } from "@/hooks/useAuth";
import { api, ApiError } from "@/lib/api";
import type { StockQuote, StockFundamentals, StockThesis } from "@/lib/types";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { ConfidenceBadge } from "@/components/ConfidenceBadge";

export default function StockPage() {
  const { loading } = useAuth();
  const params = useParams<{ ticker: string }>();
  const ticker = (params.ticker || "").toUpperCase();

  const [quote, setQuote] = useState<StockQuote | null>(null);
  const [fundamentals, setFundamentals] = useState<StockFundamentals | null>(null);
  const [thesis, setThesis] = useState<StockThesis | null>(null);
  const [thesisLoading, setThesisLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (loading || !ticker) return;
    api.get<{ quote: StockQuote; fundamentals: StockFundamentals }>(`/stocks/${ticker}`)
      .then((r) => { setQuote(r.quote); setFundamentals(r.fundamentals); })
      .catch(() => {});
  }, [loading, ticker]);

  async function generateThesis() {
    setThesisLoading(true);
    setError(null);
    try {
      const result = await api.post<StockThesis>(`/ai/analyze-stock/${ticker}`);
      setThesis(result);
    } catch (e) {
      setError(e instanceof ApiError ? e.message : "Couldn't generate a thesis right now.");
    }
    setThesisLoading(false);
  }

  return (
    <div className="flex flex-col gap-6">
      <div>
        <h1 className="text-2xl font-semibold tracking-tight">{ticker}</h1>
        {fundamentals && <p className="text-neutral-500 text-sm">{fundamentals.name} · {fundamentals.sector}</p>}
      </div>

      <div className="grid grid-cols-2 sm:grid-cols-4 gap-4">
        <Card><CardHeader className="pb-0"><p className="text-xs text-neutral-500">Price</p><p className="text-xl font-semibold">${quote?.price?.toFixed(2) ?? "—"}</p></CardHeader></Card>
        <Card><CardHeader className="pb-0"><p className="text-xs text-neutral-500">Change</p><p className={`text-xl font-semibold ${quote && quote.change_pct >= 0 ? "text-emerald-600" : "text-red-600"}`}>{quote ? `${quote.change_pct >= 0 ? "+" : ""}${quote.change_pct}%` : "—"}</p></CardHeader></Card>
        <Card><CardHeader className="pb-0"><p className="text-xs text-neutral-500">P/E</p><p className="text-xl font-semibold">{fundamentals?.pe_ratio?.toFixed(1) ?? "—"}</p></CardHeader></Card>
        <Card><CardHeader className="pb-0"><p className="text-xs text-neutral-500">Analyst target</p><p className="text-xl font-semibold">{fundamentals?.analyst_target ? `$${fundamentals.analyst_target}` : "—"}</p></CardHeader></Card>
      </div>

      <Card>
        <CardHeader>
          <div className="flex items-center justify-between">
            <CardTitle>Investment thesis</CardTitle>
            <Button size="sm" onClick={generateThesis} disabled={thesisLoading}>{thesisLoading ? "Researching..." : "Generate thesis"}</Button>
          </div>
        </CardHeader>
        <CardContent className="flex flex-col gap-4">
          {error && <p className="text-sm text-red-600">{error}</p>}
          {thesis && (
            <>
              <ConfidenceBadge confidence={thesis.confidence_bucket} />
              <div className="grid sm:grid-cols-2 gap-4">
                <div>
                  <p className="text-sm font-medium text-emerald-700 mb-1">Bull case</p>
                  <ul className="text-sm text-neutral-700 list-disc list-inside space-y-1">
                    {thesis.bull_case.map((b, i) => <li key={i}>{b}</li>)}
                  </ul>
                </div>
                <div>
                  <p className="text-sm font-medium text-red-700 mb-1">Bear case</p>
                  <ul className="text-sm text-neutral-700 list-disc list-inside space-y-1">
                    {thesis.bear_case.map((b, i) => <li key={i}>{b}</li>)}
                  </ul>
                </div>
              </div>
              <div className="flex gap-6 text-sm">
                <span>Fair value estimate: <strong>${thesis.fair_value_estimate_low} – ${thesis.fair_value_estimate_high}</strong></span>
                <span>Confidence: <strong>{thesis.confidence}%</strong></span>
              </div>
              <p className="text-xs text-neutral-400">{thesis.disclaimer}</p>
            </>
          )}
          {!thesis && !error && <p className="text-sm text-neutral-400">Generate an AI research thesis for {ticker}.</p>}
        </CardContent>
      </Card>
    </div>
  );
}
