"use client";

import { useEffect, useState } from "react";
import { useParams, useRouter } from "next/navigation";
import Link from "next/link";
import { Button } from "@/components/ui/button";
import { ApiError, solo as soloApi } from "@/lib/api";
import { getToken } from "@/lib/auth";
import type { FillInProposalDetail } from "@/types";

function fmtDate(iso: string) {
  return new Date(iso + "T00:00:00").toLocaleDateString("en-GB", {
    weekday: "long",
    day: "numeric",
    month: "long",
  });
}

function fmtTime(t: string) {
  return t.slice(0, 5);
}

export default function SuccessPage() {
  const params = useParams();
  const router = useRouter();
  const proposalId = Number(params.id);

  const [detail, setDetail] = useState<FillInProposalDetail | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const token = getToken();
    if (!token) { router.push("/login"); return; }

    soloApi.getProposal(proposalId, token)
      .then(setDetail)
      .catch((err: unknown) => {
        if (err instanceof ApiError && err.status === 404) {
          router.push("/solo");
        }
      })
      .finally(() => setLoading(false));
  }, [proposalId, router]);

  if (loading || !detail) {
    return (
      <div className="flex items-center justify-center min-h-[62vh]">
        <p className="text-muted-foreground text-sm">Loading…</p>
      </div>
    );
  }

  return (
    <div className="flex flex-col items-center gap-8 max-w-md mx-auto pt-8 pb-12 text-center">
      {/* Icon */}
      <div className="flex items-center justify-center w-20 h-20 rounded-full bg-green-500/15 border border-green-500/30">
        <span className="text-4xl select-none">✅</span>
      </div>

      {/* Headline */}
      <div className="flex flex-col gap-1">
        <h1 className="text-2xl font-bold">You&apos;re in!</h1>
        <p className="text-muted-foreground">
          You&apos;ve joined{" "}
          <span className="text-foreground font-semibold">{detail.team_name}</span>
          {" "}for their {detail.format} game.
        </p>
      </div>

      {/* Match card */}
      <div className="w-full rounded-xl border bg-card p-5 flex flex-col gap-4 text-left">
        <div className="flex flex-col gap-1">
          <p className="text-xs uppercase tracking-widest text-muted-foreground font-medium">Match</p>
          <p className="font-semibold">{detail.format}</p>
        </div>

        <div className="flex flex-col gap-1">
          <p className="text-xs uppercase tracking-widest text-muted-foreground font-medium">When</p>
          <p className="font-semibold">{fmtDate(detail.preferred_date)}</p>
          <p className="text-sm text-muted-foreground">
            {fmtTime(detail.time_start)} – {fmtTime(detail.time_end)}
          </p>
        </div>

        {detail.nearest_field ? (
          <div className="flex flex-col gap-1">
            <p className="text-xs uppercase tracking-widest text-muted-foreground font-medium">Venue</p>
            <p className="font-semibold">{detail.nearest_field.name}</p>
            {detail.nearest_field.address && (
              <p className="text-sm text-muted-foreground">{detail.nearest_field.address}</p>
            )}
            {detail.nearest_field.price_per_match != null && (
              <p className="text-sm text-muted-foreground">
                £{detail.nearest_field.price_per_match} per match
              </p>
            )}
          </div>
        ) : (
          <div className="flex flex-col gap-1">
            <p className="text-xs uppercase tracking-widest text-muted-foreground font-medium">Venue</p>
            <p className="text-sm text-muted-foreground">To be confirmed</p>
          </div>
        )}
      </div>

      {/* Actions */}
      <div className="flex flex-col gap-3 w-full">
        <Button asChild className="w-full">
          <Link href="/matches">Go to my matches</Link>
        </Button>
        <Button variant="outline" asChild className="w-full">
          <Link href="/solo">Find another squad</Link>
        </Button>
      </div>
    </div>
  );
}
