"use client";
import Link from "next/link";
import { Button } from "@/components/ui/button";

export default function Landing() {
  return (
    <div className="flex flex-col items-center justify-center text-center py-24 gap-6">
      <h1 className="text-4xl font-semibold tracking-tight">Axiom Invest</h1>
      <p className="max-w-xl text-neutral-600">
        AI-powered portfolio intelligence, before you trade. Research your holdings, follow
        notable investors, and practice with paper trading &mdash; all in one place.
      </p>
      <div className="flex gap-3">
        <Link href="/register"><Button size="lg">Get started</Button></Link>
        <Link href="/login"><Button size="lg" variant="outline">Log in</Button></Link>
      </div>
    </div>
  );
}
