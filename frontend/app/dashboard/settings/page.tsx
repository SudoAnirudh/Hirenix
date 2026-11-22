"use client";

import React, { useState, useEffect } from "react";
import {
  Settings,
  User,
  ShieldCheck,
  Github,
  Linkedin,
  Save,
  RefreshCw,
  Unlink,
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
import { getLatestLinkedin } from "@/lib/api";

export default function SettingsPage() {
  const [activeTab, setActiveTab] = useState<"account" | "integrations">(
    "account",
  );
  const [saved, setSaved] = useState(false);
  const [githubConnected, setGithubConnected] = useState(true);
  const [linkedinConnected, setLinkedinConnected] = useState(false);
  const [resyncingGithub, setResyncingGithub] = useState(false);
  const [resyncingLinkedin, setResyncingLinkedin] = useState(false);

  useEffect(() => {
    getLatestLinkedin()
      .then((data) => {
        const score =
          (data as any)?.metrics?.overall_score ?? data?.overall_score;
        if (data && score > 0) {
          setLinkedinConnected(true);
        } else {
          setLinkedinConnected(false);
        }
      })
      .catch(() => setLinkedinConnected(false));
  }, []);

  const handleResyncGithub = () => {
    setResyncingGithub(true);
    setTimeout(() => {
      setResyncingGithub(false);
      toast.success("GitHub repositories and commits re-synced!");
    }, 1200);
  };

  const handleDisconnectGithub = () => {
    setGithubConnected(false);
    toast.success("GitHub account disconnected.");
  };

  const handleConnectGithub = () => {
    setGithubConnected(true);
    toast.success("GitHub account connected.");
  };

  const handleResyncLinkedin = () => {
    setResyncingLinkedin(true);
    setTimeout(() => {
      setResyncingLinkedin(false);
      toast.success("LinkedIn audit profile data re-synced!");
    }, 1200);
  };

  const handleDisconnectLinkedin = () => {
    setLinkedinConnected(false);
    toast.success("LinkedIn profile disconnected.");
  };

  const handleConnectLinkedin = () => {
    setLinkedinConnected(true);
    toast.success("LinkedIn profile connected.");
  };

  const [targetRole, setTargetRole] = useState("AI / Backend Engineer");
  const [targetLocation, setTargetLocation] = useState(
    "San Francisco, CA / Remote",
  );
  const [targetSalary, setTargetSalary] = useState("$180,000+");

  const handleSave = () => {
    if (typeof window !== "undefined") {
      localStorage.setItem("hirenix_target_role", targetRole);
    }
    setSaved(true);
    setTimeout(() => setSaved(false), 1500);
  };

  return (
    <div className="space-y-6">
      {/* Header Bar */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 p-6 rounded-xl bg-card border border-border">
        <div>
          <div className="flex items-center gap-2 text-xs font-mono font-bold text-primary uppercase tracking-wider">
            <Settings size={14} /> System Configuration
          </div>
          <h1 className="text-2xl font-bold font-heading text-foreground mt-1">
            Workstation Settings & Integrations
          </h1>
          <p className="text-xs text-muted-foreground mt-1">
            Manage target roles, connected accounts, and AI preference
            parameters.
          </p>
        </div>

        <div className="flex items-center gap-2 border border-border rounded-lg p-1 bg-muted/50 text-xs shrink-0">
          <button
            onClick={() => setActiveTab("account")}
            className={`px-3 py-1.5 rounded-md font-semibold transition-colors ${
              activeTab === "account"
                ? "bg-card text-foreground shadow-xs"
                : "text-muted-foreground hover:text-foreground"
            }`}
          >
            Target Preferences
          </button>
          <button
            onClick={() => setActiveTab("integrations")}
            className={`px-3 py-1.5 rounded-md font-semibold transition-colors ${
              activeTab === "integrations"
                ? "bg-card text-foreground shadow-xs"
                : "text-muted-foreground hover:text-foreground"
            }`}
          >
            Connected Accounts
          </button>
        </div>
      </div>

      {activeTab === "account" && (
        <Card>
          <CardHeader>
            <CardTitle className="text-base font-bold">
              Target Career Preferences
            </CardTitle>
            <CardDescription className="text-xs">
              Hirenix matching algorithms use these settings to rank job
              openings and compute skill gap vectors.
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-4 text-xs">
            <div className="space-y-1">
              <label className="font-semibold text-foreground">
                Target Role Title
              </label>
              <input
                type="text"
                value={targetRole}
                onChange={(e) => setTargetRole(e.target.value)}
                className="w-full p-2.5 bg-muted/50 border border-border rounded-lg font-mono text-xs text-foreground focus:outline-none focus:border-primary"
              />
            </div>

            <div className="space-y-1">
              <label className="font-semibold text-foreground">
                Target Work Locations
              </label>
              <input
                type="text"
                value={targetLocation}
                onChange={(e) => setTargetLocation(e.target.value)}
                className="w-full p-2.5 bg-muted/50 border border-border rounded-lg font-mono text-xs text-foreground focus:outline-none focus:border-primary"
              />
            </div>

            <div className="space-y-1">
              <label className="font-semibold text-foreground">
                Minimum Target Salary
              </label>
              <input
                type="text"
                value={targetSalary}
                onChange={(e) => setTargetSalary(e.target.value)}
                className="w-full p-2.5 bg-muted/50 border border-border rounded-lg font-mono text-xs text-foreground focus:outline-none focus:border-primary"
              />
            </div>

            <div className="pt-2 flex items-center justify-between">
              <Button onClick={handleSave} variant="primary" size="sm">
                <Save size={14} className="mr-1.5" /> Save Preferences
              </Button>

              {saved && (
                <span className="font-mono text-xs text-emerald-600 font-bold">
                  ✓ Settings Saved Successfully
                </span>
              )}
            </div>
          </CardContent>
        </Card>
      )}

      {activeTab === "integrations" && (
        <div className="space-y-4">
          <Card>
            <CardHeader className="pb-3">
              <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
                <div className="flex items-center gap-3">
                  <div className="p-2 rounded-lg bg-muted text-foreground border border-border">
                    <Github size={20} />
                  </div>
                  <div>
                    <CardTitle className="text-sm font-bold">
                      GitHub Account Integration
                    </CardTitle>
                    <CardDescription className="text-xs">
                      {githubConnected
                        ? "Synchronized handle: @sudo-anirudh"
                        : "Account currently disconnected"}
                    </CardDescription>
                  </div>
                </div>
                <div className="flex items-center gap-2">
                  <span
                    className={`font-mono text-[10px] font-bold px-2 py-0.5 rounded border ${
                      githubConnected
                        ? "bg-emerald-500/10 text-emerald-600 dark:text-emerald-400 border-emerald-500/20"
                        : "bg-muted text-muted-foreground border-border"
                    }`}
                  >
                    {githubConnected ? "CONNECTED & SYNCED" : "DISCONNECTED"}
                  </span>
                  {githubConnected ? (
                    <>
                      <Button
                        size="sm"
                        variant="outline"
                        onClick={handleResyncGithub}
                        disabled={resyncingGithub}
                        className="text-xs h-7 px-2.5"
                      >
                        <RefreshCw
                          size={12}
                          className={`mr-1 ${resyncingGithub ? "animate-spin" : ""}`}
                        />
                        {resyncingGithub ? "Syncing..." : "Re-sync"}
                      </Button>
                      <Button
                        size="sm"
                        variant="outline"
                        onClick={handleDisconnectGithub}
                        className="text-xs h-7 px-2.5 text-rose-500 hover:text-rose-600"
                      >
                        <Unlink size={12} className="mr-1" /> Disconnect
                      </Button>
                    </>
                  ) : (
                    <Button
                      size="sm"
                      variant="primary"
                      onClick={handleConnectGithub}
                      className="text-xs h-7 px-3"
                    >
                      Connect Account
                    </Button>
                  )}
                </div>
              </div>
            </CardHeader>
          </Card>

          <Card>
            <CardHeader className="pb-3">
              <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
                <div className="flex items-center gap-3">
                  <div className="p-2 rounded-lg bg-muted text-foreground border border-border">
                    <Linkedin size={20} className="text-[#0A66C2]" />
                  </div>
                  <div>
                    <CardTitle className="text-sm font-bold">
                      LinkedIn Profile Audit
                    </CardTitle>
                    <CardDescription className="text-xs">
                      {linkedinConnected
                        ? "Verified PDF profile audit active"
                        : "No LinkedIn profile linked"}
                    </CardDescription>
                  </div>
                </div>
                <div className="flex items-center gap-2">
                  <span
                    className={`font-mono text-[10px] font-bold px-2 py-0.5 rounded border ${
                      linkedinConnected
                        ? "bg-emerald-500/10 text-emerald-600 dark:text-emerald-400 border-emerald-500/20"
                        : "bg-muted text-muted-foreground border-border"
                    }`}
                  >
                    {linkedinConnected ? "CONNECTED" : "DISCONNECTED"}
                  </span>
                  {linkedinConnected ? (
                    <>
                      <Button
                        size="sm"
                        variant="outline"
                        onClick={handleResyncLinkedin}
                        disabled={resyncingLinkedin}
                        className="text-xs h-7 px-2.5"
                      >
                        <RefreshCw
                          size={12}
                          className={`mr-1 ${resyncingLinkedin ? "animate-spin" : ""}`}
                        />
                        {resyncingLinkedin ? "Syncing..." : "Re-sync"}
                      </Button>
                      <Button
                        size="sm"
                        variant="outline"
                        onClick={handleDisconnectLinkedin}
                        className="text-xs h-7 px-2.5 text-rose-500 hover:text-rose-600"
                      >
                        <Unlink size={12} className="mr-1" /> Disconnect
                      </Button>
                    </>
                  ) : (
                    <Button
                      size="sm"
                      variant="primary"
                      onClick={handleConnectLinkedin}
                      className="text-xs h-7 px-3"
                    >
                      Connect Account
                    </Button>
                  )}
                </div>
              </div>
            </CardHeader>
          </Card>
        </div>
      )}
    </div>
  );
}
