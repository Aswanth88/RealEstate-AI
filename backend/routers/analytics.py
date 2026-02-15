"""
Analytics router — dashboard stats, audit log, lead export.

All read-heavy endpoints are cached server-side to prevent
the frontend polling from hammering SQLite every 10-15 seconds.

Cache TTLs:
  /stats      → 60s  (dashboard stat cards)
  /dashboard  → 60s  (full dashboard payload)
  /audit      → 30s  (audit log, changes more often)
"""
import time
from fastapi import APIRouter, Query
from database import (
    get_stats, get_audit_logs, get_all_leads,
    get_all_appointments, get_all_campaigns,
)

router = APIRouter()

# ─── In-process cache ─────────────────────────────────────────────────────────
_cache: dict = {}


def _get_cached(key: str, ttl: float, loader):
    """Return cached value if fresh, else call loader() and cache result."""
    now = time.monotonic()
    entry = _cache.get(key)
    if entry and (now - entry["at"]) < ttl:
        return entry["data"]
    data = loader()
    _cache[key] = {"data": data, "at": now}
    return data


def _invalidate(key: str):
    _cache.pop(key, None)


# ─── Endpoints ────────────────────────────────────────────────────────────────

@router.get("/stats")
async def get_dashboard_stats():
    """
    Stat card data for the dashboard header.
    Cached for 60s — safe for frontend to poll at 30-60s intervals.
    """
    return _get_cached("stats", 60.0, get_stats)


@router.get("/dashboard")
async def get_full_dashboard():
    """
    Combined payload: stats + recent audit entries + upcoming appointments.
    Cached for 60s.
    """
    def _load():
        stats = get_stats()
        audit = get_audit_logs(limit=20)
        appts = get_all_appointments()
        return {
            "stats": stats,
            "recent_audit": audit,
            "upcoming_appointments": [
                a for a in appts
                if a.get("status") in ("PENDING", "CONFIRMED")
            ][:10],
        }
    return _get_cached("dashboard", 60.0, _load)


@router.get("/audit")
async def get_audit(
    limit: int = Query(default=100, ge=1, le=500),
    lead_id: str = Query(default=None),
):
    """
    Full audit log. Cached for 30s.
    Optionally filter by lead_id via ?lead_id=xxx.
    """
    cache_key = f"audit:{lead_id}:{limit}"
    return _get_cached(
        cache_key,
        30.0,
        lambda: get_audit_logs(limit=limit, lead_id=lead_id),
    )


@router.get("/leads/export")
async def export_leads():
    """Export all leads as JSON. Cached for 60s."""
    def _load():
        leads = get_all_leads()
        return {"count": len(leads), "leads": leads}
    return _get_cached("leads_export", 60.0, _load)


@router.get("/pipeline")
async def get_pipeline():
    """
    Lead pipeline breakdown by status and score distribution.
    Useful for the Kanban / funnel view.
    """
    def _load():
        leads = get_all_leads()
        pipeline = {}
        score_buckets = {"0-25": 0, "26-50": 0, "51-75": 0, "76-100": 0}

        for lead in leads:
            status = lead.get("status", "NEW")
            pipeline[status] = pipeline.get(status, 0) + 1

            score = lead.get("lead_score", 0) or 0
            if score <= 25:
                score_buckets["0-25"] += 1
            elif score <= 50:
                score_buckets["26-50"] += 1
            elif score <= 75:
                score_buckets["51-75"] += 1
            else:
                score_buckets["76-100"] += 1

        return {
            "by_status": pipeline,
            "score_distribution": score_buckets,
            "total": len(leads),
        }
    return _get_cached("pipeline", 60.0, _load)


@router.get("/appointments/summary")
async def appointments_summary():
    """
    Appointment counts by status.
    Cached for 30s.
    """
    def _load():
        appts = get_all_appointments()
        by_status = {}
        for a in appts:
            s = a.get("status", "PENDING")
            by_status[s] = by_status.get(s, 0) + 1
        return {
            "total": len(appts),
            "by_status": by_status,
            "upcoming": [
                a for a in appts
                if a.get("status") in ("PENDING", "CONFIRMED")
            ][:20],
        }
    return _get_cached("appt_summary", 30.0, _load)


@router.get("/campaigns/summary")
async def campaigns_summary():
    """
    Campaign send stats.
    Cached for 60s.
    """
    def _load():
        campaigns = get_all_campaigns()
        by_status = {}
        by_type = {}
        for c in campaigns:
            s = c.get("status", "PENDING")
            by_status[s] = by_status.get(s, 0) + 1
            t = c.get("campaign_type", "UNKNOWN")
            by_type[t] = by_type.get(t, 0) + 1
        return {
            "total": len(campaigns),
            "by_status": by_status,
            "by_type": by_type,
            "sent": by_status.get("SENT", 0),
            "pending": by_status.get("PENDING", 0),
        }
    return _get_cached("campaigns_summary", 60.0, _load)


@router.delete("/cache")
async def clear_cache():
    """
    Manually invalidate all analytics caches.
    Call this after bulk data changes if you need fresh stats immediately.
    """
    _cache.clear()
    return {"cleared": True, "message": "All analytics caches cleared"}