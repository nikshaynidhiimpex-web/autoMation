"""SQLite snapshots: every run saves view counts so the next run can measure
REAL growth (views gained per hour between two runs), not just the average
since upload. Also remembers trending-chart ranks to spot new entries."""
import sqlite3
from datetime import datetime, timedelta, timezone

KEEP_DAYS = 7


class Store:
    def __init__(self, path):
        path.parent.mkdir(parents=True, exist_ok=True)
        self.db = sqlite3.connect(path)
        self.db.executescript("""
            CREATE TABLE IF NOT EXISTS snapshots (
                video_id TEXT, ts TEXT, views INTEGER, likes INTEGER, comments INTEGER,
                PRIMARY KEY (video_id, ts));
            CREATE TABLE IF NOT EXISTS chart (
                region TEXT, ts TEXT, video_id TEXT, rank INTEGER);
            CREATE INDEX IF NOT EXISTS chart_rt ON chart(region, ts);
        """)

    def previous_snapshots(self, ids, before, min_gap_minutes=20):
        """Latest snapshot per video that is at least `min_gap` older than now."""
        cutoff = (before - timedelta(minutes=min_gap_minutes)).isoformat()
        out = {}
        for part in range(0, len(ids), 500):
            chunk = ids[part:part + 500]
            q = ",".join("?" * len(chunk))
            rows = self.db.execute(f"""
                SELECT video_id, ts, views FROM snapshots
                WHERE video_id IN ({q}) AND ts <= ?
                ORDER BY ts""", (*chunk, cutoff)).fetchall()
            for vid, ts, views in rows:
                out[vid] = (datetime.fromisoformat(ts), views)
        return out

    def previous_chart(self, region, before):
        row = self.db.execute("SELECT MAX(ts) FROM chart WHERE region=? AND ts<?",
                              (region, before.isoformat())).fetchone()
        if not row or not row[0]:
            return None, {}
        ranks = dict(self.db.execute(
            "SELECT video_id, rank FROM chart WHERE region=? AND ts=?",
            (region, row[0])).fetchall())
        return datetime.fromisoformat(row[0]), ranks

    def save(self, now, videos, charts):
        ts = now.isoformat()
        self.db.executemany(
            "INSERT OR REPLACE INTO snapshots VALUES (?,?,?,?,?)",
            [(v["id"], ts, v["views"], v["likes"], v["comments"]) for v in videos])
        for region, ids in charts.items():
            self.db.executemany("INSERT INTO chart VALUES (?,?,?,?)",
                                [(region, ts, vid, i + 1) for i, vid in enumerate(ids)])
        old = (now - timedelta(days=KEEP_DAYS)).isoformat()
        self.db.execute("DELETE FROM snapshots WHERE ts < ?", (old,))
        self.db.execute("DELETE FROM chart WHERE ts < ?", (old,))
        self.db.commit()


def utcnow():
    return datetime.now(timezone.utc).replace(microsecond=0)
