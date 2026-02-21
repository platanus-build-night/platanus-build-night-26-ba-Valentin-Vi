// Public player profile — server component (no auth required)
import { Badge } from "@/components/ui/badge";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";

// Placeholder until backend exposes GET /players/{id}
export default function PlayerProfilePage({ params }: { params: { id: string } }) {
  return (
    <div className="max-w-xl flex flex-col gap-6">
      <h1 className="text-2xl font-bold">Player #{params.id}</h1>
      <Card>
        <CardHeader><CardTitle className="text-base">Profile</CardTitle></CardHeader>
        <CardContent>
          <p className="text-sm text-muted-foreground">
            Public player profiles are coming soon.
          </p>
        </CardContent>
      </Card>
    </div>
  );
}
