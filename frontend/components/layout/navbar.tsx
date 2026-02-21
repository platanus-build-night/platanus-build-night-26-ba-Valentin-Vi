"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { clearToken } from "@/lib/auth";
import { Button } from "@/components/ui/button";

export function Navbar() {
  const router = useRouter();

  function handleLogout() {
    clearToken();
    router.push("/login");
  }

  return (
    <header className="border-b bg-background">
      <div className="mx-auto flex h-14 max-w-7xl items-center justify-between px-4">
        <Link href="/dashboard" className="font-bold text-lg tracking-tight">
          Sportify
        </Link>

        <nav className="flex items-center gap-6 text-sm font-medium">
          <Link href="/dashboard" className="text-muted-foreground hover:text-foreground transition-colors">
            Dashboard
          </Link>
          <Link href="/teams" className="text-muted-foreground hover:text-foreground transition-colors">
            Teams
          </Link>
          <Link href="/matches" className="text-muted-foreground hover:text-foreground transition-colors">
            Matches
          </Link>
          <Link href="/fields" className="text-muted-foreground hover:text-foreground transition-colors">
            Fields
          </Link>
          <Link href="/solo" className="text-muted-foreground hover:text-foreground transition-colors">
            Find Squad
          </Link>
        </nav>

        <Button variant="ghost" size="sm" onClick={handleLogout}>
          Log out
        </Button>
      </div>
    </header>
  );
}
