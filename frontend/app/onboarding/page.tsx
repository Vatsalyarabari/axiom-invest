"use client";
import { useState } from "react";
import { useRouter } from "next/navigation";
import { api, ApiError } from "@/lib/api";
import { Button } from "@/components/ui/button";
import { Select } from "@/components/ui/select";
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from "@/components/ui/card";
import { useAuth } from "@/hooks/useAuth";

const STEPS = ["experience_level", "risk_tolerance", "investment_goal", "time_horizon", "preferred_assets", "loss_scenario_answer"] as const;

export default function OnboardingPage() {
  useAuth();
  const router = useRouter();
  const [step, setStep] = useState(0);
  const [answers, setAnswers] = useState<Record<string, string>>({});
  const [mismatch, setMismatch] = useState<string | null>(null);
  const [saving, setSaving] = useState(false);

  async function saveAndNext(field: string, value: string) {
    const updated = { ...answers, [field]: value };
    setAnswers(updated);
    setSaving(true);
    try {
      const payload: Record<string, unknown> = { [field]: value, onboarding_step: step + 1 };
      if (field === "preferred_assets") payload.preferred_assets = [value];
      const result = await api.post<{ risk_mismatch: { message: string } | null }>("/profile", payload);
      if (result.risk_mismatch) {
        setMismatch(result.risk_mismatch.message);
        setSaving(false);
        return;
      }
    } catch {
      /* keep going even if a save fails — don't block onboarding on a network blip */
    }
    setSaving(false);
    if (step + 1 >= STEPS.length) router.push("/dashboard");
    else setStep(step + 1);
  }

  async function skip() {
    await api.post("/profile/skip").catch(() => {});
    router.push("/dashboard");
  }

  if (mismatch) {
    return (
      <div className="flex justify-center py-16">
        <Card className="w-full max-w-md">
          <CardHeader><CardTitle>Quick check</CardTitle></CardHeader>
          <CardContent className="flex flex-col gap-3">
            <p className="text-sm text-neutral-700">{mismatch}</p>
            <div className="flex gap-2">
              <Button variant="outline" onClick={() => { setMismatch(null); setStep(step + 1); }}>No, keep Aggressive</Button>
              <Button onClick={() => { setAnswers((a) => ({ ...a, risk_tolerance: "" })); setMismatch(null); setStep(1); }}>Yes, let me review</Button>
            </div>
          </CardContent>
        </Card>
      </div>
    );
  }

  const questions: Record<(typeof STEPS)[number], { title: string; options: [string, string][] }> = {
    experience_level: { title: "How would you describe your investing experience?", options: [["beginner", "Beginner"], ["intermediate", "Intermediate"], ["advanced", "Advanced"]] },
    risk_tolerance: { title: "How would you describe your risk tolerance?", options: [["conservative", "Conservative"], ["balanced", "Balanced"], ["growth", "Growth"], ["aggressive", "Aggressive"]] },
    investment_goal: { title: "What's your main investment goal?", options: [["long_term_growth", "Long-term growth"], ["dividend", "Dividend income"], ["safe_wealth", "Preserve wealth safely"], ["aggressive", "Aggressive growth"], ["learning", "Just learning"]] },
    time_horizon: { title: "What's your investment time horizon?", options: [["under_1yr", "Under 1 year"], ["1_3yr", "1-3 years"], ["3_5yr", "3-5 years"], ["5_plus_yr", "5+ years"]] },
    preferred_assets: { title: "What do you prefer investing in?", options: [["stocks", "Individual stocks"], ["etfs", "ETFs"], ["both", "Both"]] },
    loss_scenario_answer: { title: "Your portfolio drops 20% in a month. What do you do?", options: [["A", "Sell everything"], ["B", "Sell some"], ["C", "Hold and wait"], ["D", "Buy more"]] },
  };

  const key = STEPS[step];
  const q = questions[key];

  return (
    <div className="flex justify-center py-16">
      <Card className="w-full max-w-md">
        <CardHeader>
          <CardDescription>Step {step + 1} of {STEPS.length}</CardDescription>
          <CardTitle>{q.title}</CardTitle>
        </CardHeader>
        <CardContent className="flex flex-col gap-2">
          {q.options.map(([value, label]) => (
            <Button key={value} variant="outline" disabled={saving} onClick={() => saveAndNext(key, value)} className="justify-start">
              {label}
            </Button>
          ))}
          <button onClick={skip} className="text-xs text-neutral-400 underline mt-2">
            Skip for now
          </button>
        </CardContent>
      </Card>
    </div>
  );
}
