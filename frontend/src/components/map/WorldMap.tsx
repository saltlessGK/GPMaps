import { useEffect, useRef } from 'react';
import * as maplibregl from 'maplibre-gl';
import maplibreWorkerUrl from 'maplibre-gl/dist/maplibre-gl-worker.mjs?url';
import 'maplibre-gl/dist/maplibre-gl.css';

const STYLE_URL = 'https://tiles.openfreemap.org/styles/positron';

maplibregl.setWorkerUrl(maplibreWorkerUrl);

export default function WorldMap() {
  const containerRef = useRef<HTMLDivElement>(null);
  const mapRef = useRef<maplibregl.Map | null>(null);

  useEffect(() => {
    if (!containerRef.current || mapRef.current) return;

    const map = new maplibregl.Map({
      container: containerRef.current,
      style: STYLE_URL,
      center: [30, 40],   // [longitude, latitude]
      zoom: 2,
      minZoom: 1,
    });
    map.addControl(new maplibregl.NavigationControl(), 'top-right');
    mapRef.current = map;

    map.on('load', () => {
      map.addSource('countries', { type: 'geojson', data: '/data/countries.geojson' });

      map.addLayer({
        id: 'countries-outline',
        type: 'line',
        source: 'countries',
        paint: { 'line-color': '#555', 'line-width': 0.6 },
      });

      // Hover fill, driven by feature-state
      map.addLayer({
        id: 'countries-fill',
        type: 'fill',
        source: 'countries',
        paint: {
          'fill-color': '#2b6cb0',
          'fill-opacity': ['case', ['boolean', ['feature-state', 'hover'], false], 0.25, 0],
        },
      });

      const layers = map.getStyle().layers.filter((l) => 'source-layer' in l && l['source-layer'] === 'boundary');
      console.table(layers.map((l) => ({ id: l.id, type: l.type, filter: JSON.stringify(l.filter) })));

      map.addSource('events', { type: 'geojson', data: { type: 'FeatureCollection', features: [] } });
      map.addLayer({
        id: 'events-circles',
        type: 'circle',
        source: 'events',
        paint: { 'circle-radius': 6, 'circle-color': '#c53030', 'circle-stroke-width': 1, 'circle-stroke-color': '#fff' },
      });
      
      loadEvents(map);
      map.on('moveend', () => loadEvents(map));
    });

    return () => {
      map.remove();
      mapRef.current = null;
    };
  }, []);

  return <div ref={containerRef} style={{ width: '100%', height: '100vh' }} />;
}

async function loadEvents(map: maplibregl.Map) {
  const b = map.getBounds();
  const bbox = [b.getWest(), b.getSouth(), b.getEast(), b.getNorth()].join(',');
  const res = await fetch(`/api/v1/spike/events?bbox=${bbox}`);
  const data = await res.json();
  (map.getSource('events') as maplibregl.GeoJSONSource).setData(data);
}
