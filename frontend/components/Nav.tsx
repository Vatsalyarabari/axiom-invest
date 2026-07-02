"use client";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { cn } from "@/lib/utils";

const links = [
  { href: "/dashboard", label: "Dashboard" },
  { href: "/holdings", label: "Holdings" },
  { href: "/watchlist", label: "Watchlist" },
  { href: "/earnings", label: "Earnings" },
  { href: "/godfather", label: "Godfather Tracker" },
  { href: "/simulate", label: "Simulate" },
  { href: "/journal", label: "Journal" },
  { href: "/paper", label: "Paper Trading" },
];

export function Nav() {
  const pathname = usePathname();
  if (pathname === "/" || pathname === "/login" || pathname === "/register") return null;

  return (
    <header className="border-b border-neutral-200 bg-white">
      <div className="max-w-6xl mx-auto px-4 sm:px-6 h-14 flex items-center gap-6 overflow-x-auto">
        <Link href="/dashboard" className="font-semibold tracking-tight whitespace-nowrap">
          Axiom Invest
        </Link>
        <nav className="flex items-center gap-4 text-sm">
          {links.map((l) => (
            <Link
              key={l.href}
              href={l.href}
              className={cn(
                "whitespace-nowrap text-neutral-500 hover:text-neutral-900 transition-colors",
                pathname.startsWith(l.href) && "text-neutral-900 font-medium"
              )}
            >
              {l.label}
            </Link>
          ))}
        </nav>
      </div>
    </header>
  );
}
