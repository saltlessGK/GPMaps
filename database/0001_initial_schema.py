"""Initial schema for GPMaps (work package 2.2)

Revision ID: 0001
Revises:
"""
from alembic import op

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    statements = [
        """CREATE EXTENSION IF NOT EXISTS postgis""",
        """CREATE EXTENSION IF NOT EXISTS citext""",
        """CREATE TYPE user_role AS ENUM ('registered', 'moderator')""",
        """CREATE TYPE report_status AS ENUM ('submitted', 'under_review', 'verified', 'rejected')""",
        """CREATE TYPE event_status AS ENUM ('unverified', 'verified')""",
        """-- Reference and geography
CREATE TABLE countries (
  iso3 char(3) PRIMARY KEY,
  name text NOT NULL,
  travel_advice_url text,
  geom geometry(MultiPolygon, 4326) NOT NULL
)""",
        """CREATE TABLE territories (
  id int GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  name text NOT NULL,
  status_note text NOT NULL,
  valid_from date,
  valid_to date,
  geom geometry(MultiPolygon, 4326) NOT NULL
)""",
        """CREATE TABLE places (  -- city gazetteer
  id int GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  name text NOT NULL,
  country_iso3 char(3) NOT NULL REFERENCES countries,
  territory_id int REFERENCES territories,
  geom geometry(Point, 4326) NOT NULL
)""",
        """-- Verified record
CREATE TABLE conflicts (
  id int GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  slug text NOT NULL UNIQUE,
  name text NOT NULL,
  summary text NOT NULL,
  start_date date NOT NULL,
  end_date date
)""",
        """CREATE TABLE conflict_countries (
  conflict_id int REFERENCES conflicts,
  country_iso3 char(3) REFERENCES countries,
  PRIMARY KEY (conflict_id, country_iso3)
)""",
        """CREATE TABLE events (
  id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  conflict_id int NOT NULL REFERENCES conflicts,
  title text NOT NULL,
  summary text,
  event_type text NOT NULL,
  start_date date NOT NULL,
  end_date date,
  date_precision smallint NOT NULL DEFAULT 1 CHECK (date_precision BETWEEN 1 AND 5),
  geom geometry(Point, 4326) NOT NULL,
  location_precision smallint NOT NULL CHECK (location_precision BETWEEN 1 AND 7),
  location_name text NOT NULL,
  country_iso3 char(3) REFERENCES countries,
  territory_id int REFERENCES territories,
  status event_status NOT NULL DEFAULT 'unverified',
  fatalities_best int CHECK (fatalities_best >= 0),
  ucdp_event_id bigint UNIQUE,
  updated_at timestamptz NOT NULL DEFAULT now(),
  CHECK (end_date IS NULL OR end_date >= start_date)
)""",
        """CREATE TABLE actors (
  id int GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  name text NOT NULL UNIQUE
)""",
        """CREATE TABLE event_actors (
  event_id bigint REFERENCES events ON DELETE CASCADE,
  actor_id int REFERENCES actors,
  PRIMARY KEY (event_id, actor_id)
)""",
        """CREATE TABLE sources (
  id int GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  name text NOT NULL UNIQUE,
  kind text NOT NULL CHECK (kind IN ('dataset', 'news', 'official', 'other')),
  homepage_url text,  -- for a dataset: its download or dataset page
  rss_url text,
  licence_note text,
  -- News terms, one row per publisher
  visibility text NOT NULL DEFAULT 'public' CHECK (visibility IN ('public', 'registered')),
  requires_byline boolean NOT NULL DEFAULT false,
  retention interval,  -- null = keep; '24 hours' = purge after that long
  tagging_method text NOT NULL DEFAULT 'keyword' CHECK (tagging_method IN ('keyword', 'api_tags', 'manual'))
)""",
        """CREATE TABLE event_sources (
  id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  event_id bigint NOT NULL REFERENCES events ON DELETE CASCADE,
  source_id int NOT NULL REFERENCES sources,
  url text,
  citation text,  -- for sources that give a reference but no link
  CHECK (length(trim(coalesce(url, ''))) > 0 OR length(trim(coalesce(citation, ''))) > 0)
)""",
        """CREATE UNIQUE INDEX ON event_sources (event_id, source_id, coalesce(url, ''), coalesce(citation, ''))""",
        """CREATE TABLE event_links (
  from_event_id bigint REFERENCES events ON DELETE CASCADE,
  to_event_id bigint REFERENCES events ON DELETE CASCADE,
  link_type text NOT NULL CHECK (link_type IN ('led_to', 'response_to', 'related')),
  PRIMARY KEY (from_event_id, to_event_id),
  CHECK (from_event_id <> to_event_id)
)""",
        """-- News: metadata only
CREATE TABLE articles (
  id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  source_id int NOT NULL REFERENCES sources,
  headline text NOT NULL,
  byline text,
  url text NOT NULL UNIQUE,
  published_at timestamptz NOT NULL,
  fetched_at timestamptz NOT NULL DEFAULT now(),
  source_tags text[]  -- tags returned by the publisher's API, if any
)""",
        """CREATE TABLE tag_countries (  -- maps API tags to countries (api_tags sources only)
  source_id int REFERENCES sources,
  tag text,
  country_iso3 char(3) REFERENCES countries,
  PRIMARY KEY (source_id, tag, country_iso3)
)""",
        """CREATE TABLE article_countries (
  article_id bigint REFERENCES articles ON DELETE CASCADE,
  country_iso3 char(3) REFERENCES countries,
  method text NOT NULL CHECK (method IN ('keyword', 'api_tag', 'manual')),
  PRIMARY KEY (article_id, country_iso3)
)""",
        """CREATE TABLE event_articles (
  event_id bigint REFERENCES events ON DELETE CASCADE,
  article_id bigint REFERENCES articles ON DELETE CASCADE,
  PRIMARY KEY (event_id, article_id)
)""",
        """-- Accounts
CREATE TABLE users (
  id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  email citext NOT NULL UNIQUE,
  display_name text NOT NULL,
  password_hash text NOT NULL,
  role user_role NOT NULL DEFAULT 'registered',
  created_at timestamptz NOT NULL DEFAULT now()
)""",
        """CREATE TABLE sessions (
  token_hash bytea PRIMARY KEY,
  user_id bigint NOT NULL REFERENCES users ON DELETE CASCADE,
  expires_at timestamptz NOT NULL
)""",
        """-- Community content
CREATE TABLE reports (
  id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  reporter_id bigint NOT NULL REFERENCES users,
  conflict_id int NOT NULL REFERENCES conflicts,
  place_id int NOT NULL REFERENCES places,
  title text NOT NULL,
  body text NOT NULL,
  observed_on date NOT NULL,
  status report_status NOT NULL DEFAULT 'submitted',
  event_id bigint REFERENCES events,
  created_at timestamptz NOT NULL DEFAULT now(),
  CHECK (event_id IS NULL OR status = 'verified')
)""",
        """CREATE TABLE report_status_history (
  id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  report_id bigint NOT NULL REFERENCES reports,
  from_status report_status NOT NULL,
  to_status report_status NOT NULL,
  moderator_id bigint NOT NULL REFERENCES users,
  reason text NOT NULL CHECK (length(trim(reason)) > 0),
  changed_at timestamptz NOT NULL DEFAULT now()
)""",
        """CREATE TABLE threads (
  id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  conflict_id int NOT NULL REFERENCES conflicts,
  event_id bigint REFERENCES events,
  author_id bigint NOT NULL REFERENCES users,
  title text NOT NULL,
  body text NOT NULL,
  created_at timestamptz NOT NULL DEFAULT now(),
  hidden_at timestamptz  -- unused by the MVP API
)""",
        """CREATE TABLE posts (
  id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  thread_id bigint NOT NULL REFERENCES threads ON DELETE CASCADE,
  author_id bigint NOT NULL REFERENCES users,
  body text NOT NULL,
  created_at timestamptz NOT NULL DEFAULT now(),
  hidden_at timestamptz  -- unused by the MVP API
)""",
        """-- Every event needs a source (checked at commit)
CREATE FUNCTION check_event_has_source() RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE eid bigint;
BEGIN
  IF TG_TABLE_NAME = 'events' THEN eid := NEW.id; ELSE eid := OLD.event_id; END IF;
  IF EXISTS (SELECT 1 FROM events WHERE id = eid)
     AND NOT EXISTS (SELECT 1 FROM event_sources WHERE event_id = eid) THEN
    RAISE EXCEPTION 'event % has no source', eid;
  END IF;
  RETURN NULL;
END $$""",
        """CREATE CONSTRAINT TRIGGER event_needs_source AFTER INSERT ON events
  DEFERRABLE INITIALLY DEFERRED FOR EACH ROW EXECUTE FUNCTION check_event_has_source()""",
        """CREATE CONSTRAINT TRIGGER event_keeps_source AFTER UPDATE OR DELETE ON event_sources
  DEFERRABLE INITIALLY DEFERRED FOR EACH ROW EXECUTE FUNCTION check_event_has_source()""",
        """-- Publishers that require a byline (articles are rejected without one)
CREATE FUNCTION check_article_byline() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
  IF (SELECT requires_byline FROM sources WHERE id = NEW.source_id)
     AND length(trim(coalesce(NEW.byline, ''))) = 0 THEN
    RAISE EXCEPTION 'source % requires a byline', NEW.source_id;
  END IF;
  RETURN NEW;
END $$""",
        """CREATE TRIGGER article_needs_byline BEFORE INSERT OR UPDATE ON articles
  FOR EACH ROW EXECUTE FUNCTION check_article_byline()""",
        """-- The only way the API reads articles: hides expired items and carries visibility
CREATE VIEW live_articles AS
  SELECT a.*, s.name AS source_name, s.visibility
  FROM articles a JOIN sources s ON s.id = a.source_id
  WHERE s.retention IS NULL OR a.fetched_at > now() - s.retention""",
        """CREATE INDEX ON countries USING gist (geom)""",
        """CREATE INDEX ON territories USING gist (geom)""",
        """CREATE INDEX ON events USING gist (geom)""",
        """CREATE INDEX ON events (conflict_id, start_date, id)""",
        """CREATE INDEX ON articles (published_at DESC)""",
        """CREATE INDEX ON articles (source_id, fetched_at)""",
        """CREATE INDEX ON article_countries (country_iso3)""",
        """CREATE INDEX ON reports (status, created_at)""",
        """CREATE INDEX ON places USING gist (geom)""",
    ]
    for statement in statements:
        op.execute(statement)


def downgrade() -> None:
    op.execute("DROP VIEW IF EXISTS live_articles")
    for table in ['posts', 'threads', 'report_status_history', 'reports', 'sessions', 'users', 'event_articles', 'article_countries', 'tag_countries', 'articles', 'event_links', 'event_sources', 'sources', 'event_actors', 'actors', 'events', 'conflict_countries', 'conflicts', 'places', 'territories', 'countries']:
        op.execute(f"DROP TABLE IF EXISTS {table} CASCADE")
    for function in ['check_event_has_source', 'check_article_byline']:
        op.execute(f"DROP FUNCTION IF EXISTS {function}() CASCADE")
    for enum in ['event_status', 'report_status', 'user_role']:
        op.execute(f"DROP TYPE IF EXISTS {enum}")
