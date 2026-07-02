"use client";
import { useEffect, useState } from "react";
import Link from "next/link";
import { useAuth } from "@/hooks/useAuth";
import { api, ApiError } from "@/lib/api";
import type { PortfolioRisk } from "@/lib/types";
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { ProfileBanner } from "@/components/ProfileBanner";
import { ConfidenceBadge } from "@/components/ConfidenceBadge";

interface Summary { total_value: number; total_cost: number; total_gain_pct: number; }
interface AnalysisResult { summary: string; observations: { topic: string; explanation: string }[]; confidence: string; disclaimer: string; }

export default function DashboardPage() {
  const { loading } = useAuth();
  const [summary, setSummary] = useState<Summary | null>(null);
  const [risk, setRisk] = useState<PortfolioRisk | null>(null);
  const [analysis, setAnalysis] = useState<AnalysisResult | null>(null);
  const [analyzing, setAnalyzing] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (loading) return;
    api.get<Summary>("/portfolio/summary").then(setSummary).catch(() => {});
    api.get<PortfolioRisk>("/portfolio/risk").then(setRisk).catch(() => {});
  }, [loading]);

  async function runAnalysis() {
    setAnalyzing(true);
    setError(null);
    try {
      const result = await api.post<AnalysisResult>("/ai/analyze-portfolio");
      setAnalysis(result);
    } catch (e) {
      if (e instanceof ApiError && e.code === "PROFILE_INCOMPLETE") setError("Complete your investment profile first.");
      else if (e instanceof ApiError && e.code === "RATE_LIMITED") setError("You've hit the analysis limit (3/hour). Try again later.");
      else setError("Couldn't generate an analysis right now. Try again in a moment.");
    }
    setAnalyzing(false);
  }

  return (
    <div className="flex flex-col gap-6">
      <ProfileBanner />
      <div>
        <h1 className="text-2xl font-semibold tracking-tight">Dashboard</h1>
        <p className="text-neutral-500 text-sm">Your portfolio, at a glance.</p>
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
        <Card>
          <CardHeader><CardDescription>Total value</CardDescription><CardTitle className="text-2xl">${summary?.total_value?.toLocaleString() ?? "—"}</CardTitle></CardHeader>
        </Card>
        <Card>
          <CardHeader><CardDescription>Total gain/loss</CardDescription>
            <CardTitle className={`text-2xl ${summary && summary.total_gain_pct >= 0 ? "text-emerald-600" : "text-red-600"}`}>
              {summary ? `${summary.total_gain_pct >= 0 ? "+" : ""}${summary.total_gain_pct}%` : "—"}
            </CardTitle>
          </CardHeader>
        </Card>
        <Card>
          <CardHeader><CardDescription>Diversification score</CardDescription><CardTitle className="text-2xl">{risk?.diversification_score ?? "—"}/100</CardTitle></CardHeader>
        </Card>
      </div>

      {risk && risk.risk_flags.length > 0 && (
        <Card>
          <CardHeader><CardTitle>Risk flags</CardTitle></CardHeader>
          <CardContent className="flex flex-col gap-2">
            {risk.risk_flags.map((f, i) => <Badge key={i} variant="warning" className="w-fit">{f}</Badge>)}
            {risk.concentration_warnings.map((f, i) => <Badge key={`c${i}`} variant="danger" className="w-fit">{f}</Badge>)}
          </CardContent>
        </Card>
      )}

      {risk && risk.allocation.length > 0 && (
        <Card>
          <CardHeader><CardTitle>Sector allocation</CardTitle></CardHeader>
          <CardContent className="flex flex-col gap-2">
            {risk.allocation.map((a) => (
              <div key={a.sector} className="flex items-center gap-3">
                <span className="w-32 text-sm text-neutral-600 truncate">{a.sector}</span>
                <div className="flex-1 h-2 bg-neutral-100 rounded-full overflow-hidden">
                  <div className="h-full bg-neutral-900" style={{ width: `${a.pct}%` }} />
                </div>
                <span className="w-12 text-right text-sm text-neutral-500">{a.pct}%</span>
              </div>
            ))}
          </CardContent>
        </Card>
      )}

      <Card>
        <CardHeader>
          <div className="flex items-center justify-between">
            <CardTitle>AI portfolio research</CardTitle>
            <Button size="sm" onClick={runAnalysis} disabled={analyzing}>{analyzing ? "Analyzing..." : "Analyze my portfolio"}</Button>
          </div>
        </CardHeader>
        <CardContent className="flex flex-col gap-3">
          {error && <p className="text-sm text-red-600">{error}</p>}
          {analysis && (
            <>
              <ConfidenceBadge confidence={analysis.confidence} />
              <p className="text-sm text-neutral-700">{analysis.summary}</p>
              {analysis.observations?.map((o, i) => (
                <div key={i} className="border-t border-neutral-100 pt-2">
                  <p className="text-sm font-medium">{o.topic}</p>
                  <p className="text-sm text-neutral-600">{o.explanation}</p>
                </div>
              ))}
              <p className="text-xs text-neutral-400 pt-2">{analysis.disclaimer}</p>
            </>
          )}
          {!analysis && !error && <p className="text-sm text-neutral-400">Run an analysis to see a plain-English breakdown of your portfolio.</p>}
        </CardContent>
      </Card>

      {!summary?.total_value && (
        <p className="text-sm text-neutral-500">
          No holdings yet. <Link href="/holdings" className="underline">Add your first holding</Link>.
        </p>
      )}
    </div>
  );
}
