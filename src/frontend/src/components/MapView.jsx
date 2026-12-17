import { useEffect, useRef } from "react";
import L from "leaflet";
import "leaflet/dist/leaflet.css";

export const VILLAGE_CENTER = [27.574, 81.596];

export const MARKER_COLORS = {
  high: "#d32f2f",
  medium: "#f2a100",
  low: "#2e9e5b",
  visited: "#2e9e5b",
  neutral: "#8b93b8",
};

function icon(color, pulse, selected) {
  return L.divIcon({
    className: "gmarker-wrap",
    html: `<span class="gmarker${pulse ? " pulse" : ""}${selected ? " sel" : ""}" style="background:${color}"></span>`,
    iconSize: [26, 26],
    iconAnchor: [13, 13],
  });
}

// markers: [{id, lat, lon, color, pulse, title, label}]
export default function MapView({ markers, selectedId, onSelect, height = "100%" }) {
  const elRef = useRef(null);
  const mapRef = useRef(null);
  const layerRef = useRef(null);
  const onSelectRef = useRef(onSelect);
  onSelectRef.current = onSelect;

  useEffect(() => {
    const map = L.map(elRef.current, { center: VILLAGE_CENTER, zoom: 14, zoomControl: true, attributionControl: true, scrollWheelZoom: false });
    L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", {
      maxZoom: 19,
      attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>',
    }).addTo(map);
    layerRef.current = L.layerGroup().addTo(map);
    mapRef.current = map;
    const t = setTimeout(() => map.invalidateSize(), 200);
    return () => {
      clearTimeout(t);
      map.remove();
      mapRef.current = null;
    };
  }, []);

  useEffect(() => {
    const layer = layerRef.current;
    if (!layer) return;
    layer.clearLayers();
    markers.forEach((m) => {
      if (m.lat == null || m.lon == null) return;
      const mk = L.marker([m.lat, m.lon], {
        icon: icon(m.color, m.pulse, m.id === selectedId),
        title: m.title,
        keyboard: true,
        riseOnHover: true,
        zIndexOffset: m.pulse ? 1000 : m.id === selectedId ? 500 : 0,
      });
      mk.bindTooltip(m.title, { direction: "top", offset: [0, -10] });
      mk.on("click", () => onSelectRef.current && onSelectRef.current(m.id));
      mk.addTo(layer);
    });
  }, [markers, selectedId]);

  useEffect(() => {
    if (!selectedId || !mapRef.current) return;
    const m = markers.find((x) => x.id === selectedId);
    if (m && m.lat != null) mapRef.current.panTo([m.lat, m.lon], { animate: true });
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [selectedId]);

  return <div ref={elRef} className="map" style={{ height }} role="application" aria-label="गाँव का नक्शा (village map)" />;
}
