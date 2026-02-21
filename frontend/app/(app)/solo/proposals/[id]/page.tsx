"use client";

import { useEffect, useRef, useState } from "react";
import { useParams, useRouter } from "next/navigation";
import Link from "next/link";
import { Button } from "@/components/ui/button";
import { SoloPitch } from "@/components/pitch/SoloPitch";
import { ApiError, solo as soloApi } from "@/lib/api";
import { getToken } from "@/lib/auth";
import type { FillInProposalDetail, ProposalStatus } from "@/types";

// ── Helpers ───────────────────────────────────────────────────────────────────

function fmtDate(iso: string) {
  return new Date(iso + "T00:00:00").toLocaleDateString("en-GB", {
    weekday: "short",
    day: "numeric",
    month: "short",
  });
}

function fmtTime(t: string) {
  return t.slice(0, 5);
}

function StatusBadge({ status }: { status: ProposalStatus }) {
  const styles: Record<ProposalStatus, string> = {
    PENDING:  "bg-blue-500/15 text-blue-400 border border-blue-500/30",
    ACCEPTED: "bg-green-500/15 text-green-400 border border-green-500/30",
    DECLINED: "bg-zinc-500/15 text-zinc-400 border border-zinc-500/30",
    EXPIRED:  "bg-red-500/15 text-red-400 border border-red-500/30",
  };
  return (
    <span className={`text-xs font-semibold px-2.5 py-1 rounded-full ${styles[status]}`}>
      {status}
    </span>
  );
}

// ── Countdown hook ────────────────────────────────────────────────────────────

function useCountdown(expiresAt: string, onExpired: () => void) {
  const expiredCalled = useRef(false);
  const [seconds, setSeconds] = useState(() =>
    Math.max(0, Math.floor((new Date(expiresAt).getTime() - Date.now()) / 1000))
  );

  useEffect(() => {
    if (seconds === 0 && !expiredCalled.current) {
      expiredCalled.current = true;
      onExpired();
      return;
    }
    if (seconds === 0) return;

    const t = setInterval(() => {
      setSeconds((s) => {
        if (s <= 1) {
          clearInterval(t);
          return 0;
        }
        return s - 1;
      });
    }, 1000);
    return () => clearInterval(t);
  }, [seconds]); // eslint-disable-line react-hooks/exhaustive-deps

  const mm = String(Math.floor(seconds / 60)).padStart(2, "0");
  const ss = String(seconds % 60).padStart(2, "0");
  return `${mm}:${ss}`;
}

// ── ELO delta indicator ───────────────────────────────────────────────────────

function EloDelta({ value }: { value: number }) {
  if (value === 0) return null;
  const up = value > 0;
  return (
    <span className={`text-xs font-semibold tabular-nums ${up ? "text-green-400" : "text-red-400"}`}>
      {up ? "↑" : "↓"}{Math.abs(Math.round(value))}
    </span>
  );
}

// ── Terminal states (non-pending) ─────────────────────────────────────────────

function TerminalState({ status }: { status: ProposalStatus }) {
  const config = {
    ACCEPTED: {
      icon: "✅",
      title: "You joined the squad",
      body: "Head to your matches to see the full squad details.",
      href: "/matches",
      label: "Go to matches",
    },
    DECLINED: {
      icon: "👋",
      title: "Proposal declined",
      body: "Your solo request has been re-queued. Check back for a new proposal.",
      href: "/solo",
      label: "Find another squad",
    },
    EXPIRED: {
      icon: "⏰",
      title: "Proposal expired",
      body: "You didn't respond in time. Your request is back in the queue.",
      href: "/solo",
      label: "Try again",
    },
  }[status as "ACCEPTED" | "DECLINED" | "EXPIRED"];

  if (!config) return null;

  return (
    <div className="flex flex-col items-center justify-center min-h-[62vh] gap-5 text-center px-6">
      <span className="text-5xl select-none">{config.icon}</span>
      <div>
        <h2 className="text-xl font-bold">{config.title}</h2>
        <p className="text-muted-foreground mt-2 max-w-xs">{config.body}</p>
      </div>
      <Button asChild>
        <Link href={config.href}>{config.label}</Link>
      </Button>
    </div>
  );
}

// ── Main proposal view ────────────────────────────────────────────────────────

function ProposalView({ detail, proposalId }: { detail: FillInProposalDetail; proposalId: number }) {
  const router = useRouter();
  const [acting, setActing] = useState<"accept" | "decline" | null>(null);
  const [actionError, setActionError] = useState<string | null>(null);

  const confirmedCount = detail.squad.filter((s) => s.confirmed).length;
  const totalSlots = detail.squad.length;
  const fillPct = Math.round((confirmedCount / totalSlots) * 100);
  const eloDelta = detail.team_elo_with_you - detail.team_elo;

  async function handleExpired() {
    const token = getToken();
    if (!token) return;
    try {
      await soloApi.declineProposal(proposalId, token);
    } catch {
      // best-effort — backend may have already expired it
    }
    router.push("/solo?expired=1");
  }

  const countdown = useCountdown(detail.expires_at, handleExpired);

  async function handleAccept() {
    const token = getToken();
    if (!token) { router.push("/login"); return; }
    setActing("accept");
    setActionError(null);
    try {
      await soloApi.acceptProposal(proposalId, token);
      router.push(`/solo/proposals/${proposalId}/success`);
    } catch (err) {
      setActionError(err instanceof Error ? err.message : "Failed to accept");
      setActing(null);
    }
  }

  async function handleDecline() {
    const token = getToken();
    if (!token) { router.push("/login"); return; }
    setActing("decline");
    setActionError(null);
    try {
      await soloApi.declineProposal(proposalId, token);
      router.push("/solo");
    } catch (err) {
      setActionError(err instanceof Error ? err.message : "Failed to decline");
      setActing(null);
    }
  }

  return (
    <div className="flex flex-col gap-6 max-w-md mx-auto pb-10">
      {/* Header */}
      <div className="flex items-center justify-between">
        <Link href="/solo" className="text-muted-foreground hover:text-foreground text-sm">
          ← Back
        </Link>
        <StatusBadge status={detail.status} />
      </div>

      {/* Team + match info */}
      <div className="text-center">
        <h1 className="text-2xl font-bold">{detail.team_name}</h1>
        <p className="text-sm text-muted-foreground mt-0.5">
          {detail.format} · {fmtDate(detail.preferred_date)} · {fmtTime(detail.time_start)}–{fmtTime(detail.time_end)}
        </p>
      </div>

      {/* Pitch */}
      <SoloPitch format={detail.format} confirmedCount={confirmedCount} />

      {/* Squad progress */}
      <div className="flex flex-col gap-2">
        <div className="flex items-center justify-between text-sm">
          <span className="text-muted-foreground">Squad</span>
          <span className="font-semibold tabular-nums">{confirmedCount} / {totalSlots}</span>
        </div>
        <div className="h-1.5 w-full rounded-full bg-muted overflow-hidden">
          <div
            className="h-full rounded-full bg-primary transition-all"
            style={{ width: `${fillPct}%` }}
          />
        </div>
        <p className="text-xs text-muted-foreground text-right tabular-nums">
          Expires in{" "}
          <span className="text-foreground font-semibold">{countdown}</span>
        </p>
      </div>

      {/* ELO comparison */}
      <div className="rounded-xl border bg-card p-4 flex flex-col gap-3">
        <div className="flex items-center justify-between">
          <span className="text-sm text-muted-foreground">Team ELO</span>
          <span className="font-bold tabular-nums text-lg">{Math.round(detail.team_elo)}</span>
        </div>
        <div className="flex items-center justify-between">
          <span className="text-sm text-muted-foreground">ELO with you</span>
          <div className="flex items-center gap-2">
            <EloDelta value={eloDelta} />
            <span className="font-bold tabular-nums text-lg">{Math.round(detail.team_elo_with_you)}</span>
          </div>
        </div>
        <div className="flex items-center justify-between border-t pt-3">
          <span className="text-sm text-muted-foreground">Your ELO</span>
          <span className="font-semibold tabular-nums">{Math.round(detail.your_elo)}</span>
        </div>
      </div>

      {/* Nearest field */}
      {detail.nearest_field && (
        <div className="rounded-xl border bg-card p-4 flex flex-col gap-1.5">
          <div className="flex items-start gap-2">
            <span className="text-base mt-0.5">📍</span>
            <div className="flex-1">
              <p className="font-semibold text-sm">{detail.nearest_field.name}</p>
              {detail.nearest_field.address && (
                <p className="text-xs text-muted-foreground">{detail.nearest_field.address}</p>
              )}
            </div>
            {detail.nearest_field.price_per_match != null && (
              <span className="text-sm font-semibold shrink-0">
                £{detail.nearest_field.price_per_match}
              </span>
            )}
          </div>
        </div>
      )}

      {/* Open slots note */}
      {detail.open_slots_remaining > 0 && (
        <p className="text-xs text-muted-foreground text-center">
          {detail.open_slots_remaining} more slot{detail.open_slots_remaining !== 1 ? "s" : ""} still open after you
        </p>
      )}

      {/* Actions */}
      {actionError && (
        <p className="text-sm text-destructive text-center">{actionError}</p>
      )}

      <div className="flex gap-3">
        <Button
          variant="outline"
          className="flex-1"
          onClick={handleDecline}
          disabled={acting !== null}
        >
          {acting === "decline" ? "Declining…" : "Decline"}
        </Button>
        <Button
          className="flex-1"
          onClick={handleAccept}
          disabled={acting !== null}
        >
          {acting === "accept" ? "Joining…" : "Join Squad"}
        </Button>
      </div>
    </div>
  );
}

// ── Page ─────────────────────────────────────────────────────────────────────

export default function ProposalPage() {
  const params = useParams();
  const router = useRouter();
  const proposalId = Number(params.id);

  const [detail, setDetail] = useState<FillInProposalDetail | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const token = getToken();
    if (!token) { router.push("/login"); return; }

    soloApi.getProposal(proposalId, token)
      .then(setDetail)
      .catch((err) => {
        if (err instanceof ApiError && err.status === 404) {
          setError("Proposal not found.");
        } else {
          setError(err instanceof Error ? err.message : "Failed to load proposal.");
        }
      })
      .finally(() => setLoading(false));
  }, [proposalId, router]);

  if (loading) {
    return (
      <div className="flex items-center justify-center min-h-[62vh]">
        <p className="text-muted-foreground text-sm">Loading…</p>
      </div>
    );
  }

  if (error || !detail) {
    return (
      <div className="flex flex-col items-center justify-center min-h-[62vh] gap-4 text-center">
        <p className="text-muted-foreground">{error ?? "Something went wrong."}</p>
        <Button variant="outline" asChild><Link href="/solo">Go back</Link></Button>
      </div>
    );
  }

  // Non-pending states get a simple terminal screen
  if (detail.status !== "PENDING") {
    return <TerminalState status={detail.status} />;
  }

  return <ProposalView detail={detail} proposalId={proposalId} />;
}
