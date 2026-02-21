"use client"

import { useCallback, useEffect, useMemo, useRef, useState } from "react"
import dynamic from "next/dynamic"
import { Search } from "lucide-react"
import { Badge } from "@/components/ui/badge"
import { Input } from "@/components/ui/input"
import { Label } from "@/components/ui/label"
import { Slider } from "@/components/ui/slider"
import { fields as fieldsApi } from "@/lib/api"
import { cn } from "@/lib/utils"
import type { Field } from "@/types"

const VenueMap = dynamic(() => import("@/components/map/VenueMap"), {
  ssr: false,
  loading: () => (
    <div className="w-full h-full bg-muted animate-pulse flex items-center justify-center">
      <span className="text-muted-foreground text-sm">Loading map…</span>
    </div>
  ),
})

// ── Mock data ─────────────────────────────────────────────────────────────────

const MOCK_FIELDS: Field[] = [
  {
    id: -1, owner_id: 0,
    name: "Hackney Marshes — Pitch 4",
    description: "Classic full-size grass pitch on East London's iconic marshes.",
    address: "Homerton Rd, London E9 5PF",
    latitude: 51.5492, longitude: -0.0117,
    is_active: true,
    min_age: null, max_age: null, min_elo: null, max_elo: null,
    price_per_match: 40,
    available_formats: ["7v7", "11v11"],
  },
  {
    id: -2, owner_id: 0,
    name: "PowerLeague Shoreditch",
    description: "Floodlit 3G astroturf pitches in the heart of East London.",
    address: "50 New North Rd, London N1 6LS",
    latitude: 51.5317, longitude: -0.0869,
    is_active: true,
    min_age: null, max_age: null, min_elo: null, max_elo: null,
    price_per_match: 75,
    available_formats: ["5v5", "7v7"],
  },
  {
    id: -3, owner_id: 0,
    name: "Goals Soccer Centre — Wembley",
    description: "Premium 5-a-side facility next to Wembley Stadium.",
    address: "Engineers Way, Wembley HA9 0EQ",
    latitude: 51.5556, longitude: -0.2780,
    is_active: true,
    min_age: null, max_age: null, min_elo: null, max_elo: null,
    price_per_match: 90,
    available_formats: ["5v5"],
  },
  {
    id: -4, owner_id: 0,
    name: "Battersea Sports Centre",
    description: "Full-size 3G pitch with changing rooms and floodlights.",
    address: "Battersea Park Rd, London SW11 4NJ",
    latitude: 51.4733, longitude: -0.1650,
    is_active: true,
    min_age: null, max_age: null, min_elo: null, max_elo: null,
    price_per_match: 55,
    available_formats: ["7v7", "11v11"],
  },
  {
    id: -5, owner_id: 0,
    name: "Mile End Astroturf",
    description: "Council-run all-weather pitch, open bookings available.",
    address: "Burdett Rd, London E3 4HL",
    latitude: 51.5213, longitude: -0.0332,
    is_active: true,
    min_age: null, max_age: null, min_elo: null, max_elo: null,
    price_per_match: 30,
    available_formats: ["5v5", "7v7"],
  },
  {
    id: -6, owner_id: 0,
    name: "Dulwich Sports Ground",
    description: "Quiet south London ground with natural grass and parking.",
    address: "Green Dale, London SE22 8ST",
    latitude: 51.4398, longitude: -0.0784,
    is_active: true,
    min_age: null, max_age: null, min_elo: null, max_elo: null,
    price_per_match: 45,
    available_formats: ["11v11"],
  },
  {
    id: -7, owner_id: 0,
    name: "Tottenham Powerleague 5s",
    description: "Six floodlit 3G pitches near White Hart Lane.",
    address: "Paxton Rd, London N17 0JD",
    latitude: 51.6048, longitude: -0.0598,
    is_active: true,
    min_age: null, max_age: null, min_elo: null, max_elo: null,
    price_per_match: 70,
    available_formats: ["5v5"],
  },
  {
    id: -8, owner_id: 0,
    name: "Harrow Leisure Centre",
    description: "Indoor and outdoor pitches with full facilities.",
    address: "Christchurch Ave, Harrow HA3 5BD",
    latitude: 51.5798, longitude: -0.3347,
    is_active: true,
    min_age: null, max_age: null, min_elo: null, max_elo: null,
    price_per_match: 60,
    available_formats: ["5v5", "7v7"],
  },
]

// ── Helpers ───────────────────────────────────────────────────────────────────

function priceTier(price: number | null): string {
  if (price == null) return "—"
  if (price <= 25) return "£"
  if (price <= 50) return "££"
  if (price <= 100) return "£££"
  return "££££"
}

// ── VenueCard ─────────────────────────────────────────────────────────────────

interface VenueCardProps {
  field: Field
  selected: boolean
  onClick: () => void
}

function VenueCard({ field, selected, onClick }: VenueCardProps) {
  const hue = (field.id * 47) % 360

  return (
    <button
      data-field-id={field.id}
      onClick={onClick}
      className={cn(
        "w-full flex gap-3 rounded-xl p-3 text-left transition-all border",
        selected
          ? "border-primary bg-primary/5 shadow-sm"
          : "border-transparent hover:bg-muted"
      )}
    >
      {/* Color swatch — deterministic per venue id */}
      <div
        className="w-16 h-16 rounded-lg shrink-0"
        style={{ background: `hsl(${hue}, 55%, 62%)` }}
      />

      {/* Info */}
      <div className="flex-1 min-w-0 flex flex-col gap-1">
        <div className="flex items-start justify-between gap-2">
          <p className="font-semibold text-sm leading-tight truncate">{field.name}</p>
          <span className="text-sm font-medium text-muted-foreground shrink-0">
            {priceTier(field.price_per_match)}
          </span>
        </div>

        {field.address && (
          <p className="text-xs text-muted-foreground truncate">{field.address}</p>
        )}

        {field.available_formats && field.available_formats.length > 0 && (
          <div className="flex gap-1 flex-wrap mt-0.5">
            {field.available_formats.map((fmt) => (
              <Badge key={fmt} variant="secondary" className="text-xs px-1.5 py-0">
                {fmt}
              </Badge>
            ))}
          </div>
        )}
      </div>
    </button>
  )
}

// ── Page ──────────────────────────────────────────────────────────────────────

export default function FieldsPage() {
  // Geo state
  const [center, setCenter] = useState<[number, number]>([51.505, -0.09]) // London fallback
  const [radiusKm, setRadiusKm] = useState(4)

  // API data — seeded with mock data so the list is never empty on first render
  const [allFields, setAllFields] = useState<Field[]>(MOCK_FIELDS)
  const [loading, setLoading] = useState(false)

  // Filters
  const [searchText, setSearchText] = useState("")
  const [priceRange, setPriceRange] = useState<[number, number]>([0, 200])

  // Selection
  const [selectedId, setSelectedId] = useState<number | null>(null)

  // Refs
  const listRef = useRef<HTMLDivElement>(null)

  // Derived: client-side filtered list
  const filteredFields = useMemo(
    () =>
      allFields.filter((f) => {
        const price = f.price_per_match ?? 0
        const withinPrice = price >= priceRange[0] && price <= priceRange[1]
        const matchesText =
          searchText.trim() === "" ||
          f.name.toLowerCase().includes(searchText.toLowerCase()) ||
          (f.address ?? "").toLowerCase().includes(searchText.toLowerCase())
        return withinPrice && matchesText
      }),
    [allFields, priceRange, searchText]
  )

  // Geolocation on mount
  useEffect(() => {
    navigator.geolocation?.getCurrentPosition(
      (pos) => setCenter([pos.coords.latitude, pos.coords.longitude]),
      () => {} // silent fallback to London
    )
  }, [])

  // Fetch fields when center or radius changes — 600ms debounce
  useEffect(() => {
    const timer = setTimeout(async () => {
      setLoading(true)
      try {
        const results = await fieldsApi.browse({
          lat: center[0],
          lng: center[1],
          radius_km: radiusKm,
        })
        // Merge real results (positive IDs) with mock data, real results take precedence
        const realIds = new Set(results.map((r) => r.id))
        setAllFields([...results, ...MOCK_FIELDS.filter((m) => !realIds.has(m.id))])
      } catch (err) {
        console.error(err)
        setAllFields(MOCK_FIELDS)
      } finally {
        setLoading(false)
      }
    }, 600)
    return () => clearTimeout(timer)
  }, [center, radiusKm])

  // Scroll selected card into view when selection changes
  useEffect(() => {
    if (!selectedId || !listRef.current) return
    listRef.current
      .querySelector(`[data-field-id="${selectedId}"]`)
      ?.scrollIntoView({ behavior: "smooth", block: "nearest" })
  }, [selectedId])

  // Stable callbacks
  const handleSelectField = useCallback((id: number) => {
    setSelectedId((prev) => (prev === id ? null : id))
  }, [])

  const handleCenterChange = useCallback((lat: number, lng: number) => {
    setCenter([lat, lng])
  }, [])

  const handleUseMyLocation = useCallback(() => {
    navigator.geolocation?.getCurrentPosition((pos) => {
      setCenter([pos.coords.latitude, pos.coords.longitude])
    })
  }, [])

  const handleRadiusChange = useCallback((km: number) => {
    setRadiusKm(km)
  }, [])

  return (
    /*
     * Fixed container that fills the viewport below the navbar (h-14 = 56px).
     * Breaks out of the (app)/layout.tsx <main> padding/max-width constraints.
     */
    <div className="fixed inset-x-0 bottom-0 top-14 flex overflow-hidden">
      {/* ── Left pane: Map (≈60%) ─────────────────────────────────────────── */}
      <div className="relative flex-[3]">
        <VenueMap
          fields={allFields}
          selectedId={selectedId}
          center={center}
          radiusKm={radiusKm}
          onSelectField={handleSelectField}
          onCenterChange={handleCenterChange}
          onUseMyLocation={handleUseMyLocation}
          onRadiusChange={handleRadiusChange}
        />
      </div>

      {/* ── Right pane: Filters + venue list (≈40%) ───────────────────────── */}
      <div className="flex-[2] flex flex-col border-l bg-background overflow-hidden">
        {/* Filter section */}
        <div className="p-4 border-b flex flex-col gap-4 shrink-0">
          {/* Price range */}
          <div className="flex flex-col gap-2">
            <div className="flex items-center justify-between">
              <Label className="text-sm font-medium">Price Range</Label>
              <span className="text-sm text-muted-foreground tabular-nums">
                £{priceRange[0]} – £{priceRange[1]}
              </span>
            </div>
            <Slider
              min={0}
              max={200}
              step={5}
              value={priceRange}
              onValueChange={(v) => setPriceRange(v as [number, number])}
            />
            <div className="flex justify-between text-xs text-muted-foreground">
              <span>£0</span>
              <span>£200</span>
            </div>
          </div>

          {/* Text search */}
          <div className="relative">
            <Search
              className="absolute left-3 top-1/2 -translate-y-1/2 text-muted-foreground"
              size={15}
            />
            <Input
              placeholder="Venue search"
              value={searchText}
              onChange={(e) => setSearchText(e.target.value)}
              className="pl-9"
            />
          </div>
        </div>

        {/* Result count bar */}
        <div className="flex items-center justify-between px-4 py-2 text-xs text-muted-foreground border-b shrink-0">
          <span>
            {filteredFields.length} venue{filteredFields.length !== 1 ? "s" : ""}
          </span>
          {loading && <span>Searching…</span>}
        </div>

        {/* Venue list */}
        <div ref={listRef} className="flex-1 overflow-y-auto p-3 flex flex-col gap-1">
          {filteredFields.length === 0 && !loading && (
            <p className="text-sm text-muted-foreground text-center mt-8">
              No venues found in this area.
            </p>
          )}
          {filteredFields.map((f) => (
            <VenueCard
              key={f.id}
              field={f}
              selected={f.id === selectedId}
              onClick={() => handleSelectField(f.id)}
            />
          ))}
        </div>
      </div>
    </div>
  )
}
