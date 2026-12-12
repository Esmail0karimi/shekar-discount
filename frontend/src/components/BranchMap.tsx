"use client";

import { useEffect, useRef } from "react";
import L from "leaflet";
import "leaflet/dist/leaflet.css";

export interface MapPoint {
  lat: number;
  lng: number;
  title: string;
  popup: string;
}

const SARI_CENTER: [number, number] = [36.5655, 53.0589];

export default function BranchMap({ points }: { points: MapPoint[] }) {
  const containerRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (!containerRef.current) return;

    const map = L.map(containerRef.current, { zoomControl: true });
    const center: [number, number] = points.length ? [points[0].lat, points[0].lng] : SARI_CENTER;
    map.setView(center, points.length ? 13 : 12);

    // سرویس نقشه: OpenStreetMap (رایگان، بدون API Key) — قابل جایگزینی با تغییر این لایه
    L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
      maxZoom: 19,
      attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>',
    }).addTo(map);

    points.forEach((p) => {
      L.circleMarker([p.lat, p.lng], {
        radius: 9,
        color: "#ffffff",
        weight: 2,
        fillColor: "#0f766e",
        fillOpacity: 1,
      })
        .addTo(map)
        .bindPopup(`<b>${p.title}</b><br/>${p.popup}`);
    });

    if (points.length > 1) {
      map.fitBounds(
        L.latLngBounds(points.map((p) => [p.lat, p.lng] as [number, number])),
        { padding: [30, 30] }
      );
    }

    return () => {
      map.remove();
    };
  }, [points]);

  return <div ref={containerRef} className="h-[440px] w-full rounded-2xl ring-1 ring-slate-200" />;
}
