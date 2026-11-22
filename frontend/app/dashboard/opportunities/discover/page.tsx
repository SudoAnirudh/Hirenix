"use client";

import React, { useState, useEffect } from "react";
import {
  Search,
  Briefcase,
  CheckCircle2,
  AlertCircle,
  Zap,
  Bookmark,
  FileText,
  Mic,
  SlidersHorizontal,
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
import Link from "next/link";
import { toast } from "sonner";

interface Job {
  id: string;
  title: string;
  company: string;
  location: string;
  type: string;
  salary: string;
  score: number;
  postedDate: string;
  requiredSkills: string[];
  candidateSkills: { name: string; matched: boolean }[];
  description: string;
}

export default function JobDiscoveryPage() {
  const [searchQuery, setSearchQuery] = useState("");
  const [selectedJob, setSelectedJob] = useState<Job | null>(null);
  const [savedJobIds, setSavedJobIds] = useState<string[]>([]);

  // Filter parameters state
  const [isFilterOpen, setIsFilterOpen] = useState(false);
  const [minScoreFilter, setMinScoreFilter] = useState<number>(0);
  const [locationFilter, setLocationFilter] = useState<string>("all");

  useEffect(() => {
    try {
      const savedRaw = localStorage.getItem("hirenix_saved_jobs");
      if (savedRaw) {
        const list = JSON.parse(savedRaw);
        if (Array.isArray(list)) {
          setSavedJobIds(list.map((item: { id: string }) => item.id));
        }
      }
    } catch {
      // Ignored
    }
  }, []);

  const handleToggleBookmark = (job: Job, e?: React.MouseEvent) => {
    e?.stopPropagation();
    try {
      const savedRaw = localStorage.getItem("hirenix_saved_jobs");
      let list: Array<{
        id: string;
        title: string;
        company: string;
        location: string;
        alignment_score: number;
        reason: string;
        apply_url: string;
      }> = savedRaw ? JSON.parse(savedRaw) : [];

      const exists = list.some((item) => item.id === job.id);
      if (exists) {
        list = list.filter((item) => item.id !== job.id);
        localStorage.setItem("hirenix_saved_jobs", JSON.stringify(list));
        setSavedJobIds(list.map((item) => item.id));
        toast.success(`Removed ${job.company} from Saved Jobs.`);
      } else {
        list.push({
          id: job.id,
          title: job.title,
          company: job.company,
          location: job.location,
          alignment_score: job.score,
          reason: job.description,
          apply_url: "#",
        });
        localStorage.setItem("hirenix_saved_jobs", JSON.stringify(list));
        setSavedJobIds(list.map((item) => item.id));
        toast.success(
          `Saved ${job.title} at ${job.company} to Saved Positions!`,
        );
      }
    } catch {
      toast.error("Failed to update saved jobs.");
    }
  };

  const jobs: Job[] = [
    {
      id: "job-1",
      title: "Senior AI Infrastructure Engineer",
      company: "Anthropic",
      location: "San Francisco, CA (Hybrid)",
      type: "Full-time",
      salary: "$190,000 - $240,000",
      score: 92,
      postedDate: "2 days ago",
      requiredSkills: [
        "Python",
        "FastAPI",
        "PyTorch",
        "RAG Architecture",
        "AWS Bedrock",
        "Docker",
      ],
      candidateSkills: [
        { name: "Python", matched: true },
        { name: "FastAPI", matched: true },
        { name: "RAG Architecture", matched: true },
        { name: "Docker", matched: true },
        { name: "PyTorch", matched: true },
        { name: "AWS Bedrock", matched: false },
      ],
      description:
        "Building production LLM inference pipelines, fine-tuning infrastructure, and vector search systems at scale.",
    },
    {
      id: "job-2",
      title: "Backend Platform Engineer",
      company: "Stripe",
      location: "Remote (US/Canada)",
      type: "Full-time",
      salary: "$180,000 - $220,000",
      score: 87,
      postedDate: "1 day ago",
      requiredSkills: [
        "Go",
        "PostgreSQL",
        "Kafka",
        "Docker",
        "Kubernetes",
        "gRPC",
      ],
      candidateSkills: [
        { name: "Go", matched: true },
        { name: "PostgreSQL", matched: true },
        { name: "Docker", matched: true },
        { name: "Kafka", matched: true },
        { name: "Kubernetes", matched: false },
        { name: "gRPC", matched: false },
      ],
      description:
        "Architect high-throughput payment processing APIs and distributed database storage primitives.",
    },
    {
      id: "job-3",
      title: "LLM Systems Engineer",
      company: "Scale AI",
      location: "New York, NY",
      type: "Full-time",
      salary: "$175,000 - $215,000",
      score: 84,
      postedDate: "3 days ago",
      requiredSkills: [
        "Python",
        "Vector Databases",
        "LangChain",
        "Ray",
        "AWS",
        "FastAPI",
      ],
      candidateSkills: [
        { name: "Python", matched: true },
        { name: "FastAPI", matched: true },
        { name: "Vector Databases", matched: true },
        { name: "LangChain", matched: true },
        { name: "AWS", matched: false },
        { name: "Ray", matched: false },
      ],
      description:
        "Scale automated data labeling agent loops and vector retrieval models for enterprise foundation models.",
    },
  ];

  const activeFilterCount =
    (minScoreFilter > 0 ? 1 : 0) + (locationFilter !== "all" ? 1 : 0);

  const resetFilters = () => {
    setMinScoreFilter(0);
    setLocationFilter("all");
    setSearchQuery("");
  };

  const filteredJobs = jobs.filter((j) => {
    const matchesQuery =
      j.title.toLowerCase().includes(searchQuery.toLowerCase()) ||
      j.company.toLowerCase().includes(searchQuery.toLowerCase()) ||
      j.requiredSkills.some((s) =>
        s.toLowerCase().includes(searchQuery.toLowerCase()),
      );
    const matchesScore = j.score >= minScoreFilter;
    const matchesLocation =
      locationFilter === "all" ||
      j.location.toLowerCase().includes(locationFilter.toLowerCase());
    return matchesQuery && matchesScore && matchesLocation;
  });

  const activeJob =
    selectedJob && filteredJobs.some((j) => j.id === selectedJob.id)
      ? selectedJob
      : filteredJobs[0] || jobs[0];

  const matchedSkills = activeJob.candidateSkills.filter((s) => s.matched);
  const missingSkills = activeJob.candidateSkills.filter((s) => !s.matched);

  return (
    <div className="space-y-6">
      {/* Header Bar */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 p-6 rounded-xl bg-card border border-border">
        <div>
          <div className="flex items-center gap-2 text-xs font-mono font-bold text-primary uppercase tracking-wider">
            <Briefcase size={14} /> Recruiting Intelligence
          </div>
          <h1 className="text-2xl font-bold font-heading text-foreground mt-1">
            Job Discovery & Compatibility Matrix
          </h1>
          <p className="text-xs text-muted-foreground mt-1">
            Search verified positions and evaluate side-by-side technical skill
            alignment.
          </p>
        </div>
      </div>

      {/* Search & Filter Bar */}
      <div className="space-y-3">
        <div className="flex flex-col sm:flex-row items-center gap-3">
          <div className="relative flex-1 w-full">
            <Search
              size={16}
              className="absolute left-3 top-1/2 -translate-y-1/2 text-muted-foreground"
            />
            <input
              type="text"
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              placeholder="Filter roles, companies, or tech stack (e.g. 'FastAPI', 'Anthropic', 'Go')..."
              className="w-full pl-9 pr-4 py-2 text-xs bg-card border border-border rounded-lg focus:outline-none focus:border-primary text-foreground"
            />
          </div>
          <div className="flex items-center gap-2 w-full sm:w-auto">
            <Button
              variant={
                isFilterOpen || activeFilterCount > 0 ? "primary" : "outline"
              }
              size="sm"
              onClick={() => setIsFilterOpen(!isFilterOpen)}
              className="cursor-pointer"
            >
              <SlidersHorizontal size={14} className="mr-1.5" /> Filter
              Parameters
              {activeFilterCount > 0 && (
                <span className="ml-1.5 px-1.5 py-0.2 rounded-full bg-primary-foreground/20 text-[10px] font-mono font-bold">
                  {activeFilterCount}
                </span>
              )}
            </Button>
          </div>
        </div>

        {/* Working Filter Parameters Drawer */}
        {isFilterOpen && (
          <div className="p-4 rounded-xl bg-card border border-border shadow-xs animate-in fade-in duration-150 space-y-4">
            <div className="flex items-center justify-between border-b border-border/60 pb-2">
              <span className="text-xs font-mono font-bold uppercase tracking-wider text-muted-foreground">
                Active Filter Parameters
              </span>
              {activeFilterCount > 0 && (
                <button
                  onClick={resetFilters}
                  className="flex items-center gap-1 text-[11px] font-medium text-primary hover:underline cursor-pointer"
                >
                  <RotateCcw size={12} /> Reset Filters
                </button>
              )}
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-3 gap-4 text-xs">
              <div className="space-y-1.5">
                <label className="text-[11px] font-semibold text-foreground">
                  Minimum Alignment Score
                </label>
                <div className="flex gap-1.5">
                  {[
                    { label: "All", value: 0 },
                    { label: "85%+", value: 85 },
                    { label: "90%+", value: 90 },
                  ].map((lvl) => (
                    <button
                      key={lvl.value}
                      onClick={() => setMinScoreFilter(lvl.value)}
                      className={`px-3 py-1 rounded-md text-[11px] font-medium border transition-colors cursor-pointer ${
                        minScoreFilter === lvl.value
                          ? "bg-primary text-primary-foreground border-primary"
                          : "bg-muted/50 text-muted-foreground border-border hover:text-foreground"
                      }`}
                    >
                      {lvl.label}
                    </button>
                  ))}
                </div>
              </div>

              <div className="space-y-1.5">
                <label className="text-[11px] font-semibold text-foreground">
                  Location & Workplace
                </label>
                <div className="flex gap-1.5">
                  {[
                    { label: "All", value: "all" },
                    { label: "Remote", value: "remote" },
                    { label: "Hybrid", value: "hybrid" },
                  ].map((loc) => (
                    <button
                      key={loc.value}
                      onClick={() => setLocationFilter(loc.value)}
                      className={`px-3 py-1 rounded-md text-[11px] font-medium border transition-colors cursor-pointer ${
                        locationFilter === loc.value
                          ? "bg-primary text-primary-foreground border-primary"
                          : "bg-muted/50 text-muted-foreground border-border hover:text-foreground"
                      }`}
                    >
                      {loc.label}
                    </button>
                  ))}
                </div>
              </div>
            </div>
          </div>
        )}
      </div>

      {/* Split Workstation View */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        {/* Left Column: Job Search Table/List */}
        <div className="lg:col-span-6 space-y-3">
          <div className="text-xs font-mono uppercase text-muted-foreground font-bold px-1 flex justify-between items-center">
            <span>Matched Openings ({filteredJobs.length})</span>
            {savedJobIds.length > 0 && (
              <span className="text-[11px] text-primary font-normal">
                {savedJobIds.length} bookmarked
              </span>
            )}
          </div>

          {filteredJobs.length === 0 ? (
            <div className="p-8 rounded-xl border border-dashed border-border text-center space-y-2">
              <p className="text-sm font-semibold text-foreground">
                No matching opportunities found
              </p>
              <p className="text-xs text-muted-foreground">
                Try widening your search terms or resetting the filter
                parameters.
              </p>
              <Button
                variant="outline"
                size="sm"
                onClick={resetFilters}
                className="mt-2"
              >
                Reset All Filters
              </Button>
            </div>
          ) : (
            filteredJobs.map((job) => {
              const isSelected = activeJob.id === job.id;
              const isSaved = savedJobIds.includes(job.id);
              return (
                <div
                  key={job.id}
                  onClick={() => setSelectedJob(job)}
                  className={`p-4 rounded-xl border transition-all cursor-pointer space-y-3 relative group ${
                    isSelected
                      ? "border-primary bg-primary/5 shadow-xs"
                      : "border-border bg-card hover:border-slate-300 dark:hover:border-slate-700"
                  }`}
                >
                  <div className="flex items-start justify-between gap-3">
                    <div>
                      <h3 className="font-bold text-sm text-foreground">
                        {job.title}
                      </h3>
                      <div className="text-xs text-muted-foreground flex items-center gap-2 mt-0.5">
                        <span className="font-medium text-foreground">
                          {job.company}
                        </span>{" "}
                        • <span>{job.location}</span>
                      </div>
                    </div>
                    <div className="flex items-center gap-1.5 shrink-0">
                      <span className="px-2 py-0.5 rounded font-mono font-bold text-xs bg-emerald-500/10 text-emerald-600 dark:text-emerald-400 border border-emerald-500/20">
                        {job.score}% Match
                      </span>
                      <button
                        onClick={(e) => handleToggleBookmark(job, e)}
                        className={`p-1 rounded-md transition-colors ${
                          isSaved
                            ? "text-primary bg-primary/10"
                            : "text-muted-foreground hover:text-foreground"
                        }`}
                        title={isSaved ? "Remove from Saved" : "Save Job"}
                        aria-label={`Bookmark ${job.title}`}
                      >
                        <Bookmark
                          size={15}
                          className={isSaved ? "fill-primary text-primary" : ""}
                        />
                      </button>
                    </div>
                  </div>

                  <div className="flex flex-wrap gap-1">
                    {job.requiredSkills.map((s) => (
                      <span
                        key={s}
                        className="px-2 py-0.5 rounded bg-muted text-[10px] font-mono text-foreground"
                      >
                        {s}
                      </span>
                    ))}
                  </div>

                  <div className="flex items-center justify-between text-[11px] text-muted-foreground pt-1 border-t border-border/60">
                    <span>{job.salary}</span>
                    <span>{job.postedDate}</span>
                  </div>
                </div>
              );
            })
          )}
        </div>

        {/* Right Column: Compatibility Matrix Detail Workstation */}
        <div className="lg:col-span-6 space-y-6">
          <Card key={activeJob.id} className="border-primary/30">
            <CardHeader className="pb-4">
              <div className="flex items-start justify-between gap-3">
                <div>
                  <CardTitle className="text-lg font-bold">
                    {activeJob.title}
                  </CardTitle>
                  <CardDescription className="text-xs mt-0.5">
                    {activeJob.company} • {activeJob.location}
                  </CardDescription>
                </div>
                <div className="flex items-center gap-2">
                  <span className="px-2.5 py-1 rounded font-mono font-bold text-xs bg-emerald-500/10 text-emerald-600 dark:text-emerald-400 border border-emerald-500/20">
                    {activeJob.score}% Alignment
                  </span>
                  <button
                    onClick={() => handleToggleBookmark(activeJob)}
                    className={`p-1.5 rounded-lg border transition-all cursor-pointer ${
                      savedJobIds.includes(activeJob.id)
                        ? "border-primary bg-primary/10 text-primary"
                        : "border-border bg-card text-muted-foreground hover:text-foreground"
                    }`}
                    title={
                      savedJobIds.includes(activeJob.id)
                        ? "Remove Bookmark"
                        : "Bookmark Role"
                    }
                    aria-label="Bookmark this role"
                  >
                    <Bookmark
                      size={15}
                      className={
                        savedJobIds.includes(activeJob.id)
                          ? "fill-primary text-primary"
                          : ""
                      }
                    />
                  </button>
                </div>
              </div>

              <div className="flex items-center gap-3 pt-3">
                <Link href="/dashboard/career/resume">
                  <Button size="sm" variant="primary">
                    <FileText size={14} className="mr-1.5" /> Tailor Resume for
                    Role
                  </Button>
                </Link>
                <Link href="/dashboard/preparation/interviews">
                  <Button size="sm" variant="outline">
                    <Mic size={14} className="mr-1.5" /> Practice Role Interview
                  </Button>
                </Link>
              </div>
            </CardHeader>

            <CardContent className="space-y-6 text-xs">
              {/* Description */}
              <div className="space-y-1">
                <div className="font-mono text-[10px] font-bold uppercase text-muted-foreground">
                  Role Overview
                </div>
                <p className="text-muted-foreground leading-relaxed">
                  {activeJob.description}
                </p>
              </div>

              {/* Candidate vs Job Matrix */}
              <div className="space-y-3">
                <div className="font-mono text-[10px] font-bold uppercase text-muted-foreground flex justify-between">
                  <span>Skill Requirement Alignment</span>
                  <span>Candidate Status</span>
                </div>

                <div className="divide-y divide-border border border-border rounded-lg overflow-hidden bg-card">
                  {activeJob.candidateSkills.map((sk) => (
                    <div
                      key={sk.name}
                      className="flex items-center justify-between p-3 text-xs"
                    >
                      <span className="font-medium text-foreground">
                        {sk.name}
                      </span>
                      {sk.matched ? (
                        <span className="inline-flex items-center gap-1 font-mono text-[11px] font-bold text-emerald-600 dark:text-emerald-400">
                          <CheckCircle2 size={13} /> Matched in Resume
                        </span>
                      ) : (
                        <span className="inline-flex items-center gap-1 font-mono text-[11px] font-bold text-amber-600 dark:text-amber-400">
                          <AlertCircle size={13} /> Missing Gap
                        </span>
                      )}
                    </div>
                  ))}
                </div>
              </div>

              {/* Dynamic Action Recommendation */}
              <div className="p-4 rounded-lg bg-muted/60 border border-border space-y-2">
                <div className="font-mono text-[10px] font-bold uppercase text-primary flex items-center gap-1.5">
                  <Zap size={12} /> Hirenix Analysis Insight
                </div>
                <p className="text-muted-foreground leading-relaxed text-[11px]">
                  {missingSkills.length > 0 ? (
                    <>
                      You have matched {matchedSkills.length} out of{" "}
                      {activeJob.candidateSkills.length} core technical
                      requirements for {activeJob.title} at {activeJob.company}.
                      Adding{" "}
                      {missingSkills
                        .slice(0, 2)
                        .map((s) => `"${s.name}"`)
                        .join(" and ")}{" "}
                      experience will increase your alignment to{" "}
                      {Math.min(98, activeJob.score + 10)}%+.
                    </>
                  ) : (
                    <>
                      You have matched all {matchedSkills.length} required
                      competencies for {activeJob.title} at {activeJob.company}.
                      Your profile provides complete technical coverage for this
                      position.
                    </>
                  )}
                </p>
              </div>
            </CardContent>
          </Card>
        </div>
      </div>
    </div>
  );
}
