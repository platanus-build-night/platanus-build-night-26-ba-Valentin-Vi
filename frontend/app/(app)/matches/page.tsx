"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { matches as matchesApi } from "@/lib/api";
import { getToken } from "@/lib/auth";
import type { Match } from "@/types";

const STATUS_VARIANT: Record<string, "default" | "secondary" | "destructive" | "outline"> = {
  SCHEDULED: "default",
  PLAYED: "secondary",
  CANCELLED: "destructive",
};

export default function MatchesPage() {
  const router = useRouter();
  const [myMatches, setMyMatches] = useState<Match[]>([]);
  const [openRequests, setOpenRequests] = useState<number>(0);

  useEffect(() => {
    const token = getToken();
    if (!token) { router.push("/login"); return; }
    Promise.all([
      matchesApi.myMatches(token),
      matchesApi.myRequests(token),
    ]).then(([m, reqs]) => {
      setMyMatches(m);
      setOpenRequests(reqs.length);
    }).catch(console.error);
  }, [router]);

  return (
    <div className="flex flex-col gap-6">
      <div className="flex items-center justify-between">
        <h1 className="text-2xl font-bold">Matches</h1>
        <Button asChild>
          <Link href="/matches/request">Request a match</Link>
        </Button>
      </div>

      {openRequests > 0 && (
        <p className="text-sm text-muted-foreground">
          {openRequests} open match request{openRequests > 1 ? "s" : ""} pending matchmaking.
        </p>
      )}

      <div className="flex flex-col gap-3">
        {myMatches.length === 0 ? (
          <p className="text-muted-foreground">No matches yet.</p>
        ) : (
          myMatches.map((m) => (
            <Card key={m.id}>
              <CardContent className="flex items-center justify-between py-4">
                <div className="flex flex-col gap-0.5">
                  <p className="text-sm font-medium">
                    Team {m.team_a_id} vs Team {m.team_b_id}
                  </p>
                  <p className="text-xs text-muted-foreground">
                    {m.scheduled_date} · {m.scheduled_time.slice(0, 5)}
                  </p>
                </div>
                <Badge variant={STATUS_VARIANT[m.status] ?? "outline"}>
                  {m.status}
                </Badge>
              </CardContent>
            </Card>
          ))
        )}
      </div>
    </div>
  );
}
