"use client";
import { useEffect, useState } from "react";
import { useAuth } from "@/hooks/useAuth";
import { api } from "@/lib/api";
import type { JournalEntry } from "@/lib/types";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Select } from "@/components/ui/select";
import { Badge } from "@/components/ui/badge";

interface Recheck { verdict: string; summary: string; reason_by_reason: { original_reason: string; still_holds: boolean; note: string }[]; disclaimer: string; price_change_pct: number | null; }

export default function JournalPage() {
  const { loading } = useAuth();
  const [entries, setEntries] = useState<JournalEntry[]>([]);
  const [ticker, setTicker] = useState("");
  const [action, setAction] = useState<"buy" | "sell" | "watch">("buy");
  const [reasons, setReasons] = useState("");
  const [entryPrice, setEntryPrice] = useState("");
  const [rechecks, setRechecks] = useState<Record<string, Recheck>>({});
  const [rechecking, setRechecking] = useState<string | null>(null);

  async function refresh() { setEntries(await api.get<JournalEntry[]>("/journal")); }
  useEffect(() => { if (!loading) refresh().catch(() => {}); }, [loading]);

  async function add(e: React.FormEvent) {
    e.preventDefault();
    await api.post("/journal", {
      ticker: ticker.toUpperCase(), action, reasons: reasons.split(",").map((r) => r.trim()).filter(Boolean),
      entry_price: entryPrice ? parseFloat(entryPrice) : undefined,
    });
    setTicker(""); setReasons(""); setEntryPrice("");
    refresh();
  }

  async function recheck(id: string) {
    setRechecking(id);
    const r = await api.post<Recheck>(`/journal/${id}/recheck`);
    setRechecks((prev) => ({ ...prev, [id]: r }));
    setRechecking(null);
    refresh();
  }

  const verdictVariant = (v: string) => v === "thesis_weakened" ? "danger" : v === "thesis_strengthened" ? "success" : "muted";

  return (
    <div className="flex flex-col gap-6">
      <h1 className="text-2xl font-semibold tracking-tight">Investment journal</h1>
      <Card>
        <CardHeader><CardTitle>Log a decision</CardTitle></CardHeader>
        <CardContent>
          <form onSubmit={add} className="flex flex-col gap-2">
            <div className="flex gap-2 flex-wrap">
              <Input placeholder="Ticker" value={ticker} onChange={(e) => setTicker(e.target.value.toUpperCase())} className="w-28" required />
              <Select value={action} onChange={(e) => setAction(e.target.value as "buy" | "sell" | "watch")} className="w-32">
                <option value="buy">Buy</option><option value="sell">Sell</option><option value="watch">Watch</option>
              </Select>
              <Input placeholder="Entry price (optional)" type="number" value={entryPrice} onChange={(e) => setEntryPrice(e.target.value)} className="w-40" />
            </div>
            <Input placeholder="Reasons, comma-separated (e.g. Cloud growth, AI expansion)" value={reasons} onChange={(e) => setReasons(e.target.value)} />
            <Button type="submit" className="w-fit">Save entry</Button>
          </form>
        </CardContent>
      </Card>

      <div className="flex flex-col gap-3">
        {entries.map((entry) => (
          <Card key={entry.id}>
            <CardContent className="pt-5 flex flex-col gap-2">
              <div className="flex items-center justify-between">
                <div>
                  <span className="font-medium">{entry.ticker}</span>
                  <Badge variant="muted" className="ml-2">{entry.action}</Badge>
                </div>
                <Button size="sm" variant="outline" onClick={() => recheck(entry.id)} disabled={rechecking === entry.id}>
                  {rechecking === entry.id ? "Rechecking..." : "Is this thesis still valid?"}
                </Button>
              </div>
              <p className="text-sm text-neutral-600">Reasons: {entry.reasons.join(", ")}</p>
              {(rechecks[entry.id] || entry.last_review_verdict) && (
                <div className="border-t border-neutral-100 pt-2 text-sm">
                  <Badge variant={verdictVariant((rechecks[entry.id]?.verdict) || entry.last_review_verdict || "")}>
                    {(rechecks[entry.id]?.verdict || entry.last_review_verdict || "").replaceAll("_", " ")}
                  </Badge>
                  {rechecks[entry.id] && <p className="text-neutral-600 mt-1">{rechecks[entry.id].summary}</p>}
                </div>
              )}
            </CardContent>
          </Card>
        ))}
        {entries.length === 0 && <p className="text-sm text-neutral-400">No journal entries yet.</p>}
      </div>
    </div>
  );
}
