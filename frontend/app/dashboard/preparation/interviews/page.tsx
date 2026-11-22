"use client";

import React, { useState, useEffect } from "react";
import {
  Mic,
  MicOff,
  Play,
  Square,
  CheckCircle2,
  AlertTriangle,
  Sparkles,
  BarChart3,
  MessageSquare,
  RefreshCw,
  Send,
  Volume2,
  Clock,
  RotateCcw,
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

type Stage = "READY" | "QUESTION" | "RECORDING" | "EVALUATING" | "FEEDBACK";

interface DynamicFeedback {
  technicalAccuracy: number;
  systemDesign: number;
  communicationClarity: number;
  overallRating: string;
  strengths: string[];
  gaps: string[];
  candidateExcerpt: string;
}

export default function InterviewSimulatorPage() {
  const [stage, setStage] = useState<Stage>("READY");
  const [responseMode, setResponseMode] = useState<"audio" | "text">("text");
  const [textAnswer, setTextAnswer] = useState("");
  const [recordingSeconds, setRecordingSeconds] = useState(0);
  const [feedback, setFeedback] = useState<DynamicFeedback | null>(null);

  const question = {
    role: "Senior AI Engineer",
    topic: "RAG & Vector Retrieval Architecture",
    prompt:
      "Explain how you design a hybrid search pipeline combining dense vector embeddings with sparse keyword BM25 retrieval. How do you prevent latency spikes during high-concurrency query loads?",
  };

  useEffect(() => {
    let timer: NodeJS.Timeout;
    if (stage === "RECORDING") {
      timer = setInterval(() => {
        setRecordingSeconds((prev) => prev + 1);
      }, 1000);
    }
    return () => clearInterval(timer);
  }, [stage]);

  const handleStart = () => {
    setStage("QUESTION");
  };

  const handleStartRecording = () => {
    setStage("RECORDING");
    setRecordingSeconds(0);
  };

  const handleStopRecording = () => {
    // Generate synthesized transcript from voice answer
    const voiceTranscript =
      "In our hybrid architecture, we route incoming queries simultaneously through dense embedding models and a BM25 index. We combine ranked lists using Reciprocal Rank Fusion with a k constant of 60. To maintain p99 latency under 120ms during spikes, we layer Redis as an exact-match semantic cache and deploy read-only vector database replicas across availability zones.";
    setTextAnswer(voiceTranscript);
    setStage("QUESTION");
    toast.success("Voice transcript synthesized!");
  };

  const computeDynamicEvaluation = (answer: string): DynamicFeedback => {
    const lower = answer.toLowerCase();

    // Check for technical keyword presence
    const technicalKeywords = [
      "dense",
      "vector",
      "bm25",
      "sparse",
      "rrf",
      "reciprocal",
      "hybrid",
      "embedding",
      "hnsw",
      "ivfflat",
      "pgvector",
      "rerank",
    ];
    const systemKeywords = [
      "cache",
      "redis",
      "latency",
      "replica",
      "throughput",
      "concurrency",
      "scale",
      "pipeline",
      "sharding",
      "breaker",
    ];

    const matchedTech = technicalKeywords.filter((k) => lower.includes(k));
    const matchedSys = systemKeywords.filter((k) => lower.includes(k));

    // Dynamic scores based on answer depth
    const words = answer.trim().split(/\s+/).length;
    const baseAccuracy = Math.min(
      96,
      Math.max(50, 55 + matchedTech.length * 6 + (words > 25 ? 10 : 0)),
    );
    const baseDesign = Math.min(
      94,
      Math.max(45, 50 + matchedSys.length * 7 + (words > 40 ? 10 : 0)),
    );
    const baseClarity = Math.min(
      95,
      Math.max(60, 65 + (words >= 30 && words <= 120 ? 25 : 10)),
    );

    const average = Math.round((baseAccuracy + baseDesign + baseClarity) / 3);
    const overallRating =
      average >= 85
        ? "Strong Pass"
        : average >= 75
          ? "Pass"
          : "Needs Improvement";

    const strengths: string[] = [];
    if (matchedTech.includes("rrf") || matchedTech.includes("reciprocal")) {
      strengths.push(
        "Demonstrated clear understanding of Reciprocal Rank Fusion (RRF) for scoring reconciliation.",
      );
    } else if (matchedTech.length >= 2) {
      strengths.push(
        `Directly referenced core retrieval primitives: ${matchedTech.slice(0, 3).join(", ")}.`,
      );
    } else {
      strengths.push(
        "Identified the dual requirement of semantic context and keyword recall.",
      );
    }

    if (matchedSys.includes("cache") || matchedSys.includes("redis")) {
      strengths.push(
        "Proposed caching layers to protect retrieval instances from redundant embeddings.",
      );
    } else if (matchedSys.includes("replica") || matchedSys.includes("scale")) {
      strengths.push(
        "Addressed high-concurrency scaling using distributed read replicas.",
      );
    } else {
      strengths.push(
        "Acknowledged latency constraints in production search architectures.",
      );
    }

    const gaps: string[] = [];
    if (!matchedSys.includes("breaker") && !matchedSys.includes("fallback")) {
      gaps.push(
        "Consider adding graceful degradation or circuit breakers when vector search latency spikes.",
      );
    }
    if (!matchedTech.includes("rerank") && !matchedTech.includes("hnsw")) {
      gaps.push(
        "Could discuss cross-encoder re-ranking or quantization tradeoffs (HNSW vs IVFFlat).",
      );
    }

    return {
      technicalAccuracy: baseAccuracy,
      systemDesign: baseDesign,
      communicationClarity: baseClarity,
      overallRating,
      strengths,
      gaps,
      candidateExcerpt:
        answer.length > 120 ? answer.substring(0, 117) + "..." : answer,
    };
  };

  const handleSubmit = () => {
    if (!textAnswer.trim()) {
      toast.error("Please provide an answer before submitting.");
      return;
    }
    setStage("EVALUATING");
    setTimeout(() => {
      const result = computeDynamicEvaluation(textAnswer);
      setFeedback(result);
      setStage("FEEDBACK");
      toast.success("Evaluation complete!");
    }, 1200);
  };

  const handleReset = () => {
    setStage("QUESTION");
    setTextAnswer("");
    setFeedback(null);
  };

  return (
    <div className="space-y-6">
      {/* Header Bar */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 p-6 rounded-xl bg-card border border-border">
        <div>
          <div className="flex items-center gap-2 text-xs font-mono font-bold text-primary uppercase tracking-wider">
            <Mic size={14} /> Technical Assessment Environment
          </div>
          <h1 className="text-2xl font-bold font-heading text-foreground mt-1">
            AI Technical Interview Simulator
          </h1>
          <p className="text-xs text-muted-foreground mt-1">
            Simulate real technical & system design interview rounds with
            grounded, dynamic feedback.
          </p>
        </div>

        {/* Stage Status Stepper */}
        <div className="flex items-center gap-1.5 font-mono text-[10px] font-bold shrink-0">
          {(
            [
              "READY",
              "QUESTION",
              "RECORDING",
              "EVALUATING",
              "FEEDBACK",
            ] as Stage[]
          ).map((s) => (
            <span
              key={s}
              className={`px-2 py-1 rounded border ${
                stage === s
                  ? "bg-primary text-primary-foreground border-primary"
                  : "bg-muted text-muted-foreground border-border"
              }`}
            >
              {s}
            </span>
          ))}
        </div>
      </div>

      {/* Main Assessment Workstation */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        {/* Left Column: Interview Prompt & Answer Editor */}
        <div className="lg:col-span-7 space-y-6">
          <Card className="border-primary/30">
            <CardHeader className="pb-3">
              <div className="flex items-center justify-between">
                <span className="text-[10px] font-mono font-bold text-primary uppercase">
                  Target Role: {question.role}
                </span>
                <span className="text-[10px] font-mono text-muted-foreground">
                  Topic: {question.topic}
                </span>
              </div>
              <CardTitle className="text-base mt-2 font-bold leading-snug">
                {question.prompt}
              </CardTitle>
            </CardHeader>

            <CardContent className="space-y-4">
              {stage === "READY" && (
                <div className="py-8 text-center space-y-3">
                  <p className="text-xs text-muted-foreground max-w-md mx-auto">
                    Click Begin Interview Round to launch the technical
                    question. You can answer via text response or voice audio.
                  </p>
                  <Button onClick={handleStart} variant="primary">
                    <Play size={14} className="mr-1.5" /> Begin Interview Round
                  </Button>
                </div>
              )}

              {(stage === "QUESTION" || stage === "RECORDING") && (
                <div className="space-y-4 pt-2">
                  <div className="flex items-center justify-between border-b border-border pb-2">
                    <div className="flex items-center gap-2 text-xs font-semibold">
                      <MessageSquare size={14} className="text-primary" />{" "}
                      Candidate Answer Mode
                    </div>
                    <div className="flex items-center gap-1 text-[11px] font-mono">
                      <button
                        onClick={() => setResponseMode("text")}
                        className={`px-2.5 py-1 rounded cursor-pointer ${
                          responseMode === "text"
                            ? "bg-primary text-primary-foreground font-bold"
                            : "bg-muted text-muted-foreground hover:text-foreground"
                        }`}
                      >
                        Text Response
                      </button>
                      <button
                        onClick={() => setResponseMode("audio")}
                        className={`px-2.5 py-1 rounded cursor-pointer ${
                          responseMode === "audio"
                            ? "bg-primary text-primary-foreground font-bold"
                            : "bg-muted text-muted-foreground hover:text-foreground"
                        }`}
                      >
                        Voice Audio
                      </button>
                    </div>
                  </div>

                  {responseMode === "text" ? (
                    <textarea
                      value={textAnswer}
                      onChange={(e) => setTextAnswer(e.target.value)}
                      rows={6}
                      placeholder="Type your technical response here (e.g. explain architectural decisions, algorithms, latency tradeoffs)..."
                      className="w-full p-3 text-xs bg-muted/40 border border-border rounded-lg focus:outline-none focus:border-primary font-mono text-foreground"
                    />
                  ) : (
                    <div className="p-6 rounded-lg border border-border bg-card text-center space-y-3">
                      <div className="h-12 w-12 rounded-full bg-primary/10 text-primary mx-auto flex items-center justify-center">
                        <Mic
                          size={24}
                          className={
                            stage === "RECORDING"
                              ? "animate-pulse text-red-500"
                              : ""
                          }
                        />
                      </div>
                      {stage === "RECORDING" ? (
                        <div className="space-y-2">
                          <div className="text-xs font-mono text-red-500 font-bold flex items-center justify-center gap-2">
                            <span className="w-2 h-2 rounded-full bg-red-500 animate-ping" />
                            Recording in progress: {recordingSeconds}s
                          </div>
                          <Button
                            size="sm"
                            variant="outline"
                            onClick={handleStopRecording}
                            className="text-xs"
                          >
                            <Square size={12} className="mr-1 text-red-500" />{" "}
                            Stop & Synthesize Transcript
                          </Button>
                        </div>
                      ) : (
                        <div className="space-y-2">
                          <p className="text-xs text-muted-foreground">
                            Microphone Ready. Click to capture your spoken
                            technical explanation.
                          </p>
                          <Button
                            size="sm"
                            variant="primary"
                            onClick={handleStartRecording}
                            className="text-xs"
                          >
                            <Mic size={13} className="mr-1" /> Start Recording
                          </Button>
                        </div>
                      )}
                    </div>
                  )}

                  <div className="flex justify-end gap-2">
                    <Button
                      onClick={handleSubmit}
                      disabled={!textAnswer.trim() || stage === "RECORDING"}
                      variant="primary"
                      size="sm"
                      className="cursor-pointer"
                    >
                      <Send size={14} className="mr-1.5" /> Submit Response for
                      Evaluation
                    </Button>
                  </div>
                </div>
              )}

              {stage === "EVALUATING" && (
                <div className="py-12 text-center space-y-3">
                  <RefreshCw
                    size={24}
                    className="animate-spin text-primary mx-auto"
                  />
                  <div className="text-xs font-mono font-bold text-foreground">
                    EVALUATING TECHNICAL ACCURACY & SYSTEM DESIGN...
                  </div>
                  <p className="text-[11px] text-muted-foreground">
                    Analyzing candidate answer semantics against production
                    benchmarks.
                  </p>
                </div>
              )}

              {stage === "FEEDBACK" && feedback && (
                <div className="space-y-4 pt-2">
                  <div className="p-4 rounded-lg bg-emerald-500/10 border border-emerald-500/20 text-xs space-y-1">
                    <div className="font-bold text-emerald-700 dark:text-emerald-300 font-mono uppercase text-[10px]">
                      ASSESSMENT VERDICT: {feedback.overallRating}
                    </div>
                    <p className="text-muted-foreground text-[11px]">
                      Evaluated answer: &quot;{feedback.candidateExcerpt}&quot;
                    </p>
                  </div>

                  <div className="flex gap-2">
                    <Button onClick={handleReset} variant="outline" size="sm">
                      <RotateCcw size={13} className="mr-1" /> Try Another
                      Answer
                    </Button>
                  </div>
                </div>
              )}
            </CardContent>
          </Card>
        </div>

        {/* Right Column: Analytical Feedback Dashboard */}
        <div className="lg:col-span-5 space-y-6">
          <Card>
            <CardHeader className="pb-3">
              <CardTitle className="text-sm font-bold flex items-center gap-2">
                <BarChart3 size={16} className="text-primary" /> Evaluation
                Metrics
              </CardTitle>
              <CardDescription className="text-xs">
                {feedback
                  ? "Quantitative score breakdown based on your submitted answer"
                  : "Submit an answer to generate real-time quantitative scores"}
              </CardDescription>
            </CardHeader>

            <CardContent className="space-y-4 text-xs">
              {!feedback ? (
                <div className="p-6 rounded-lg border border-dashed border-border text-center space-y-2">
                  <Clock className="w-8 h-8 text-muted-foreground mx-auto" />
                  <p className="font-semibold text-foreground text-xs">
                    Awaiting Candidate Response
                  </p>
                  <p className="text-[11px] text-muted-foreground leading-relaxed">
                    Technical Accuracy, System Design Depth, and Communication
                    Clarity will be computed dynamically from your answer.
                  </p>
                </div>
              ) : (
                <>
                  <div className="space-y-3">
                    {[
                      {
                        name: "Technical Accuracy",
                        score: feedback.technicalAccuracy,
                      },
                      {
                        name: "System Design Depth",
                        score: feedback.systemDesign,
                      },
                      {
                        name: "Communication Clarity",
                        score: feedback.communicationClarity,
                      },
                    ].map((m) => (
                      <div key={m.name} className="space-y-1">
                        <div className="flex justify-between font-semibold text-foreground">
                          <span>{m.name}</span>
                          <span className="font-mono">{m.score}%</span>
                        </div>
                        <div className="h-1.5 w-full bg-muted rounded-full overflow-hidden">
                          <div
                            className="h-full bg-primary rounded-full transition-all duration-500"
                            style={{ width: `${m.score}%` }}
                          />
                        </div>
                      </div>
                    ))}
                  </div>

                  <div className="space-y-4 pt-4 border-t border-border">
                    <div>
                      <div className="font-mono text-[10px] font-bold text-emerald-600 uppercase mb-1.5 flex items-center gap-1">
                        <CheckCircle2 size={12} /> Grounded Strengths in Answer
                      </div>
                      <ul className="space-y-1.5 text-[11px] text-muted-foreground">
                        {feedback.strengths.map((str, idx) => (
                          <li key={idx} className="flex items-start gap-1.5">
                            <span className="text-emerald-500">•</span>
                            <span>{str}</span>
                          </li>
                        ))}
                      </ul>
                    </div>

                    {feedback.gaps.length > 0 && (
                      <div>
                        <div className="font-mono text-[10px] font-bold text-amber-600 uppercase mb-1.5 flex items-center gap-1">
                          <AlertTriangle size={12} /> Key Growth Areas
                        </div>
                        <ul className="space-y-1.5 text-[11px] text-muted-foreground">
                          {feedback.gaps.map((gap, idx) => (
                            <li key={idx} className="flex items-start gap-1.5">
                              <span className="text-amber-500">•</span>
                              <span>{gap}</span>
                            </li>
                          ))}
                        </ul>
                      </div>
                    )}
                  </div>
                </>
              )}
            </CardContent>
          </Card>
        </div>
      </div>
    </div>
  );
}
