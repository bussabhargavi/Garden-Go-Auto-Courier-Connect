# test_app.py
import os
import pytest
from app import create_app, db
from models import User, Product, Category, Cart, CartItem, Order, OrderItem, Audit

@pytest.fixture
def app():
    app = create_app()
    app.config['TESTING'] = True
    app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///:memory:'
    app.config['MAIL_SERVER'] = 'smtp.example.com'
    app.config['MAIL_PORT'] = 587
    app.config['MAIL_USE_TLS'] = True
    app.config['MAIL_USERNAME'] = 'test@example.com'
    app.config['MAIL_PASSWORD'] = 'testpassword'
    app.config['SECRET_KEY'] = 'testsecret'
    app.config['MAIL_DEFAULT_SENDER'] = 'test@example.com'
    app.config['MAIL_USE_SSL'] = False
    app.config['MAIL_DEBUG'] = True
    app.config['WTF_CSRF_ENABLED'] = True

    with app.app_context():
        db.create_all()
        yield app
        db.drop_all()

@pytest.fixture
def client(app):
    return app.test_client()

@pytest.fixture
def init_database():
    # Ensure database is cleared
    db.session.query(CartItem).delete()
    db.session.query(Cart).delete()
    db.session.query(Product).delete()
    db.session.query(Category).delete()
    db.session.query(User).delete()

    # Create a test user and category
    user = User(name="Admin", email="admin@example.com", password="password", role="admin")
    category = Category(category_name="Test Category")
    db.session.add(user)
    db.session.add(category)
    db.session.commit()
    return user, category

def login(client, user):
    response = client.post('/auth', data={
        'email': user.email,
        'password': 'password',
        'login_btn': True
    })
    assert response.status_code == 302  # Redirect to admin dashboard
    
def test_add_product(client, init_database):
    user, category = init_database
    login(client, user)

    response = client.post('/add_pro', data={
        'name': 'Test Product',
        'category': category.category_id,
        'cost_price': 10.0,
        'selling_price': 15.0,
        'quantity': 100,
        'description': 'A test product',
        'weight': 1.0,
        'image_option': 'url',
        'image_url': 'http://example.com/image.jpg'
    })

    assert response.status_code == 302  # Redirect to admin dashboard
    assert Product.query.count() == 1
    assert Product.query.first().name == 'Test Product'

def test_edit_product(client, init_database):
    user, category = init_database
    login(client, user)

    # Add a product to edit
    product = Product(
        name='Old Product',
        category_id=category.category_id,
        cost_price=10.0,
        selling_price=15.0,
        stock_quantity=100,
        description='An old product',
        product_weight=1.0
    )
    db.session.add(product)
    db.session.commit()

    response = client.post('/edit_product/', data={
        'product_id': product.product_id,
        'name': 'Updated Product',
        'description': 'An updated product',
        'cost_price': 12.0,
        'selling_price': 18.0,
        'quantity': 50,
        'category': category.category_id,
        'weight': 1.5,
        'action': 'update'
    })

    assert response.status_code == 302  # Redirect to admin dashboard
    updated_product = Product.query.get(product.product_id)
    assert updated_product.name == 'Updated Product'
    assert updated_product.cost_price == 12.0

def test_delete_product(client, init_database):
    user, category = init_database
    login(client, user)

    # Add a product to delete
    product = Product(
        name='Product to Delete',
        category_id=category.category_id,
        cost_price=10.0,
        selling_price=15.0,
        stock_quantity=100,
        description='A product to delete',
        product_weight=1.0
    )
    db.session.add(product)
    db.session.commit()

    response = client.post('/delete_product', data={
        'product_id': product.product_id,
        'action': 'delete'
    })

    assert response.status_code == 302  # Redirect to admin dashboard
    assert Product.query.count() == 0

@pytest.fixture(autouse=True)
def fix_sqlalchemy_warnings():
    from sqlalchemy.orm import configure_mappers
    configure_mappers()