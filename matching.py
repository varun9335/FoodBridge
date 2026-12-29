"""
matching.py — FoodBridge Match Score

Proposal formula (p.11 of the proposal):
    Match Score = Distance (40) + Quantity Compatibility (25)
                + Time Urgency (20) + Category Fit (10)
                + Verification Status (5)  = 100 max

Each component is scored out of its weight and the breakdown is
returned so the UI can show *why* an NGO ranked where it did.
"""

from datetime import datetime, timezone


def _parse_dt(value):
    """Parse an ISO datetime string (with or without trailing Z)."""
    if isinstance(value, datetime):
        return value
    if not value:
        return None
    try:
        return datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except ValueError:
        return None


def minutes_remaining(listing):
    """Minutes left until the pickup deadline (negative if expired)."""
    deadline = _parse_dt(listing.get("pickup_deadline"))
    if deadline is None:
        return 0
    if deadline.tzinfo is None:
        deadline = deadline.replace(tzinfo=timezone.utc)
    delta = deadline - datetime.now(timezone.utc)
    return int(delta.total_seconds() // 60)


def distance_score(distance_km):
    """40 points — closer NGOs score higher."""
    if distance_km is None:
        return 10
    if distance_km <= 2:
        return 40
    if distance_km <= 5:
        return 30
    if distance_km <= 10:
        return 20
    if distance_km <= 15:
        return 10
    return 5


def quantity_score(capacity, quantity):
    """25 points — can the NGO take the whole quantity?"""
    if not capacity or not quantity:
        return 5
    if capacity >= quantity:
        return 25
    if capacity >= quantity * 0.5:
        return 18
    if capacity >= quantity * 0.25:
        return 10
    return 5


def urgency_score(mins_left):
    """20 points — less time left means more urgent (higher priority)."""
    if mins_left <= 0:
        return 0
    if mins_left <= 30:
        return 20
    if mins_left <= 60:
        return 15
    if mins_left <= 120:
        return 10
    return 5


def category_score(org, listing):
    """10 points — does the NGO accept this food type (veg / non-veg)?"""
    pref = (org.get("food_pref") or "both").lower()
    veg_type = (listing.get("veg_type") or "veg").lower()
    if pref == "both":
        return 10
    if pref == veg_type:
        return 10
    return 5


def verification_score(org):
    """5 points — verified organisations only get the full marks."""
    return 5 if org.get("verified") else 0


def compute_match_score(org, listing):
    """Return {'total': int, 'breakdown': {...}} for one org + listing."""
    mins_left = minutes_remaining(listing)
    breakdown = {
        "distance": distance_score(org.get("distance_km")),
        "quantity": quantity_score(org.get("capacity"), listing.get("quantity")),
        "urgency": urgency_score(mins_left),
        "category": category_score(org, listing),
        "verification": verification_score(org),
    }
    breakdown["total"] = sum(breakdown.values())
    return breakdown


def rank_organizations(orgs, listing):
    """Rank all organisations for a listing, best Match Score first."""
    ranked = []
    for org in orgs:
        score = compute_match_score(org, listing)
        ranked.append({**org, "match_score": score["total"], "breakdown": score})
    ranked.sort(key=lambda o: o["match_score"], reverse=True)
    return ranked
