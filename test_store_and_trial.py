import os
import sys
import unittest
from fastapi.testclient import TestClient

# Ensure root import
sys.path.insert(0, os.path.dirname(__file__))

from app.main import app
from app.database import SessionLocal
from app.models import AdminUser, Order, MerchantConfig, PaymentTransaction

class TestStoreAndTrial(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(app)

    def test_01_easypaisa_config_in_merchant_config(self):
        """Verify Easypaisa number 03324939203 is configured in MerchantConfig default"""
        db = SessionLocal()
        try:
            config = db.query(MerchantConfig).first()
            self.assertIsNotNone(config)
            self.assertEqual(config.easypaisa_number, "03324939203")
            self.assertEqual(config.trial_fee_pkr, 50.0)
            self.assertEqual(config.trial_duration_days, 7)
        finally:
            db.close()

    def test_02_signup_with_7day_trial_and_easypaisa(self):
        """Test signup for a real merchant with 7-day trial and Rs. 50 Easypaisa TRX ID"""
        # Clean any old test user
        db = SessionLocal()
        try:
            old = db.query(AdminUser).filter(AdminUser.email == "storeowner@teststore.pk").first()
            if old:
                db.query(PaymentTransaction).filter(PaymentTransaction.user_id == old.id).delete()
                db.delete(old)
                db.commit()
        finally:
            db.close()

        signup_payload = {
            "full_name": "Store Owner Test",
            "store_name": "Super Deals PK",
            "email": "storeowner@teststore.pk",
            "phone_number": "03001234567",
            "password": "Password123!",
            "confirm_password": "Password123!",
            "subscription_plan": "7-Day Trial",
            "payment_trx_id": "EP-TRX-987654321",
            "sender_phone": "03324939203"
        }
        res = self.client.post("/signup", data=signup_payload, follow_redirects=False)
        self.assertIn(res.status_code, [302, 303])
        self.assertIn("welcome=1", res.headers.get("location", ""))

        db = SessionLocal()
        try:
            user = db.query(AdminUser).filter(AdminUser.email == "storeowner@teststore.pk").first()
            self.assertIsNotNone(user)
            self.assertEqual(user.subscription_plan, "7-Day Trial")
            self.assertEqual(user.payment_trx_id, "EP-TRX-987654321")
            self.assertEqual(user.payment_amount_pkr, 50.0)
            self.assertIsNotNone(user.trial_starts_at)
            self.assertIsNotNone(user.trial_ends_at)
            self.assertTrue(user.is_trial())
            self.assertGreaterEqual(user.days_remaining(), 6)

            # Check transaction record
            trx = db.query(PaymentTransaction).filter(PaymentTransaction.user_id == user.id).first()
            self.assertIsNotNone(trx)
            self.assertEqual(trx.trx_id, "EP-TRX-987654321")
            self.assertEqual(trx.amount_pkr, 50.0)
            self.assertEqual(trx.payment_method, "EASYPAISA")
        finally:
            db.close()

    def test_03_login_and_billing_dashboard(self):
        """Test login with the new account and viewing the billing/trial page"""
        login_res = self.client.post(
            "/login",
            data={"email": "storeowner@teststore.pk", "password": "Password123!"},
            follow_redirects=False
        )
        self.assertIn(login_res.status_code, [302, 303])
        
        # View Billing Page
        billing_res = self.client.get("/billing")
        self.assertEqual(billing_res.status_code, 200)
        self.assertIn("03324939203", billing_res.text)
        self.assertIn("7-Day Trial", billing_res.text)
        self.assertIn("Rs. 50", billing_res.text)

    def test_04_renew_or_extend_trial(self):
        """Test extending the 7-day trial using Easypaisa Rs. 50 renewal form"""
        # Ensure logged in
        self.client.post(
            "/login",
            data={"email": "storeowner@teststore.pk", "password": "Password123!"},
            follow_redirects=False
        )

        renew_payload = {
            "trx_id": "EP-RENEW-11223344",
            "sender_phone": "03324939203",
            "plan_name": "7-Day Trial"
        }
        res = self.client.post("/billing/renew-trial", data=renew_payload, follow_redirects=False)
        self.assertIn(res.status_code, [302, 303])

        db = SessionLocal()
        try:
            user = db.query(AdminUser).filter(AdminUser.email == "storeowner@teststore.pk").first()
            self.assertEqual(user.payment_trx_id, "EP-RENEW-11223344")
            # Should have two transactions now
            trxs = db.query(PaymentTransaction).filter(PaymentTransaction.user_id == user.id).all()
            self.assertEqual(len(trxs), 2)
        finally:
            db.close()

    def test_05_manual_store_order_creation(self):
        """Test creating a real manual store order with Pakistani phone & city"""
        self.client.post(
            "/login",
            data={"email": "storeowner@teststore.pk", "password": "Password123!"},
            follow_redirects=False
        )

        order_form = {
            "customer_name": "Muhammad Bilal",
            "customer_phone": "03217654321",
            "delivery_city": "Lahore",
            "shipping_address": "House 14-B, Model Town, Lahore",
            "items_summary": "Smart Fitness Watch Ultra x 1",
            "total_amount": "3499.0",
            "assigned_courier": "TRAX",
            "payment_method": "COD",
            "order_notes": "Call before delivery"
        }
        res = self.client.post("/api/orders/create", data=order_form, headers={"accept": "application/json"})
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertTrue(data.get("success"))
        self.assertIsNotNone(data.get("order_id"))
        order_number = data.get("order_number")
        self.assertTrue(order_number.startswith("PK-") or order_number.startswith("WEB-"))

        # Verify DB
        db = SessionLocal()
        try:
            order = db.query(Order).filter(Order.order_number == order_number).first()
            self.assertIsNotNone(order)
            self.assertEqual(order.customer_name, "Muhammad Bilal")
            self.assertEqual(order.customer_phone, "923217654321")
            self.assertEqual(order.delivery_city, "Lahore")
            self.assertEqual(order.total_amount, 3499.0)
            self.assertEqual(order.status, "PENDING_CONFIRMATION")
        finally:
            db.close()

    def test_06_store_webhook_checkout_api(self):
        """Test public/external store checkout API endpoint (/api/store/orders) for custom websites"""
        payload = {
            "order_number": "WEB-7890",
            "customer_name": "Ayesha Khan",
            "customer_phone": "0302-9876543",
            "delivery_address": "Flat 302, Gulshan-e-Iqbal Block 13D, Karachi",
            "destination_city": "Karachi",
            "product_name": "Wireless Earbuds Pro x 2",
            "cod_amount": 4200.0,
            "payment_method": "COD",
            "courier_partner": "Trax",
            "notes": "Leave with security if not home"
        }
        res = self.client.post("/api/store/orders", json=payload)
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertTrue(data.get("success"))
        self.assertEqual(data.get("order_number"), "WEB-7890")

        # Verify tracking works
        track_res = self.client.get("/track/WEB-7890")
        self.assertEqual(track_res.status_code, 200)
        self.assertIn("Ayesha Khan", track_res.text)

    def test_07_order_deletion(self):
        """Test deleting an order from the store"""
        self.client.post(
            "/login",
            data={"email": "storeowner@teststore.pk", "password": "Password123!"},
            follow_redirects=False
        )

        db = SessionLocal()
        try:
            order = db.query(Order).filter(Order.order_number == "WEB-7890").first()
            self.assertIsNotNone(order)
            order_id = order.id
        finally:
            db.close()

        del_res = self.client.post(f"/api/orders/{order_id}/delete", headers={"accept": "application/json"})
        self.assertEqual(del_res.status_code, 200)
        self.assertTrue(del_res.json().get("success"))

        db = SessionLocal()
        try:
            deleted_order = db.query(Order).filter(Order.id == order_id).first()
            self.assertIsNone(deleted_order)
        finally:
            db.close()

    def test_08_trial_security_rejection_without_trx(self):
        """Verify trial registration is rejected without Easypaisa payment TRX ID"""
        bad_payload = {
            "full_name": "No Pay User",
            "store_name": "Fake Store",
            "email": "nopay@test.pk",
            "phone_number": "03009999999",
            "password": "Password123!",
            "confirm_password": "Password123!",
            "subscription_plan": "7-Day Trial",
            "payment_trx_id": "", # Missing TRX ID
            "sender_phone": ""
        }
        res = self.client.post("/signup", data=bad_payload)
        self.assertEqual(res.status_code, 200)
        self.assertIn("TRX ID) is required to activate your 7-Day Trial", res.text)

    def test_09_expired_trial_lockout_and_redirect(self):
        """Verify that an expired trial user is locked out from protected views and redirected to /billing"""
        from datetime import datetime, timedelta
        db = SessionLocal()
        try:
            user = db.query(AdminUser).filter(AdminUser.email == "storeowner@teststore.pk").first()
            # Artificially expire the trial
            user.trial_ends_at = datetime.utcnow() - timedelta(days=1)
            db.commit()
        finally:
            db.close()

        # Login
        self.client.post(
            "/login",
            data={"email": "storeowner@teststore.pk", "password": "Password123!"},
            follow_redirects=False
        )

        # Accessing protected dashboard should redirect to billing
        dash_res = self.client.get("/", follow_redirects=False)
        self.assertEqual(dash_res.status_code, 303)
        self.assertIn("/billing", dash_res.headers.get("location", ""))
        self.assertIn("expired=1", dash_res.headers.get("location", ""))

        # But /billing should be accessible to renew
        billing_res = self.client.get("/billing")
        self.assertEqual(billing_res.status_code, 200)

        # Reset user back to active for clean state
        db = SessionLocal()
        try:
            user = db.query(AdminUser).filter(AdminUser.email == "storeowner@teststore.pk").first()
            user.trial_ends_at = datetime.utcnow() + timedelta(days=7)
            db.commit()
        finally:
            db.close()

if __name__ == "__main__":
    unittest.main()
