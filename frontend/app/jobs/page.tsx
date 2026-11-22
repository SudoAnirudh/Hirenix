"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { Footer } from "@/components/landing/Footer";
import { LandingNavbar } from "@/components/landing/LandingNavbar";
import { motion } from "framer-motion";
import {
  Briefcase,
  Sparkles,
  MapPin,
  DollarSign,
  ArrowRight,
  ShieldCheck,
  Building2,
  Lock,
} from "lucide-react";
import { Button } from "@/components/ui/button";
import { getSession } from "@/lib/auth";

interface PublicJob {
  id: string;
  title: string;
  company: string;
  location: string;
  type: string;
  salary: string;
  skills: string[];
  description: string;
}

export default function JobsPage() {
  const [session, setSession] = useState<{ user?: unknown } | null>(null);

  useEffect(() => {
    getSession()
      .then((sess) => setSession(sess))
      .catch(() => setSession(null));
  }, []);

  const publicJobs: PublicJob[] = [
    {
      id: "pub-1",
      title: "Senior AI Infrastructure Engineer",
      company: "Anthropic",
      location: "San Francisco, CA (Hybrid)",
      type: "Full-time",
      salary: "$190,000 - $240,000",
      skills: [
        "Python",
        "FastAPI",
        "PyTorch",
        "RAG Architecture",
        "AWS Bedrock",
      ],
      description:
        "Building production LLM inference pipelines, fine-tuning infrastructure, and vector search systems at scale.",
    },
    {
      id: "pub-2",
      title: "Backend Platform Engineer",
      company: "Stripe",
      location: "Remote (US/Canada)",
      type: "Full-time",
      salary: "$180,000 - $220,000",
      skills: ["Go", "PostgreSQL", "Kafka", "Docker", "Kubernetes", "gRPC"],
      description:
        "Architect high-throughput payment processing APIs and distributed database storage primitives.",
    },
    {
      id: "pub-3",
      title: "LLM Systems Engineer",
      company: "Scale AI",
      location: "New York, NY",
      type: "Full-time",
      salary: "$175,000 - $215,000",
      skills: [
        "Python",
        "Vector Databases",
        "LangChain",
        "Ray",
        "AWS",
        "FastAPI",
      ],
      description:
        "Scale automated data labeling agent loops and vector retrieval models for enterprise foundation models.",
    },
    {
      id: "pub-4",
      title: "Distributed Systems Engineer",
      company: "Datadog",
      location: "Remote (Global)",
      type: "Full-time",
      salary: "$170,000 - $210,000",
      skills: ["Go", "Distributed Systems", "Kafka", "PostgreSQL", "Linux"],
      description:
        "Build telemetry pipelines ingesting trillions of events daily with strict sub-second query latency budgets.",
    },
    {
      id: "pub-5",
      title: "Research Systems Engineer",
      company: "OpenAI",
      location: "San Francisco, CA",
      type: "Full-time",
      salary: "$200,000 - $260,000",
      skills: [
        "Python",
        "PyTorch",
        "CUDA",
        "GPU Clusters",
        "Distributed Training",
      ],
      description:
        "Scale multi-node training clusters and optimize tensor parallel communication primitives for frontier models.",
    },
    {
      id: "pub-6",
      title: "Staff Cloud Architect",
      company: "Vercel",
      location: "Remote",
      type: "Full-time",
      salary: "$185,000 - $230,000",
      skills: ["Next.js", "TypeScript", "Edge Runtime", "AWS", "Serverless"],
      description:
        "Architect global edge distribution layers and low-latency SSR application infrastructure.",
    },
  ];

  return (
    <main className="dark bg-slate-950 text-slate-100 min-h-screen relative overflow-hidden flex flex-col justify-between selection:bg-brand-blue/30 selection:text-brand-blue">
      {/* Background Orbs */}
      <div className="fixed inset-0 overflow-hidden pointer-events-none">
        <div className="absolute top-[-10%] left-[-10%] w-[50%] h-[50%] bg-blue-600/10 blur-[120px] rounded-full" />
        <div className="absolute bottom-[-10%] right-[-10%] w-[60%] h-[60%] bg-indigo-600/10 blur-[150px] rounded-full" />
      </div>

      <LandingNavbar />

      <section className="relative z-10 pt-40 pb-20 px-6 max-w-7xl mx-auto w-full">
        <div className="text-center space-y-4 mb-16">
          <div className="inline-flex items-center gap-2 px-4 py-1.5 rounded-full bg-blue-500/10 text-blue-400 border border-blue-500/20 text-xs font-mono font-bold uppercase tracking-wider">
            <Briefcase size={14} /> Verified Positions
          </div>
          <h1 className="text-4xl sm:text-6xl font-black font-display tracking-tight text-white">
            Curated Tech Openings
          </h1>
          <p className="text-sm md:text-base text-slate-400 max-w-2xl mx-auto leading-relaxed font-medium">
            Discover roles from top AI labs and high-growth engineering teams.
            Sign in to Hirenix to unlock your real-time hybrid AI Match % and
            skill gap analysis.
          </p>
          <div className="pt-2">
            {session?.user ? (
              <Link href="/dashboard/opportunities/discover">
                <Button
                  size="lg"
                  className="h-12 px-8 rounded-xl font-bold bg-blue-600 hover:bg-blue-500 text-white shadow-lg shadow-blue-500/20"
                >
                  <Sparkles size={16} className="mr-2" /> Explore in Job
                  Discovery (AI Unlocked)
                </Button>
              </Link>
            ) : (
              <Link href="/auth/login">
                <Button
                  size="lg"
                  variant="primary"
                  className="h-12 px-8 rounded-xl font-bold"
                >
                  <Sparkles size={16} className="mr-2" /> Sign in for AI Match %
                </Button>
              </Link>
            )}
          </div>
        </div>

        {/* Jobs Grid */}
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
          {publicJobs.map((job) => (
            <motion.div
              key={job.id}
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              className="p-6 rounded-[28px] bg-slate-900/60 border border-white/10 hover:border-blue-500/30 transition-all flex flex-col justify-between space-y-4 backdrop-blur-xl group"
            >
              <div className="space-y-3">
                <div className="flex items-start justify-between gap-3">
                  <div>
                    <h3 className="font-bold text-base text-white group-hover:text-blue-400 transition-colors">
                      {job.title}
                    </h3>
                    <div className="text-xs text-slate-400 flex items-center gap-2 mt-1">
                      <span className="font-semibold text-slate-200">
                        {job.company}
                      </span>{" "}
                      • <span>{job.location}</span>
                    </div>
                  </div>
                  <span className="px-2.5 py-1 rounded-full font-mono font-bold text-[10px] bg-blue-500/10 text-blue-400 border border-blue-500/20 shrink-0">
                    {job.salary}
                  </span>
                </div>

                <p className="text-xs text-slate-400 leading-relaxed line-clamp-2">
                  {job.description}
                </p>

                <div className="flex flex-wrap gap-1.5 pt-1">
                  {job.skills.map((s) => (
                    <span
                      key={s}
                      className="px-2 py-0.5 rounded-md bg-white/5 border border-white/5 text-[10px] font-mono text-slate-300"
                    >
                      {s}
                    </span>
                  ))}
                </div>
              </div>

              <div className="pt-4 border-t border-white/10 flex items-center justify-between">
                <div className="flex items-center gap-1.5 text-[11px] font-mono">
                  {session?.user ? (
                    <>
                      <Sparkles size={12} className="text-emerald-400" />
                      <span className="text-emerald-400 font-bold">
                        AI Match Unlocked
                      </span>
                    </>
                  ) : (
                    <>
                      <Lock size={12} className="text-blue-400" />
                      <span className="text-slate-400">AI Score Locked</span>
                    </>
                  )}
                </div>
                <Link
                  href={
                    session?.user
                      ? `/dashboard/opportunities/discover`
                      : `/auth/login?redirect=/dashboard/opportunities/discover`
                  }
                >
                  <Button
                    size="sm"
                    className="text-xs h-8 px-3.5 font-bold text-white bg-slate-800 hover:bg-slate-700 border border-slate-600 shadow-sm transition-all inline-flex items-center"
                  >
                    {session?.user ? "Analyze Match" : "View Alignment"}{" "}
                    <ArrowRight size={12} className="ml-1" />
                  </Button>
                </Link>
              </div>
            </motion.div>
          ))}
        </div>
      </section>

      <Footer />
    </main>
  );
}
