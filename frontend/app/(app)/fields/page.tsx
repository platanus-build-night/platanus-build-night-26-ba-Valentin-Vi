"use client";

import { useEffect, useState } from "react";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Input } from "@/components/ui/input";
import { Button } from "@/components/ui/button";
import { Label } from "@/components/ui/label";
import { fields as fieldsApi } from "@/lib/api";
import type { Field } from "@/types";

const MOCK_FIELDS: Field[] = [
  {
    id: -1, owner_id: 0,
    name: "Hackney Marshes — Pitch 4",
    description: "Classic full-size grass pitch on East London's iconic marshes.",
    address: "Homerton Rd, London E9 5PF",
    latitude: 51.5492, longitude: -0.0117,
    is_active: true, min_age: null, max_age: null, min_elo: null, max_elo: null,
    price_per_match: 40,
    available_formats: ["7v7", "11v11"],
  },
  {
    id: -2, owner_id: 0,
    name: "PowerLeague Shoreditch",
    description: "Floodlit 3G astroturf pitches in the heart of East London.",
    address: "50 New North Rd, London N1 6LS",
    latitude: 51.5317, longitude: -0.0869,
    is_active: true, min_age: null, max_age: null, min_elo: null, max_elo: null,
    price_per_match: 75,
    available_formats: ["5v5", "7v7"],
  },
  {
    id: -3, owner_id: 0,
    name: "Goals Soccer Centre — Wembley",
    description: "Premium 5-a-side facility next to Wembley Stadium.",
    address: "Engineers Way, Wembley HA9 0EQ",
    latitude: 51.5556, longitude: -0.2780,
    is_active: true, min_age: null, max_age: null, min_elo: null, max_elo: null,
    price_per_match: 90,
    available_formats: ["5v5"],
  },
  {
    id: -4, owner_id: 0,
    name: "Battersea Sports Centre",
    description: "Full-size 3G pitch with changing rooms and floodlights.",
    address: "Battersea Park Rd, London SW11 4NJ",
    latitude: 51.4733, longitude: -0.1650,
    is_active: true, min_age: null, max_age: null, min_elo: null, max_elo: null,
    price_per_match: 55,
    available_formats: ["7v7", "11v11"],
  },
  {
    id: -5, owner_id: 0,
    name: "Mile End Astroturf",
    description: "Council-run all-weather pitch, open bookings available.",
    address: "Burdett Rd, London E3 4HL",
    latitude: 51.5213, longitude: -0.0332,
    is_active: true, min_age: null, max_age: null, min_elo: null, max_elo: null,
    price_per_match: 30,
    available_formats: ["5v5", "7v7"],
  },
  {
    id: -6, owner_id: 0,
    name: "Dulwich Sports Ground",
    description: "Quiet south London ground with natural grass and parking.",
    address: "Green Dale, London SE22 8ST",
    latitude: 51.4398, longitude: -0.0784,
    is_active: true, min_age: null, max_age: null, min_elo: null, max_elo: null,
    price_per_match: 45,
    available_formats: ["11v11"],
  },
  {
    id: -7, owner_id: 0,
    name: "Tottenham Powerleague 5s",
    description: "Six floodlit 3G pitches near White Hart Lane.",
    address: "Paxton Rd, London N17 0JD",
    latitude: 51.6048, longitude: -0.0598,
    is_active: true, min_age: null, max_age: null, min_elo: null, max_elo: null,
    price_per_match: 70,
    available_formats: ["5v5"],
  },
  {
    id: -8, owner_id: 0,
    name: "Harrow Leisure Centre",
    description: "Indoor and outdoor pitches with full facilities.",
    address: "Christchurch Ave, Harrow HA3 5BD",
    latitude: 51.5798, longitude: -0.3347,
    is_active: true, min_age: null, max_age: null, min_elo: null, max_elo: null,
    price_per_match: 60,
    available_formats: ["5v5", "7v7"],
  },
]

export default function FieldsPage() {
  const [fieldList, setFieldList] = useState<Field[]>(MOCK_FIELDS);
  const [lat, setLat] = useState("");
  const [lng, setLng] = useState("");
  const [radius, setRadius] = useState("10");

  useEffect(() => {
    fieldsApi.browse().then((results) => {
      const realIds = new Set(results.map((r) => r.id));
      setFieldList([...results, ...MOCK_FIELDS.filter((m) => !realIds.has(m.id))]);
    }).catch(console.error);
  }, []);

  async function handleSearch(e: React.FormEvent) {
    e.preventDefault();
    const params = lat && lng
      ? { lat: Number(lat), lng: Number(lng), radius_km: Number(radius) }
      : undefined;
    const results = await fieldsApi.browse(params);
    const realIds = new Set(results.map((r) => r.id));
    setFieldList([...results, ...MOCK_FIELDS.filter((m) => !realIds.has(m.id))]);
  }

  return (
    <div className="flex flex-col gap-6">
      <h1 className="text-2xl font-bold">Fields</h1>

      <form onSubmit={handleSearch} className="flex flex-wrap items-end gap-3">
        <div className="grid gap-1.5">
          <Label htmlFor="lat">Latitude</Label>
          <Input id="lat" value={lat} onChange={(e) => setLat(e.target.value)} placeholder="51.5" className="w-32" />
        </div>
        <div className="grid gap-1.5">
          <Label htmlFor="lng">Longitude</Label>
          <Input id="lng" value={lng} onChange={(e) => setLng(e.target.value)} placeholder="-0.1" className="w-32" />
        </div>
        <div className="grid gap-1.5">
          <Label htmlFor="radius">Radius (km)</Label>
          <Input id="radius" value={radius} onChange={(e) => setRadius(e.target.value)} className="w-24" />
        </div>
        <Button type="submit" variant="outline">Search</Button>
      </form>

      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
        {fieldList.length === 0 && (
          <p className="text-muted-foreground col-span-full">No fields found.</p>
        )}
        {fieldList.map((f) => (
          <Card key={f.id}>
            <CardHeader className="pb-2">
              <CardTitle className="text-base">{f.name}</CardTitle>
            </CardHeader>
            <CardContent className="flex flex-col gap-2 text-sm">
              {f.address && <p className="text-muted-foreground">{f.address}</p>}
              <div className="flex flex-wrap gap-1">
                {!f.is_active && <Badge variant="destructive">Inactive</Badge>}
              </div>
            </CardContent>
          </Card>
        ))}
      </div>
    </div>
  );
}
