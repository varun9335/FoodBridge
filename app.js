// FoodBridge frontend — plain JS, no build step.
// Talks to the Flask JSON API in app.py and re-renders on every change.

const $ = (id) => document.getElementById(id);
let board = null;

async function api(path, method = "GET", body = null) {
  const res = await fetch(path, {
    method,
    headers: { "Content-Type": "application/json" },
    body: body ? JSON.stringify(body) : null,
  });
  const data = await res.json();
  if (!res.ok) throw new Error(data.error || "Request failed");
  return data;
}

function countdownText(mins) {
  if (mins === null || mins === undefined) return "";
  if (mins <= 0) return "Deadline passed";
  const h = Math.floor(mins / 60), m = mins % 60;
  return h > 0 ? `${h}h ${m}m left` : `${m}m left`;
}

async function refresh() {
  board = await api("/api/board");
  const s = board.stats;
  $("stat-meals").textContent = s.meals_rescued;
  $("stat-pickups").textContent = s.successful_pickups;
  $("stat-avg").textContent = s.avg_pickup_minutes;
  $("stat-active").textContent = s.active_listings;
  $("stat-expired").textContent = s.expired_listings;

  $("pickups").innerHTML = board.pickups.map((p) =>
    `<li>${p.meals_rescued} meals — ${p.food_type} → ${p.org_name} · OTP-verified ✓ (${p.duration_minutes} min)</li>`
  ).join("") || "<li>No pickups yet.</li>";

  $("listings").innerHTML = board.listings.map((l) => `
    <div class="listing">
      <b>${l.food_type}</b> — ${l.quantity} meals (${l.veg_type})<br>
      Donor: ${l.donor_name} · ${l.location || ""}<br>
      Prep: ${l.prep_time || "—"} · Status:
      <span class="status ${l.status}">${l.status}</span> ·
      <span class="countdown">${countdownText(l.minutes_remaining)}</span>
    </div>`).join("");

  const sel = $("match-listing");
  const prev = sel.value;
  sel.innerHTML = board.listings.map((l) =>
    `<option value="${l.id}">#${l.id} — ${l.food_type} (${l.quantity} meals, ${l.status})</option>`).join("");
  if (prev) sel.value = prev;
  await loadMatches();

  $("orgs").innerHTML = board.organizations.map((o) =>
    `<li>${o.name} — ${o.location}, ${o.distance_km} km, capacity ${o.capacity} meals, ${o.verified ? "✅ Verified" : "❌ Not verified"}</li>`).join("");

  $("claims").innerHTML = board.claims.map((c) => {
    const otpBox = c.status === "Claimed"
      ? `<form onsubmit="verifyOtp(event, ${c.id})">
           <input name="otp" placeholder="Enter 4-digit OTP" maxlength="4" required>
           <button type="submit">Verify Handover</button>
         </form>`
      : `<span>OTP-verified ✓</span>`;
    return `<div class="listing"><b>#${c.id}</b> — ${c.food_type} (${c.quantity} meals) → ${c.org_name}
      · Match Score ${c.match_score}/100 · Status: <b>${c.status}</b><br>${otpBox}</div>`;
  }).join("") || "<p>No claims yet — claim a listing from the matching panel.</p>";
}

async function loadMatches() {
  const id = $("match-listing").value;
  if (!id) return;
  const data = await api(`/api/matches/${id}`);
  $("matches").innerHTML = data.matches.map((m, i) => {
    const b = m.breakdown;
    return `<div class="match ${i === 0 ? "recommended" : ""}">
      <b>${m.name}</b> ${i === 0 ? '<span class="badge">RECOMMENDED FIRST</span>' : ""}
      ${m.verified ? "✅ Verified" : "❌ Not verified"} — ${m.distance_km} km, capacity ${m.capacity}<br>
      <b>Match Score: ${m.match_score}/100</b>
      <div class="bar"><div style="width:${m.match_score}%"></div></div>
      <small>Distance ${b.distance}/40 · Quantity ${b.quantity}/25 · Urgency ${b.urgency}/20 · Category ${b.category}/10 · Verification ${b.verification}/5</small><br>
      <button onclick="claimListing(${data.listing.id}, ${m.id})"
        ${data.listing.status !== "Available" ? "disabled" : ""}>Claim this listing</button>
    </div>`;
  }).join("");
}

async function claimListing(listingId, orgId) {
  const claim = await api("/api/claims", "POST", { listing_id: listingId, org_id: orgId });
  $("msg").textContent = `✅ Claimed! Handover OTP is ${claim.otp} (demo: shown on screen, in production it goes by SMS).`;
  await refresh();
}

async function verifyOtp(event, claimId) {
  event.preventDefault();
  const otp = event.target.otp.value;
  try {
    const res = await api("/api/verify", "POST", { claim_id: claimId, otp });
    $("msg").textContent = `✅ Handover verified! ${res.meals_rescued} meals rescued in ${res.duration_minutes} min.`;
  } catch (e) {
    $("msg").textContent = `❌ ${e.message}`;
  }
  await refresh();
}

$("listing-form").addEventListener("submit", async (e) => {
  e.preventDefault();
  const f = new FormData(e.target);
  await api("/api/listings", "POST", {
    donor_name: f.get("donor_name"), food_type: f.get("food_type"),
    quantity: Number(f.get("quantity")), veg_type: f.get("veg_type"),
    prep_time: f.get("prep_time"), location: f.get("location"),
    pickup_deadline_minutes: Number(f.get("pickup_deadline_minutes")),
  });
  e.target.reset();
  $("msg").textContent = "✅ Listing created!";
  await refresh();
});

$("org-form").addEventListener("submit", async (e) => {
  e.preventDefault();
  const f = new FormData(e.target);
  await api("/api/organizations", "POST", {
    name: f.get("name"), location: f.get("location"),
    distance_km: Number(f.get("distance_km") || 5),
    capacity: Number(f.get("capacity") || 100),
    food_pref: f.get("food_pref"), verified: f.get("verified") === "on",
  });
  e.target.reset();
  await refresh();
});

$("match-listing").addEventListener("change", loadMatches);
$("reset-btn").addEventListener("click", async () => {
  await api("/api/reset", "POST");
  $("msg").textContent = "↺ Demo reset to seed data.";
  await refresh();
});

refresh();
setInterval(refresh, 30000); // refresh countdowns / expiry every 30 s
