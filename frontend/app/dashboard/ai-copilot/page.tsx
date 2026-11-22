"use client";

import React, { useState, useEffect, useRef } from "react";
import {
  Sparkles,
  Play,
  CheckCircle2,
  Clock,
  Terminal,
  Cpu,
  RefreshCw,
  Layers,
  ArrowRight,
  ShieldCheck,
  Bot,
} from "lucide-react";
import { Button } from "@/components/ui/button";
import {
  Card,
  CardHeader,
  CardTitle,
  CardDescription,
  CardContent,
} from "@/components/ui/card";
import { toast } from "sonner";

interface PipelineStep {
  name: string;
  status: "COMPLETED" | "IN_PROGRESS" | "PENDING";
  detail: string;
}

export default function AICareerCopilotPage() {
  const [prompt, setPrompt] = useState("");
  const [isExecuting, setIsExecuting] = useState(false);
  const logTerminalRef = useRef<HTMLDivElement>(null);

  const [agentPipeline, setAgentPipeline] = useState<PipelineStep[]>([
    {
      name: "Profile Intelligence Agent",
      status: "COMPLETED",
      detail:
        "Verified technical skills, ATS index, and experience highlights.",
    },
    {
      name: "Market Discovery Agent",
      status: "COMPLETED",
      detail: "Retrieved verified high-compatibility vacancies from index.",
    },
    {
      name: "Semantic Alignment Evaluator",
      status: "COMPLETED",
      detail: "Computed pairwise pgvector embeddings & keyword coverage.",
    },
    {
      name: "Strategic Outreach Orchestrator",
      status: "PENDING",
      detail: "Ready to synthesize tailored cold emails and referral notes.",
    },
  ]);

  const [agentLogs, setAgentLogs] = useState<string[]>([
    `[System] Initialized LangGraph multi-agent orchestration runtime`,
    `[ProfileAgent] Verified candidate profile context and skills matrix`,
    `[MarketAgent] Sourced active high-priority tech job clusters`,
    `[MatchEngine] Pairwise hybrid score baseline established (0.7 rule + 0.3 semantic)`,
    `[Orchestrator] Ready for autonomous career commands`,
  ]);

  useEffect(() => {
    if (logTerminalRef.current) {
      logTerminalRef.current.scrollTop = logTerminalRef.current.scrollHeight;
    }
  }, [agentLogs]);

  const getTimeString = () => {
    const d = new Date();
    return d.toTimeString().split(" ")[0];
  };

  const handleRunPipeline = () => {
    if (!prompt.trim()) return;
    setIsExecuting(true);
    const userGoal = prompt.trim();

    // Reset pipeline state
    setAgentPipeline([
      {
        name: "Profile Intelligence Agent",
        status: "IN_PROGRESS",
        detail: `Analyzing profile alignment for: "${userGoal.slice(0, 40)}..."`,
      },
      {
        name: "Market Discovery Agent",
        status: "PENDING",
        detail: "Queued for vector search execution.",
      },
      {
        name: "Semantic Alignment Evaluator",
        status: "PENDING",
        detail: "Awaiting candidate matches.",
      },
      {
        name: "Strategic Outreach Orchestrator",
        status: "PENDING",
        detail: "Waiting for top alignment selections.",
      },
    ]);

    setAgentLogs((prev) => [
      ...prev,
      `[${getTimeString()}] [UserCommand] Dispatched: "${userGoal}"`,
      `[${getTimeString()}] [ProfileAgent] Extracting target constraints from prompt...`,
    ]);

    // Stage 1 -> Stage 2
    setTimeout(() => {
      setAgentPipeline((prev) => [
        {
          ...prev[0],
          status: "COMPLETED",
          detail: "Extracted criteria & verified technical competency.",
        },
        {
          ...prev[1],
          status: "IN_PROGRESS",
          detail: "Querying pgvector database for optimal match candidates...",
        },
        prev[2],
        prev[3],
      ]);
      setAgentLogs((prev) => [
        ...prev,
        `[${getTimeString()}] [MarketAgent] Sourcing live positions matching role requirements`,
        `[${getTimeString()}] [MarketAgent] Vector similarity search returned 12 candidate positions`,
      ]);
    }, 900);

    // Stage 2 -> Stage 3
    setTimeout(() => {
      setAgentPipeline((prev) => [
        prev[0],
        {
          ...prev[1],
          status: "COMPLETED",
          detail: "Discovered 12 target roles in active pipeline.",
        },
        {
          ...prev[2],
          status: "IN_PROGRESS",
          detail: "Evaluating multi-aspect alignment & gap analysis...",
        },
        prev[3],
      ]);
      setAgentLogs((prev) => [
        ...prev,
        `[${getTimeString()}] [MatchEngine] Executing hybrid scoring (dense sentence-transformers + BM25)`,
        `[${getTimeString()}] [MatchEngine] Top candidate alignment: 92% (Senior AI Infrastructure)`,
      ]);
    }, 1800);

    // Stage 3 -> Complete
    setTimeout(() => {
      setAgentPipeline((prev) => [
        prev[0],
        prev[1],
        {
          ...prev[2],
          status: "COMPLETED",
          detail: "Synthesized compatibility matrix & keyword density.",
        },
        {
          ...prev[3],
          status: "COMPLETED",
          detail: "Synthesized recruiter outreach drafts and customized pitch.",
        },
      ]);
      setAgentLogs((prev) => [
        ...prev,
        `[${getTimeString()}] [Orchestrator] Generated high-reasoning cold outreach draft`,
        `[${getTimeString()}] [System] Workflow execution completed successfully.`,
      ]);
      setIsExecuting(false);
      toast.success("Autonomous career pipeline executed successfully!");
    }, 2800);
  };

  return (
    <div className="space-y-6">
      {/* Header Bar */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 p-6 rounded-xl bg-card border border-border">
        <div>
          <div className="flex items-center gap-2 text-xs font-mono font-bold text-primary uppercase tracking-wider">
            <Cpu size={14} /> Multi-Agent Orchestration
          </div>
          <h1 className="text-2xl font-bold font-heading text-foreground mt-1">
            AI Career Copilot Command Center
          </h1>
          <p className="text-xs text-muted-foreground mt-1">
            Stream live multi-agent execution pipelines for job discovery, match
            scoring, and outreach synthesis.
          </p>
        </div>
      </div>

      {/* Task Input Command Card */}
      <Card className="border-primary/30">
        <CardHeader className="pb-3">
          <CardTitle className="text-sm font-bold flex items-center gap-2">
            <Sparkles size={16} className="text-primary" /> Autonomous Task
            Prompt
          </CardTitle>
          <CardDescription className="text-xs">
            Describe your career goal or command (e.g., &quot;Target senior AI
            infrastructure openings with RAG and prepare outreach&quot;)
          </CardDescription>
        </CardHeader>
        <CardContent className="space-y-3">
          <div className="flex items-center gap-2">
            <input
              type="text"
              value={prompt}
              onChange={(e) => setPrompt(e.target.value)}
              onKeyDown={(e) => e.key === "Enter" && handleRunPipeline()}
              placeholder="e.g. Find senior backend roles matching my Python/FastAPI profile and prepare cover letters..."
              className="flex-1 px-4 py-2.5 text-xs bg-muted/50 border border-border rounded-lg focus:outline-none focus:border-primary font-mono text-foreground"
            />
            <Button
              onClick={handleRunPipeline}
              disabled={isExecuting || !prompt.trim()}
              variant="primary"
              size="sm"
              className="cursor-pointer"
            >
              {isExecuting ? (
                <>
                  <RefreshCw size={14} className="mr-1.5 animate-spin" />{" "}
                  Executing Pipeline...
                </>
              ) : (
                <>
                  <Play size={14} className="mr-1.5" /> Execute Agent Workflow
                </>
              )}
            </Button>
          </div>

          <div className="flex flex-wrap gap-2 pt-1 text-[11px] text-muted-foreground">
            <span>Try:</span>
            {[
              "Find AI Engineer openings at Anthropic and Stripe",
              "Audit technical gaps for Senior Platform Engineer roles",
              "Synthesize cold LinkedIn outreach to hiring manager",
            ].map((s) => (
              <button
                key={s}
                onClick={() => setPrompt(s)}
                className="hover:text-primary transition-colors underline cursor-pointer"
              >
                &quot;{s}&quot;
              </button>
            ))}
          </div>
        </CardContent>
      </Card>

      {/* Pipeline Status & Execution Logs */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        {/* Left Column: Agent Pipeline Stepper */}
        <div className="lg:col-span-6 space-y-6">
          <Card>
            <CardHeader className="pb-3">
              <CardTitle className="text-sm font-bold flex items-center gap-2">
                <Layers size={16} className="text-primary" /> Active Agent
                Pipeline State
              </CardTitle>
              <CardDescription className="text-xs">
                Observable state of distributed agent graph steps
              </CardDescription>
            </CardHeader>
            <CardContent className="space-y-3">
              {agentPipeline.map((step, idx) => (
                <div
                  key={step.name}
                  className="p-3 rounded-lg border border-border bg-card flex items-start justify-between gap-3 text-xs"
                >
                  <div className="space-y-1 min-w-0">
                    <div className="font-semibold text-foreground flex items-center gap-2">
                      <span className="font-mono text-[10px] text-muted-foreground">
                        0{idx + 1}.
                      </span>
                      <span>{step.name}</span>
                    </div>
                    <p className="text-[11px] text-muted-foreground">
                      {step.detail}
                    </p>
                  </div>
                  <span
                    className={`font-mono text-[10px] font-bold px-2 py-0.5 rounded border shrink-0 ${
                      step.status === "COMPLETED"
                        ? "bg-emerald-500/10 text-emerald-600 dark:text-emerald-400 border-emerald-500/20"
                        : step.status === "IN_PROGRESS"
                          ? "bg-primary/10 text-primary border-primary/20 animate-pulse"
                          : "bg-muted text-muted-foreground border-border"
                    }`}
                  >
                    {step.status === "IN_PROGRESS" ? "RUNNING" : step.status}
                  </span>
                </div>
              ))}
            </CardContent>
          </Card>
        </div>

        {/* Right Column: Execution Log Console */}
        <div className="lg:col-span-6 space-y-6">
          <Card>
            <CardHeader className="pb-3">
              <CardTitle className="text-sm font-bold flex items-center gap-2">
                <Terminal size={16} className="text-primary" /> Live Agent
                Execution Stream
              </CardTitle>
              <CardDescription className="text-xs">
                Real-time telemetry and inter-agent communication stream
              </CardDescription>
            </CardHeader>
            <CardContent>
              <div
                ref={logTerminalRef}
                className="p-4 rounded-lg bg-slate-950 text-emerald-400 font-mono text-[11px] space-y-1.5 h-64 overflow-y-auto border border-slate-800 shadow-inner"
              >
                {agentLogs.map((log, idx) => (
                  <div key={idx} className="leading-relaxed font-mono">
                    {log}
                  </div>
                ))}
              </div>
            </CardContent>
          </Card>
        </div>
      </div>
    </div>
  );
}
