"use client";
import { useEffect, useState } from "react";
import Link from "next/link";
import { useAuth } from "@/hooks/useAuth";
import { api, ApiError } from "@/lib/api";
import type { Holding, Account } from "@/lib/types";
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Select } from "@/components/ui/select";
import { Badge } from "@/components/ui/badge";

const BROKER_LABELS: Record<string, string> = {
  manual: "Manual", ibkr: "Interactive Brokers", questrade: "Questrade",
  wealthsimple: "Wealthsimple", robinhood: "Robinhood", schwab: "Charles Schwab", fidelity: "Fidelity",
};

export default function HoldingsPage() {
  const { loading } = useAuth();
  const [accounts, setAccounts] = useState<Account[]>([]);
  const [holdings, setHoldings] = useState<Holding[]>([]);
  const [newAccountSource, setNewAccountSource] = useState("manual");
  const [newAccountLabel, setNewAccountLabel] = useState("");
  const [ticker, setTicker] = useState("");
  const [quantity, setQuantity] = useState("");
  const [avgPrice, setAvgPrice] = useState("");
  const [accountId, setAccountId] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [syncMsg, setSyncMsg] = useState<string | null>(null);

  async function refresh() {
    const [a, h] = await Promise.all([api.get<Account[]>("/accounts"), api.get<Holding[]>("/holdings")]);
    setAccounts(a);
    setHoldings(h);
    if (a.length && !accountId) setAccountId(a[0].id);
  }

  useEffect(() => { if (!loading) refresh().catch(() => {}); }, [loading]);

  async function addAccount(e: React.FormEvent) {
    e.preventDefault();
    if (!newAccountLabel) return;
    await api.post("/accounts", { source: newAccountSource, label: newAccountLabel });
    setNewAccountLabel("");
    refresh();
  }

  async function addHolding(e: React.FormEvent) {
    e.preventDefault();
    setError(null);
    try {
      await api.post("/holdings", { account_id: accountId, ticker, quantity: parseFloat(quantity), avg_price: parseFloat(avgPrice) });
      setTicker(""); setQuantity(""); setAvgPrice("");
      refresh();
    } catch (e) {
      setError(e instanceof ApiError ? e.message : "Couldn't add that holding.");
    }
  }

  async function deleteHolding(id: string) {
    await api.delete(`/holdings/${id}`);
    refresh();
  }

  async function syncAccount(id: string) {
    setSyncMsg("Syncing...");
    try {
      const r = await api.post<{ synced_positions: number }>(`/accounts/${id}/sync`);
      setSyncMsg(`Synced ${r.synced_positions} positions.`);
      refresh();
    } catch (e) {
      setSyncMsg(e instanceof ApiError ? e.message : "Sync failed.");
    }
  }

  return (
    <div className="flex flex-col gap-6">
      <h1 className="text-2xl font-semibold tracking-tight">Holdings</h1>

      <Card>
        <CardHeader><CardTitle>Accounts</CardTitle><CardDescription>Manual entry works for every broker. Live sync is available for IBKR and Questrade.</CardDescription></CardHeader>
        <CardContent className="flex flex-col gap-3">
          <div className="flex flex-wrap gap-2">
            {accounts.map((a) => (
              <Badge key={a.id} variant="muted" className="gap-1">
                {a.label} · {BROKER_LABELS[a.source]}
                {a.sync_enabled && (
                  <button onClick={() => syncAccount(a.id)} className="ml-1 underline">sync</button>
                )}
              </Badge>
            ))}
          </div>
          {syncMsg && <p className="text-xs text-neutral-500">{syncMsg}</p>}
          <form onSubmit={addAccount} className="flex gap-2 flex-wrap">
            <Select value={newAccountSource} onChange={(e) => setNewAccountSource(e.target.value)} className="w-48">
              {Object.entries(BROKER_LABELS).map(([v, l]) => <option key={v} value={v}>{l}</option>)}
            </Select>
            <Input placeholder="Account label, e.g. My TFSA" value={newAccountLabel} onChange={(e) => setNewAccountLabel(e.target.value)} className="w-56" />
            <Button type="submit" variant="outline">Add account</Button>
          </form>
        </CardContent>
      </Card>

      <Card>
        <CardHeader><CardTitle>Add a holding</CardTitle></CardHeader>
        <CardContent>
          <form onSubmit={addHolding} className="flex gap-2 flex-wrap items-center">
            <Select value={accountId} onChange={(e) => setAccountId(e.target.value)} className="w-48">
              {accounts.map((a) => <option key={a.id} value={a.id}>{a.label}</option>)}
            </Select>
            <Input placeholder="Ticker" value={ticker} onChange={(e) => setTicker(e.target.value.toUpperCase())} className="w-24" required />
            <Input placeholder="Quantity" type="number" step="any" value={quantity} onChange={(e) => setQuantity(e.target.value)} className="w-28" required />
            <Input placeholder="Avg price" type="number" step="any" value={avgPrice} onChange={(e) => setAvgPrice(e.target.value)} className="w-28" required />
            <Button type="submit">Add</Button>
          </form>
          {error && <p className="text-sm text-red-600 mt-2">{error}</p>}
        </CardContent>
      </Card>

      <Card>
        <CardHeader><CardTitle>Your holdings</CardTitle></CardHeader>
        <CardContent>
          <div className="flex flex-col divide-y divide-neutral-100">
            {holdings.map((h) => (
              <div key={h.id} className="flex items-center justify-between py-3">
                <div>
                  <Link href={`/stocks/${h.ticker}`} className="font-medium hover:underline">{h.ticker}</Link>
                  <p className="text-xs text-neutral-500">{h.quantity} shares @ ${h.avg_price}</p>
                </div>
                <div className="flex items-center gap-3">
                  <span className="text-sm text-neutral-600">${h.market_value?.toLocaleString() ?? "—"}</span>
                  <Button size="sm" variant="ghost" onClick={() => deleteHolding(h.id)}>Remove</Button>
                </div>
              </div>
            ))}
            {holdings.length === 0 && <p className="text-sm text-neutral-400 py-3">No holdings yet.</p>}
          </div>
          <a href={`${process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000"}/holdings/export`} className="text-xs underline text-neutral-500 mt-3 inline-block">
            Export CSV
          </a>
        </CardContent>
      </Card>
    </div>
  );
}
