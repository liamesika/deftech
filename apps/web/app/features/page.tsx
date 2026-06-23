"use client";

import { useEffect, useRef, useState } from "react";
import maplibregl from "maplibre-gl";
import "maplibre-gl/dist/maplibre-gl.css";

interface Feature {
  id: string;
  geometry: any;
  // other properties
}

interface Finding {
  id: string;
  rule_id: string;
  feature_id: string;
  severity: string;
  message: string;
}

export default function FeaturesPage() {
  const mapContainer = useRef<HTMLDivElement>(null);
  const map = useRef<maplibregl.Map | null>(null);
  const [buildings, setBuildings] = useState<Feature[]>([]);
  const [roads, setRoads] = useState<Feature[]>([]);
  const [lighting, setLighting] = useState<Feature[]>([]);
  const [findings, setFindings] = useState<Finding[]>([]);
  const [exportJobId, setExportJobId] = useState<string | null>(null);

  useEffect(() => {
    if (map.current) return;

    map.current = new maplibregl.Map({
      container: mapContainer.current!,
      style: "https://demotiles.maplibre.org/style.json",
      center: [34.78, 32.08],
      zoom: 10,
    });

    map.current.on("load", () => {
      fetchFeatures();
    });

    return () => {
      map.current?.remove();
    };
  }, []);

  const fetchFeatures = async () => {
    if (!map.current) return;
    const bounds = map.current.getBounds();
    const bbox = `${bounds.getWest()},${bounds.getSouth()},${bounds.getEast()},${bounds.getNorth()}`;

    const [b, r, l] = await Promise.all([
      fetch(`/api/features/buildings?bbox=${bbox}`).then(r => r.json()),
      fetch(`/api/features/roads?bbox=${bbox}`).then(r => r.json()),
      fetch(`/api/features/lighting?bbox=${bbox}`).then(r => r.json()),
    ]);

    setBuildings(b);
    setRoads(r);
    setLighting(l);

    // Add to map as GeoJSON sources
    if (map.current.getSource("buildings")) {
      (map.current.getSource("buildings") as maplibregl.GeoJSONSource).setData({
        type: "FeatureCollection",
        features: b.map(f => ({ type: "Feature", geometry: f.geometry, properties: f })),
      });
    } else {
      map.current.addSource("buildings", {
        type: "geojson",
        data: { type: "FeatureCollection", features: b.map(f => ({ type: "Feature", geometry: f.geometry, properties: f })) },
      });
      map.current.addLayer({
        id: "buildings",
        type: "fill",
        source: "buildings",
        paint: { "fill-color": "#ff0000", "fill-opacity": 0.5 },
      });
    }

    // Similar for roads and lighting
  };

  const runRules = async () => {
    await fetch("/api/rules/run", { method: "POST" });
    const f = await fetch("/api/rules/findings").then(r => r.json());
    setFindings(f);
  };

  const triggerExport = async () => {
    const res = await fetch("/api/exports/gdb", { method: "POST" });
    const { job_id } = await res.json();
    setExportJobId(job_id);
  };

  return (
    <div style={{ height: "100vh", display: "flex" }}>
      <div style={{ width: 300, padding: 16, borderRight: "1px solid #ccc" }}>
        <h2>Findings</h2>
        <ul>
          {findings.map(f => (
            <li key={f.id}>{f.message}</li>
          ))}
        </ul>
        <button onClick={runRules}>Run Rules</button>
        <button onClick={triggerExport}>Trigger GDB Export</button>
        {exportJobId && <p>Export job: {exportJobId}</p>}
      </div>
      <div ref={mapContainer} style={{ flex: 1 }} />
    </div>
  );
}