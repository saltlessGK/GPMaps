CREATE EXTENSION IF NOT EXISTS postgis;

CREATE TABLE spike_events (
  id int GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  title text NOT NULL,
  location_precision smallint NOT NULL,
  geom geometry(Point, 4326) NOT NULL
);
CREATE INDEX ON spike_events USING gist (geom);

INSERT INTO spike_events (title, location_precision, geom) VALUES
  ('Test event: Kyiv',  1, ST_SetSRID(ST_MakePoint(30.52, 50.45), 4326)),
  ('Test event: Yangon', 2, ST_SetSRID(ST_MakePoint(96.16, 16.84), 4326)),
  ('Test event: Stepanakert', 3, ST_SetSRID(ST_MakePoint(46.75, 39.82), 4326));