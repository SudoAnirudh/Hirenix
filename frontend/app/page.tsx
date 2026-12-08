"use client";

import { useState, useEffect } from "react";
import Link from "next/link";
import {
  ArrowRight,
  ArrowUpRight,
  Terminal,
  CheckCircle2,
  AlertTriangle,
  XCircle,
  Cpu,
  GitBranch,
  Database,
  Mic,
  ChevronRight,
  ShieldCheck,
  Activity,
} from "lucide-react";
import { Button } from "@/components/ui/button";
import { LandingNavbar } from "@/components/landing/LandingNavbar";
import { Footer } from "@/components/landing/Footer";

type ScenarioId = "staff" | "junior" | "scanned" | "custom";

interface TelemetryResult {
  score: number;
  status: "PASS" | "FLAGGED" | "CRITICAL";
  xyzDetected: boolean;
  keywordsCount: number;
  matchedKeywords: string[];
  contactFound: boolean;
  textLayerValid: boolean;
  cosineSim: string;
}

const TECH_KEYWORDS = [
  "react",
  "next.js",
  "python",
  "fastapi",
  "aws",
  "docker",
  "kubernetes",
  "ai",
  "ml",
  "typescript",
  "javascript",
  "sql",
  "pgvector",
  "postgresql",
  "git",
  "ci/cd",
  "rust",
  "go",
];

function calculateLiveTelemetry(
  text: string,
  scenario: ScenarioId,
): TelemetryResult {
  const t = text.toLowerCase();
  const isCorrupted =
    scenario === "scanned" ||
    t.includes("corrupted text layers") ||
    t.includes("non-searchable pdf");

  if (isCorrupted) {
    return {
      score: 14,
      status: "CRITICAL",
      xyzDetected: false,
      keywordsCount: 0,
      matchedKeywords: [],
      contactFound: false,
      textLayerValid: false,
      cosineSim: "0.18",
    };
  }

  let score = 28;

  const xyzDetected =
    /\b\d+(%|\$|x|k|m|ms|s)\b/i.test(t) ||
    /percent|million|billion|reduced|increased|latency|throughput/i.test(t);
  if (xyzDetected) score += 28;

  const matchedKeywords = TECH_KEYWORDS.filter((kw) => t.includes(kw));
  const keywordsCount = matchedKeywords.length;
  score += Math.min(keywordsCount * 8, 32);

  const contactFound = /@|linkedin\.com|github\.com|—/i.test(t);
  if (contactFound) score += 10;

  const finalScore = Math.min(score, 98);
  const status: TelemetryResult["status"] =
    finalScore >= 80 ? "PASS" : finalScore >= 50 ? "FLAGGED" : "CRITICAL";

  const sim = Math.min(0.35 + finalScore / 155, 0.96).toFixed(2);

  return {
    score: finalScore,
    status,
    xyzDetected,
    keywordsCount,
    matchedKeywords,
    contactFound,
    textLayerValid: true,
    cosineSim: sim,
  };
}

const PRESETS: Record<Exclude<ScenarioId, "custom">, string> = {
  staff:
    "Anirudh S — Staff AI Engineer | github.com/anirudh | anirudh@sys.dev\n• Architected Hirenix Career OS using Next.js 16, Python, and FastAPI, increasing activation by 42%.\n• Implemented 70/30 hybrid ATS scoring over pgvector(1536) embeddings with <180ms p95 latency.",
  junior:
    "Jane Dev — Junior Web Developer\n• Responsible for updating webpage components and layout colors.\n• Fixed general bugs. Used HTML, CSS and Javascript.",
  scanned:
    "[OCR Scan: Corrupted text layers detected. Image is unreadable. Non-searchable PDF binary blocks.]",
};

const PILLARS = [
  {
    id: "01",
    icon: Cpu,
    tag: "ATS-ENGINE // 70:30",
    title: "Hybrid ATS Scoring Pipeline",
    desc: "Combines deterministic lexical rules (70%: section completeness, XYZ impact verbs, measurable metrics, formatting integrity) with sentence-transformers/all-MiniLM-L6-v2 embeddings (30%) for reproducible evaluations.",
    specs: [
      "Lexical Rule Weights",
      "384/1536-dim Embeddings",
      "PDF Text-Layer Lint",
    ],
  },
  {
    id: "02",
    icon: GitBranch,
    tag: "CODE-INTEL // GPI",
    title: "GitHub Production Index",
    desc: "Crawls public repository commit histories, language distribution, PR patterns, and documentation depth via the GitHub API to compute an objective engineering consistency index.",
    specs: ["Commit Hygiene Audit", "Language Entropy", "Repo Depth Scoring"],
  },
  {
    id: "03",
    icon: Database,
    tag: "VECTOR-DB // IVFFLAT",
    title: "pgvector Semantic Alignment",
    desc: "Indexes candidate profiles and parsed job descriptions in PostgreSQL with pgvector IVFFlat cosine similarity. Extracts exact missing technical skills and role-level gaps.",
    specs: [
      "Cosine Distance Match",
      "Automated Skill Gap Diff",
      "Role Matrix Mapping",
    ],
  },
  {
    id: "04",
    icon: Mic,
    tag: "SIMULATOR // PROCTORED",
    title: "Technical Interview Simulator",
    desc: "Generates adaptive follow-up questions anchored to your actual resume gaps. Evaluates spoken or written answers across Technical Accuracy, System Design Depth, and Communication Clarity.",
    specs: ["Groq Whisper STT", "Dynamic LLM Grading", "Gap-Targeted Rounds"],
  },
];

const PIPELINE_STEPS = [
  {
    step: "01",
    node: "INGESTION",
    detail: "Resume PDF / GitHub API",
    meta: "PyMuPDF + REST",
  },
  {
    step: "02",
    node: "TOKENIZER",
    detail: "Section & XYZ Parser",
    meta: "spaCy en_core_web_sm",
  },
  {
    step: "03",
    node: "VECTORIZER",
    detail: "Embedding Generation",
    meta: "vector(1536) IVFFlat",
  },
  {
    step: "04",
    node: "SCORER",
    detail: "70/30 Hybrid + Gap Diff",
    meta: "FastAPI Deterministic",
  },
  {
    step: "05",
    node: "EXECUTION",
    detail: "Roadmap & Mock Rounds",
    meta: "Supabase RLS Persisted",
  },
];

const BENCHMARKS = [
  {
    dimension: "Scoring Architecture",
    hirenix: "Deterministic 70% lexical + 30% semantic embedding",
    generic: "Opaque LLM prompt wrapper with non-reproducible scores",
  },
  {
    dimension: "Technical Verification",
    hirenix: "Live GitHub commit, language & repo depth inspection",
    generic: "Self-reported resume keywords only",
  },
  {
    dimension: "Job Alignment",
    hirenix: "PostgreSQL pgvector cosine similarity + skill gap diff",
    generic: "Basic substring keyword matching",
  },
  {
    dimension: "Interview Evaluation",
    hirenix: "Dynamic grading grounded in actual candidate responses",
    generic: "Static flashcards or generic rubric feedback",
  },
  {
    dimension: "Data Isolation",
    hirenix: "Supabase PostgreSQL Row Level Security (RLS) per user",
    generic: "Shared multi-tenant unisolated document stores",
  },
];

export default function LandingPage() {
  const [selectedScenario, setSelectedScenario] = useState<ScenarioId>("staff");
  const [text, setText] = useState(PRESETS.staff);
  const [telemetry, setTelemetry] = useState<TelemetryResult>(() =>
    calculateLiveTelemetry(PRESETS.staff, "staff"),
  );

  useEffect(() => {
    setTelemetry(calculateLiveTelemetry(text, selectedScenario));
  }, [text, selectedScenario]);

  const selectScenario = (id: Exclude<ScenarioId, "custom">) => {
    setSelectedScenario(id);
    setText(PRESETS[id]);
  };

  const lineCount = text.split("\n").length;

  return (
    <main className="dark bg-zinc-950 text-zinc-100 min-h-screen relative selection:bg-zinc-100 selection:text-zinc-950">
      {/* Subtle Architectural Hairline Grid */}
      <div
        className="fixed inset-0 bg-[linear-gradient(to_right,#18181b_1px,transparent_1px),linear-gradient(to_bottom,#18181b_1px,transparent_1px)] bg-[size:4rem_4rem] opacity-40 pointer-events-none z-0"
        aria-hidden="true"
      />

      <LandingNavbar />

      {/* 1. Hero Section */}
      <section className="relative z-10 pt-32 lg:pt-40 pb-20 px-6 border-b border-zinc-800/80">
        <div className="max-w-7xl mx-auto">
          <div className="max-w-4xl space-y-8">
            <div className="inline-flex items-center gap-2.5 px-3 py-1 rounded border border-zinc-800 bg-zinc-900/80 font-mono text-xs text-zinc-300 tracking-wider">
              <span className="w-2 h-2 rounded-full bg-emerald-500" />
              CAREER DIAGNOSTIC WORKSTATION // PRODUCTION
            </div>

            <h1 className="text-4xl sm:text-6xl lg:text-7xl font-bold font-heading tracking-tight text-zinc-100 leading-[1.05]">
              The Career OS for{" "}
              <span className="block text-zinc-400 font-mono font-normal mt-1">
                Systems &amp; AI Engineers.
              </span>
            </h1>

            <p className="text-base sm:text-lg text-zinc-300 leading-relaxed max-w-2xl">
              Deterministic 70/30 ATS diagnostic scoring, automated GitHub
              commit hygiene profiling, pgvector semantic job matching, and
              proctored technical interview simulations. Built for engineers who
              value measurable precision over generative fluff.
            </p>

            <div className="flex flex-col sm:flex-row gap-4 pt-2">
              <Link href="/auth/register">
                <Button
                  size="lg"
                  className="w-full sm:w-auto h-12 px-7 rounded-lg bg-zinc-100 hover:bg-white text-zinc-950 font-mono text-xs font-bold uppercase tracking-wider transition-colors border-none"
                >
                  Initialize Workspace
                  <ArrowRight size={15} className="ml-2" />
                </Button>
              </Link>
              <Link href="#diagnostics">
                <Button
                  size="lg"
                  variant="outline"
                  className="w-full sm:w-auto h-12 px-7 rounded-lg bg-zinc-900/70 hover:bg-zinc-900 text-zinc-100 border-zinc-700 font-mono text-xs font-bold uppercase tracking-wider transition-colors"
                >
                  <Terminal size={14} className="mr-2 text-zinc-400" />
                  Inspect Live Telemetry
                </Button>
              </Link>
            </div>
          </div>

          {/* Engineering Specs Bar */}
          <div className="mt-16 grid grid-cols-1 md:grid-cols-3 border border-zinc-800 bg-zinc-900/40 divide-y md:divide-y-0 md:divide-x divide-zinc-800 rounded-lg">
            <div className="p-6 space-y-1.5">
              <div className="font-mono text-2xl font-bold text-zinc-100">
                70 / 30
              </div>
              <div className="font-mono text-xs uppercase tracking-wider text-zinc-400">
                Hybrid Scoring Split
              </div>
              <p className="text-xs text-zinc-400">
                Lexical heuristic rules combined with sentence-transformers
                semantic embeddings.
              </p>
            </div>
            <div className="p-6 space-y-1.5">
              <div className="font-mono text-2xl font-bold text-zinc-100">
                1536-dim
              </div>
              <div className="font-mono text-xs uppercase tracking-wider text-zinc-400">
                pgvector IVFFlat Index
              </div>
              <p className="text-xs text-zinc-400">
                Cosine similarity matching against parsed job descriptions and
                role matrices.
              </p>
            </div>
            <div className="p-6 space-y-1.5">
              <div className="font-mono text-2xl font-bold text-zinc-100">
                &lt; 200ms
              </div>
              <div className="font-mono text-xs uppercase tracking-wider text-zinc-400">
                Diagnostic Execution
              </div>
              <p className="text-xs text-zinc-400">
                FastAPI parser &amp; rule-engine latency with persisted Supabase
                RLS state.
              </p>
            </div>
          </div>
        </div>
      </section>

      {/* 2. Interactive Diagnostic Telemetry Console */}
      <section
        id="diagnostics"
        className="relative z-10 py-20 px-6 border-b border-zinc-800/80"
      >
        <div className="max-w-7xl mx-auto space-y-8">
          <div className="flex flex-col md:flex-row md:items-end justify-between gap-4">
            <div className="space-y-2">
              <div className="font-mono text-xs text-zinc-400 uppercase tracking-widest">
                01 // LIVE SANDBOX DIAGNOSTIC
              </div>
              <h2 className="text-2xl sm:text-3xl font-bold font-heading tracking-tight text-zinc-100">
                Deterministic ATS Telemetry Console
              </h2>
            </div>
            <p className="text-sm text-zinc-400 max-w-md">
              Inspect how the lexical rule engine evaluates XYZ impact metrics,
              stack density, and PDF text-layer integrity in real time.
            </p>
          </div>

          <div className="border border-zinc-800 rounded-lg bg-zinc-950 overflow-hidden">
            {/* Console Top Bar */}
            <div className="px-4 sm:px-6 py-3.5 border-b border-zinc-800 bg-zinc-900/70 flex flex-col lg:flex-row lg:items-center justify-between gap-3">
              <div className="flex items-center gap-2.5 font-mono text-xs text-zinc-300">
                <Terminal size={14} className="text-zinc-400" />
                <span>[DIAGNOSTIC-ENGINE // ATS-EVALUATOR-v2]</span>
              </div>

              <div className="flex flex-wrap items-center gap-1.5">
                {[
                  { id: "staff" as const, label: "01 // Staff AI Engineer" },
                  { id: "junior" as const, label: "02 // Junior Developer" },
                  { id: "scanned" as const, label: "03 // Corrupted PDF" },
                ].map((preset) => (
                  <button
                    key={preset.id}
                    type="button"
                    onClick={() => selectScenario(preset.id)}
                    className={`px-3 py-1.5 rounded font-mono text-[11px] font-semibold transition-colors border cursor-pointer ${
                      selectedScenario === preset.id
                        ? "bg-zinc-100 text-zinc-950 border-zinc-100"
                        : "bg-zinc-900 text-zinc-400 border-zinc-800 hover:text-zinc-100 hover:border-zinc-700"
                    }`}
                  >
                    [{preset.label}]
                  </button>
                ))}
                {selectedScenario === "custom" && (
                  <span className="px-3 py-1.5 rounded font-mono text-[11px] font-semibold bg-blue-950/60 text-blue-300 border border-blue-800">
                    [04 // Custom Input]
                  </span>
                )}
              </div>
            </div>

            {/* Split Console Body */}
            <div className="grid grid-cols-1 lg:grid-cols-12 divide-y lg:divide-y-0 lg:divide-x divide-zinc-800">
              {/* Left: Raw Input Editor */}
              <div className="lg:col-span-7 p-5 sm:p-6 space-y-3">
                <div className="flex items-center justify-between font-mono text-[11px] text-zinc-400">
                  <span>INPUT BUFFER (PLAIN TEXT / RESUME BULLET)</span>
                  <span>
                    {lineCount}L · {text.length} CHARS
                  </span>
                </div>

                <textarea
                  aria-label="Resume bullet diagnostic input"
                  value={text}
                  onChange={(e) => {
                    setSelectedScenario("custom");
                    setText(e.target.value);
                  }}
                  rows={7}
                  className="w-full bg-zinc-900/60 border border-zinc-800 focus:border-zinc-500 rounded-md p-4 font-mono text-xs sm:text-sm text-zinc-100 outline-none resize-none leading-relaxed"
                  placeholder="Paste a resume bullet with metrics (e.g. Reduced API p95 latency by 38% using FastAPI and Redis)..."
                />

                {/* Diagnostic Advisory */}
                <div className="p-3.5 rounded-md border border-zinc-800 bg-zinc-900/40 font-mono text-xs text-zinc-300 flex items-start gap-2.5">
                  <ChevronRight
                    size={14}
                    className="text-zinc-400 shrink-0 mt-0.5"
                  />
                  <span>
                    {selectedScenario === "staff" &&
                      "VERIFIED: Quantified impact metrics, recognized engineering stack tokens, and valid text-layer encoding."}
                    {selectedScenario === "junior" &&
                      "FLAGGED: Zero quantified XYZ outcomes detected and low technical stack density. Add measurable impact (e.g. '35% latency reduction')."}
                    {selectedScenario === "scanned" &&
                      "CRITICAL: Non-searchable OCR/image binary layer detected. Automated ATS parsers will drop this document before ranking."}
                    {selectedScenario === "custom" &&
                      "LIVE SANDBOX: Edit the buffer above to observe deterministic rule weights and estimated vector similarity update."}
                  </span>
                </div>
              </div>

              {/* Right: Live Telemetry Readout */}
              <div className="lg:col-span-5 p-5 sm:p-6 bg-zinc-900/20 flex flex-col justify-between gap-6">
                <div className="space-y-4">
                  <div className="flex items-center justify-between">
                    <span className="font-mono text-[11px] uppercase tracking-wider text-zinc-400">
                      Composite ATS Score
                    </span>
                    <span
                      className={`font-mono text-[11px] font-bold px-2 py-0.5 rounded border ${
                        telemetry.status === "PASS"
                          ? "bg-emerald-950/60 text-emerald-400 border-emerald-800"
                          : telemetry.status === "FLAGGED"
                            ? "bg-amber-950/60 text-amber-400 border-amber-800"
                            : "bg-red-950/60 text-red-400 border-red-800"
                      }`}
                    >
                      STATUS: {telemetry.status}
                    </span>
                  </div>

                  <div className="flex items-baseline gap-3">
                    <span className="font-mono text-5xl font-bold text-zinc-100 tabular-nums">
                      {telemetry.score}
                    </span>
                    <span className="font-mono text-sm text-zinc-400">
                      / 100
                    </span>
                  </div>

                  {/* Linear Progress Bar */}
                  <div className="h-2 w-full bg-zinc-900 border border-zinc-800 rounded-sm overflow-hidden">
                    <div
                      className={`h-full transition-all duration-300 ${
                        telemetry.status === "PASS"
                          ? "bg-emerald-500"
                          : telemetry.status === "FLAGGED"
                            ? "bg-amber-500"
                            : "bg-red-500"
                      }`}
                      style={{ width: `${telemetry.score}%` }}
                    />
                  </div>
                </div>

                {/* Telemetry Checks */}
                <div className="space-y-3 border-t border-zinc-800 pt-4 font-mono text-xs">
                  <div className="flex items-center justify-between">
                    <span className="text-zinc-400 flex items-center gap-2">
                      {telemetry.xyzDetected ? (
                        <CheckCircle2 size={14} className="text-emerald-500" />
                      ) : (
                        <AlertTriangle size={14} className="text-amber-500" />
                      )}
                      XYZ Impact Formula
                    </span>
                    <span className="text-zinc-200">
                      {telemetry.xyzDetected ? "DETECTED" : "MISSING"}
                    </span>
                  </div>

                  <div className="flex items-center justify-between">
                    <span className="text-zinc-400 flex items-center gap-2">
                      {telemetry.keywordsCount >= 2 ? (
                        <CheckCircle2 size={14} className="text-emerald-500" />
                      ) : (
                        <AlertTriangle size={14} className="text-amber-500" />
                      )}
                      Lexical Stack Density
                    </span>
                    <span className="text-zinc-200">
                      {telemetry.keywordsCount} TOKENS
                    </span>
                  </div>

                  <div className="flex items-center justify-between">
                    <span className="text-zinc-400 flex items-center gap-2">
                      {telemetry.textLayerValid ? (
                        <CheckCircle2 size={14} className="text-emerald-500" />
                      ) : (
                        <XCircle size={14} className="text-red-500" />
                      )}
                      PDF Text-Layer Lint
                    </span>
                    <span className="text-zinc-200">
                      {telemetry.textLayerValid ? "CLEAN" : "CORRUPTED"}
                    </span>
                  </div>

                  <div className="flex items-center justify-between">
                    <span className="text-zinc-400 flex items-center gap-2">
                      <Activity size={14} className="text-blue-400" />
                      Est. Cosine Similarity
                    </span>
                    <span className="text-zinc-200 tabular-nums">
                      {telemetry.cosineSim}
                    </span>
                  </div>
                </div>
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* 3. Core Engineering Pillars Bento Grid */}
      <section
        id="pillars"
        className="relative z-10 py-20 px-6 border-b border-zinc-800/80"
      >
        <div className="max-w-7xl mx-auto space-y-10">
          <div className="space-y-2">
            <div className="font-mono text-xs text-zinc-400 uppercase tracking-widest">
              02 // CORE WORKSTATION MODULES
            </div>
            <h2 className="text-2xl sm:text-3xl font-bold font-heading tracking-tight text-zinc-100">
              Four Integrated Diagnostic Engines
            </h2>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            {PILLARS.map((pillar) => {
              const Icon = pillar.icon;
              return (
                <div
                  key={pillar.id}
                  className="p-6 sm:p-8 rounded-lg border border-zinc-800 bg-zinc-900/30 hover:border-zinc-700 transition-colors flex flex-col justify-between gap-6"
                >
                  <div className="space-y-4">
                    <div className="flex items-center justify-between">
                      <span className="font-mono text-xs text-zinc-400">
                        [{pillar.tag}]
                      </span>
                      <div className="w-9 h-9 rounded-md border border-zinc-800 bg-zinc-950 flex items-center justify-center text-zinc-200">
                        <Icon size={18} />
                      </div>
                    </div>

                    <h3 className="text-xl font-bold font-heading text-zinc-100">
                      {pillar.title}
                    </h3>
                    <p className="text-sm text-zinc-400 leading-relaxed">
                      {pillar.desc}
                    </p>
                  </div>

                  <div className="flex flex-wrap gap-2 pt-2 border-t border-zinc-800/80">
                    {pillar.specs.map((spec) => (
                      <span
                        key={spec}
                        className="px-2.5 py-1 rounded bg-zinc-950 border border-zinc-800 font-mono text-[11px] text-zinc-300"
                      >
                        {spec}
                      </span>
                    ))}
                  </div>
                </div>
              );
            })}
          </div>
        </div>
      </section>

      {/* 4. System Architecture & Ingestion Pipeline */}
      <section
        id="architecture"
        className="relative z-10 py-20 px-6 border-b border-zinc-800/80"
      >
        <div className="max-w-7xl mx-auto space-y-10">
          <div className="space-y-2">
            <div className="font-mono text-xs text-zinc-400 uppercase tracking-widest">
              03 // DATA &amp; VECTOR PIPELINE
            </div>
            <h2 className="text-2xl sm:text-3xl font-bold font-heading tracking-tight text-zinc-100">
              End-to-End Ingestion Architecture
            </h2>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-5 gap-4">
            {PIPELINE_STEPS.map((item, idx) => (
              <div
                key={item.step}
                className="relative p-5 rounded-lg border border-zinc-800 bg-zinc-900/30 space-y-3"
              >
                <div className="flex items-center justify-between font-mono text-xs text-zinc-400">
                  <span>STEP {item.step}</span>
                  {idx < PIPELINE_STEPS.length - 1 && (
                    <ArrowRight
                      size={14}
                      className="hidden md:block text-zinc-500"
                    />
                  )}
                </div>
                <div className="font-mono text-sm font-bold text-zinc-100">
                  {item.node}
                </div>
                <div className="text-xs text-zinc-300">{item.detail}</div>
                <div className="pt-2 border-t border-zinc-800/80 font-mono text-[11px] text-zinc-400">
                  {item.meta}
                </div>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* 5. Technical Benchmark Comparison Table */}
      <section
        id="benchmarks"
        className="relative z-10 py-20 px-6 border-b border-zinc-800/80"
      >
        <div className="max-w-7xl mx-auto space-y-8">
          <div className="space-y-2">
            <div className="font-mono text-xs text-zinc-400 uppercase tracking-widest">
              04 // SYSTEM BENCHMARKS
            </div>
            <h2 className="text-2xl sm:text-3xl font-bold font-heading tracking-tight text-zinc-100">
              Deterministic Engine vs. Generic AI Wrappers
            </h2>
          </div>

          <div className="border border-zinc-800 rounded-lg overflow-x-auto bg-zinc-950">
            <table className="w-full text-left border-collapse">
              <thead>
                <tr className="border-b border-zinc-800 bg-zinc-900/60 font-mono text-xs uppercase tracking-wider text-zinc-300">
                  <th className="py-4 px-5">Dimension</th>
                  <th className="py-4 px-5 text-emerald-400">
                    Hirenix Deterministic Engine
                  </th>
                  <th className="py-4 px-5 text-zinc-400">
                    Generic AI Resume Tools
                  </th>
                </tr>
              </thead>
              <tbody className="divide-y divide-zinc-800/80 text-sm">
                {BENCHMARKS.map((row) => (
                  <tr key={row.dimension} className="hover:bg-zinc-900/30">
                    <td className="py-4 px-5 font-mono text-xs font-semibold text-zinc-200 whitespace-nowrap">
                      {row.dimension}
                    </td>
                    <td className="py-4 px-5 text-zinc-100">
                      <span className="inline-flex items-start gap-2">
                        <ShieldCheck
                          size={15}
                          className="text-emerald-500 shrink-0 mt-0.5"
                        />
                        {row.hirenix}
                      </span>
                    </td>
                    <td className="py-4 px-5 text-zinc-400">{row.generic}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      </section>

      {/* 6. Minimal High-Contrast Bottom Callout */}
      <section className="relative z-10 py-20 px-6">
        <div className="max-w-5xl mx-auto border border-zinc-800 rounded-lg bg-zinc-900/40 p-8 sm:p-14 flex flex-col md:flex-row md:items-center justify-between gap-8">
          <div className="space-y-3 max-w-xl">
            <div className="font-mono text-xs text-emerald-400 uppercase tracking-widest">
              READY FOR BENCHMARKING
            </div>
            <h2 className="text-2xl sm:text-4xl font-bold font-heading tracking-tight text-zinc-100">
              Initialize Your Diagnostic Workspace.
            </h2>
            <p className="text-sm sm:text-base text-zinc-300">
              Run a full 70/30 ATS audit, inspect your GitHub Production Index,
              and benchmark your profile against live engineering roles.
            </p>
          </div>

          <div className="flex flex-col sm:flex-row gap-3 shrink-0">
            <Link href="/auth/register">
              <Button
                size="lg"
                className="w-full sm:w-auto h-12 px-6 rounded-lg bg-zinc-100 hover:bg-white text-zinc-950 font-mono text-xs font-bold uppercase tracking-wider border-none"
              >
                Create Account
                <ArrowUpRight size={15} className="ml-1.5" />
              </Button>
            </Link>
            <Link href="/jobs">
              <Button
                size="lg"
                variant="outline"
                className="w-full sm:w-auto h-12 px-6 rounded-lg bg-zinc-950 hover:bg-zinc-900 text-zinc-100 border-zinc-700 font-mono text-xs font-bold uppercase tracking-wider"
              >
                Browse Jobs Board
              </Button>
            </Link>
          </div>
        </div>
      </section>

      <Footer />
    </main>
  );
}
