"use client";

import React, { useState, useEffect } from "react";
import {
  Map as MapIcon,
  CheckCircle2,
  Clock,
  Sparkles,
  ChevronDown,
  ChevronUp,
  CheckSquare,
  Square,
  ArrowRight,
  ExternalLink,
} from "lucide-react";
import { Button } from "@/components/ui/button";
import {
  Card,
  CardHeader,
  CardTitle,
  CardDescription,
  CardContent,
} from "@/components/ui/card";
import Link from "next/link";
import { toast } from "sonner";
import { getProgress } from "@/lib/api";

interface Milestone {
  id: number;
  step: string;
  title: string;
  status: "COMPLETED" | "IN_PROGRESS" | "UPCOMING";
  desc: string;
  impact: string;
  actionUrl: string;
  tasks: Array<{ id: string; label: string; done: boolean }>;
}

export default function CareerRoadmapPage() {
  const [milestones, setMilestones] = useState<Milestone[]>([
    {
      id: 1,
      step: "01",
      title: "Current Profile Baseline",
      status: "COMPLETED",
      desc: "Python, FastAPI, RAG embeddings, Docker, PostgreSQL.",
      impact: "Resume ATS Baseline",
      actionUrl: "/dashboard/career/resume",
      tasks: [
        {
          id: "1-1",
          label: "Upload latest resume PDF to Workstation",
          done: true,
        },
        {
          id: "1-2",
          label: "Verify extracted skills and project metrics",
          done: true,
        },
        {
          id: "1-3",
          label: "Run initial ATS hybrid baseline diagnostic",
          done: true,
        },
      ],
    },
    {
      id: 2,
      step: "02",
      title: "Close Critical Skill Gaps",
      status: "IN_PROGRESS",
      desc: "Master AWS Bedrock, S3 SDK, and Kubernetes deployment manifests.",
      impact: "+12% Target Role Compatibility",
      actionUrl: "/dashboard/opportunities/discover",
      tasks: [
        {
          id: "2-1",
          label: "Integrate AWS Bedrock / S3 SDK sample in backend",
          done: true,
        },
        {
          id: "2-2",
          label: "Write Kubernetes Helm chart / deployment manifests",
          done: false,
        },
        {
          id: "2-3",
          label: "Add verified AWS & K8s credentials to Resume Editor",
          done: false,
        },
      ],
    },
    {
      id: 3,
      step: "03",
      title: "Portfolio Project Enhancement",
      status: "UPCOMING",
      desc: "Build & deploy a distributed vector store with benchmarks and CI/CD pipelines.",
      impact: "+15% GitHub Production Index",
      actionUrl: "/dashboard/career/github",
      tasks: [
        {
          id: "3-1",
          label: "Push reproducible vector search benchmark repo to GitHub",
          done: false,
        },
        {
          id: "3-2",
          label: "Configure GitHub Actions CI/CD with automated test matrix",
          done: false,
        },
        {
          id: "3-3",
          label: "Synchronize GitHub Profile on Hirenix for GPI score boost",
          done: false,
        },
      ],
    },
    {
      id: 4,
      step: "04",
      title: "Target Role Application Launch",
      status: "UPCOMING",
      desc: "Apply for Senior AI Engineer openings at Anthropic, Stripe, and Scale AI.",
      impact: "Expected 3x Interview Conversion Rate",
      actionUrl: "/dashboard/opportunities/applications",
      tasks: [
        {
          id: "4-1",
          label: "Bookmark target openings in Job Discovery Workstation",
          done: false,
        },
        {
          id: "4-2",
          label: "Conduct 2 mock technical rounds in Interview Simulator",
          done: false,
        },
        {
          id: "4-3",
          label: "Track active submissions in Applications CRM",
          done: false,
        },
      ],
    },
  ]);

  const [expandedId, setExpandedId] = useState<number | null>(2);

  useEffect(() => {
    getProgress()
      .then((prog: any) => {
        const ats = prog?.ats_trend?.at(-1)?.score;
        if (ats) {
          setMilestones((prev) =>
            prev.map((m) =>
              m.id === 1
                ? {
                    ...m,
                    impact: `${Math.round(ats * 10) / 10}% Resume ATS Score`,
                  }
                : m,
            ),
          );
        }
      })
      .catch(console.error);
  }, []);

  const toggleTask = (milestoneId: number, taskId: string) => {
    setMilestones((prev) =>
      prev.map((m) => {
        if (m.id !== milestoneId) return m;
        const updatedTasks = m.tasks.map((t) =>
          t.id === taskId ? { ...t, done: !t.done } : t,
        );
        const allDone = updatedTasks.every((t) => t.done);
        const anyDone = updatedTasks.some((t) => t.done);
        const newStatus = allDone
          ? "COMPLETED"
          : anyDone
            ? "IN_PROGRESS"
            : "UPCOMING";
        return { ...m, tasks: updatedTasks, status: newStatus };
      }),
    );
    toast.success("Roadmap progress updated!");
  };

  const getStatusBadge = (status: Milestone["status"]) => {
    switch (status) {
      case "COMPLETED":
        return (
          <span className="inline-flex items-center gap-1 font-mono text-[10px] font-bold px-2.5 py-0.5 rounded-full bg-emerald-500/10 text-emerald-600 dark:text-emerald-400 border border-emerald-500/20">
            <CheckCircle2 size={11} /> Completed
          </span>
        );
      case "IN_PROGRESS":
        return (
          <span className="inline-flex items-center gap-1 font-mono text-[10px] font-bold px-2.5 py-0.5 rounded-full bg-indigo-500/10 text-indigo-600 dark:text-indigo-400 border border-indigo-500/20">
            <Clock size={11} className="animate-spin" /> In Progress
          </span>
        );
      case "UPCOMING":
        return (
          <span className="inline-flex items-center gap-1 font-mono text-[10px] font-bold px-2.5 py-0.5 rounded-full bg-muted text-muted-foreground border border-border">
            Upcoming
          </span>
        );
    }
  };

  return (
    <div className="space-y-6">
      {/* Header Bar */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 p-6 rounded-xl bg-card border border-border">
        <div>
          <div className="flex items-center gap-2 text-xs font-mono font-bold text-primary uppercase tracking-wider">
            <MapIcon size={14} /> Career Growth Path
          </div>
          <h1 className="text-2xl font-bold font-heading text-foreground mt-1">
            Actionable Career Skill Roadmap
          </h1>
          <p className="text-xs text-muted-foreground mt-1">
            Interactive milestone path to bridge technical skill gaps and reach
            your target role.
          </p>
        </div>
      </div>

      {/* Roadmap Milestone Progression */}
      <div className="space-y-4">
        {milestones.map((m) => {
          const isExpanded = expandedId === m.id;
          return (
            <Card
              key={m.id}
              className={`border transition-all ${
                m.status === "IN_PROGRESS"
                  ? "border-primary/40 bg-card shadow-sm"
                  : m.status === "COMPLETED"
                    ? "border-border bg-card"
                    : "border-border bg-muted/20"
              }`}
            >
              <CardHeader
                className="py-4 px-6 cursor-pointer select-none"
                onClick={() => setExpandedId(isExpanded ? null : m.id)}
              >
                <div className="flex items-start justify-between gap-4">
                  <div className="flex items-start gap-4">
                    <div className="h-9 w-9 rounded-lg bg-muted border border-border font-mono font-extrabold text-xs flex items-center justify-center text-foreground shrink-0">
                      {m.step}
                    </div>
                    <div>
                      <div className="flex items-center gap-2">
                        <CardTitle className="text-base font-bold text-foreground">
                          {m.title}
                        </CardTitle>
                        {isExpanded ? (
                          <ChevronUp
                            size={16}
                            className="text-muted-foreground"
                          />
                        ) : (
                          <ChevronDown
                            size={16}
                            className="text-muted-foreground"
                          />
                        )}
                      </div>
                      <CardDescription className="text-xs text-muted-foreground mt-0.5">
                        {m.desc}
                      </CardDescription>
                    </div>
                  </div>

                  <div className="flex flex-col items-end gap-1.5 shrink-0">
                    {getStatusBadge(m.status)}
                    <span className="font-mono text-[11px] font-bold text-primary">
                      {m.impact}
                    </span>
                  </div>
                </div>
              </CardHeader>

              {isExpanded && (
                <CardContent className="pt-0 px-6 pb-5 space-y-4 border-t border-border/50 animate-in fade-in duration-150">
                  <div className="pt-3 space-y-2">
                    <div className="text-[10px] font-mono font-bold uppercase text-muted-foreground">
                      Actionable Milestones (
                      {m.tasks.filter((t) => t.done).length}/{m.tasks.length}{" "}
                      Completed)
                    </div>
                    <div className="space-y-1.5">
                      {m.tasks.map((task) => (
                        <div
                          key={task.id}
                          onClick={() => toggleTask(m.id, task.id)}
                          className="flex items-center gap-2 p-2 rounded-lg bg-muted/40 hover:bg-muted/70 transition-colors cursor-pointer text-xs"
                        >
                          {task.done ? (
                            <CheckSquare
                              size={16}
                              className="text-emerald-500 shrink-0"
                            />
                          ) : (
                            <Square
                              size={16}
                              className="text-muted-foreground shrink-0"
                            />
                          )}
                          <span
                            className={
                              task.done
                                ? "line-through text-muted-foreground"
                                : "text-foreground font-medium"
                            }
                          >
                            {task.label}
                          </span>
                        </div>
                      ))}
                    </div>
                  </div>

                  <div className="flex justify-end pt-2">
                    <Link href={m.actionUrl}>
                      <Button size="sm" variant="outline" className="text-xs">
                        Open Associated Workstation{" "}
                        <ArrowRight size={13} className="ml-1" />
                      </Button>
                    </Link>
                  </div>
                </CardContent>
              )}
            </Card>
          );
        })}
      </div>
    </div>
  );
}
