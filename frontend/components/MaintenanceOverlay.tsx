"use client";

import { useEffect, useSyncExternalStore } from "react";
import { motion } from "framer-motion";
import {
  Terminal,
  ShieldCheck,
  RefreshCw,
  ArrowUpRight,
  FileSearch,
  GitBranch,
  Briefcase,
  Mic,
} from "lucide-react";

const HIRENIX_FEATURES = [
  {
    name: "Resume Analysis",
    desc: "ATS scoring & feedback",
    icon: FileSearch,
  },
  {
    name: "GitHub Insights",
    desc: "Repository & code audit",
    icon: GitBranch,
  },
  {
    name: "Job Matching",
    desc: "Skill gap & role fit",
    icon: Briefcase,
  },
  {
    name: "Mock Interviews",
    desc: "Role-tailored practice",
    icon: Mic,
  },
] as const;

const subscribeNoop = () => () => {};
const getPreviewBypassClient = () =>
  new URLSearchParams(window.location.search).get("preview") === "true";
const getPreviewBypassServer = () => false;

export function MaintenanceOverlay() {
  const isMaintenanceEnv = process.env.NEXT_PUBLIC_MAINTENANCE_MODE !== "false";
  const isPreviewBypass = useSyncExternalStore(
    subscribeNoop,
    getPreviewBypassClient,
    getPreviewBypassServer,
  );

  const isActive = isMaintenanceEnv && !isPreviewBypass;

  useEffect(() => {
    if (!isActive) return;
    const prevOverflow = document.body.style.overflow;
    document.body.style.overflow = "hidden";
    return () => {
      document.body.style.overflow = prevOverflow;
    };
  }, [isActive]);

  if (!isActive) return null;

  return (
    <div
      role="dialog"
      aria-modal="true"
      aria-labelledby="maintenance-title"
      className="fixed inset-0 z-[9999] flex items-center justify-center bg-[#0a0a0a] p-4 sm:p-6 text-zinc-100 overflow-y-auto"
    >
      {/* Subtle Architectural Hairline Grid */}
      <div
        className="fixed inset-0 bg-[linear-gradient(to_right,#18181b_1px,transparent_1px),linear-gradient(to_bottom,#18181b_1px,transparent_1px)] bg-[size:3.5rem_3.5rem] opacity-40 pointer-events-none"
        aria-hidden="true"
      />

      {/* Main Card */}
      <motion.div
        initial={{ opacity: 0, y: 12, scale: 0.99 }}
        animate={{ opacity: 1, y: 0, scale: 1 }}
        transition={{ duration: 0.35, ease: "easeOut" }}
        className="relative z-10 w-full max-w-2xl border border-zinc-800 bg-zinc-950 shadow-2xl"
      >
        {/* Corner Precision Ticks */}
        <span
          className="pointer-events-none absolute -top-px -left-px h-3 w-3 border-t-2 border-l-2 border-zinc-400"
          aria-hidden="true"
        />
        <span
          className="pointer-events-none absolute -top-px -right-px h-3 w-3 border-t-2 border-r-2 border-zinc-400"
          aria-hidden="true"
        />
        <span
          className="pointer-events-none absolute -bottom-px -left-px h-3 w-3 border-b-2 border-l-2 border-zinc-400"
          aria-hidden="true"
        />
        <span
          className="pointer-events-none absolute -bottom-px -right-px h-3 w-3 border-b-2 border-r-2 border-zinc-400"
          aria-hidden="true"
        />

        {/* Top Bar */}
        <div className="flex items-center justify-between border-b border-zinc-800 bg-zinc-900/60 px-6 py-4">
          <div className="flex items-center gap-2.5">
            <span className="flex h-7 w-7 items-center justify-center rounded border border-zinc-700 bg-zinc-950 text-zinc-200">
              <Terminal size={14} />
            </span>
            <span className="font-heading text-sm font-bold tracking-tight text-zinc-100">
              HIRENIX
            </span>
          </div>

          <span className="inline-flex items-center gap-1.5 rounded border border-amber-500/40 bg-amber-500/10 px-2.5 py-0.5 font-mono text-[11px] font-semibold text-amber-400">
            <span className="h-1.5 w-1.5 rounded-full bg-amber-400 animate-pulse" />
            Maintenance
          </span>
        </div>

        {/* Main Content */}
        <div className="p-6 sm:p-8 space-y-6">
          <div className="space-y-3">
            <h1
              id="maintenance-title"
              className="font-heading text-2xl sm:text-3xl font-bold tracking-tight text-zinc-100"
            >
              We&apos;re upgrading Hirenix.
            </h1>
            <p className="text-sm leading-relaxed text-zinc-300">
              Our platform is temporarily offline while we roll out a major
              redesign and performance update. We&apos;ll be back online
              shortly.
            </p>
          </div>

          {/* Animated Rollout Bar */}
          <div className="relative rounded border border-zinc-800 bg-zinc-900/30 p-4 space-y-3 overflow-hidden">
            <motion.div
              animate={{ x: ["-100%", "250%"] }}
              transition={{ duration: 2.6, repeat: Infinity, ease: "linear" }}
              className="pointer-events-none absolute top-0 left-0 h-0.5 w-1/3 bg-amber-400/80"
            />
            <div className="flex items-center justify-between text-xs text-zinc-300">
              <span className="font-medium">Deploying platform update</span>
              <span className="font-mono text-[11px] text-amber-400">
                In progress
              </span>
            </div>
            <div className="h-1.5 w-full overflow-hidden rounded-sm border border-zinc-800 bg-zinc-950">
              <motion.div
                initial={{ width: "45%" }}
                animate={{ width: ["60%", "72%", "65%"] }}
                transition={{
                  duration: 3.5,
                  repeat: Infinity,
                  ease: "easeInOut",
                }}
                className="h-full bg-amber-400"
              />
            </div>
          </div>

          {/* Hirenix Modules */}
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-2.5">
            {HIRENIX_FEATURES.map((item, idx) => {
              const Icon = item.icon;
              return (
                <motion.div
                  key={item.name}
                  initial={{ opacity: 0, y: 6 }}
                  animate={{ opacity: 1, y: 0 }}
                  transition={{ delay: 0.08 + idx * 0.06, duration: 0.3 }}
                  className="flex items-center gap-3 rounded border border-zinc-800 bg-zinc-900/40 px-3.5 py-2.5"
                >
                  <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded border border-zinc-800 bg-zinc-950 text-zinc-200">
                    <Icon size={15} />
                  </div>
                  <div className="min-w-0">
                    <div className="text-xs font-semibold text-zinc-100">
                      {item.name}
                    </div>
                    <div className="text-[11px] text-zinc-400">{item.desc}</div>
                  </div>
                </motion.div>
              );
            })}
          </div>

          {/* Data Safety Notice */}
          <div className="flex items-center gap-2.5 rounded border border-zinc-800/80 bg-zinc-900/25 px-4 py-3 text-xs text-zinc-300">
            <ShieldCheck size={15} className="text-emerald-400 shrink-0" />
            <span>
              Your account, saved jobs, and analysis history are completely safe
              and untouched.
            </span>
          </div>

          {/* Actions */}
          <div className="flex flex-col sm:flex-row gap-3 pt-1">
            <motion.button
              type="button"
              whileHover={{ scale: 1.01 }}
              whileTap={{ scale: 0.98 }}
              onClick={() => window.location.reload()}
              className="flex-1 inline-flex items-center justify-center gap-2 rounded border border-zinc-200 bg-zinc-100 hover:bg-white text-zinc-950 px-4 py-2.5 text-xs font-semibold transition-colors cursor-pointer"
            >
              <RefreshCw size={13} />
              Check Again
            </motion.button>

            <a
              href="https://github.com/SudoAnirudh/Hirenix"
              target="_blank"
              rel="noopener noreferrer"
              className="inline-flex items-center justify-center gap-1.5 rounded border border-zinc-800 bg-zinc-950 hover:border-zinc-600 text-zinc-300 hover:text-zinc-100 px-4 py-2.5 text-xs transition-colors"
            >
              <span>Follow Updates</span>
              <ArrowUpRight size={13} />
            </a>
          </div>
        </div>
      </motion.div>
    </div>
  );
}
