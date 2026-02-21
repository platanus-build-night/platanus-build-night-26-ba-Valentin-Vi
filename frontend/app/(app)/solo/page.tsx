"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import { Button } from "@/components/ui/button";
import { Label } from "@/components/ui/label";
import { ApiError, solo as soloApi } from "@/lib/api";
import { getToken } from "@/lib/auth";
import type { MatchFormat } from "@/types";

const FORMATS: MatchFormat[] = ["5v5", "7v7", "11v11"];

type ViewState = "form" | "searching" | "no_match";

function SearchingView() {
  return (
    <div className="flex flex-col items-center justify-center min-h-[62vh] gap-8">
      <span className="text-6xl animate-bounce select-none">⚽</span>
      <div className="text-center">
        <p className="text-xl font-semibold">Looking for a team…</p>
        <p className="text-sm text-muted-foreground mt-1">Scanning squads that need a player</p>
      </div>
    </div>
  );
}

function NoMatchView({ onBack }: { onBack: () => void }) {
  return (
    <div className="flex flex-col items-center justify-center min-h-[62vh] gap-5 text-center px-6">
      <span className="text-5xl select-none">📋</span>
      <div>
        <h2 className="text-xl font-bold">No teams right now</h2>
        <p className="text-muted-foreground mt-2 max-w-xs">
          Your request is live. When a squad needs a player with your criteria,
          you&apos;ll receive a proposal to accept or decline.
        </p>
      </div>
      <p className="text-sm text-muted-foreground">
        Check{" "}
        <button
          onClick={() => window.location.assign("/solo/proposals")}
          className="text-primary underline underline-offset-4"
        >
          your proposals
        </button>{" "}
        anytime.
      </p>
      <Button variant="outline" onClick={onBack}>
        New request
      </Button>
    </div>
  );
}

export default function SoloPage() {
  const router = useRouter();

  const [view, setView] = useState<ViewState>("form");
  const [format, setFormat] = useState<MatchFormat>("5v5");
  const [date, setDate] = useState("");
  const [timeStart, setTimeStart] = useState("");
  const [timeEnd, setTimeEnd] = useState("");
  const [lat, setLat] = useState<number | null>(null);
  const [lng, setLng] = useState<number | null>(null);
  const [radius, setRadius] = useState(10);
  const [locating, setLocating] = useState(false);
  const [error, setError] = useState<string | null>(null);

  function geolocate() {
    if (!navigator.geolocation) {
      setError("Geolocation not supported by your browser.");
      return;
    }
    setLocating(true);
    setError(null);
    navigator.geolocation.getCurrentPosition(
      (pos) => {
        setLat(parseFloat(pos.coords.latitude.toFixed(5)));
        setLng(parseFloat(pos.coords.longitude.toFixed(5)));
        setLocating(false);
      },
      () => {
        setError("Could not get location. Please allow location access.");
        setLocating(false);
      }
    );
  }

  async function handleSearch() {
    if (lat === null || lng === null || !date || !timeStart || !timeEnd) {
      setError("Please fill in all fields and set your location.");
      return;
    }
    const token = getToken();
    if (!token) { router.push("/login"); return; }

    setError(null);
    setView("searching");

    try {
      // 1. Create solo lookup request
      const req = await soloApi.createRequest(
        {
          format,
          preferred_date: date,
          time_start: timeStart,
          time_end: timeEnd,
          search_lat: lat,
          search_lng: lng,
          search_radius_km: radius,
        },
        token
      );

      // 2. Small delay so the searching animation feels alive
      await new Promise<void>((r) => setTimeout(r, 1800));

      // 3. Trigger matchmaking
      const proposal = await soloApi.triggerMatchmaking(req.id, token);

      // 4. Proposal found — go straight to the detail screen
      router.push(`/solo/proposals/${proposal.id}`);
    } catch (err) {
      if (err instanceof ApiError && err.status === 404) {
        // No team found — request is queued, show info state
        setView("no_match");
      } else {
        setView("form");
        setError(err instanceof Error ? err.message : "Something went wrong.");
      }
    }
  }

  if (view === "searching") return <SearchingView />;
  if (view === "no_match") return <NoMatchView onBack={() => setView("form")} />;

  const canSubmit = lat !== null && !!date && !!timeStart && !!timeEnd;

  return (
    <div className="flex flex-col gap-6 max-w-md mx-auto">
      <div>
        <h1 className="text-2xl font-bold">Find a Squad</h1>
        <p className="text-sm text-muted-foreground mt-0.5">
          Join a team that needs one more player
        </p>
      </div>

      <div className="flex flex-col gap-5">
        {/* Format */}
        <div className="grid gap-2">
          <Label>Format</Label>
          <div className="flex gap-2">
            {FORMATS.map((f) => (
              <button
                key={f}
                type="button"
                onClick={() => setFormat(f)}
                className={`flex-1 rounded-md border px-3 py-2 text-sm font-medium transition-colors ${
                  format === f
                    ? "border-primary bg-primary text-primary-foreground"
                    : "border-input hover:bg-accent"
                }`}
              >
                {f}
              </button>
            ))}
          </div>
        </div>

        {/* Date */}
        <div className="grid gap-2">
          <Label htmlFor="date">Date</Label>
          <input
            id="date"
            type="date"
            value={date}
            onChange={(e) => setDate(e.target.value)}
            className="flex h-9 w-full rounded-md border border-input bg-transparent px-3 py-1 text-sm shadow-sm transition-colors focus-visible:outline-none focus-visible:ring-1 focus-visible:ring-ring"
          />
        </div>

        {/* Time window */}
        <div className="grid grid-cols-2 gap-3">
          <div className="grid gap-2">
            <Label htmlFor="time_start">Available from</Label>
            <input
              id="time_start"
              type="time"
              value={timeStart}
              onChange={(e) => setTimeStart(e.target.value)}
              className="flex h-9 w-full rounded-md border border-input bg-transparent px-3 py-1 text-sm shadow-sm transition-colors focus-visible:outline-none focus-visible:ring-1 focus-visible:ring-ring"
            />
          </div>
          <div className="grid gap-2">
            <Label htmlFor="time_end">Until</Label>
            <input
              id="time_end"
              type="time"
              value={timeEnd}
              onChange={(e) => setTimeEnd(e.target.value)}
              className="flex h-9 w-full rounded-md border border-input bg-transparent px-3 py-1 text-sm shadow-sm transition-colors focus-visible:outline-none focus-visible:ring-1 focus-visible:ring-ring"
            />
          </div>
        </div>

        {/* Location */}
        <div className="grid gap-2">
          <div className="flex items-center justify-between">
            <Label>Location</Label>
            <button
              type="button"
              onClick={geolocate}
              disabled={locating}
              className="text-xs text-primary hover:underline disabled:opacity-50"
            >
              {locating ? "Locating…" : "Use my location"}
            </button>
          </div>
          <div className="grid grid-cols-2 gap-3">
            <div className="grid gap-1.5">
              <Label htmlFor="solo_lat" className="text-xs text-muted-foreground">Latitude</Label>
              <input
                id="solo_lat"
                type="number"
                step="any"
                placeholder="51.5"
                value={lat ?? ""}
                onChange={(e) => setLat(e.target.value ? parseFloat(e.target.value) : null)}
                className="flex h-9 w-full rounded-md border border-input bg-transparent px-3 py-1 text-sm shadow-sm transition-colors focus-visible:outline-none focus-visible:ring-1 focus-visible:ring-ring"
              />
            </div>
            <div className="grid gap-1.5">
              <Label htmlFor="solo_lng" className="text-xs text-muted-foreground">Longitude</Label>
              <input
                id="solo_lng"
                type="number"
                step="any"
                placeholder="-0.1"
                value={lng ?? ""}
                onChange={(e) => setLng(e.target.value ? parseFloat(e.target.value) : null)}
                className="flex h-9 w-full rounded-md border border-input bg-transparent px-3 py-1 text-sm shadow-sm transition-colors focus-visible:outline-none focus-visible:ring-1 focus-visible:ring-ring"
              />
            </div>
          </div>
        </div>

        {/* Radius */}
        <div className="grid gap-2">
          <div className="flex items-center justify-between">
            <Label htmlFor="radius">Search radius</Label>
            <span className="text-sm font-semibold tabular-nums">{radius} km</span>
          </div>
          <input
            id="radius"
            type="range"
            min={2}
            max={50}
            step={1}
            value={radius}
            onChange={(e) => setRadius(Number(e.target.value))}
            className="w-full accent-primary h-1.5 cursor-pointer"
          />
          <div className="flex justify-between text-xs text-muted-foreground">
            <span>2 km</span>
            <span>50 km</span>
          </div>
        </div>

        {error && <p className="text-sm text-destructive">{error}</p>}

        <Button
          onClick={handleSearch}
          disabled={!canSubmit}
          className="w-full mt-1"
          size="lg"
        >
          ▶ Find Squad
        </Button>
      </div>
    </div>
  );
}
