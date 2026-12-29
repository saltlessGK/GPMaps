import json
import psycopg
from fastapi import FastAPI

app = FastAPI()
DSN = "postgresql://gpmaps:gpmaps_dev@localhost:5432/gpmaps"

QUERY = """
SELECT COALESCE(jsonb_agg(jsonb_build_object(
  'type','Feature','id',id,
  'geometry', ST_AsGeoJSON(geom)::jsonb,
  'properties', jsonb_build_object('title', title, 'location_precision', location_precision)
)), '[]'::jsonb)
FROM spike_events
WHERE geom && ST_MakeEnvelope(%s, %s, %s, %s, 4326)
"""

@app.get("/api/v1/spike/events")
def events(bbox: str = "-180,-90,180,90"):
    w, s, e, n = (float(x) for x in bbox.split(","))
    with psycopg.connect(DSN) as conn:
        features = conn.execute(QUERY, (w, s, e, n)).fetchone()[0]
    return {"type": "FeatureCollection", "features": features}