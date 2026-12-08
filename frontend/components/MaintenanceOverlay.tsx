"use client";

import { useEffect } from "react";
import { Terminal, Wrench } from "lucide-react";

export function MaintenanceOverlay() {
  const isMaintenance =
    process.env.NEXT_PUBLIC_MAINTENANCE_MODE !== "false";

  useEffect(() => {
    if (!isMaintenance) return;
    const prevOverflow = document.body.style.overflow;
    document.body.style.overflow = "hidden";
    return () => {
      document.body.style.overflow = prevOverflow;
    };
  }, [isMaintenance]);

  if (!isMaintenance) return null;

  return (
    <div
      role="dialog"
      aria-modal="true"
      aria-labelledby="maintenance-title"
      className="fixed inset-0 z-[9999] flex items-center justify-center bg-[#0a0a0a]/95 backdrop-blur-md p-6 text-zinc-100 select-none"
    >
      <div
        className="fixed inset-0 bg-[linear-gradient(to_right,#18181b_1px,transparent_1px),linear-gradient(to_bottom,#18181b_1px,transparent_1px)] bg-[size:4rem_4rem] opacity-40 pointer-events-none"
        aria-hidden="true"
      />

      <div className="relative z-10 w-full max-w-lg rounded-xl border border-zinc-800 bg-zinc-950/95 p-8 shadow-2xl space-y-6">
        <div className="flex items-center justify-between border-b border-zinc-800 pb-4">
          <div className="flex items-center gap-2.5 font-mono text-xs text-zinc-300">
            <Terminal size={14} className="text-amber-400" />
            <span>HIRENIX // SYSTEM_MAINTENANCE</span>
          </div>
          <span className="inline-flex items-center gap-1.5 rounded border border-amber-500/30 bg-amber-500/10 px-2.5 py-0.5 font-mono text-[10px] font-bold uppercase tracking-wider text-amber-400">
            <span className="h-1.5 w-1.5 rounded-full bg-amber-400 animate-pulse" />
            Offline
          </span>
        </div>

        <div className="space-y-3">
          <div className="inline-flex h-11 w-11 items-center justify-center rounded-lg border border-zinc-800 bg-zinc-900 text-amber-400">
            <Wrench size={20} />
          </div>
          <h1
            id="maintenance-title"
            className="text-2xl font-bold tracking-tight text-zinc-100"
          >
            Scheduled Maintenance in Progress
          </h1>
          <p className="text-sm leading-relaxed text-zinc-400">
            Hirenix is currently undergoing a full platform redesign and
            architecture upgrade. All workstations and APIs are temporarily
            paused while we deploy the next release.
          </p>
        </div>

        <div className="rounded-lg border border-zinc-800 bg-zinc-900/60 p-4 font-mono text-xs text-zinc-400 space-y-1.5">
          <div className="flex items-center justify-between">
            <span>STATUS</span>
            <span className="text-amber-400">UPGRADING_CORE_SERVICES</span>
          </div>
          <div className="flex items-center justify-between">
            <span>DATA_INTEGRITY</span>
            <span className="text-emerald-400">SUPABASE_RLS_PRESERVED</span>
          </div>
        </div>

        <p className="font-mono text-[11px] text-zinc-500">
          Thank you for your patience — we&apos;ll be back online shortly.
        </p>
      </div>
    </div>
  );
}
