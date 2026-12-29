🍱 FoodBridge — Real-Time Surplus Food Redistribution Platform
Good food should never go to waste while people nearby go hungry.
FoodBridge connects surplus food donors — weddings, restaurants, hostels,
colleges — with verified NGOs and shelters nearby, in real time.
Donors list surplus food, NGOs claim it through a smart Match Score,
handover is verified with a one-time OTP, and every rescued meal is
recorded on a live impact dashboard.
!Python
!Flask
!SQLite
!License

🎯 The Problem
Every day, large quantities of perfectly good food are thrown away after
weddings, events, and in hostel and restaurant kitchens — while NGOs and
shelters a few kilometres away struggle to feed people. The food exists,
the need exists, but there is no fast, trusted way to connect the two
before the food spoils.
💡 The Solution
FoodBridge closes that gap in three steps:
Donors list surplus food with quantity, location, and a pickup deadline.
NGOs are ranked by a Match Score so the best-placed receiver gets it first.
Handover is OTP-verified, and the impact is measured on a dashboard.

✨ Features
1. 🥘 Donor Module
Create a food listing: food type, quantity (meals), veg / non-veg,
  preparation time, pickup deadline, and location
Live countdown on every listing until its pickup deadline
Clear status flow: Available → Claimed → Collected
Listings past their deadline are marked Expired automatically
2. 🤝 NGO / Receiver Module
Browse nearby available listings
Every NGO is ranked by Match Score, with the full score
  breakdown shown — no black box
NGO registration
Claim a listing — claiming locks it and generates a 4-digit OTP,
  so two NGOs never travel for the same food
3. ✅ OTP Handover + Impact Dashboard
Handover is confirmed only with the correct OTP;
  a wrong OTP is rejected with an error
Dashboard tracks total meals rescued, successful pickups,
  average pickup time, and active / expired listings
Completed pickups are listed with an OTP-verified ✓ mark

🧮 How the Match Score Works
Match Score = Distance (40)
            + Quantity Compatibility (25)
            + Time Urgency (20)
            + Category Fit (10)
            + Verification (5)
Factor
Weight
Why
Distance
40
Surplus food is perishable — nearest suitable NGO first
Quantity Compatibility
25
The receiver should actually be able to use the amount
Time Urgency
20
Listings closer to expiry need faster pickup
Category Fit
10
Veg / non-veg and food-type suitability
Verification
5
Trusted, verified receivers get a small edge
The scoring logic lives in matching.py
(compute_match_score, rank_organizations).
Worked example: 200 meals of veg biryani, dal, and roti in Andheri,
60 minutes to the pickup deadline — the nearest verified NGO that can
use 200 meals ranks first, with every point of its score explained.

🛠️ Tech Stack
Layer
Technology
Backend
Python, Flask
Database
SQLite
Frontend
HTML, CSS, JavaScript (no build step)
Matching
Custom weighted scoring engine
🚀 Run Locally
pip install -r requirements.txt
python app.py
Then open http://127.0.0.1:5000 in your browser.
Seed data loads automatically, so the board is alive from the first run.
📁 Project Structure
app.py                 Flask app, SQLite storage, all API routes
matching.py            Match Score logic
templates/index.html   Frontend page (donor, NGO, dashboard)
static/style.css       Styling
static/app.js          Frontend logic (fetch API, countdown, OTP flow)
requirements.txt       Flask only
README.md              This file
🔌 API Overview
GET /api/listings · POST /api/listings · POST /api/claim ·
POST /api/verify · POST /api/reset · GET /api/dashboard

🔭 Future Scope
Firebase authentication for donors and NGOs
Live Google Maps integration for distance and directions
Push notifications when food is listed near an NGO
Volunteer pickup network for donors who cannot deliver

👤 Author
Varun Santosh Jha — Final-year BE Computer Engineering, Pune.
Built to solve a real problem: food wasted on one street,
hunger on the next.
