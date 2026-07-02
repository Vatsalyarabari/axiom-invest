"use client";
import { useEffect, useState } from "react";
import Link from "next/link";
import { useAuth } from "@/hooks/useAuth";
import { api } from "@/lib/api";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";

interface WatchItem { id: string; ticker: string; note: string | null; price: number | null; change_pct: number | null; }
interface NewsAnalysis { relevance_summary: string; likely_impact: string; disclaimer: string; }

export default function WatchlistPage() {
  const { loading } = useAuth();
  const [items, setItems] = useState<WatchItem[]>([]);
  const [ticker, setTicker] = useState("");
  const [expanded, setExpanded] = useState<string | null>(null);
  const [analysis, setAnalysis] = useState<Record<string, NewsAnalysis>>({});

  async function refresh() {
    setItems(await api.get<WatchItem[]>("/watchlist"));
  }
  useEffect(() => { if (!loading) refresh().catch(() => {}); }, [loading]);

  async function add(e: React.FormEvent) {
    e.preventDefault();
    if (!ticker) return;
    await api.post("/watchlist", { ticker: ticker.toUpperCase() });
    setTicker("");
    refresh();
  }

  async function remove(id: string) {
    await api.delete(`/watchlist/${id}`);
    refresh();
  }

  async function explain(t: string) {
    if (expanded === t) { setExpanded(null); return; }
    setExpanded(t);
    if (!analysis[t]) {
      const r = await api.get<{ analysis: NewsAnalysis }>(`/news/${t}`);
      setAnalysis((a) => ({ ...a, [t]: r.analysis }));
    }
  }

  return (
    <div className="flex flex-col gap-6">
      <h1 className="text-2xl font-semibold tracking-tight">Watchlist</h1>
      <Card>
        <CardContent className="pt-5">
          <form onSubmit={add} className="flex gap-2">
            <Input placeholder="Ticker, e.g. AAPL" value={ticker} onChange={(e) => setTicker(e.target.value.toUpperCase())} className="w-40" />
            <Button type="submit">Add to watchlist</Button>
          </form>
        </CardContent>
      </Card>

      <div className="flex flex-col gap-3">
        {items.map((item) => (
          <Card key={item.id}>
            <CardContent className="pt-5">
              <div className="flex items-center justify-between">
                <div>
                  <Link href={`/stocks/${item.ticker}`} className="font-medium hover:underline">{item.ticker}</Link>
                  <span className="ml-3 text-sm text-neutral-600">${item.price?.toFixed(2) ?? "—"}</span>
                  <span className={`ml-2 text-sm ${item.change_pct && item.change_pct >= 0 ? "text-emerald-600" : "text-red-600"}`}>
                    {item.change_pct != null ? `${item.change_pct >= 0 ? "+" : ""}${item.change_pct}%` : ""}
                  </span>
                </div>
                <div className="flex gap-2">
                  <Button size="sm" variant="outline" onClick={() => explain(item.ticker)}>{expanded === item.ticker ? "Hide" : "Why did this move?"}</Button>
                  <Button size="sm" variant="ghost" onClick={() => remove(item.id)}>Remove</Button>
                </div>
              </div>
              {expanded === item.ticker && (
                <div className="mt-3 border-t border-neutral-100 pt-3 text-sm text-neutral-700">
                  {analysis[item.ticker] ? (
                    <>
                      <p>{analysis[item.ticker].relevance_summary}</p>
                      <p className="text-xs text-neutral-400 mt-2">{analysis[item.ticker].disclaimer}</p>
                    </>
                  ) : <p className="text-neutral-400">Loading...</p>}
                </div>
              )}
            </CardContent>
          </Card>
        ))}
        {items.length === 0 && <p className="text-sm text-neutral-400">Your watchlist is empty.</p>}
      </div>
    </div>
  );
}
