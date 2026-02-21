"use client";

import { useEffect, useRef, useState } from "react";
import { useRouter } from "next/navigation";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { players as playersApi } from "@/lib/api";
import { getToken } from "@/lib/auth";
import type { AnalysisResult } from "@/types";

// ── Types ─────────────────────────────────────────────────────────────────────

type Result = "win" | "draw" | "loss";
type PageState = "idle" | "processing" | "done";

const PROCESSING_STEPS = [
  "Uploading video...",
  "Tracking player movements...",
  "Extracting performance metrics...",
  "Calculating ELO delta...",
];

// ── Sub-components ────────────────────────────────────────────────────────────

function MetricBar({ label, value }: { label: string; value: number }) {
  const pct = Math.round(value);
  const color =
    pct >= 70 ? "bg-green-500" : pct >= 45 ? "bg-amber-400" : "bg-red-500";
  return (
    <div className="flex flex-col gap-1">
      <div className="flex justify-between text-xs">
        <span className="text-muted-foreground">{label}</span>
        <span className="font-semibold tabular-nums">{pct}</span>
      </div>
      <div className="h-1.5 rounded-full bg-zinc-800 overflow-hidden">
        <div
          className={`h-full rounded-full transition-all duration-700 ${color}`}
          style={{ width: `${pct}%` }}
        />
      </div>
    </div>
  );
}

// ── Page ──────────────────────────────────────────────────────────────────────

export default function AnalyzePage() {
  const router = useRouter();
  const fileRef = useRef<HTMLInputElement>(null);

  const [state, setState] = useState<PageState>("idle");
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [matchResult, setMatchResult] = useState<Result>("win");
  const [opponentElo, setOpponentElo] = useState("1200");
  const [stepIndex, setStepIndex] = useState(0);
  const [analysis, setAnalysis] = useState<AnalysisResult | null>(null);
  const [error, setError] = useState<string | null>(null);

  // Redirect if not logged in
  useEffect(() => {
    if (!getToken()) router.push("/login");
  }, [router]);

  // Step-by-step animation during processing
  useEffect(() => {
    if (state !== "processing") return;
    setStepIndex(0);
    const timers = PROCESSING_STEPS.map((_, i) =>
      setTimeout(() => setStepIndex(i), i * 900)
    );
    return () => timers.forEach(clearTimeout);
  }, [state]);

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    if (!selectedFile) return;

    const token = getToken();
    if (!token) return router.push("/login");

    setError(null);
    setState("processing");

    // Minimum display time so the animation feels intentional
    const minDelay = new Promise((r) => setTimeout(r, 3200));

    try {
      const [result] = await Promise.all([
        playersApi.analyze(
          {
            video: selectedFile,
            result: matchResult,
            opponent_elo: Number(opponentElo) || 1200,
          },
          token
        ),
        minDelay,
      ]);
      setAnalysis(result);
      setState("done");
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Analysis failed");
      setState("idle");
    }
  }

  // ── Idle: form ───────────────────────────────────────────────────────────────

  if (state === "idle") {
    return (
      <div className="max-w-lg mx-auto flex flex-col gap-6">
        <div>
          <h1 className="text-2xl font-bold">Analyze match</h1>
          <p className="text-sm text-muted-foreground mt-1">
            Upload your match footage to extract performance metrics and update your ELO.
          </p>
        </div>

        <form onSubmit={handleSubmit} className="flex flex-col gap-5">

          {/* Video upload */}
          <Card>
            <CardContent className="pt-5">
              <div
                className="border-2 border-dashed border-zinc-700 rounded-xl p-8 text-center cursor-pointer hover:border-zinc-500 transition-colors"
                onClick={() => fileRef.current?.click()}
              >
                {selectedFile ? (
                  <div className="flex flex-col items-center gap-1">
                    <span className="text-2xl">🎬</span>
                    <p className="text-sm font-medium mt-1">{selectedFile.name}</p>
                    <p className="text-xs text-muted-foreground">
                      {(selectedFile.size / 1024 / 1024).toFixed(1)} MB
                    </p>
                    <button
                      type="button"
                      className="text-xs text-muted-foreground underline mt-1"
                      onClick={(ev) => { ev.stopPropagation(); setSelectedFile(null); }}
                    >
                      Remove
                    </button>
                  </div>
                ) : (
                  <div className="flex flex-col items-center gap-1 text-muted-foreground">
                    <span className="text-3xl">📹</span>
                    <p className="text-sm font-medium mt-1">Drop video here or click to browse</p>
                    <p className="text-xs">MP4, MOV, AVI — any format</p>
                  </div>
                )}
              </div>
              <input
                ref={fileRef}
                type="file"
                accept="video/*"
                className="hidden"
                onChange={(e) => setSelectedFile(e.target.files?.[0] ?? null)}
              />
            </CardContent>
          </Card>

          {/* Match result */}
          <Card>
            <CardHeader><CardTitle className="text-sm">Match result</CardTitle></CardHeader>
            <CardContent>
              <div className="grid grid-cols-3 gap-2">
                {(["win", "draw", "loss"] as const).map((r) => (
                  <button
                    key={r}
                    type="button"
                    onClick={() => setMatchResult(r)}
                    className={`py-2 rounded-lg text-sm font-semibold border transition-colors capitalize
                      ${matchResult === r
                        ? r === "win"  ? "bg-green-500/20 border-green-500/60 text-green-300"
                        : r === "draw" ? "bg-amber-500/20 border-amber-500/60 text-amber-300"
                        :               "bg-red-500/20   border-red-500/60   text-red-300"
                        : "bg-zinc-900 border-zinc-700 text-muted-foreground hover:border-zinc-500"
                      }`}
                  >
                    {r}
                  </button>
                ))}
              </div>
            </CardContent>
          </Card>

          {/* Opponent ELO */}
          <Card>
            <CardHeader><CardTitle className="text-sm">Opponent team ELO</CardTitle></CardHeader>
            <CardContent>
              <input
                type="number"
                value={opponentElo}
                onChange={(e) => setOpponentElo(e.target.value)}
                className="w-full bg-zinc-900 border border-zinc-700 rounded-lg px-3 py-2 text-sm focus:outline-none focus:border-zinc-500"
                min={600}
                max={2000}
                placeholder="1200"
              />
              <p className="text-xs text-muted-foreground mt-1.5">
                Used to calculate the expected result. Leave as 1200 if unknown.
              </p>
            </CardContent>
          </Card>

          {error && <p className="text-sm text-red-400">{error}</p>}

          <Button type="submit" disabled={!selectedFile} className="w-full">
            Analyze match
          </Button>
        </form>
      </div>
    );
  }

  // ── Processing ───────────────────────────────────────────────────────────────

  if (state === "processing") {
    return (
      <div className="max-w-lg mx-auto flex flex-col items-center gap-8 pt-12">
        <div className="text-5xl animate-bounce">⚽</div>
        <div className="flex flex-col gap-3 w-full max-w-xs">
          {PROCESSING_STEPS.map((step, i) => (
            <div
              key={step}
              className={`flex items-center gap-2.5 text-sm transition-opacity duration-500 ${
                i <= stepIndex ? "opacity-100" : "opacity-20"
              }`}
            >
              <span className={i < stepIndex ? "text-green-400" : i === stepIndex ? "text-white" : "text-zinc-600"}>
                {i < stepIndex ? "✓" : i === stepIndex ? "›" : "·"}
              </span>
              <span className={i === stepIndex ? "text-white font-medium" : "text-muted-foreground"}>
                {step}
              </span>
            </div>
          ))}
        </div>
      </div>
    );
  }

  // ── Results ──────────────────────────────────────────────────────────────────

  if (!analysis) return null;

  const deltaPos = analysis.elo_delta >= 0;
  const resultLabel = analysis.actual_result === 1 ? "Win" : analysis.actual_result === 0.5 ? "Draw" : "Loss";
  const resultColor = analysis.actual_result === 1 ? "text-green-400" : analysis.actual_result === 0.5 ? "text-amber-400" : "text-red-400";

  return (
    <div className="max-w-lg mx-auto flex flex-col gap-5">

      {/* ELO summary banner */}
      <Card className={`border ${deltaPos ? "border-green-500/30 bg-green-500/5" : "border-red-500/30 bg-red-500/5"}`}>
        <CardContent className="pt-5 pb-4">
          <div className="flex items-center justify-between">
            <div>
              <p className="text-xs text-muted-foreground uppercase tracking-wide mb-1">ELO updated</p>
              <div className="flex items-baseline gap-2">
                <span className="text-2xl font-bold tabular-nums">{Math.round(analysis.elo_after)}</span>
                <Badge
                  variant="outline"
                  className={`text-sm font-bold tabular-nums ${deltaPos ? "border-green-500/50 text-green-400" : "border-red-500/50 text-red-400"}`}
                >
                  {deltaPos ? "+" : ""}{analysis.elo_delta.toFixed(1)}
                </Badge>
              </div>
              <p className="text-xs text-muted-foreground mt-0.5">
                was {Math.round(analysis.elo_before)}
              </p>
            </div>
            <span className={`text-3xl font-black ${resultColor}`}>
              {resultLabel[0]}
            </span>
          </div>
        </CardContent>
      </Card>

      {/* Performance metrics */}
      <Card>
        <CardHeader><CardTitle className="text-base">Performance metrics</CardTitle></CardHeader>
        <CardContent className="flex flex-col gap-4">
          {Object.values(analysis.metrics).map((m) => (
            <MetricBar key={m.label} label={m.label} value={m.value} />
          ))}
          <div className="flex justify-between text-xs pt-1 border-t border-border">
            <span className="text-muted-foreground">Performance score</span>
            <span className={`font-bold tabular-nums ${analysis.performance_score >= 0 ? "text-green-400" : "text-red-400"}`}>
              {analysis.performance_score >= 0 ? "+" : ""}{analysis.performance_score.toFixed(2)}
            </span>
          </div>
        </CardContent>
      </Card>

      {/* ELO formula breakdown */}
      <Card>
        <CardHeader><CardTitle className="text-base">ELO breakdown</CardTitle></CardHeader>
        <CardContent className="flex flex-col gap-2 text-sm">
          <div className="flex justify-between text-muted-foreground text-xs mb-1 font-mono">
            <span>ΔE = K(actual − expected) + α × perf</span>
          </div>
          <div className="flex justify-between">
            <span className="text-muted-foreground">Actual result</span>
            <span className={`font-medium ${resultColor}`}>{resultLabel} ({analysis.actual_result})</span>
          </div>
          <div className="flex justify-between">
            <span className="text-muted-foreground">Expected result</span>
            <span className="tabular-nums">{analysis.expected_result.toFixed(3)}</span>
          </div>
          <div className="flex justify-between">
            <span className="text-muted-foreground">Outcome component <span className="text-xs">(K=25)</span></span>
            <span className={`font-semibold tabular-nums ${analysis.k_component >= 0 ? "text-green-400" : "text-red-400"}`}>
              {analysis.k_component >= 0 ? "+" : ""}{analysis.k_component.toFixed(2)}
            </span>
          </div>
          <div className="flex justify-between">
            <span className="text-muted-foreground">Metrics component <span className="text-xs">(α=0.4)</span></span>
            <span className={`font-semibold tabular-nums ${analysis.alpha_component >= 0 ? "text-green-400" : "text-red-400"}`}>
              {analysis.alpha_component >= 0 ? "+" : ""}{analysis.alpha_component.toFixed(2)}
            </span>
          </div>
          <div className="flex justify-between pt-2 border-t border-border font-bold">
            <span>Total Δ ELO</span>
            <span className={`tabular-nums text-base ${deltaPos ? "text-green-400" : "text-red-400"}`}>
              {deltaPos ? "+" : ""}{analysis.elo_delta.toFixed(2)}
            </span>
          </div>
        </CardContent>
      </Card>

      <Button variant="outline" onClick={() => { setAnalysis(null); setSelectedFile(null); setState("idle"); }}>
        Analyze another match
      </Button>

    </div>
  );
}
