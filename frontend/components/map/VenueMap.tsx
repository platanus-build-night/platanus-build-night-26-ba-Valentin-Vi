"use client"

import { useEffect, useRef } from "react"
import L from "leaflet"
import "leaflet/dist/leaflet.css"
import { LocateFixed } from "lucide-react"
import { Slider } from "@/components/ui/slider"
import type { Field } from "@/types"

interface VenueMapProps {
  fields: Field[]
  selectedId: number | null
  center: [number, number]
  radiusKm: number
  onSelectField: (id: number) => void
  onCenterChange: (lat: number, lng: number) => void
  onUseMyLocation: () => void
  onRadiusChange: (km: number) => void
}

function buildMarkerSVG(field: Field, selected: boolean): string {
  const price = field.price_per_match != null ? `£${field.price_per_match}` : "?"
  const stroke = selected ? "#ef4444" : "#3b82f6"
  const fill = selected ? "#fef2f2" : "#ffffff"
  const strokeWidth = selected ? 3 : 2
  return `<svg xmlns="http://www.w3.org/2000/svg" width="36" height="36" viewBox="0 0 36 36">
    <circle cx="18" cy="18" r="16" fill="${fill}" stroke="${stroke}" stroke-width="${strokeWidth}"/>
    <text x="18" y="22" text-anchor="middle" font-size="9" font-family="system-ui,sans-serif" fill="#111" font-weight="600">${price}</text>
  </svg>`
}

export default function VenueMap({
  fields,
  selectedId,
  center,
  radiusKm,
  onSelectField,
  onCenterChange,
  onUseMyLocation,
  onRadiusChange,
}: VenueMapProps) {
  const containerRef = useRef<HTMLDivElement>(null)
  const mapRef = useRef<L.Map | null>(null)
  const markersRef = useRef<Map<number, L.Marker>>(new Map())
  const circleRef = useRef<L.Circle | null>(null)

  // Effect 1: Initialize map once
  useEffect(() => {
    if (!containerRef.current || mapRef.current) return

    const map = L.map(containerRef.current, {
      center,
      zoom: 13,
      zoomControl: true,
    })

    L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
      attribution: "© <a href='https://www.openstreetmap.org/copyright'>OpenStreetMap</a> contributors",
      maxZoom: 19,
    }).addTo(map)

    map.on("click", (e: L.LeafletMouseEvent) => {
      onCenterChange(e.latlng.lat, e.latlng.lng)
    })

    mapRef.current = map

    return () => {
      map.remove()
      mapRef.current = null
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])

  // Effect 2: Update radius circle when center or radius changes
  useEffect(() => {
    const map = mapRef.current
    if (!map) return

    if (circleRef.current) {
      circleRef.current.remove()
    }

    circleRef.current = L.circle(center, {
      radius: radiusKm * 1000,
      color: "#3b82f6",
      fillColor: "#3b82f6",
      fillOpacity: 0.08,
      weight: 1.5,
    }).addTo(map)
  }, [center, radiusKm])

  // Effect 3: Sync markers when fields or selection changes
  useEffect(() => {
    const map = mapRef.current
    if (!map) return

    // Clear existing markers
    markersRef.current.forEach((m) => m.remove())
    markersRef.current.clear()

    // Add fresh markers
    fields.forEach((field) => {
      const isSelected = field.id === selectedId
      const icon = L.divIcon({
        className: "",
        html: buildMarkerSVG(field, isSelected),
        iconAnchor: [18, 18],
        iconSize: [36, 36],
      })

      const marker = L.marker([field.latitude, field.longitude], { icon })
        .addTo(map)
        .on("click", () => onSelectField(field.id))

      markersRef.current.set(field.id, marker)
    })

    // Fly to selected venue
    if (selectedId !== null) {
      const selected = fields.find((f) => f.id === selectedId)
      if (selected) {
        map.flyTo([selected.latitude, selected.longitude], Math.max(map.getZoom(), 15), {
          animate: true,
          duration: 0.8,
        })
      }
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [fields, selectedId])

  return (
    <div className="relative w-full h-full">
      <div ref={containerRef} className="w-full h-full" />

      {/* Radius slider — bottom-left overlay */}
      <div className="absolute bottom-8 left-4 z-[1000] bg-white/95 backdrop-blur-sm rounded-xl shadow-lg p-3 w-52 border border-gray-100">
        <div className="flex justify-between items-center text-xs font-medium mb-2.5 text-gray-700">
          <span>Search radius</span>
          <span className="font-semibold text-blue-600">{radiusKm} km</span>
        </div>
        <Slider
          min={1}
          max={50}
          step={1}
          value={[radiusKm]}
          onValueChange={([v]) => onRadiusChange(v)}
        />
      </div>

      {/* My location button — bottom-right overlay */}
      <button
        onClick={onUseMyLocation}
        className="absolute bottom-8 right-4 z-[1000] bg-white rounded-full shadow-lg border border-gray-100 px-3 py-2 text-sm font-medium hover:bg-gray-50 transition-colors flex items-center gap-1.5 text-gray-700"
      >
        <LocateFixed size={14} className="text-blue-500" />
        My location
      </button>
    </div>
  )
}
