"use client";

import { useState } from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { useAuth } from "@/hooks/use-auth";
import { Button } from "@/components/ui/button";
import { Separator } from "@/components/ui/separator";
import { ThemeToggle } from "@/components/theme-toggle";

const NAV_ITEMS = [
  { href: "/dashboard", label: "Dashboard" },
  { href: "/vocab", label: "Vocabulary" },
  { href: "/kanji", label: "Kanji" },
  { href: "/quiz", label: "Quiz" },
];

export function Nav() {
  const pathname = usePathname();
  const { user, logout } = useAuth();
  const [open, setOpen] = useState(false);

  function handleLogout() {
    logout();
    window.location.href = "/login";
  }

  return (
    <>
      {/* Mobile top bar */}
      <header className="sticky top-0 z-40 flex items-center justify-between border-b bg-background px-4 py-3 md:hidden">
        <Link href="/dashboard" className="text-lg font-bold">日本語</Link>
        <button
          onClick={() => setOpen(!open)}
          className="flex h-8 w-8 flex-col items-center justify-center gap-1"
          aria-label="Toggle menu"
        >
          <span className={`block h-0.5 w-5 bg-foreground transition-transform ${open ? "translate-y-1.5 rotate-45" : ""}`} />
          <span className={`block h-0.5 w-5 bg-foreground transition-opacity ${open ? "opacity-0" : ""}`} />
          <span className={`block h-0.5 w-5 bg-foreground transition-transform ${open ? "-translate-y-1.5 -rotate-45" : ""}`} />
        </button>
      </header>

      {/* Mobile overlay */}
      {open && (
        <div className="fixed inset-0 z-30 bg-black/40 md:hidden" onClick={() => setOpen(false)} />
      )}

      {/* Mobile slide-out */}
      <aside className={`fixed top-0 left-0 z-40 flex h-full w-64 flex-col border-r bg-background p-4 transition-transform md:hidden ${open ? "translate-x-0" : "-translate-x-full"}`}>
        <Link href="/dashboard" className="mb-6 text-xl font-bold tracking-tight" onClick={() => setOpen(false)}>
          日本語
        </Link>
        <nav className="flex flex-1 flex-col gap-1">
          {NAV_ITEMS.map((item) => (
            <Link
              key={item.href}
              href={item.href}
              onClick={() => setOpen(false)}
              className={`rounded-md px-3 py-2.5 text-sm font-medium transition-colors hover:bg-accent ${
                pathname === item.href ? "bg-accent text-accent-foreground" : "text-muted-foreground"
              }`}
            >
              {item.label}
            </Link>
          ))}
        </nav>
        <Separator className="my-3" />
        <div className="space-y-1">
          <p className="truncate px-3 text-xs text-muted-foreground">{user?.email}</p>
          <Link href="/profile" onClick={() => setOpen(false)}>
            <Button variant="ghost" size="sm" className="w-full justify-start">Profile</Button>
          </Link>
          <ThemeToggle />
          <Button variant="ghost" size="sm" className="w-full justify-start" onClick={handleLogout}>
            Sign out
          </Button>
        </div>
      </aside>

      {/* Desktop sidebar */}
      <aside className="hidden md:flex h-screen w-56 flex-col border-r bg-muted/30 p-4 sticky top-0">
        <Link href="/dashboard" className="mb-6 text-xl font-bold tracking-tight">
          日本語
        </Link>
        <nav className="flex flex-1 flex-col gap-1">
          {NAV_ITEMS.map((item) => (
            <Link
              key={item.href}
              href={item.href}
              className={`rounded-md px-3 py-2 text-sm font-medium transition-colors hover:bg-accent ${
                pathname === item.href ? "bg-accent text-accent-foreground" : "text-muted-foreground"
              }`}
            >
              {item.label}
            </Link>
          ))}
        </nav>
        <Separator className="my-3" />
        <div className="space-y-1">
          <p className="truncate px-3 text-xs text-muted-foreground">{user?.email}</p>
          <Link href="/profile">
            <Button variant="ghost" size="sm" className="w-full justify-start">Profile</Button>
          </Link>
          <ThemeToggle />
          <Button variant="ghost" size="sm" className="w-full justify-start" onClick={handleLogout}>
            Sign out
          </Button>
        </div>
      </aside>
    </>
  );
}
