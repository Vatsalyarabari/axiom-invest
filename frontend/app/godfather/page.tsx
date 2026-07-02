"use client";
import { useEffect, useState } from "react";
import { useAuth } from "@/hooks/useAuth";
import { api } from "@/lib/api";
import type { TrackedInvestor } from "@/lib/types";
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";

interface HoldingRow { ticker: string; cusip: string; shares: number; value_usd: number; filing_period: string; }
interface Explanation { explanation: string; disclaimer: string; }

export default function GodfatherPage() {
  const { loading } = useAuth();
  const [investors, setInvestors] = useState<TrackedInvestor[]>([]);
  const [selected, setSelected] = useState<TrackedInvestor | null>(null);
  const [holdings, setHoldings] = useState<HoldingRow[]>([]);
  const [syncing, setSyncing] = useState(false);
  const [syncMsg, setSyncMsg] = useState<string | null>(null);
  const [explaining, setExplaining] = useState<string | null>(null);
  const [explanations, setExplanations] = useState<Record<string, Explanation>>({});

  useEffect(() => { if (!loading) api.get<TrackedInvestor[]>("/godfather/investors").then(setInvestors).catch(() => {}); }, [loading]);

  async function selectInvestor(inv: TrackedInvestor) {
    setSelected(inv);
    const r = await api.get<{ holdings: HoldingRow[] }>(`/godfather/investors/${inv.id}/holdings`);
    setHoldings(r.holdings);
  }

  async function sync(inv: TrackedInvestor) {
    setSyncing(true);
    setSyncMsg("Pulling the latest public 13F filing from SEC EDGAR...");
    try {
      const r = await api.post<{ status: string; latest_period?: string }>(`/godfather/investors/${inv.id}/sync`);
      setSyncMsg(r.status === "synced" ? `Synced. Latest filing period: ${r.latest_period}` : "No 13F filings found.");
      selectInvestor(inv);
    } catch {
      setSyncMsg("Sync failed — SEC EDGAR may be rate-limiting. Try again shortly.");
    }
    setSyncing(false);
  }

  async function explainMove(h: HoldingRow) {
    setExplaining(h.ticker);
    const r = await api.post<Explanation>(`/godfather/investors/${selected!.id}/explain-move`, { issuer: h.ticker, shares: h.shares, value_usd: h.value_usd, filing_period: h.filing_period });
    setExplanations((e) => ({ ...e, [h.ticker]: r }));
    setExplaining(null);
  }

  return (
    <div className="flex flex-col gap-6">
      <div>
        <h1 className="text-2xl font-semibold tracking-tight">Godfather Tracker</h1>
        <p className="text-neutral-500 text-sm">Real, public SEC 13F disclosures from notable investors.</p>
      </div>

      <div className="flex flex-wrap gap-2">
        {investors.map((inv) => (
          <Button key={inv.id} variant={selected?.id === inv.id ? "default" : "outline"} size="sm" onClick={() => selectInvestor(inv)}>
            {inv.name}
          </Button>
        ))}
      </div>

      {selected && (
        <Card>
          <CardHeader>
            <div className="flex items-center justify-between">
              <div><CardTitle>{selected.name}</CardTitle><CardDescription>{selected.entity_name} · CIK {selected.cik}</CardDescription></div>
              <Button size="sm" onClick={() => sync(selected)} disabled={syncing}>{syncing ? "Syncing..." : "Pull latest 13F"}</Button>
            </div>
          </CardHeader>
          <CardContent className="flex flex-col gap-2">
            {syncMsg && <p className="text-xs text-neutral-500">{syncMsg}</p>}
            {holdings.length === 0 && <p className="text-sm text-neutral-400">No data yet — click &quot;Pull latest 13F&quot;.</p>}
            {holdings.slice(0, 25).map((h, i) => (
              <div key={i} className="border-t border-neutral-100 pt-2">
                <div className="flex items-center justify-between">
                  <div>
                    <span className="font-medium text-sm">{h.ticker}</span>
                    <span className="text-xs text-neutral-500 ml-2">{h.shares.toLocaleString()} shares · ${(h.value_usd / 1e6).toFixed(1)}M · {h.filing_period}</span>
                  </div>
                  <Button size="sm" variant="ghost" onClick={() => explainMove(h)} disabled={explaining === h.ticker}>
                    {explaining === h.ticker ? "..." : "Explain"}
                  </Button>
                </div>
                {explanations[h.ticker] && (
                  <p className="text-sm text-neutral-600 mt-1">{explanations[h.ticker].explanation}</p>
                )}
              </div>
            ))}
          </CardContent>
        </Card>
      )}
    </div>
  );
}
