"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { invites as invitesApi, players as playersApi } from "@/lib/api";
import { getToken } from "@/lib/auth";
import type { Invite } from "@/types";

export default function TeamsPage() {
  const router = useRouter();
  const [invites, setInvites] = useState<Invite[]>([]);

  useEffect(() => {
    const token = getToken();
    if (!token) { router.push("/login"); return; }
    playersApi.myInvites(token).then(setInvites).catch(console.error);
  }, [router]);

  async function respond(inviteId: number, action: "accept" | "decline") {
    const token = getToken()!;
    const fn = action === "accept" ? invitesApi.accept : invitesApi.decline;
    const updated = await fn(inviteId, token);
    setInvites((prev) => prev.filter((i) => i.id !== updated.id));
  }

  return (
    <div className="flex flex-col gap-6">
      <div className="flex items-center justify-between">
        <h1 className="text-2xl font-bold">Teams</h1>
        <Button asChild>
          <Link href="/teams/new">Create team</Link>
        </Button>
      </div>

      {invites.length > 0 && (
        <section>
          <h2 className="mb-3 text-lg font-semibold">Pending invites</h2>
          <div className="flex flex-col gap-3">
            {invites.map((inv) => (
              <Card key={inv.id}>
                <CardContent className="flex items-center justify-between py-4">
                  <span className="text-sm">
                    You've been invited to <strong>Team #{inv.team_id}</strong>
                  </span>
                  <div className="flex gap-2">
                    <Button size="sm" onClick={() => respond(inv.id, "accept")}>Accept</Button>
                    <Button size="sm" variant="outline" onClick={() => respond(inv.id, "decline")}>Decline</Button>
                  </div>
                </CardContent>
              </Card>
            ))}
          </div>
        </section>
      )}

      <Card>
        <CardHeader><CardTitle className="text-base">My Teams</CardTitle></CardHeader>
        <CardContent>
          <p className="text-sm text-muted-foreground">
            Team list coming soon — needs <code>/teams/me</code> endpoint.
          </p>
        </CardContent>
      </Card>
    </div>
  );
}
