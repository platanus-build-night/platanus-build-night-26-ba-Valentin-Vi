"use client";

import { useEffect, useState } from "react";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Input } from "@/components/ui/input";
import { Button } from "@/components/ui/button";
import { Label } from "@/components/ui/label";
import { fields as fieldsApi } from "@/lib/api";
import type { Field } from "@/types";

export default function FieldsPage() {
  const [fieldList, setFieldList] = useState<Field[]>([]);
  const [lat, setLat] = useState("");
  const [lng, setLng] = useState("");
  const [radius, setRadius] = useState("10");

  useEffect(() => {
    fieldsApi.browse().then(setFieldList).catch(console.error);
  }, []);

  async function handleSearch(e: React.FormEvent) {
    e.preventDefault();
    const params = lat && lng
      ? { lat: Number(lat), lng: Number(lng), radius_km: Number(radius) }
      : undefined;
    const results = await fieldsApi.browse(params);
    setFieldList(results);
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
