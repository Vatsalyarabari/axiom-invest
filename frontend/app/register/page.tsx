"use client";
import { useState } from "react";
import { useRouter } from "next/navigation";
import Link from "next/link";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Select } from "@/components/ui/select";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";

const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

export default function RegisterPage() {
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [country, setCountry] = useState<"CA" | "US">("CA");
  const [error, setError] = useState<string | null>(null);
  const [waitlisted, setWaitlisted] = useState(false);
  const [done, setDone] = useState(false);
  const [loading, setLoading] = useState(false);
  const router = useRouter();

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setLoading(true);
    setError(null);
    try {
      const res = await fetch(`${API_URL}/auth/register`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ name, email, password, country }),
      });
      const body = await res.json();
      if (!res.ok) {
        // Spec 8.5: don't reveal which auth method the existing account uses.
        if (body?.error?.code === "AUTH_REGISTER_FAILED" && /already/i.test(body?.error?.message || "")) {
          setError("An account with this email already exists. Sign in instead?");
        } else {
          setError(body?.error?.message || "Registration failed.");
        }
        setLoading(false);
        return;
      }
      setDone(true);
    } catch {
      setError("Couldn't reach the server. Is the backend running?");
    }
    setLoading(false);
  }

  // Spec 8.4: country gate — only CA/US get full access, everyone else sees a waitlist.
  if (waitlisted) {
    return (
      <div className="flex justify-center py-16">
        <Card className="w-full max-w-sm">
          <CardHeader><CardTitle>You&apos;re on the list</CardTitle></CardHeader>
          <CardContent><p className="text-sm text-neutral-600">Axiom Invest is currently available in Canada and the US only. We&apos;ll email you when that changes.</p></CardContent>
        </Card>
      </div>
    );
  }

  if (done) {
    return (
      <div className="flex justify-center py-16">
        <Card className="w-full max-w-sm">
          <CardHeader><CardTitle>Check your email</CardTitle></CardHeader>
          <CardContent>
            <p className="text-sm text-neutral-600">We sent a verification link to {email}. Verify your email, then log in.</p>
            <Link href="/login" className="text-sm underline mt-3 inline-block">Go to login</Link>
          </CardContent>
        </Card>
      </div>
    );
  }

  return (
    <div className="flex justify-center py-16">
      <Card className="w-full max-w-sm">
        <CardHeader><CardTitle>Create your account</CardTitle></CardHeader>
        <CardContent>
          <form onSubmit={handleSubmit} className="flex flex-col gap-3">
            <Input placeholder="Full name" value={name} onChange={(e) => setName(e.target.value)} required />
            <Input type="email" placeholder="Email" value={email} onChange={(e) => setEmail(e.target.value)} required />
            <Input type="password" placeholder="Password (min. 8 characters)" value={password} onChange={(e) => setPassword(e.target.value)} minLength={8} required />
            <Select value={country} onChange={(e) => setCountry(e.target.value as "CA" | "US")}>
              <option value="CA">Canada</option>
              <option value="US">United States</option>
              <option value="OTHER" disabled>Other country (waitlist only)</option>
            </Select>
            {error && (
              <p className="text-sm text-red-600">
                {error} {error.includes("already exists") && <Link href="/login" className="underline">Sign in</Link>}
              </p>
            )}
            <Button type="submit" disabled={loading}>{loading ? "Creating account..." : "Create account"}</Button>
            <p className="text-sm text-neutral-500 text-center">
              Already have an account? <Link href="/login" className="underline">Log in</Link>
            </p>
          </form>
        </CardContent>
      </Card>
    </div>
  );
}
