FoodBridge — Real-Time Surplus Food Redistribution Platform
Donors (weddings, restaurants, hostels, colleges) list surplus food.
Verified NGOs and shelters nearby claim it.
Handover is verified with a one-time OTP.
The impact dashboard records every rescued meal.
Built with Python Flask + SQLite and plain HTML/CSS/JS.
No build step, no paid services.
How it works
1. Donor Module
Create a listing: food type, quantity, veg / non-veg, prep time,
pickup deadline, location. Every listing shows a live countdown
to its pickup deadline and a status that moves through
Available, Claimed, Collected — or Expired if the deadline passes.
2. NGO / Receiver Module
Browse nearby listings and see every NGO ranked by Match Score,
with the score breakdown shown. NGOs can register and claim a
listing — claiming generates a 4-digit OTP and locks the listing
so nobody else can claim it.
3. Handover + Impact Dashboard
Enter the OTP to verify handover. A wrong OTP is rejected;
the correct OTP marks the listing Collected and logs the meals
rescued. The dashboard shows total meals rescued, successful
pickups, average pickup time, and active / expired listings.
Match Score
Match Score = Distance (40) + Quantity Compatibility (25)
Time Urgency (20) + Category Fit (10)
Verification (5)
Distance carries the highest weight because surplus food is
perishable — the nearest suitable NGO should get it first.
Logic lives in matching.py.
Run locally
    pip install -r requirements.txt
    python app.py
Then open http://127.0.0.1:5000
Project structure
    app.py                 Flask app, SQLite storage, API routes
    matching.py            Match Score logic
    templates/index.html   Frontend page
    static/style.css       Styling
    static/app.js          Frontend logic
    requirements.txt       Flask only
Future scope
Firebase authentication, live Google Maps integration, and push
notifications for new listings near an NGO.
