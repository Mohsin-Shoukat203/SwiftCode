import unittest
import os
import uuid
from fastapi.testclient import TestClient

from app.main import app, SESSION_COOKIE_NAME
from app.database import SessionLocal
from app.models import AdminUser, MerchantConfig, Order, Customer, OrderStatus
from app.services.auth_service import hash_password, create_session

class TestAutopilotPipeline(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.client = TestClient(app)
        cls.db = SessionLocal()

        # Seed an active test merchant admin
        email = f"autopilot_admin_{uuid.uuid4().hex[:6]}@store.pk"
        admin = AdminUser(
            email=email,
            hashed_password=hash_password("adminpass123"),
            full_name="Leather Brand Owner",
            store_name="Royal Leather Craft PK",
            phone_number="03324939203",
            subscription_plan="7-Day Trial",
            subscription_status="ACTIVE",
            subscription_price_pkr=50
        )
        cls.db.add(admin)
        cls.db.commit()
        cls.db.refresh(admin)
        cls.admin = admin

        # Create session cookie
        token = create_session(cls.db, admin.id, days=7)
        cls.auth_client = TestClient(app, cookies={SESSION_COOKIE_NAME: token})

    @classmethod
    def tearDownClass(cls):
        cls.db.close()

    def test_01_onboarding_wizard_get_and_post(self):
        """Test GET /onboarding and POST /onboarding setup wizard."""
        # 1. GET
        res = self.auth_client.get("/onboarding")
        self.assertEqual(res.status_code, 200)
        self.assertIn("Step 1: Connect Your Online Store", res.text)
        self.assertIn("Step 2: Connect Courier", res.text)
        self.assertIn("Step 3: Brand Business WhatsApp", res.text)
        self.assertIn("Step 4: Brand Business Email", res.text)

        # 2. POST
        payload = {
            "store_platform": "WOOCOMMERCE",
            "woocommerce_url": "https://royalleathercraft.pk",
            "woocommerce_consumer_key": "ck_test1234567890abcdef",
            "woocommerce_consumer_secret": "cs_test0987654321fedcba",
            "shopify_domain": "",
            "shopify_access_token": "",
            "default_courier": "POSTEX",
            "postex_api_token": "px_live_token_sample",
            "postex_pickup_address_code": "MAIN_HUB_LHR",
            "origin_city": "Lahore",
            "pickup_address": "Factory Warehouse, Gulberg III, Lahore",
            "business_whatsapp": "03324939203",
            "whatsapp_phone_number_id": "",
            "whatsapp_access_token": "",
            "sender_email": "orders@royalleathercraft.pk",
            "sender_name": "Royal Leather Craft",
            "smtp_host": "smtp.gmail.com",
            "smtp_port": 587,
            "smtp_user": "dispatch@royalleathercraft.pk",
            "smtp_password": "app_password_secret"
        }
        res_post = self.auth_client.post("/onboarding", data=payload, follow_redirects=True)
        self.assertEqual(res_post.status_code, 200)

        # Verify DB persisted
        merchant = self.db.query(MerchantConfig).first()
        self.assertEqual(merchant.woocommerce_url, "https://royalleathercraft.pk")
        self.assertEqual(merchant.default_courier, "POSTEX")
        self.assertEqual(merchant.store_phone, "03324939203")
        self.assertEqual(merchant.sender_email, "orders@royalleathercraft.pk")

    def test_02_woocommerce_webhook_order_ingestion(self):
        """Test WooCommerce order ingestion via Webhook & auto-dispatch of WhatsApp confirmation."""
        wc_payload = {
            "id": 99881,
            "total": "4500.00",
            "billing": {
                "first_name": "Hamza",
                "last_name": "Tariq",
                "phone": "03001234567",
                "email": "hamza.tariq@gmail.com",
                "city": "Karachi",
                "address_1": "Flat 4B, Clifton Block 5"
            },
            "shipping": {
                "first_name": "Hamza",
                "last_name": "Tariq",
                "city": "Karachi",
                "address_1": "Flat 4B, Clifton Block 5"
            },
            "line_items": [
                {"name": "Genuine Leather Bifold Wallet", "quantity": 1}
            ]
        }

        res = self.client.post("/api/webhooks/woocommerce/orders-create", json=wc_payload)
        self.assertEqual(res.status_code, 200)

        # Check DB
        order = self.db.query(Order).filter(Order.order_number == "WC-99881").first()
        self.assertIsNotNone(order)
        self.assertEqual(order.customer_name, "Hamza Tariq")
        self.assertEqual(order.customer_phone, "923001234567")
        self.assertEqual(order.status, OrderStatus.PENDING_CONFIRMATION.value)
        self.assertEqual(order.assigned_courier, "POSTEX")

    def test_03_customer_replies_yes_triggers_auto_booking(self):
        """Test customer typing YES on WhatsApp triggers automated PostEx courier booking and admin email alert."""
        # Simulate customer sending 'YES' from their phone 03001234567
        wa_payload = {
            "from": "03001234567",
            "text": "yes"
        }
        res = self.client.post("/api/webhooks/whatsapp", json=wa_payload)
        self.assertEqual(res.status_code, 200)

        # Verify order in DB
        self.db.expire_all()
        order = self.db.query(Order).filter(Order.order_number == "WC-99881").first()
        self.assertIsNotNone(order)
        # Status should be CONFIRMED or BOOKED_POSTEX
        self.assertIn(order.status, [OrderStatus.CONFIRMED.value, OrderStatus.BOOKED_POSTEX.value])
        # Courier tracking number must be generated
        cn = order.courier_tracking_code or order.postex_tracking_code
        self.assertIsNotNone(cn)
        self.assertTrue(cn.startswith("PX"))

    def test_04_universal_tracking_portal(self):
        """Test universal tracking query for the booked consignment."""
        order = self.db.query(Order).filter(Order.order_number == "WC-99881").first()
        cn = order.courier_tracking_code or order.postex_tracking_code

        # 1. GET /track?q=PX...
        res = self.client.get(f"/track?q={cn}")
        self.assertEqual(res.status_code, 200)
        self.assertIn(cn, res.text)
        self.assertIn("PostEx Express", res.text)
        self.assertIn("Download Airway Bill", res.text)

        # 2. Direct route /track/{cn}
        res2 = self.client.get(f"/track/{cn}")
        self.assertEqual(res2.status_code, 200)
        self.assertIn(cn, res2.text)

    def test_05_admin_airway_bill_and_load_sheet_downloads(self):
        """Test admin clicking to download/print Airway Bill (thermal slip) and Load Sheet."""
        order = self.db.query(Order).filter(Order.order_number == "WC-99881").first()
        
        # 1. Single Thermal Slip (4x6 Airway Bill)
        res_slip = self.auth_client.get(f"/orders/{order.id}/thermal-slip")
        self.assertEqual(res_slip.status_code, 200)
        self.assertIn(order.order_number, res_slip.text)
        self.assertIn("AIRWAY BILL", res_slip.text.upper())

        # 2. Load Sheet (Manifest)
        res_load = self.auth_client.get("/orders/load-sheet")
        self.assertEqual(res_load.status_code, 200)
        self.assertIn("DISPATCH LOAD SHEET", res_load.text.upper())
        self.assertIn(order.order_number, res_load.text)

        # 3. Manifest alias
        res_manifest = self.auth_client.get("/manifest")
        self.assertEqual(res_manifest.status_code, 200)

    def test_06_customer_replies_no_cancels_order(self):
        """Test customer typing NO cancels order and prevents courier dispatch."""
        # Create second order
        wc_payload2 = {
            "id": 99882,
            "total": "3200.00",
            "billing": {
                "first_name": "Zubair",
                "last_name": "Khan",
                "phone": "03009876543",
                "email": "zubair@example.com",
                "city": "Lahore",
                "address_1": "Model Town"
            },
            "shipping": {
                "city": "Lahore",
                "address_1": "Model Town"
            },
            "line_items": [{"name": "Slim Leather Cardholder", "quantity": 1}]
        }
        self.client.post("/api/webhooks/woocommerce/orders-create", json=wc_payload2)

        # Customer replies 'NO'
        res_wa = self.client.post("/api/webhooks/whatsapp", json={
            "from": "03009876543",
            "text": "no cancel"
        })
        self.assertEqual(res_wa.status_code, 200)

        # Verify DB status is CANCELLED_BY_CUSTOMER and no CN was booked
        self.db.expire_all()
        order2 = self.db.query(Order).filter(Order.order_number == "WC-99882").first()
        self.assertEqual(order2.status, OrderStatus.CANCELLED_BY_CUSTOMER.value)
        self.assertIsNone(order2.courier_tracking_code)

    def test_07_demo_storefront_rendering_and_quick_connect(self):
        """Test GET /demo-store renders leather storefront and 1-click quick-connect links to Zentro."""
        # 1. Render Storefront
        res = self.client.get("/demo-store")
        self.assertEqual(res.status_code, 200)
        self.assertIn("Royal Leather Craft PK", res.text)
        self.assertIn("Classic Bifold Leather Wallet", res.text)
        self.assertIn("Executive RFID Long Wallet", res.text)

        # 2. Quick Connect API
        res_qc = self.client.post("/api/demo-store/quick-connect")
        self.assertEqual(res_qc.status_code, 200)
        self.assertTrue(res_qc.json().get("success"))

        # Verify DB updated
        merchant = self.db.query(MerchantConfig).first()
        self.assertEqual(merchant.woocommerce_url, "http://127.0.0.1:8000/demo-store")
        self.assertEqual(merchant.woocommerce_consumer_key, "ck_demo_leather_pk")

        # 3. System Status API
        res_status = self.client.get("/demo-store/wp-json/wc/v3/system_status")
        self.assertEqual(res_status.status_code, 200)
        self.assertIn("Royal Leather Craft PK", res_status.text)

    def test_08_demo_store_checkout_and_whatsapp_autopilot(self):
        """Test placing an order on demo leather store triggers Zentro ingest, WhatsApp prompt, and PostEx booking on YES."""
        checkout_payload = {
            "product_name": "Executive RFID Long Leather Wallet (Jet Black)",
            "product_price": 3850.0,
            "customer_name": "Bilal Ahmed",
            "customer_phone": "03119876543",
            "delivery_city": "Islamabad",
            "shipping_address": "House #15, Street 4, Sector G-10/2",
            "customer_email": "bilal.ahmed@gmail.com"
        }

        # 1. Place order on demo storefront
        res_checkout = self.client.post("/api/demo-store/checkout", json=checkout_payload)
        self.assertEqual(res_checkout.status_code, 200)
        data = res_checkout.json()
        self.assertTrue(data.get("success"))
        order_info = data.get("order")
        order_num = order_info.get("order_number")
        self.assertTrue(order_num.startswith("WC-"))

        # 2. Customer replies YES on WhatsApp
        wa_reply_payload = {
            "from": "03119876543",
            "order_number": order_num,
            "text": "YES"
        }
        res_wa = self.client.post("/api/webhooks/whatsapp", json=wa_reply_payload)
        self.assertEqual(res_wa.status_code, 200)

        # 3. Check order details via demo store order status API
        res_order = self.client.get(f"/api/demo-store/order/{order_num}")
        self.assertEqual(res_order.status_code, 200)
        updated = res_order.json()
        self.assertIn(updated.get("status"), [OrderStatus.CONFIRMED.value, OrderStatus.BOOKED_POSTEX.value])
        self.assertTrue(updated.get("tracking_number").startswith("PX"))

if __name__ == "__main__":
    unittest.main()
