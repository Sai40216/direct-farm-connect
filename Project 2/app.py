from bson import ObjectId
from flask import Flask, render_template, request, redirect, url_for, flash, session
from pymongo import MongoClient
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
import os

app = Flask(__name__)
app.secret_key = "your_secret_key"  # Add your secret key for session management
# MongoDB URI (replace with your actual URI)
MONGO_URI = "mongodb+srv://saironithhajeri:Pubg586214@cluster0.ag9mucq.mongodb.net/AppName-Cluster"
client = MongoClient(MONGO_URI)
mongo_db = client['your_database_name']  # Replace with your database name
products_collection = mongo_db['products']  # Replace with your collection name
cart=mongo_db['cart']

# Upload folder configuration
UPLOAD_FOLDER = 'static/'
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER

# MongoDB connection check before each request
@app.before_request
def check_mongo_connection():
    try:
        client.admin.command('ping')  # Check connection by pinging MongoDB
        print("MongoDB connected successfully")
    except Exception as e:
        print(f"MongoDB connection failed: {e}")

@app.route('/vegetables')
def vegetables():
    # Fetch products in the 'Vegetables' category from MongoDB
    products = products_collection.find({"category": "Vegetables"})
    return render_template('vegetables.html', products=products)


from bson import ObjectId

@app.route('/add_to_cart/<product_id>')
def add_to_cart(product_id):
    try:
        # Convert string product_id to ObjectId for correct querying
        product_id_obj = ObjectId(product_id)
    except Exception as e:
        return f"Error: {str(e)}"  # If conversion fails, return error message

    # Fetch the product from the products collection using the correct ObjectId
    product = products_collection.find_one({"_id": product_id_obj})

    if product:
        # Get the cart from the session, or initialize it if it doesn't exist
        cart = session.get('cart', [])

        # Append the product to the cart
        cart.append(product)

        # Convert any ObjectId values inside the product to strings for JSON compatibility
        for item in cart:
            item['_id'] = str(item['_id'])  # Convert ObjectId to string

        # Update the session with the new cart
        session['cart'] = cart

        # Ensure mongo_db.cart is correctly initialized as a MongoDB collection
        user_cart_collection = mongo_db['cart']  # Access cart collection properly

        # Now update the user's cart in MongoDB (use a cart collection or user-specific collection)
        user_cart_collection.update_one(
            {"user_id": "current_user_id"},  # Replace with actual user ID
            {"$set": {"cart_items": cart}},  # Update the cart with the list of products
            upsert=True  # If the user's cart doesn't exist, create a new one
        )

        return redirect(url_for('cart'))  # Redirect to the cart page
    else:
        return "Product not found"  # If no product found, show error message

@app.route('/cart')
def cart():
    # Example: Get cart items from session
    cart_items = session.get('cart', [])  # Default to an empty list if cart is not found
    
    # Calculate the total price
    total = sum(item['price'] for item in cart_items)

    return render_template('cart.html', cart=cart_items, total=total)

def get_cart_items():
    # Fetch items from a session or database
    cart = session.get('cart', [])  # This assumes the cart is stored in the session
    return cart


@app.route('/fruits')
def fruits():
    # Fetch products in the 'Fruits' category from MongoDB
    products_cursor = products_collection.find({"category": "Fruits"})
    
    # Convert cursor to list
    products = list(products_cursor)
    
    # Debug print to check if the products are being fetched
    print(products)

    return render_template('fruits.html', fruits=products)


@app.route('/add_product', methods=['GET', 'POST'])
def add_product():
    if 'farmer_username' not in session:
        return redirect(url_for('login_farmer'))

    if request.method == 'POST':
        # Retrieve form data
        name = request.form['name']
        price = request.form['price']
        category = request.form['category']
        description = request.form['description']
        image = request.files['image']

        # Save the image file
        if image:
            filename = secure_filename(image.filename)
            image_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
            image.save(image_path)
        else:
            return "Image is required", 400

        # Save product details to the database
        product = {
            'name': name,
            'price': float(price),
            'category': category,
            'description': description,
            'image_path': os.path.join(app.config['UPLOAD_FOLDER'], filename),
            'farmer_username': session['farmer_username']  # Associate with the logged-in farmer
        }
        mongo_db.products.insert_one(product)

        return redirect(url_for('farmer_dashboard'))

    return render_template('add_product.html')


@app.route('/list_products')
def list_products():
    products = mongo_db.products.find()
    return render_template('list_products.html', products=products)


@app.route('/register_farmer', methods=['GET', 'POST'])
def register_farmer():
    if request.method == 'POST':
        name = request.form['name']
        username = request.form['username']
        password = request.form['password']
        confirm_password = request.form['confirm_password']
        role = 'farmer'

        if password != confirm_password:
            return "Passwords do not match", 400

        hashed_password = generate_password_hash(password)

        existing_user = mongo_db.users.find_one({'username': username})
        if existing_user:
            return "Username already exists", 400

        mongo_db.users.insert_one({'name': name, 'username': username, 'password': hashed_password, 'role': role})
        return redirect(url_for('login_farmer'))

    return render_template('register_farmer.html')


@app.route('/register_customer', methods=['GET', 'POST'])
def register_customer():
    if request.method == 'POST':
        name = request.form['name']
        username = request.form['username']
        password = request.form['password']
        confirm_password = request.form['confirm_password']
        role = 'customer'

        if password != confirm_password:
            return "Passwords do not match", 400

        hashed_password = generate_password_hash(password)

        existing_user = mongo_db.users.find_one({'username': username})
        if existing_user:
            return "Username already exists", 400

        mongo_db.users.insert_one({'name': name, 'username': username, 'password': hashed_password, 'role': role})
        return redirect(url_for('login_customer'))

    return render_template('register_customer.html')


@app.route('/login_farmer', methods=['GET', 'POST'])
def login_farmer():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']

        user = mongo_db.users.find_one({'username': username, 'role': 'farmer'})
        if user and check_password_hash(user['password'], password):
            # Store relevant farmer details in session
            session['farmer_id'] = str(user['_id'])  # Use MongoDB ID
            session['farmer_name'] = user['name']
            session['farmer_username'] = user['username']
            session['farmer_email'] = user.get('email', 'N/A')

            return redirect(url_for('farmer_dashboard'))

        flash('Invalid username or password for farmer.', 'danger')
        return redirect(url_for('login_farmer'))

    return render_template('login_farmer.html')


@app.route('/login_customer', methods=['GET', 'POST'])
def login_customer():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']

        user = mongo_db.users.find_one({'username': username})
        if user and check_password_hash(user['password'], password) and user['role'] == 'customer':
            session['user'] = username
            return redirect(url_for('customer_dashboard'))

        flash('Invalid username or password for customer.', 'danger')
        return redirect(url_for('login_customer'))

    return render_template('login_customer.html')

@app.route('/farmer_dashboard')
def farmer_dashboard():
    # Ensure the farmer is logged in
    if 'farmer_id' not in session:
        return redirect(url_for('login_farmer'))

    # Retrieve farmer details from the session
    farmer = {
        'name': session['farmer_name'],
        'username': session['farmer_username'],
        'email': session['farmer_email']
    }

    # Fetch products associated with the farmer
    products = list(mongo_db.products.find({'farmer_username': farmer['username']}))

    return render_template('farmer_dashboard.html', farmer=farmer, products=products)

@app.route('/customer_dashboard', methods=['GET'])
def customer_dashboard():
    # Ensure the customer is logged in
    if 'user' not in session:
        return redirect(url_for('login_customer'))

    # Fetch all products
    products = list(mongo_db.products.find())
    return render_template('customer_dashboard.html', products=products)

@app.route('/logout')
def logout():
    session.clear()
    flash('You have been logged out.', 'info')
    return redirect(url_for('home'))

@app.route('/')
def home():
    return render_template('home.html')

if __name__ == '__main__':
    app.run(debug=True)
