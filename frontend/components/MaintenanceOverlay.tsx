"use client";

import { useEffect, useSyncExternalStore } from "react";
import { motion } from "framer-motion";
import { RefreshCw, ShieldCheck } from "lucide-react";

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
      className="fixed inset-0 z-[9999] flex flex-col justify-between bg-[#0a0a0a] text-zinc-100 overflow-y-auto"
    >
      {/* Subtle Dot-Matrix Canvas */}
      <div
        className="fixed inset-0 bg-[radial-gradient(#27272a_1px,transparent_1px)] [background-size:24px_24px] opacity-35 pointer-events-none"
        aria-hidden="true"
      />

      {/* Top Header Strip */}
      <motion.header
        initial={{ opacity: 0, y: -10 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.4, ease: "easeOut" }}
        className="relative z-10 w-full border-b border-zinc-800/80 px-6 sm:px-10 py-5 flex items-center justify-between"
      >
        <span className="font-heading text-base font-bold tracking-tight text-zinc-100">
          HIRENIX
        </span>

        <div className="inline-flex items-center gap-2 rounded-full border border-zinc-800 bg-zinc-950 px-3 py-1 text-xs text-zinc-300">
          <span className="relative flex h-2 w-2">
            <motion.span
              animate={{ scale: [1, 2.2, 1], opacity: [0.75, 0, 0.75] }}
              transition={{ duration: 2, repeat: Infinity, ease: "easeInOut" }}
              className="absolute inline-flex h-full w-full rounded-full bg-amber-400"
            />
            <span className="relative inline-flex h-2 w-2 rounded-full bg-amber-400" />
          </span>
          <span>Maintenance</span>
        </div>
      </motion.header>

      {/* Center Editorial Split */}
      <main className="relative z-10 flex-1 flex items-center justify-center px-6 sm:px-10 py-10">
        <div className="w-full max-w-5xl grid grid-cols-1 md:grid-cols-12 gap-10 md:gap-12 items-center">
          {/* Left: Developer Illustration with Diegetic Animations */}
          <motion.div
            initial={{ opacity: 0, scale: 0.96 }}
            animate={{ opacity: 1, scale: 1 }}
            transition={{ duration: 0.5, ease: "easeOut" }}
            className="md:col-span-6 flex items-center justify-center"
          >
            <motion.div
              animate={{ y: [0, -6, 0] }}
              transition={{
                duration: 4.5,
                repeat: Infinity,
                ease: "easeInOut",
              }}
              className="relative w-full max-w-[340px] sm:max-w-[380px]"
            >
              {/* Subtle Thinking Pulse Over the { } Bubble */}
              <motion.div
                animate={{
                  opacity: [0.15, 0.55, 0.15],
                  scale: [0.95, 1.08, 0.95],
                }}
                transition={{
                  duration: 2.6,
                  repeat: Infinity,
                  ease: "easeInOut",
                }}
                className="pointer-events-none absolute top-[17%] left-[41%] h-14 w-16 rounded-xl bg-amber-400/15 blur-lg"
                aria-hidden="true"
              />

              {/* Subtle Typing Screen Flicker Over the Laptop Area */}
              <motion.div
                animate={{
                  opacity: [0.15, 0.45, 0.25, 0.5, 0.15],
                }}
                transition={{
                  duration: 2.2,
                  repeat: Infinity,
                  ease: "easeInOut",
                }}
                className="pointer-events-none absolute top-[48%] left-[33%] h-16 w-20 rounded-full bg-amber-400/20 blur-xl"
                aria-hidden="true"
              />

              {/* Subtle Thinking Pulse Over the { } Bubble */}
              <motion.div
                animate={{
                  opacity: [0.15, 0.55, 0.15],
                  scale: [0.95, 1.08, 0.95],
                }}
                transition={{
                  duration: 2.6,
                  repeat: Infinity,
                  ease: "easeInOut",
                }}
                className="pointer-events-none absolute top-[17%] left-[41%] h-14 w-16 rounded-xl bg-amber-400/15 blur-lg"
                aria-hidden="true"
              />

              {/* Subtle Typing Screen Flicker Over the Laptop Area */}
              <motion.div
                animate={{
                  opacity: [0.15, 0.45, 0.25, 0.5, 0.15],
                }}
                transition={{
                  duration: 2.2,
                  repeat: Infinity,
                  ease: "easeInOut",
                }}
                className="pointer-events-none absolute top-[48%] left-[33%] h-16 w-20 rounded-full bg-amber-400/20 blur-xl"
                aria-hidden="true"
              />

              {/* eslint-disable-next-line @next/next/no-img-element */}
              <img
                src="/maintenance-dev.jpg"
                alt="Developer thinking and coding on a laptop"
                className="relative z-10 w-full h-auto rounded-2xl mix-blend-lighten select-none pointer-events-none"
              />
            </motion.div>
          </motion.div>

          {/* Right: Editorial Copy & Action */}
          <div className="md:col-span-6 space-y-6 text-center md:text-left">
            <motion.div
              initial={{ opacity: 0, y: 14 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ duration: 0.45, delay: 0.1 }}
              className="space-y-3"
            >
              <p className="text-xs font-medium uppercase tracking-widest text-amber-400">
                Scheduled Maintenance
              </p>
              <h1
                id="maintenance-title"
                className="font-heading text-3xl sm:text-5xl font-bold tracking-tight text-zinc-100 leading-[1.1]"
              >
                We&apos;ll be back shortly.
              </h1>
            </motion.div>

            <motion.p
              initial={{ opacity: 0, y: 14 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ duration: 0.45, delay: 0.2 }}
              className="text-sm sm:text-base leading-relaxed text-zinc-400 max-w-lg mx-auto md:mx-0"
            >
              Hirenix is currently offline while we roll out a platform update.
              Thank you for your patience while we finish up.
            </motion.p>

            <motion.div
              initial={{ opacity: 0, y: 12 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ duration: 0.45, delay: 0.28 }}
              className="inline-flex items-center gap-2.5 rounded-lg border border-zinc-800 bg-zinc-900/40 px-4 py-2.5 text-xs text-zinc-300"
            >
              <ShieldCheck size={15} className="text-emerald-400 shrink-0" />
              <span>
                Your account, saved jobs, and history are completely safe.
              </span>
            </motion.div>

            <motion.div
              initial={{ opacity: 0, y: 12 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ duration: 0.45, delay: 0.35 }}
              className="pt-2 flex justify-center md:justify-start"
            >
              <motion.button
                type="button"
                whileHover={{ scale: 1.02 }}
                whileTap={{ scale: 0.97 }}
                onClick={() => window.location.reload()}
                className="w-full sm:w-auto inline-flex items-center justify-center gap-2 rounded-lg bg-zinc-100 hover:bg-white text-zinc-950 px-6 py-2.5 text-xs font-semibold transition-colors cursor-pointer"
              >
                <RefreshCw size={13} />
                Refresh Page
              </motion.button>
            </motion.div>
          </div>
        </div>
      </main>

      {/* Bottom Footer Strip */}
      <footer className="relative z-10 w-full border-t border-zinc-800/80 px-6 sm:px-10 py-4 flex items-center justify-between text-xs text-zinc-500">
        <span>© {new Date().getFullYear()} Hirenix</span>
        <span>Returning soon</span>
      </footer>
    </div>
  );
}
