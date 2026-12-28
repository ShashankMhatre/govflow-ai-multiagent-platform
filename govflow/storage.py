"""Durable shared context, optimistic concurrency, optional Redis change notifications."""
import logging
import sqlite3
from contextlib import contextmanager
from pathlib import Path

from .models import Run

logger = logging.getLogger(__name__)


class Conflict(Exception):
    pass


class Store:
    def __init__(self, url: str, redis_url: str | None = None):
        self.url = url
        self.postgres = url.startswith(("postgresql://", "postgres://"))
        self.redis = None
        if not self.postgres:
            if not url.startswith("sqlite:///"):
                raise ValueError("Unsupported database URL")
            self.path = url.removeprefix("sqlite:///")
            if self.path == ":memory:":
                raise ValueError("Use a persistent SQLite file")
            Path(self.path).parent.mkdir(parents=True, exist_ok=True)
        if redis_url:
            from redis import Redis
            self.redis = Redis.from_url(redis_url, socket_timeout=2, socket_connect_timeout=2)
        with self.connection() as conn:
            conn.execute("CREATE TABLE IF NOT EXISTS runs "
                         "(id TEXT PRIMARY KEY, revision INTEGER NOT NULL, payload TEXT NOT NULL)")

    @contextmanager
    def connection(self):
        if self.postgres:
            import psycopg
            conn = psycopg.connect(self.url, connect_timeout=5)
        else:
            conn = sqlite3.connect(self.path, timeout=10)
        try:
            with conn:
                yield conn
        finally:
            conn.close()

    def _query(self, sql: str) -> str:
        return sql.replace("?", "%s") if self.postgres else sql

    def create(self, run: Run):
        with self.connection() as conn:
            conn.execute(self._query("INSERT INTO runs VALUES (?, ?, ?)"),
                         (run.id, run.revision, run.model_dump_json()))
        self._publish(run)

    def get(self, run_id: str) -> Run | None:
        with self.connection() as conn:
            row = conn.execute(self._query("SELECT payload FROM runs WHERE id = ?"), (run_id,)).fetchone()
        return Run.model_validate_json(row[0]) if row else None

    def save(self, run: Run, expected: int):
        run.revision = expected + 1
        try:
            with self.connection() as conn:
                cursor = conn.execute(
                    self._query("UPDATE runs SET revision = ?, payload = ? WHERE id = ? AND revision = ?"),
                    (run.revision, run.model_dump_json(), run.id, expected))
                if cursor.rowcount != 1:
                    raise Conflict("Run changed; reload before retrying")
        except Exception:
            run.revision = expected
            raise
        self._publish(run)

    def _publish(self, run: Run):
        # Redis is a non-authoritative digital signal; durable memory remains in SQL.
        if self.redis:
            try:
                self.redis.publish("govflow:run_updates", f"{run.id}:{run.revision}:{run.status}")
            except Exception:
                logger.warning("Redis notification unavailable; SQL state committed")
