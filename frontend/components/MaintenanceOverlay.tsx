"use client";

import { useEffect, useState, useSyncExternalStore } from "react";
import { motion } from "framer-motion";
import { RefreshCw, ShieldCheck } from "lucide-react";

const CODE_LINES = [
  "const app = await hirenix.upgrade();",
  "await verifyAllRoutes();",
  'return { status: "ready" };',
];

const FULL_CODE = CODE_LINES.join("\n");

const subscribeNoop = () => () => {};
const getPreviewBypassClient = () =>
  new URLSearchParams(window.location.search).get("preview") === "true";
const getPreviewBypassServer = () => false;

function renderHighlightedLine(line: string, isLastVisible: boolean) {
  // Simple deterministic token highlighting without external dependencies
  const tokens = line.split(
    /(\bconst\b|\bawait\b|\breturn\b|"ready"|hirenix|verifyAllRoutes|upgrade)/g,
  );
  return (
    <>
      {tokens.map((part, idx) => {
        if (part === "const" || part === "await" || part === "return") {
          return (
            <span key={idx} className="text-amber-400">
              {part}
            </span>
          );
        }
        if (part === '"ready"') {
          return (
            <span key={idx} className="text-emerald-400">
              {part}
            </span>
          );
        }
        if (
          part === "hirenix" ||
          part === "verifyAllRoutes" ||
          part === "upgrade"
        ) {
          return (
            <span key={idx} className="text-zinc-100 font-semibold">
              {part}
            </span>
          );
        }
        return (
          <span key={idx} className="text-zinc-400">
            {part}
          </span>
        );
      })}
      {isLastVisible && (
        <motion.span
          animate={{ opacity: [1, 0, 1] }}
          transition={{ duration: 0.75, repeat: Infinity, ease: "linear" }}
          className="ml-0.5 inline-block h-3.5 w-1.5 align-middle bg-amber-400"
        />
      )}
    </>
  );
}

export function MaintenanceOverlay() {
  const isMaintenanceEnv = process.env.NEXT_PUBLIC_MAINTENANCE_MODE !== "false";
  const isPreviewBypass = useSyncExternalStore(
    subscribeNoop,
    getPreviewBypassClient,
    getPreviewBypassServer,
  );

  const isActive = isMaintenanceEnv && !isPreviewBypass;
  const [charCount, setCharCount] = useState(0);

  useEffect(() => {
    if (!isActive) return;
    const prevOverflow = document.body.style.overflow;
    document.body.style.overflow = "hidden";
    return () => {
      document.body.style.overflow = prevOverflow;
    };
  }, [isActive]);

  useEffect(() => {
    if (!isActive) return;
    let timeoutId: ReturnType<typeof setTimeout>;
    if (charCount < FULL_CODE.length) {
      timeoutId = setTimeout(() => setCharCount((c) => c + 1), 42);
    } else {
      timeoutId = setTimeout(() => setCharCount(0), 2200);
    }
    return () => clearTimeout(timeoutId);
  }, [isActive, charCount]);

  if (!isActive) return null;

  const visibleText = FULL_CODE.slice(0, charCount);
  const visibleLines = visibleText.split("\n");
  const isBuildComplete = charCount >= FULL_CODE.length;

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
          {/* Left: Developer Illustration + Overlapping Typewriter Code Editor */}
          <motion.div
            initial={{ opacity: 0, y: 14 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.5, ease: "easeOut" }}
            className="md:col-span-6 flex flex-col items-center"
          >
            <motion.div
              animate={{ y: [0, -5, 0] }}
              transition={{
                duration: 4.5,
                repeat: Infinity,
                ease: "easeInOut",
              }}
              className="w-full max-w-[300px] sm:max-w-[320px] -mb-8 relative z-0"
            >
              {/* eslint-disable-next-line @next/next/no-img-element */}
              <img
                src="/maintenance-dev.jpg"
                alt="Developer thinking and coding on a laptop"
                className="w-full h-auto rounded-2xl mix-blend-lighten select-none pointer-events-none"
              />
            </motion.div>

            {/* Overlapping Real Typewriter Editor */}
            <div className="relative z-10 w-full max-w-sm rounded-xl border border-zinc-800 bg-zinc-950/95 backdrop-blur-md overflow-hidden shadow-2xl">
              <div className="flex items-center justify-between border-b border-zinc-800 bg-zinc-900/75 px-3.5 py-2.5">
                <div className="flex items-center gap-2 font-mono text-[11px] text-zinc-200">
                  <span className="text-amber-400">&lt;/&gt;</span>
                  <span>hirenix.tsx</span>
                </div>
                <span className="font-mono text-[10px] text-zinc-500">
                  branch: main
                </span>
              </div>

              <div className="p-4 space-y-1.5 font-mono text-xs min-h-[92px]">
                {CODE_LINES.map((_, idx) => {
                  const lineText = visibleLines[idx] ?? "";
                  const showLine = idx < visibleLines.length;
                  const isLastVisible = idx === visibleLines.length - 1;
                  return (
                    <div
                      key={idx}
                      className="flex items-center gap-3 min-h-[20px]"
                    >
                      <span className="text-[10px] text-zinc-600 select-none w-4 shrink-0">
                        0{idx + 1}
                      </span>
                      <div className="truncate">
                        {showLine
                          ? renderHighlightedLine(lineText, isLastVisible)
                          : null}
                      </div>
                    </div>
                  );
                })}
              </div>

              <div className="border-t border-zinc-800 bg-zinc-900/40 px-4 py-2 font-mono text-[11px] flex items-center justify-between">
                <span
                  className={
                    isBuildComplete ? "text-emerald-400" : "text-amber-400"
                  }
                >
                  {isBuildComplete
                    ? "✓ checks passing"
                    : "$ compiling update..."}
                </span>
                <span className="text-[10px] text-zinc-500">live</span>
              </div>
            </div>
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
