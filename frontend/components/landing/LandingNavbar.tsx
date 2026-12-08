"use client";

import { useState, useEffect } from "react";
import Link from "next/link";
import { Terminal, Menu, X, ArrowUpRight } from "lucide-react";
import { Button } from "@/components/ui/button";
import { getSession } from "@/lib/auth";

export const LandingNavbar = () => {
  const [isOpen, setIsOpen] = useState(false);
  const [session, setSession] = useState<{ user?: unknown } | null>(null);

  useEffect(() => {
    getSession()
      .then((sess) => setSession(sess))
      .catch(() => setSession(null));
  }, []);

  return (
    <header className="fixed top-0 inset-x-0 w-full z-50 bg-zinc-950/90 border-b border-zinc-800/80 backdrop-blur-md">
      <div className="max-w-7xl mx-auto h-16 px-6 sm:px-8 flex items-center justify-between">
        {/* Left: Brand & Release Badge */}
        <div className="flex items-center gap-4">
          <Link href="/" className="flex items-center gap-2.5 group">
            <div className="w-8 h-8 rounded-md bg-zinc-900 border border-zinc-700/80 flex items-center justify-center text-zinc-100 group-hover:border-zinc-500 transition-colors">
              <Terminal size={15} className="text-zinc-300" />
            </div>
            <div className="flex items-baseline gap-1.5">
              <span className="font-heading font-black text-lg text-zinc-100 tracking-tight">
                HIRENIX
              </span>
              <span className="font-mono text-[10px] text-zinc-500 uppercase tracking-widest hidden sm:inline">
                / CAREER-OS
              </span>
            </div>
          </Link>

          <span className="hidden md:inline-flex items-center gap-1.5 px-2 py-0.5 rounded border border-zinc-800 bg-zinc-900/60 font-mono text-[10px] text-zinc-400 font-semibold tracking-wider">
            <span className="w-1.5 h-1.5 rounded-full bg-emerald-500 animate-pulse" />
            v2.4.0 • PROD
          </span>
        </div>

        {/* Center: Navigation Links */}
        <nav className="hidden lg:flex items-center gap-8 font-mono text-xs text-zinc-400">
          {[
            { name: "Pillars", href: "#pillars" },
            { name: "Diagnostics", href: "#diagnostics" },
            { name: "Architecture", href: "#architecture" },
            { name: "Benchmarks", href: "#benchmarks" },
            { name: "Jobs Board", href: "/jobs" },
          ].map((item) => (
            <Link
              key={item.name}
              href={item.href}
              className="hover:text-zinc-100 transition-colors tracking-wider"
            >
              [{item.name}]
            </Link>
          ))}
        </nav>

        {/* Right: Actions */}
        <div className="flex items-center gap-3">
          {session?.user ? (
            <Link href="/dashboard">
              <Button className="rounded-lg bg-zinc-100 hover:bg-white text-zinc-950 px-4 h-9 font-mono text-xs font-bold tracking-wider transition-all border-none shadow-sm">
                Launch Console{" "}
                <ArrowUpRight size={13} className="ml-1 inline" />
              </Button>
            </Link>
          ) : (
            <>
              <Link
                href="/auth/login"
                className="hidden sm:inline-block font-mono text-xs text-zinc-400 hover:text-zinc-100 transition-colors px-3 py-1.5"
              >
                Sign In
              </Link>
              <Link href="/auth/register">
                <Button className="rounded-lg bg-zinc-100 hover:bg-white text-zinc-950 px-4 h-9 font-mono text-xs font-bold tracking-wider transition-all border-none shadow-sm">
                  Initialize Workspace
                </Button>
              </Link>
            </>
          )}

          {/* Mobile Menu Toggle */}
          <button
            onClick={() => setIsOpen(!isOpen)}
            className="lg:hidden p-2 text-zinc-400 hover:text-zinc-100 transition-colors"
            aria-label="Toggle Navigation Menu"
          >
            {isOpen ? <X size={20} /> : <Menu size={20} />}
          </button>
        </div>
      </div>

      {/* Mobile Drawer */}
      {isOpen && (
        <div className="lg:hidden border-b border-zinc-800 bg-zinc-950 px-6 py-6 flex flex-col gap-4 animate-fade-down">
          <div className="flex flex-col gap-2 font-mono text-xs text-zinc-400">
            {[
              { name: "Pillars", href: "#pillars" },
              { name: "Diagnostics", href: "#diagnostics" },
              { name: "Architecture", href: "#architecture" },
              { name: "Benchmarks", href: "#benchmarks" },
              { name: "Jobs Board", href: "/jobs" },
            ].map((item) => (
              <Link
                key={item.name}
                href={item.href}
                onClick={() => setIsOpen(false)}
                className="py-2 hover:text-zinc-100 transition-colors border-b border-zinc-900"
              >
                [{item.name}]
              </Link>
            ))}
          </div>

          <div className="pt-2 flex flex-col gap-2">
            {session?.user ? (
              <Link href="/dashboard" onClick={() => setIsOpen(false)}>
                <Button className="w-full rounded-lg bg-zinc-100 hover:bg-white text-zinc-950 font-mono text-xs font-bold py-2.5">
                  Launch Console
                </Button>
              </Link>
            ) : (
              <>
                <Link
                  href="/auth/login"
                  onClick={() => setIsOpen(false)}
                  className="font-mono text-xs text-center text-zinc-400 hover:text-zinc-100 py-2"
                >
                  Sign In
                </Link>
                <Link href="/auth/register" onClick={() => setIsOpen(false)}>
                  <Button className="w-full rounded-lg bg-zinc-100 hover:bg-white text-zinc-950 font-mono text-xs font-bold py-2.5">
                    Initialize Workspace
                  </Button>
                </Link>
              </>
            )}
          </div>
        </div>
      )}
    </header>
  );
};
