"""
FoodBridge — Real-Time Surplus Food Redistribution Platform
Final-year B.Tech CSE project (standalone submission version).

Modules:
  1. Donor Module     — create food listings, live pickup countdown,
                        status tracking (Available / Claimed / Collected / Expired)
  2. NGO Module       — browse nearby listings, Match Score ranking
                        (see matching.py), register an NGO, claim a listing
                        (claiming generates a 4-digit OTP and locks the listing)
  3. Handover + Impact Dashboard — OTP-verified handover, meals rescued,
                        successful pickups, average pickup time.

Stack: Python Flask + SQLite (stdlib sqlite3). No Firebase / live Maps /
FCM in this standalone build — those are proposal / future scope and are
called out honestly in README.md.

Run:
    python -m venv venv
    venv\\Scripts\\activate        (Windows)  or  source venv/bin/activate (Mac/Linux)
    pip install -r requirements.txt
    python app.py
    Open http://127.0.0.1:5000
"""

import os
import random
import sqlite3
from datetime import datetime, timedelta, timezone

from flask import Flask, jsonify, render_template, request

from matching import minutes_remaining, rank_organizations

app = Flask(__name__)
DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "foodbridge.db")


# ---------------------------------------------------------------- DB helpers
def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    """Create tables if missing, and seed demo data on first run only."""
    conn = get_db()
    conn.executescript(
        """
        CREATE TABLE IF NOT EXISTS organizations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            location TEXT,
            distance_km REAL DEFAULT 5,
            capacity INTEGER DEFAULT 100,
            verified INTEGER DEFAULT 0,
            food_pref TEXT DEFAULT 'both',
            phone TEXT
        );
        CREATE TABLE IF NOT EXISTS listings (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            donor_name TEXT NOT NULL,
            food_type TEXT NOT NULL,
            quantity INTEGER NOT NULL,
            veg_type TEXT DEFAULT 'veg',
            prep_time TEXT,
            pickup_deadline TEXT NOT NULL,
            location TEXT,
            status TEXT DEFAULT 'Available',
            created_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS claims (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            listing_id INTEGER NOT NULL,
            org_id INTEGER NOT NULL,
            otp TEXT NOT NULL,
            match_score INTEGER,
            status TEXT DEFAULT 'Claimed',
            claimed_at TEXT NOT NULL,
            FOREIGN KEY (listing_id) REFERENCES listings(id),
            FOREIGN KEY (org_id) REFERENCES organizations(id)
        );
        CREATE TABLE IF NOT EXISTS pickups (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            claim_id INTEGER NOT NULL,
            listing_id INTEGER NOT NULL,
            org_id INTEGER NOT NULL,
            meals_rescued INTEGER NOT NULL,
            duration_minutes INTEGER,
            verified_at TEXT NOT NULL,
            FOREIGN KEY (claim_id) REFERENCES claims(id)
        );
        """
    )
    conn.commit()
    count = conn.execute("SELECT COUNT(*) FROM listings").fetchone()[0]
    if count == 0:
        seed_demo_data(conn)
    conn.close()


def seed_demo_data(conn):
    """Andheri wedding scenario from the proposal + 2 completed pickups."""
    now = datetime.now(timezone.utc)
    orgs = [
        # name, location, distance_km, capacity, verified, food_pref, phone
        ("Hope Foundation", "Andheri West", 2.0, 150, 1, "both", "+91 98765 00001"),
        ("Seva Trust", "Bandra East", 7.0, 300, 1, "both", "+91 98765 00002"),
        ("Annada Shelter", "Jogeshwari", 4.5, 80, 1, "veg", "+91 98765 00003"),
        ("Care Kitchen", "Andheri East", 3.0, 200, 0, "both", "+91 98765 00004"),
    ]
    cur = conn.execute(
        "INSERT INTO organizations (name, location, distance_km, capacity,"
        " verified, food_pref, phone) VALUES (?, ?, ?, ?, ?, ?, ?)", orgs[0])
    hope_id = cur.lastrowid  # never hardcode 1: ids change after a reset
    conn.executemany(
        "INSERT INTO organizations (name, location, distance_km, capacity,"
        " verified, food_pref, phone) VALUES (?, ?, ?, ?, ?, ?, ?)",
        orgs[1:],
    )

    def add_listing(donor, food, qty, veg, prep, deadline, loc, status):
        cur = conn.execute(
            "INSERT INTO listings (donor_name, food_type, quantity, veg_type,"
            " prep_time, pickup_deadline, location, status, created_at)"
            " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (donor, food, qty, veg, prep, deadline.isoformat(),
             loc, status, now.isoformat()),
        )
        return cur.lastrowid

    # Main demo listing: 200 meals, 60 minutes to pick up (proposal p.3).
    add_listing(
        "Wedding Organizer, Andheri", "Veg Biryani, Dal, Roti", 200, "veg",
        "10:00 PM", now + timedelta(minutes=60), "Andheri, Mumbai", "Available",
    )
    # Two already-collected pickups, so the dashboard is not empty:
    # 50 + 35 = 85 meals rescued, 2 successful pickups, avg 14 min.
    for donor, food, qty, mins in [
        ("Community Hall, Juhu", "Veg Pulao, Dal", 50, 12),
        ("College Canteen, Andheri", "Roti, Sabzi", 35, 16),
    ]:
        lid = add_listing(donor, food, qty, "veg", "7:00 PM",
                          now - timedelta(hours=2), "Andheri, Mumbai", "Collected")
        claimed = (now - timedelta(hours=2, minutes=mins)).isoformat()
        cur = conn.execute(
            "INSERT INTO claims (listing_id, org_id, otp, match_score,"
            " status, claimed_at) VALUES (?, ?, '0000', 88, 'Completed', ?)",
            (lid, hope_id, claimed),
        )
        conn.execute(
            "INSERT INTO pickups (claim_id, listing_id, org_id, meals_rescued,"
            " duration_minutes, verified_at) VALUES (?, ?, ?, ?, ?, ?)",
            (cur.lastrowid, lid, hope_id, qty, mins, now.isoformat()),
        )
    conn.commit()


def row_to_dict(row):
    return dict(row) if row is not None else None


def expire_overdue_listings(conn):
    """Listings past their pickup deadline become Expired automatically."""
    now = datetime.now(timezone.utc).isoformat()
    conn.execute(
        "UPDATE listings SET status='Expired'"
        " WHERE status='Available' AND pickup_deadline < ?", (now,))
    conn.commit()


# ------------------------------------------------------------------- routes
@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/board")
def board():
    """Everything the dashboard needs in one call."""
    conn = get_db()
    expire_overdue_listings(conn)
    orgs = [row_to_dict(r) for r in conn.execute("SELECT * FROM organizations")]
    listings = [row_to_dict(r) for r in
                conn.execute("SELECT * FROM listings ORDER BY id DESC")]
    for lst in listings:
        lst["minutes_remaining"] = minutes_remaining(lst)
    claims = [row_to_dict(r) for r in conn.execute(
        "SELECT c.*, o.name AS org_name, l.food_type, l.quantity"
        " FROM claims c JOIN organizations o ON o.id = c.org_id"
        " JOIN listings l ON l.id = c.listing_id ORDER BY c.id DESC")]
    pickups = [row_to_dict(r) for r in conn.execute(
        "SELECT p.*, o.name AS org_name, l.food_type"
        " FROM pickups p JOIN organizations o ON o.id = p.org_id"
        " JOIN listings l ON l.id = p.listing_id ORDER BY p.id DESC")]
    meals = conn.execute(
        "SELECT COALESCE(SUM(meals_rescued), 0) FROM pickups").fetchone()[0]
    avg = conn.execute(
        "SELECT COALESCE(AVG(duration_minutes), 0) FROM pickups").fetchone()[0]
    stats = {
        "meals_rescued": meals,
        "successful_pickups": len(pickups),
        "avg_pickup_minutes": round(avg, 1),
        "active_listings": sum(1 for l in listings if l["status"] == "Available"),
        "expired_listings": sum(1 for l in listings if l["status"] == "Expired"),
    }
    conn.close()
    return jsonify({"organizations": orgs, "listings": listings,
                    "claims": claims, "pickups": pickups, "stats": stats})


@app.route("/api/matches/<int:listing_id>")
def matches(listing_id):
    """Ranked NGOs for one listing, with the Match Score breakdown."""
    conn = get_db()
    listing = row_to_dict(conn.execute(
        "SELECT * FROM listings WHERE id=?", (listing_id,)).fetchone())
    if not listing:
        conn.close()
        return jsonify({"error": "Listing not found"}), 404
    orgs = [row_to_dict(r) for r in conn.execute("SELECT * FROM organizations")]
    conn.close()
    return jsonify({"listing": listing,
                    "matches": rank_organizations(orgs, listing)})


@app.route("/api/listings", methods=["POST"])
def create_listing():
    """Donor Module: create a surplus food listing."""
    data = request.get_json(force=True)
    quantity = int(data.get("quantity", 0))
    if quantity <= 0 or not data.get("food_type"):
        return jsonify({"error": "food_type and a quantity > 0 are required"}), 400
    # Deadline: either minutes from now, or an ISO datetime.
    if data.get("pickup_deadline_minutes"):
        deadline = datetime.now(timezone.utc) + timedelta(
            minutes=int(data["pickup_deadline_minutes"]))
    elif data.get("pickup_deadline"):
        deadline = datetime.fromisoformat(
            str(data["pickup_deadline"]).replace("Z", "+00:00"))
    else:
        deadline = datetime.now(timezone.utc) + timedelta(minutes=60)
    conn = get_db()
    cur = conn.execute(
        "INSERT INTO listings (donor_name, food_type, quantity, veg_type,"
        " prep_time, pickup_deadline, location, status, created_at)"
        " VALUES (?, ?, ?, ?, ?, ?, ?, 'Available', ?)",
        (data.get("donor_name", "Donor"), data["food_type"], quantity,
         data.get("veg_type", "veg"), data.get("prep_time", ""),
         deadline.isoformat(), data.get("location", ""),
         datetime.now(timezone.utc).isoformat()),
    )
    conn.commit()
    listing = row_to_dict(conn.execute(
        "SELECT * FROM listings WHERE id=?", (cur.lastrowid,)).fetchone())
    conn.close()
    return jsonify(listing), 201


@app.route("/api/organizations", methods=["POST"])
def create_organization():
    """NGO Module: register a receiver organisation."""
    data = request.get_json(force=True)
    if not data.get("name"):
        return jsonify({"error": "name is required"}), 400
    conn = get_db()
    cur = conn.execute(
        "INSERT INTO organizations (name, location, distance_km, capacity,"
        " verified, food_pref, phone) VALUES (?, ?, ?, ?, ?, ?, ?)",
        (data["name"], data.get("location", ""),
         float(data.get("distance_km", 5)), int(data.get("capacity", 100)),
         1 if data.get("verified") else 0,
         data.get("food_pref", "both"), data.get("phone", "")),
    )
    conn.commit()
    org = row_to_dict(conn.execute(
        "SELECT * FROM organizations WHERE id=?", (cur.lastrowid,)).fetchone())
    conn.close()
    return jsonify(org), 201


@app.route("/api/claims", methods=["POST"])
def claim_listing():
    """NGO Module: claim a listing. Generates a 4-digit OTP, locks it."""
    data = request.get_json(force=True)
    conn = get_db()
    listing = row_to_dict(conn.execute(
        "SELECT * FROM listings WHERE id=?", (data.get("listing_id"),)).fetchone())
    org = row_to_dict(conn.execute(
        "SELECT * FROM organizations WHERE id=?", (data.get("org_id"),)).fetchone())
    if not listing or not org:
        conn.close()
        return jsonify({"error": "Listing or organisation not found"}), 404
    if listing["status"] != "Available":
        conn.close()
        return jsonify({"error": f"Listing is {listing['status']}, cannot claim"}), 400
    from matching import compute_match_score
    score = compute_match_score(org, listing)["total"]
    otp = f"{random.randint(1000, 9999)}"
    cur = conn.execute(
        "INSERT INTO claims (listing_id, org_id, otp, match_score,"
        " status, claimed_at) VALUES (?, ?, ?, ?, 'Claimed', ?)",
        (listing["id"], org["id"], otp, score,
         datetime.now(timezone.utc).isoformat()),
    )
    conn.execute("UPDATE listings SET status='Claimed' WHERE id=?", (listing["id"],))
    conn.commit()
    claim = row_to_dict(conn.execute(
        "SELECT * FROM claims WHERE id=?", (cur.lastrowid,)).fetchone())
    conn.close()
    # Demo note: the OTP is returned in the response and shown on screen.
    # In production this would go by SMS to the donor instead.
    return jsonify(claim), 201


@app.route("/api/verify", methods=["POST"])
def verify_handover():
    """Handover Module: OTP check. Wrong OTP is rejected, correct OTP
    marks the listing Collected and logs the meals rescued."""
    data = request.get_json(force=True)
    conn = get_db()
    claim = row_to_dict(conn.execute(
        "SELECT * FROM claims WHERE id=?", (data.get("claim_id"),)).fetchone())
    if not claim:
        conn.close()
        return jsonify({"error": "Claim not found"}), 404
    if claim["status"] != "Claimed":
        conn.close()
        return jsonify({"error": f"Claim is already {claim['status']}"}), 400
    if str(data.get("otp", "")).strip() != str(claim["otp"]):
        conn.close()
        return jsonify({"error": "Wrong OTP — handover not verified"}), 400
    listing = row_to_dict(conn.execute(
        "SELECT * FROM listings WHERE id=?", (claim["listing_id"],)).fetchone())
    claimed_at = datetime.fromisoformat(
        claim["claimed_at"].replace("Z", "+00:00"))
    duration = max(1, int((datetime.now(timezone.utc) - claimed_at)
                          .total_seconds() // 60))
    conn.execute(
        "INSERT INTO pickups (claim_id, listing_id, org_id, meals_rescued,"
        " duration_minutes, verified_at) VALUES (?, ?, ?, ?, ?, ?)",
        (claim["id"], claim["listing_id"], claim["org_id"],
         listing["quantity"], duration, datetime.now(timezone.utc).isoformat()),
    )
    conn.execute("UPDATE claims SET status='Completed' WHERE id=?", (claim["id"],))
    conn.execute("UPDATE listings SET status='Collected' WHERE id=?",
                 (listing["id"],))
    conn.commit()
    conn.close()
    return jsonify({"ok": True, "meals_rescued": listing["quantity"],
                    "duration_minutes": duration})


@app.route("/api/reset", methods=["POST"])
def reset_demo():
    """Demo Reset: wipe everything and re-seed the Andheri scenario."""
    conn = get_db()
    conn.execute("DELETE FROM pickups")
    conn.execute("DELETE FROM claims")
    conn.execute("DELETE FROM listings")
    conn.execute("DELETE FROM organizations")
    # Restart AUTOINCREMENT ids so the demo always starts at #1 again.
    try:
        conn.execute("DELETE FROM sqlite_sequence")
    except sqlite3.OperationalError:
        pass
    conn.commit()
    seed_demo_data(conn)
    conn.close()
    return jsonify({"ok": True, "message": "Demo reset to seed data"})


if __name__ == "__main__":
    init_db()
    app.run(host="127.0.0.1", port=5000, debug=True)
