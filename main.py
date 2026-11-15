from functools import wraps
from flask import Flask, render_template, request, redirect, session
from werkzeug.security import generate_password_hash, check_password_hash
import psycopg2
from database import (
    get_products, add_product, get_farmers,
    get_providers, add_provider, get_bookings, add_booking,
    get_loans, add_loan, update_loan_status, add_repayment,
    get_farmer_by_phone, register_farmer,get_utility_orders, add_utility_order, get_utilities,
)


app = Flask(__name__, template_folder="templetes")
app.secret_key = "vygvffcctfcftctddx"

def login_required(f):
    @wraps(f)
    def wrapper(*args, **kwargs):
        if "farmer_id" not in session:
            return redirect("/login")
        return f(*args, **kwargs)
    return wrapper


@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        phone = request.form["phone"].strip()
        if get_farmer_by_phone(phone):
            return render_template("register.html",
                                   error="That phone number is already registered.")
        register_farmer(
            request.form["name"].strip(),
            phone,
            request.form["location"].strip(),
            request.form["email"].strip(),
            generate_password_hash(request.form["password"]),
        )
        return redirect("/login")
    return render_template("register.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        farmer = get_farmer_by_phone(request.form["phone"].strip())
        if farmer and farmer[2] and check_password_hash(farmer[2], request.form["password"]):
            session["farmer_id"] = farmer[0]
            session["name"] = farmer[1]
            return redirect("/")
        return render_template("login.html", error="Wrong phone number or password.")
    return render_template("login.html")


@app.route("/logout")
def logout():
    session.clear()
    return redirect("/login")


@app.route("/")
def home():
    return render_template("home.html")



@app.route("/products")
@login_required
def products():
    return render_template(
        "products.html",
        products_data=get_products(),
        farmers=get_farmers(),
    )

@app.route("/add_product", methods=["POST"])
@login_required
def add_product_route():
    add_product(
        request.form["farmer_id"] or None,
        request.form["p_name"],
        request.form["quantity"],
        request.form["price"],
        request.form["description"],
    )
    return redirect("/products")


@app.route("/loans")
@login_required
def loans():
    return render_template(
        "loans.html",
        loans_data=get_loans(),
        farmers=get_farmers(),
    )

@app.route("/add_loan", methods=["POST"])
@login_required
def add_loan_route():
    add_loan(
        request.form["farmer_id"],
        request.form["amount"],
        request.form["interest_rate"],
        request.form["repayment_method"],
    )
    return redirect("/loans")

@app.route("/update_loan_status", methods=["POST"])
@login_required
def update_loan_status_route():
    update_loan_status(request.form["loan_id"], request.form["status"])
    return redirect("/loans")

@app.route("/add_repayment", methods=["POST"])
@login_required
def add_repayment_route():
    add_repayment(request.form["loan_id"], request.form["amount_paid"])
    return redirect("/loans")


@app.route("/farmservices")
@login_required
def farmservices():
    return render_template(
        "farmservices.html",
        bookings=get_bookings(),
        providers=get_providers(),
        farmers=get_farmers(),
    )

@app.route("/add_provider", methods=["POST"])
@login_required
def add_provider_route():
    try:
        add_provider(
            request.form["name"],
            request.form["phone"],
            request.form["location"],
            request.form["service_type"],
        )
    except psycopg2.errors.UniqueViolation:
        return 'That phone number is already registered. <a href="/farmservices">Go back</a>'
    return redirect("/farmservices")

@app.route("/add_booking", methods=["POST"])
@login_required
def add_booking_route():
    add_booking(
        request.form["farmer_id"] or None,
        request.form["provider_id"] or None,
        request.form["booking_date"] or None,
        request.form["status"],
    )
    return redirect("/farmservices")


@app.route("/farmutility")
def farmutility():
    utilities = get_utilities()
    names = {u[0]: u[1] for u in utilities}  
    return render_template(
        "farmutility.html",
        utilities=utilities,
        names=names,
        orders=get_utility_orders(session["farmer_id"]),
    )


@app.route("/add_utility_order", methods=["POST"])
def add_utility_order_route():
    add_utility_order(
        session["farmer_id"],
        request.form["utility_id"],
        request.form["quantity"],
    )
    return redirect("/farmutility")


@app.route("/about")
def about():
    return render_template("about.html")

if __name__ == "__main__":
    app.run(debug=True)
    