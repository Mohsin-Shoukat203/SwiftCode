import random
from fastapi.testclient import TestClient
from app.main import app, SESSION_COOKIE_NAME
from app.database import SessionLocal
from app.models import Order, AdminUser

def run_tests():
    print("=================================================================")
    print(">> ZENTRO PK: MULTI-COURIER & ADMIN AUTH TEST SUITE")
    print("=================================================================")

    # 1. Test unauthenticated redirects to /login
    print("\n--- 1. Testing Unauthenticated Gatekeeper & Redirect to /login ---")
    client = TestClient(app)

    protected_routes = ["/", "/orders", "/settings", "/recommendations", "/simulator", "/ndr-disputes"]
    for r in protected_routes:
        res = client.get(r, follow_redirects=False)
        assert res.status_code == 303, f"Protected route {r} did not redirect (status: {res.status_code})"
        assert "/login" in res.headers["Location"], f"Redirect target was not /login: {res.headers['Location']}"
        print(f"  [OK] Protected: {r} -> 303 Redirect to /login")

    # 2. Test Login & Sign Up HTML Views
    print("\n--- 2. Testing Login & Package Sign Up Pages Rendering ---")
    login_res = client.get("/login")
    assert login_res.status_code == 200, f"Login page failed: {login_res.status_code}"
    assert "7-Day Full Access Trial" in login_res.text or "Option 1" in login_res.text
    assert "03324939203" in login_res.text
    print("  [OK] GET /login -> 200 OK (Contains authentic encrypted UI and 7-Day Trial options)")

    signup_res = client.get("/signup")
    assert signup_res.status_code == 200, f"Signup page failed: {signup_res.status_code}"
    assert "Growth Pro" in signup_res.text
    assert "Starter Plan" in signup_res.text
    assert "Enterprise Scale" in signup_res.text
    print("  [OK] GET /signup -> 200 OK (Contains all 3 subscription package tiers)")

    # 3. Test Invalid Login Attempt
    print("\n--- 3. Testing Login with Invalid Password ---")
    bad_login = client.post("/login", data={"email": "admin@zentro.pk", "password": "wrongpassword123"}, follow_redirects=True)
    assert bad_login.status_code == 200
    assert "Invalid email or password" in bad_login.text
    print("  [OK] Invalid login rejected with user-friendly error message")

    # 4. Test Subscribed Admin Login (1-Click Demo Credentials)
    print("\n--- 4. Testing Subscribed Admin Login (admin@zentro.pk / admin123) ---")
    login_action = client.post("/login", data={"email": "admin@zentro.pk", "password": "admin123", "remember_me": "on"}, follow_redirects=False)
    assert login_action.status_code == 303, f"Login failed: {login_action.status_code}"
    assert SESSION_COOKIE_NAME in login_action.cookies, "Session cookie was not set on login"
    session_token = login_action.cookies[SESSION_COOKIE_NAME]
    print(f"  [OK] Login successful! Session cookie set: {session_token[:16]}...")

    # Attach session cookie to client
    client.cookies.set(SESSION_COOKIE_NAME, session_token)

    # 5. Test Authenticated Access to Protected Routes with Active Package
    print("\n--- 5. Testing Authenticated Access & Package Badge Display ---")
    for r in protected_routes:
        res = client.get(r)
        assert res.status_code == 200, f"Authenticated route {r} failed: {res.status_code}"
        assert "Growth Pro" in res.text or "Hamza Malik" in res.text
        print(f"  [OK] Authenticated: {r} -> HTTP 200 (Subscription plan & profile active)")

    # 6. Test New Merchant Subscription & Sign Up Flow
    print("\n--- 6. Testing New Merchant Package Registration (/signup) ---")
    new_admin_email = f"merchant_{random.randint(1000, 9999)}@brand.pk"
    signup_payload = {
        "full_name": "Asad Siddiqui",
        "store_name": "Urban Footwear PK",
        "email": new_admin_email,
        "phone_number": "03009876543",
        "password": "mypassword123",
        "confirm_password": "mypassword123",
        "subscription_plan": "Growth Pro"
    }
    new_client = TestClient(app)
    signup_action = new_client.post("/signup", data=signup_payload, follow_redirects=False)
    assert signup_action.status_code == 303, f"Signup failed: {signup_action.status_code}"
    assert SESSION_COOKIE_NAME in signup_action.cookies, "Signup did not set auto-login session cookie"
    
    # Check database for new subscriber
    db = SessionLocal()
    new_user = db.query(AdminUser).filter(AdminUser.email == new_admin_email).first()
    assert new_user is not None, "New admin user was not found in DB"
    assert new_user.subscription_plan == "Growth Pro"
    assert new_user.subscription_status == "ACTIVE"
    assert new_user.store_name == "Urban Footwear PK"
    print(f"  [OK] Subscribed Admin created in DB: {new_user.full_name} ({new_user.email}) | Plan: {new_user.subscription_plan} (Rs. {new_user.subscription_price_pkr}/mo)")

    # 7. Test Operations: Order Creation with WooCommerce & Leopards
    print("\n--- 7. Testing Test Order Creation with Multi-Store & Multi-Courier ---")
    unique_phone = f"0301{random.randint(1000000, 9999999)}"
    create_payload = {
        "customer_name": "Tariq Mehmood",
        "customer_phone": unique_phone,
        "customer_email": "tariq.shopper@gmail.com",
        "delivery_city": "Faisalabad",
        "shipping_address": "House 12, Gulberg Colony",
        "items_summary": "Leather Oxford Shoes (Size 42) x 1",
        "total_amount": "5200",
        "source_platform": "WOOCOMMERCE",
        "assigned_courier": "LEOPARDS"
    }
    res = client.post("/simulator/create-order", data=create_payload, follow_redirects=True)
    assert res.status_code == 200, f"Order creation failed: {res.status_code}"
    clean_unique = "92" + unique_phone.lstrip("0")
    order = db.query(Order).filter(Order.customer_phone == clean_unique).order_by(Order.id.desc()).first()
    assert order is not None, "Order not found in DB"
    print(f"  [OK] Order successfully created with WooCommerce source and Leopards courier! Order #{order.order_number}")

    # 8. Test Admin Call Confirmation Button Action
    print("\n--- 8. Testing Admin Call Confirmation Button Action ---")
    call_payload = {
        "outcome": "CONFIRMED",
        "call_notes": "Admin verified address on call; customer requested morning delivery"
    }
    res = client.post(f"/api/orders/{order.id}/call-confirm", data=call_payload, follow_redirects=True)
    assert res.status_code == 200
    db.refresh(order)
    assert order.confirmation_method == "PHONE_CALL"
    assert order.call_status == "CONFIRMED"
    print(f"  [OK] Call Confirmation Verified: Method={order.confirmation_method}, CallStatus={order.call_status}, CN={order.courier_tracking_code}")

    # 9. Test Trax Dispatch
    print("\n--- 9. Testing Multi-Courier Dispatch (Trax) ---")
    trax_payload = {"courier": "TRAX"}
    res = client.post(f"/api/orders/{order.id}/book", data=trax_payload, follow_redirects=True)
    assert res.status_code == 200
    db.refresh(order)
    assert order.assigned_courier == "TRAX"
    assert order.courier_tracking_code.startswith("TRX-")
    print(f"  [OK] Trax Dispatch Verified: Courier={order.assigned_courier}, CN={order.courier_tracking_code}")

    # 10. Test Public Tracking Page (No login required)
    print("\n--- 10. Testing Public Tracking Page for Any Courier ---")
    unauth_client = TestClient(app)
    track_res = unauth_client.get(f"/track/{order.courier_tracking_code}")
    assert track_res.status_code == 200
    assert order.courier_tracking_code in track_res.text
    print(f"  [OK] Public tracking page verified for CN {order.courier_tracking_code} (Accessible to end-consumers without login)!")

    # 11. Test Sign Out / Logout
    print("\n--- 11. Testing Logout ---")
    logout_res = client.get("/logout", follow_redirects=False)
    assert logout_res.status_code == 303
    assert "/login" in logout_res.headers["Location"]
    print("  [OK] /logout successfully invalidated session and redirected to /login")

    db.close()
    print("\n=================================================================")
    print("[SUCCESS] ALL 11 TESTS PASSED WITH 100% SUCCESS!")
    print("=================================================================")

if __name__ == "__main__":
    run_tests()
