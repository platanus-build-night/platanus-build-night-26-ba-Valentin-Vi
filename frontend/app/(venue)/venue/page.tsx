"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { getToken } from "@/lib/auth";

export default function VenueDashboardPage() {
  const router = useRouter();

  useEffect(() => {
    if (!getToken()) router.push("/login");
  }, [router]);

  return (
    <div className="flex flex-col gap-6">
      <h1 className="text-2xl font-bold">Venue Dashboard</h1>

      <div className="grid gap-4 sm:grid-cols-3">
        <Card>
          <CardHeader><CardTitle className="text-base">My Fields</CardTitle></CardHeader>
          <CardContent>
            <p className="text-sm text-muted-foreground">Field management coming soon.</p>
          </CardContent>
        </Card>
        <Card>
          <CardHeader><CardTitle className="text-base">Upcoming Matches</CardTitle></CardHeader>
          <CardContent>
            <p className="text-sm text-muted-foreground">Calendar view coming soon.</p>
          </CardContent>
        </Card>
        <Card>
          <CardHeader><CardTitle className="text-base">Revenue</CardTitle></CardHeader>
          <CardContent>
            <p className="text-sm text-muted-foreground">Revenue summary coming soon.</p>
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
