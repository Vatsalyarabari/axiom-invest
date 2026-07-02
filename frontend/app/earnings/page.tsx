"use client";
import { useState } from "react";
import { useAuth } from "@/hooks/useAuth";
import { api, ApiError } from "@/lib/api";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Badge } from "@/components/ui/badge";

interface EarningsResult {
  ticker: string; next_earnings_date: string | null; eps_estimate: number | null; eps_actual: number | null;
  eps_result: string; analysis: { summary: string; overall_impact: string; disclaimer: string };
}

const impactVariant = (i: string) => i === "positive" ? "success" : i === "negative" ? "danger" : "muted";

export default function EarningsPage() {
  useAuth();
  const [ticker, setTicker] = useState("");
  const [result, setResult] = useState<EarningsResult | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function lookup(e: React.FormEvent) {
    e.preventDefault();
    setLoading(true);
    setError(null);
    try {
      setResult(await api.get<EarningsResult>(`/earnings/${ticker.toUpperCase()}`));
    } catch (e) {
      setError(e instanceof ApiError ? e.message : "Couldn't fetch earnings data.");
    }
    setLoading(false);
  }

  return (
    <div className="flex flex-col gap-6">
      <h1 className="text-2xl font-semibold tracking-tight">Earnings assistant</h1>
      <Card>
        <CardContent className="pt-5">
          <form onSubmit={lookup} className="flex gap-2">
            <Input placeholder="Ticker, e.g. MSFT" value={ticker} onChange={(e) => setTicker(e.target.value.toUpperCase())} className="w-40" required />
            <Button type="submit" disabled={loading}>{loading ? "Looking up..." : "Look up"}</Button>
          </form>
          {error && <p className="text-sm text-red-600 mt-2">{error}</p>}
        </CardContent>
      </Card>

      {result && (
        <Card>
          <CardHeader><CardTitle>{result.ticker}</CardTitle></CardHeader>
          <CardContent className="flex flex-col gap-3">
            <div className="flex gap-4 text-sm">
              <span>EPS estimate: <strong>{result.eps_estimate ?? "—"}</strong></span>
              <span>EPS actual: <strong>{result.eps_actual ?? "—"}</strong></span>
              <Badge variant={result.eps_result === "beat" ? "success" : result.eps_result === "miss" ? "danger" : "muted"}>{result.eps_result}</Badge>
            </div>
            {result.next_earnings_date && <p className="text-sm text-neutral-500">Next earnings date: {result.next_earnings_date}</p>}
            <Badge variant={impactVariant(result.analysis.overall_impact)} className="w-fit">Overall impact: {result.analysis.overall_impact}</Badge>
            <p className="text-sm text-neutral-700">{result.analysis.summary}</p>
            <p className="text-xs text-neutral-400">{result.analysis.disclaimer}</p>
          </CardContent>
        </Card>
      )}
    </div>
  );
}
