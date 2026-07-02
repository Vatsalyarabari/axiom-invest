"use client";
import Link from "next/link";
import { useEffect, useState } from "react";
import { api } from "@/lib/api";

export function ProfileBanner() {
  const [complete, setComplete] = useState(true);

  useEffect(() => {
    api.get<{ complete: boolean }>("/profile/complete").then((r) => setComplete(r.complete)).catch(() => {});
  }, []);

  if (complete) return null;

  return (
    <div className="mb-4 rounded-md bg-amber-50 border border-amber-200 px-4 py-3 text-sm text-amber-800 flex items-center justify-between">
      <span>Complete your investment profile to unlock AI insights.</span>
      <Link href="/onboarding" className="underline font-medium">Complete now</Link>
    </div>
  );
}
