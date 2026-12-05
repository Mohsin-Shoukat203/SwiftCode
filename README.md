# ⚡ Zentro — Pakistani E-Commerce Multi-Store & Courier Operations OS

An all-in-one Cash-on-Delivery (COD) operations, multi-courier dispatch, and recommendation marketing system built specifically for Pakistani e-commerce merchants (**Shopify & WooCommerce**) and local couriers (**PostEx, Leopards Courier, Trax Logistics**).

---

## 🌟 Key Features

1. **Generic Multi-Store Integration (Shopify & WooCommerce):**
   * Connect your store whether you are on **Shopify** (Admin API & Webhooks) or **WooCommerce** (REST API Consumer Key/Secret & Webhooks).
   * Webhook listeners stream orders automatically upon customer checkout.
   * On-demand **"Sync Orders from Store"** button pulls processing orders directly into Zentro.

2. **Generic Multi-Courier Dispatch (PostEx, Leopards, Trax):**
   * Decoupled from single-courier dependency. Merchants configure credentials for their registered couriers:
     * **PostEx Express:** Merchant API Token & Pickup Code.
     * **Leopards Courier (LCS):** API Key, API Password, Account ID.
     * **Trax Logistics:** Sonic API Key & Pickup ID.
   * Set your **Default Courier** for auto-dispatch or route individual orders per city rates.
   * Auto-generates courier-specific Consignment Numbers (`PX...`, `LCS...`, `TRX...`) and tracking pages.

3. **WhatsApp & Admin Call Confirmation:**
   * **Automated WhatsApp:** Interactive quick-reply buttons (`[✅ Confirm Order]`, `[❌ Cancel Order]`).
   * **Direct Call Confirmation Action:** For customers who do not have WhatsApp or require phone verification, admins can tap **"Call Customer"** directly in the order queue. Opens a quick-dialer, logs call outcome (Confirmed, Cancelled, No Answer, Reschedule), saves notes, and approves orders immediately.

4. **Product Recommendation Email Marketing with Anti-Spam Opt-Out:**
   * AI categorizes what customers buy (Footwear, Apparel, Leather, Beauty, Electronics).
   * Send personalized cross-sell recommendation emails featuring complementary store items and coupon codes.
   * **Strict Unsubscribe Protection:** Every email includes a one-click unsubscribe link (`/unsubscribe/{token}`). If a customer blocks marketing emails, Zentro permanently prevents any promotional emails from being transmitted to that buyer.

5. **Customer Fraud & RTO Intelligence:**
   * Automatically normalizes Pakistani phone numbers (`0300...` &rarr; `92300...`).
   * Analyzes customer delivery vs return ratio. Flags high-risk serial returners (`>40% return rate`) before dispatch.

6. **1-Click 4x6 Thermal Airway Bill (AWB) & Multi-Courier Load Sheet:**
   * Standard 4" x 6" thermal label formatted for Xprinter, TSC, and Zebra label printers with dynamic courier branding (PostEx / Leopards / Trax).
   * Consolidated multi-courier pickup load sheet with scannable barcodes and rider signature blocks.

7. **Automated NDR (Non-Delivery Report) Rescue Bot:**
   * When a rider logs *"Customer Unreachable"*, the bot immediately pings the buyer on WhatsApp: *"Did our rider call you?"*
   * If the rider lied, the system automatically logs a timestamped **Rider Malpractice Dispute Ticket** ready to escalate to the courier to waive return fees!

8. **Institutional Trust UI Design System:**
   * Modern **Trust Navy (`#0b192c`)**, **Royal Trust Blue (`#2563eb`)**, and **Sky Light Blue (`#0ea5e9`)** aesthetic engineered to build maximum client and buyer confidence.

---

## 🚀 Quick Start Guide

### 1. Requirements
* Python 3.10+ (Python 3.13 verified)

### 2. Run the Application
Open a terminal in this directory and run:

```bash
# Using the pre-configured virtual environment:
.\venv\Scripts\python.exe run.py
```

Or on any standard Python installation:
```bash
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
python migrate.py
python run.py
```

### 3. Open in Browser
* **Web Dashboard:** [http://127.0.0.1:8000](http://127.0.0.1:8000)
* **Orders & Dispatch:** [http://127.0.0.1:8000/orders](http://127.0.0.1:8000/orders)
* **✨ Recommendation & Email Hub:** [http://127.0.0.1:8000/recommendations](http://127.0.0.1:8000/recommendations)
* **📦 Public Live Tracking View:** [http://127.0.0.1:8000/track/PX9284729104](http://127.0.0.1:8000/track/PX9284729104)
* **Interactive Test Lab:** [http://127.0.0.1:8000/simulator](http://127.0.0.1:8000/simulator)
* **NDR Dispute Manager:** [http://127.0.0.1:8000/ndr-disputes](http://127.0.0.1:8000/ndr-disputes)
* **Integration Hub:** [http://127.0.0.1:8000/settings](http://127.0.0.1:8000/settings)
* **API Documentation (Swagger):** [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)

---

## ⚙️ How Clients Configure Their Setup

1. Open **[Integration Hub](http://127.0.0.1:8000/settings)** in the dashboard.
2. **Store Connection:**
   * Select **Shopify** (paste Domain and copy Webhook URL `{host}/api/webhooks/shopify/orders-create`) OR
   * Select **WooCommerce** (paste Website URL, Consumer Key, Consumer Secret, and copy Webhook URL `{host}/api/webhooks/woocommerce/orders-create`).
3. **Couriers:**
   * Set your **Default Courier** (PostEx, Leopards, or Trax).
   * Enter credentials for your courier accounts.
   *(Leave keys blank to use built-in realistic simulators for test orders)*.
4. **WhatsApp Business Cloud API:**
   * Enter Meta Phone Number ID and Permanent Access Token.
5. **Marketing Email (SMTP):**
   * Configure SMTP Host (e.g. `smtp.gmail.com`), Port, Username, and App Password to send live recommendation emails.

---

## 📁 Project Architecture

```
zentro/
├── app/
│   ├── main.py                     # FastAPI application routes, webhooks & view handlers
│   ├── database.py                 # SQLite / SQLAlchemy database configuration
│   ├── models.py                   # MerchantConfig, Customer, Order, DisputeLog, EmailLogs
│   ├── schemas.py                  # Pydantic data schemas
│   ├── services/
│   │   ├── risk_engine.py          # Phone normalization & RTO fraud calculation
│   │   ├── courier_hub.py          # Multi-courier dispatch dispatcher
│   │   ├── postex_service.py       # PostEx API integration & simulation
│   │   ├── leopards_service.py     # Leopards Courier API integration & simulation
│   │   ├── trax_service.py         # Trax Logistics API integration & simulation
│   │   ├── woocommerce_service.py  # WooCommerce REST API & webhook parser
│   │   ├── email_service.py        # Marketing emails with strict unsubscribe enforcement
│   │   ├── whatsapp_service.py     # Meta WhatsApp Cloud API interactive messages
│   │   ├── ndr_service.py          # Automated NDR rescue bot & rider dispute logger
│   │   └── recommendation_service.py # Category classification & targeted recommendations
│   └── templates/
│       ├── base.html               # Trust Navy & Royal Blue responsive app shell
│       ├── dashboard.html          # KPI metrics & live multi-store pipeline
│       ├── orders.html             # Order queue, Call Confirmation modal & dispatch
│       ├── recommendations.html    # Cross-sell email campaigns & opt-out management
│       ├── settings.html           # Multi-store, multi-courier, WhatsApp & SMTP settings
│       ├── simulator.html          # Interactive multi-platform testing lab
│       ├── ndr_disputes.html       # Courier accountability & dispute tickets
│       ├── tracking.html           # Public live tracking view with related perks
│       ├── unsubscribe.html        # Public customer opt-out confirmation page
│       ├── thermal_slip.html       # 4x6 inch thermal shipping label (AWB)
│       └── loadsheet.html          # Consolidated dispatch load sheet for couriers
├── migrate.py                      # Database schema migration script
├── run.py                          # Single-command starter script
├── requirements.txt                # Python dependencies
└── README.md                       # Comprehensive setup documentation
```
