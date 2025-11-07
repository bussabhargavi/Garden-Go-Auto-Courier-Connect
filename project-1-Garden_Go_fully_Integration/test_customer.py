import pytest
from flask import url_for
from app import create_app, db
from models import User, Product, Cart, CartItem, Subscription

@pytest.fixture
def app(monkeypatch):
    # Mock environment variables for testing
    monkeypatch.setenv('MAIL_SERVER', 'smtp.example.com')
    monkeypatch.setenv('MAIL_PORT', '587')
    monkeypatch.setenv('MAIL_USE_TLS', 'True')
    monkeypatch.setenv('MAIL_USERNAME', 'test@example.com')
    monkeypatch.setenv('MAIL_PASSWORD', 'password')
    monkeypatch.setenv('SECRET_KEY', 'test_secret_key')
    monkeypatch.setenv('MAIL_DEFAULT_SENDER', 'noreply@example.com')
    monkeypatch.setenv('MAIL_USE_SSL', 'True')
    monkeypatch.setenv('MAIL_DEBUG', 'True')
    monkeypatch.setenv('WTF_CSRF_ENABLED', 'True')
    
    # Create the app with test configurations
    app = create_app()
    app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///:memory:'  # Use in-memory database for testing
    app.config['TESTING'] = True
    app.config['SERVER_NAME'] = 'localhost'  # Set SERVER_NAME for URL generation
    with app.app_context():
        db.create_all()
        yield app
        db.drop_all()

@pytest.fixture
def client(app):
    return app.test_client()

@pytest.fixture
def init_database(app):
    with app.app_context():
        user = User(name="Updated User", email="test@example.com", password="password", role="customer", address="123 New St")
        product = Product(name="Test Product", cost_price=10.0, selling_price=20.0, stock_quantity=10)
        db.session.add(user)
        db.session.add(product)
        db.session.commit()
        # Create and associate a cart for the user
        cart = Cart(user_id=user.user_id)
        db.session.add(cart)
        db.session.commit()

@pytest.fixture
def login_client(client, app, init_database):
    with client.session_transaction() as session:
        user = User.query.filter_by(email="test@example.com").first()
        session['_user_id'] = str(user.user_id)  # Simulate login

def test_show_catalog(client, init_database):
    response = client.get(url_for('customer.show_catalog'))  # Correct endpoint name
    assert response.status_code == 200
    assert b"Test Product" in response.data

def test_add_to_cart(client, app, init_database, login_client):
    user = User.query.filter_by(email="test@example.com").first()
    product = Product.query.first()
    cart = Cart.query.filter_by(user_id=user.user_id).first()
    assert cart is not None
    response = client.post(url_for('customer.add_to_cart', product_id=product.product_id), data={"quantity": "2"})
    assert response.status_code == 302
    cart_item = CartItem.query.filter_by(cart_id=cart.cart_id, product_id=product.product_id).first()
    assert cart_item is not None
    assert cart_item.quantity == 2

def test_subscribe(client, app, init_database, login_client):
    user = User.query.filter_by(email="test@example.com").first()
    subscription_data = {
        "customer_id": user.user_id,
        "subscription": {
            "endpoint": "https://example.com",
            "keys": {"p256dh": "key_p256dh", "auth": "key_auth"}
        }
    }
    response = client.post(url_for('customer.subscribe'), json=subscription_data)
    assert response.status_code == 201

def test_update_profile(client, app, init_database, login_client):
    new_data = {
        "recipient_name": "Updated User",
        "address": "123 New St",
        "region": "New Region",
        "country": "India",
        "pin": "123456",
        "phone_no": "9876543210"
    }
    response = client.post(url_for('customer.cust_profile'), data=new_data)
    assert response.status_code == 302
    with app.app_context():
        user = User.query.filter_by(email="test@example.com").first()
        assert user.name == "Updated User"
        assert user.address == "123 New St"
def test_checkout(client, app, init_database, login_client):                 # 
    with app.app_context():
        user = User.query.filter_by(email="test@example.com").first()
        product = Product.query.first()

        # Add a product to the cart
        cart = Cart(user_id=user.user_id)
        db.session.add(cart)
        db.session.commit()

        client.post(url_for('customer.add_to_cart', product_id=product.product_id), data={"quantity": 1})

        # Proceed to checkout
        response = client.post(url_for('customer.checkout'), follow_redirects=True)

        # Ensure the response status is OK and success message exists
        assert response.status_code == 200
        with client.session_transaction() as session:
            flashed_messages = session.get('_flashes', [])
            assert any("Your order has been placed successfully!")