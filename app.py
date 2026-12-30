"""
AutoWorth - Smart Car Evaluation System
Full Backend with Admin Panel
"""

from flask import (
    Flask, request, jsonify, render_template,
    redirect, url_for, session, flash
)
from flask_sqlalchemy import SQLAlchemy
from flask_cors import CORS
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime, timedelta
import os

# -------------------------------------------------
# APP CONFIG
# -------------------------------------------------
app = Flask(__name__)
app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "autoworth-secret-key-2026-change-me")
app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///autoworth.db"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

CORS(app)  # Allow frontend HTML pages to call APIs

db = SQLAlchemy(app)

# Default admin credentials (change after first login in production)
ADMIN_USERNAME = "admin"
ADMIN_PASSWORD_HASH = generate_password_hash("admin123")


# -------------------------------------------------
# DATABASE MODELS
# -------------------------------------------------
class Contact(db.Model):
    __tablename__ = "contacts"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(120), nullable=False)
    subject = db.Column(db.String(200), nullable=False)
    message = db.Column(db.Text, nullable=False)
    status = db.Column(db.String(30), default="New")  # New / Read / Replied
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def to_dict(self):
        return {
            "id": self.id,
            "name": self.name,
            "email": self.email,
            "subject": self.subject,
            "message": self.message,
            "status": self.status,
            "created_at": self.created_at.strftime("%Y-%m-%d %H:%M:%S") if self.created_at else None,
        }


class CarEvaluation(db.Model):
    __tablename__ = "car_evaluations"

    id = db.Column(db.Integer, primary_key=True)
    brand = db.Column(db.String(80), nullable=False)
    model = db.Column(db.String(80), nullable=False)
    year = db.Column(db.String(30), nullable=False)
    kilometer = db.Column(db.String(40), nullable=False)
    owners = db.Column(db.String(10), nullable=False)
    fuel = db.Column(db.String(30), nullable=False)
    transmission = db.Column(db.String(30), nullable=False)
    condition = db.Column(db.String(30), nullable=False)
    engine_condition = db.Column(db.String(30), nullable=False)
    insurance = db.Column(db.String(40), nullable=False)

    # Calculated prices (stored)
    min_price = db.Column(db.Float, nullable=False)
    max_price = db.Column(db.Float, nullable=False)
    average_price = db.Column(db.Float, nullable=False)

    # Optional user info
    user_name = db.Column(db.String(120), nullable=True)
    user_email = db.Column(db.String(120), nullable=True)
    user_phone = db.Column(db.String(30), nullable=True)

    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def to_dict(self):
        return {
            "id": self.id,
            "brand": self.brand,
            "model": self.model,
            "year": self.year,
            "kilometer": self.kilometer,
            "owners": self.owners,
            "fuel": self.fuel,
            "transmission": self.transmission,
            "condition": self.condition,
            "engine_condition": self.engine_condition,
            "insurance": self.insurance,
            "min_price": self.min_price,
            "max_price": self.max_price,
            "average_price": self.average_price,
            "formatted_min": f"₹{self.min_price:,.0f}",
            "formatted_max": f"₹{self.max_price:,.0f}",
            "formatted_avg": f"₹{self.average_price:,.0f}",
            "user_name": self.user_name,
            "user_email": self.user_email,
            "user_phone": self.user_phone,
            "created_at": self.created_at.strftime("%Y-%m-%d %H:%M:%S") if self.created_at else None,
        }


# -------------------------------------------------
# PRICE CALCULATION ENGINE (same logic as frontend)
# -------------------------------------------------
CAR_MODELS = {
    "Maruti Suzuki": {
        "Swift": 1.00, "Baleno": 1.15, "Dzire": 1.10,
        "Brezza": 1.35, "Wagon R": 0.90
    },
    "Hyundai": {
        "i10": 0.95, "i20": 1.15, "Creta": 1.45,
        "Venue": 1.30, "Verna": 1.25
    },
    "Tata": {
        "Nexon": 1.35, "Punch": 1.25, "Tiago": 0.90,
        "Altroz": 1.10, "Harrier": 1.70
    },
    "Honda": {
        "City": 1.35, "Amaze": 1.05, "Jazz": 1.00,
        "WR-V": 1.20, "Civic": 1.50
    },
    "Kia": {
        "Seltos": 1.45, "Sonet": 1.30, "Carens": 1.40,
        "Carnival": 2.00, "EV6": 2.50
    },
}

CAR_PRICES = {
    "2010-2012": {"min": 250000, "max": 350000},
    "2013-2015": {"min": 320000, "max": 430000},
    "2016-2018": {"min": 400000, "max": 550000},
    "2019-2021": {"min": 500000, "max": 680000},
    "2022": {"min": 600000, "max": 800000},
}

KM_ADJUSTMENTS = {
    "0-10000": 1.05, "10000-20000": 1.00, "20000-30000": 0.98,
    "30000-40000": 0.97, "40000-50000": 0.94, "50000-60000": 0.92,
    "60000-70000": 0.90, "70000-80000": 0.88, "80000-90000": 0.86,
    "90000-100000": 0.83, "100000+": 0.78,
}

CONDITION_ADJUSTMENTS = {
    "Poor": 0.85, "Good": 1.00, "Better": 1.05, "Excellent": 1.10
}

ENGINE_ADJUSTMENTS = {
    "Excellent": 1.05, "Good": 1.00, "Average": 0.93, "Poor": 0.82
}

INSURANCE_ADJUSTMENTS = {
    "Comprehensive": 1.02, "Third Party": 1.00, "Expired": 0.97
}

OWNER_ADJUSTMENTS = {
    "1": 1.00, "2": 0.96, "3": 0.92, "4": 0.88
}

FUEL_ADJUSTMENTS = {
    "Petrol": 1.00, "Diesel": 1.03, "CNG": 0.95, "EV": 1.00, "Hybrid": 1.02
}

TRANSMISSION_ADJUSTMENTS = {
    "Manual": 1.00, "Automatic": 1.05
}


def format_inr(amount) -> str:
    """Format a number as Indian Rupees, e.g. 350000 -> ₹3,50,000."""
    value = int(round(float(amount)))
    sign = "-" if value < 0 else ""
    digits = str(abs(value))
    if len(digits) <= 3:
        grouped = digits
    else:
        head, tail = digits[:-3], digits[-3:]
        groups = []
        while len(head) > 2:
            groups.append(head[-2:])
            head = head[:-2]
        if head:
            groups.append(head)
        groups.reverse()
        grouped = ",".join(groups) + "," + tail
    return f"{sign}₹{grouped}"


def parse_submitted_price(value):
    """Accept a number or a rupee string such as '₹3,50,000'."""
    if value is None or value == "":
        return None
    if isinstance(value, (int, float)):
        return float(value)
    cleaned = str(value).replace("₹", "").replace(",", "").strip()
    return float(cleaned)


VALUATION_FIELDS = [
    "brand", "model", "year", "kilometer", "owners",
    "fuel", "transmission", "condition", "engineCondition", "insurance",
]


def normalize_valuation_data(data):
    """Validate and clean car-valuation input. Returns (payload, error_message)."""
    if not isinstance(data, dict):
        return None, "Invalid request. Send car details as JSON."

    payload = dict(data)
    if not payload.get("engineCondition") and payload.get("engine_condition"):
        payload["engineCondition"] = payload["engine_condition"]

    missing = []
    for field in VALUATION_FIELDS:
        value = payload.get(field)
        if value is None or str(value).strip() == "":
            missing.append(field)
        else:
            payload[field] = str(value).strip()

    if missing:
        return None, "Please fill all fields: " + ", ".join(missing)

    payload["owners"] = str(payload["owners"])
    return payload, None


def valuation_summary(data: dict, prices: dict) -> str:
    return (
        f"A {data['year']} {data['brand']} {data['model']} in {data['condition']} condition, "
        f"with {data['kilometer']} km driven, {data['fuel']} fuel, {data['transmission']} transmission, "
        f"{data['owners']} previous owner(s), {data['engineCondition']} engine condition and "
        f"{data['insurance']} insurance, has an estimated market value of "
        f"{format_inr(prices['average_price'])} "
        f"(range {format_inr(prices['min_price'])} – {format_inr(prices['max_price'])})."
    )


def build_valuation_payload(data: dict, prices: dict) -> dict:
    return {
        "brand": data["brand"],
        "model": data["model"],
        "car_name": f"{data['brand']} {data['model']}",
        "year": data["year"],
        "fuel": data["fuel"],
        "transmission": data["transmission"],
        "kilometer": data["kilometer"],
        "kilometers_driven": data["kilometer"],
        "condition": data["condition"],
        "owners": data["owners"],
        "engine_condition": data["engineCondition"],
        "insurance": data["insurance"],
        "min_price": prices["min_price"],
        "max_price": prices["max_price"],
        "average_price": prices["average_price"],
        "estimated_price": prices["average_price"],
        "estimated_market_value": format_inr(prices["average_price"]),
        "formatted_min": format_inr(prices["min_price"]),
        "formatted_max": format_inr(prices["max_price"]),
        "formatted_avg": format_inr(prices["average_price"]),
        "price_range": f"{format_inr(prices['min_price'])} - {format_inr(prices['max_price'])}",
        "summary": valuation_summary(data, prices),
    }


def find_recent_duplicate(data: dict, prices: dict, seconds: int = 120):
    """Return an identical valuation saved very recently, to block double submits."""
    cutoff = datetime.utcnow() - timedelta(seconds=seconds)
    return (
        CarEvaluation.query.filter_by(
            brand=data["brand"],
            model=data["model"],
            year=data["year"],
            kilometer=data["kilometer"],
            owners=str(data["owners"]),
            fuel=data["fuel"],
            transmission=data["transmission"],
            condition=data["condition"],
            engine_condition=data["engineCondition"],
            insurance=data["insurance"],
            min_price=prices["min_price"],
            max_price=prices["max_price"],
            average_price=prices["average_price"],
        )
        .filter(CarEvaluation.created_at >= cutoff)
        .order_by(CarEvaluation.created_at.desc())
        .first()
    )


def calculate_car_price(data: dict) -> dict:
    """Calculate estimated min, max and average price for a car."""
    brand = data.get("brand")
    model = data.get("model")
    year = data.get("year")
    kilometer = data.get("kilometer")
    owners = str(data.get("owners", "1"))
    fuel = data.get("fuel")
    transmission = data.get("transmission")
    condition = data.get("condition")
    engine = data.get("engineCondition") or data.get("engine_condition")
    insurance = data.get("insurance")

    base = CAR_PRICES.get(year)
    model_factor = CAR_MODELS.get(brand, {}).get(model)

    if not base or model_factor is None:
        return {"error": "Price data is not available for the selected brand/model/year."}

    adjustment = (
        KM_ADJUSTMENTS.get(kilometer, 1.0)
        * CONDITION_ADJUSTMENTS.get(condition, 1.0)
        * ENGINE_ADJUSTMENTS.get(engine, 1.0)
        * INSURANCE_ADJUSTMENTS.get(insurance, 1.0)
        * OWNER_ADJUSTMENTS.get(owners, 1.0)
        * FUEL_ADJUSTMENTS.get(fuel, 1.0)
        * TRANSMISSION_ADJUSTMENTS.get(transmission, 1.0)
        * model_factor
    )

    min_price = round(base["min"] * adjustment)
    max_price = round(base["max"] * adjustment)
    average = round((min_price + max_price) / 2)

    return {
        "min_price": min_price,
        "max_price": max_price,
        "average_price": average,
        "formatted_min": format_inr(min_price),
        "formatted_max": format_inr(max_price),
        "formatted_avg": format_inr(average),
        "car_name": f"{brand} {model} | {year}",
    }


# -------------------------------------------------
# AUTH HELPER
# -------------------------------------------------
def login_required(f):
    from functools import wraps

    @wraps(f)
    def decorated(*args, **kwargs):
        if not session.get("admin_logged_in"):
            flash("Please login to access the admin panel.", "warning")
            return redirect(url_for("admin_login"))
        return f(*args, **kwargs)

    return decorated


# -------------------------------------------------
# PUBLIC API ROUTES
# -------------------------------------------------
@app.route("/api/contact", methods=["POST"])
def api_contact():
    """Receive contact form submission from Contactpage.html"""
    try:
        data = request.get_json(silent=True) or request.form

        name = (data.get("name") or "").strip()
        email = (data.get("email") or "").strip()
        subject = (data.get("subject") or "").strip()
        message = (data.get("message") or "").strip()

        if not all([name, email, subject, message]):
            return jsonify({"success": False, "message": "All fields are required."}), 400

        contact = Contact(
            name=name,
            email=email,
            subject=subject,
            message=message,
        )
        db.session.add(contact)
        db.session.commit()

        return jsonify({
            "success": True,
            "message": "Thank you! Your message has been sent successfully. We will contact you soon."
        }), 201

    except Exception as e:
        db.session.rollback()
        return jsonify({"success": False, "message": f"Server error: {str(e)}"}), 500


@app.route("/api/calculate-valuation", methods=["POST"])
def api_calculate_valuation():
    """Calculate an estimated price and return it. Does not write to the database."""
    try:
        raw = request.get_json(silent=True) or request.form
        data, error = normalize_valuation_data(raw)
        if error:
            return jsonify({"success": False, "message": error}), 400

        prices = calculate_car_price(data)
        if "error" in prices:
            return jsonify({"success": False, "message": prices["error"]}), 400

        return jsonify({
            "success": True,
            "message": "Valuation calculated.",
            "saved": False,
            "data": build_valuation_payload(data, prices),
        })
    except Exception as e:
        return jsonify({"success": False, "message": f"Server error: {str(e)}"}), 500


@app.route("/api/save-valuation", methods=["POST"])
def api_save_valuation():
    """Validate car details, confirm the price, and store one valuation record."""
    try:
        raw = request.get_json(silent=True) or request.form
        data, error = normalize_valuation_data(raw)
        if error:
            return jsonify({"success": False, "message": error}), 400

        prices = calculate_car_price(data)
        if "error" in prices:
            return jsonify({"success": False, "message": prices["error"]}), 400

        submitted = raw.get("estimated_price", raw.get("average_price"))
        try:
            submitted_price = parse_submitted_price(submitted)
        except (TypeError, ValueError):
            return jsonify({
                "success": False,
                "message": "Estimated price is not a valid amount.",
            }), 400

        if submitted_price is None:
            return jsonify({
                "success": False,
                "message": "Estimated price is required before saving.",
            }), 400

        if abs(submitted_price - float(prices["average_price"])) > 1:
            return jsonify({
                "success": False,
                "message": "Estimated price does not match the calculated valuation. Please calculate again.",
            }), 400

        existing = find_recent_duplicate(data, prices)
        if existing:
            return jsonify({
                "success": True,
                "message": "Your car valuation has been saved successfully!",
                "valuation_id": f"AW-{existing.id:05d}",
                "id": existing.id,
                "already_saved": True,
                "data": existing.to_dict(),
            })

        evaluation = CarEvaluation(
            brand=data["brand"],
            model=data["model"],
            year=data["year"],
            kilometer=data["kilometer"],
            owners=str(data["owners"]),
            fuel=data["fuel"],
            transmission=data["transmission"],
            condition=data["condition"],
            engine_condition=data["engineCondition"],
            insurance=data["insurance"],
            min_price=prices["min_price"],
            max_price=prices["max_price"],
            average_price=prices["average_price"],
            user_name=raw.get("user_name") or raw.get("name"),
            user_email=raw.get("user_email") or raw.get("email"),
            user_phone=raw.get("user_phone") or raw.get("phone"),
        )
        db.session.add(evaluation)
        db.session.commit()

        return jsonify({
            "success": True,
            "message": "Your car valuation has been saved successfully!",
            "valuation_id": f"AW-{evaluation.id:05d}",
            "id": evaluation.id,
            "already_saved": False,
            "data": evaluation.to_dict(),
        }), 201
    except Exception as e:
        db.session.rollback()
        return jsonify({"success": False, "message": f"Server error: {str(e)}"}), 500


@app.route("/api/evaluate", methods=["POST"])
def api_evaluate():
    """
    Backward-compatible endpoint: calculate and store in one request.
    The Analyze Market form uses /api/calculate-valuation and /api/save-valuation.
    """
    try:
        raw = request.get_json(silent=True) or request.form
        data, error = normalize_valuation_data(raw)
        if error:
            return jsonify({"success": False, "message": error}), 400

        result = calculate_car_price(data)
        if "error" in result:
            return jsonify({"success": False, "message": result["error"]}), 400

        evaluation = CarEvaluation(
            brand=data["brand"],
            model=data["model"],
            year=data["year"],
            kilometer=data["kilometer"],
            owners=str(data["owners"]),
            fuel=data["fuel"],
            transmission=data["transmission"],
            condition=data["condition"],
            engine_condition=data["engineCondition"],
            insurance=data["insurance"],
            min_price=result["min_price"],
            max_price=result["max_price"],
            average_price=result["average_price"],
            user_name=raw.get("user_name") or raw.get("name"),
            user_email=raw.get("user_email") or raw.get("email"),
            user_phone=raw.get("user_phone") or raw.get("phone"),
        )
        db.session.add(evaluation)
        db.session.commit()

        payload = build_valuation_payload(data, result)
        payload["id"] = evaluation.id
        payload["valuation_id"] = f"AW-{evaluation.id:05d}"
        payload["details"] = evaluation.to_dict()

        return jsonify({
            "success": True,
            "message": "Car valuation calculated and saved successfully.",
            "data": payload,
        }), 201

    except Exception as e:
        db.session.rollback()
        return jsonify({"success": False, "message": f"Server error: {str(e)}"}), 500


@app.route("/api/models/<brand>", methods=["GET"])
def api_models(brand):
    """Return list of models for a brand (optional helper for frontend)."""
    models = list(CAR_MODELS.get(brand, {}).keys())
    return jsonify({"brand": brand, "models": models})


@app.route("/api/health", methods=["GET"])
def health():
    return jsonify({"status": "ok", "service": "AutoWorth Backend", "time": datetime.utcnow().isoformat()})


# -------------------------------------------------
# ADMIN PANEL ROUTES
# -------------------------------------------------
@app.route("/admin/login", methods=["GET", "POST"])
def admin_login():
    if session.get("admin_logged_in"):
        return redirect(url_for("admin_dashboard"))

    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")

        if username == ADMIN_USERNAME and check_password_hash(ADMIN_PASSWORD_HASH, password):
            session["admin_logged_in"] = True
            session["admin_username"] = username
            flash("Welcome to AutoWorth Admin Panel!", "success")
            return redirect(url_for("admin_dashboard"))
        else:
            flash("Invalid username or password.", "danger")

    return render_template("admin_login.html")


@app.route("/admin/logout")
def admin_logout():
    session.clear()
    flash("You have been logged out.", "info")
    return redirect(url_for("admin_login"))


@app.route("/admin")
@app.route("/admin/dashboard")
@login_required
def admin_dashboard():
    total_contacts = Contact.query.count()
    new_contacts = Contact.query.filter_by(status="New").count()
    total_evaluations = CarEvaluation.query.count()

    # Recent items
    recent_contacts = Contact.query.order_by(Contact.created_at.desc()).limit(5).all()
    recent_cars = CarEvaluation.query.order_by(CarEvaluation.created_at.desc()).limit(5).all()

    # Simple stats
    avg_price = db.session.query(db.func.avg(CarEvaluation.average_price)).scalar() or 0

    return render_template(
        "admin_dashboard.html",
        total_contacts=total_contacts,
        new_contacts=new_contacts,
        total_evaluations=total_evaluations,
        avg_price=round(avg_price),
        recent_contacts=recent_contacts,
        recent_cars=recent_cars,
    )


@app.route("/admin/contacts")
@login_required
def admin_contacts():
    status_filter = request.args.get("status", "all")
    query = Contact.query.order_by(Contact.created_at.desc())

    if status_filter and status_filter != "all":
        query = query.filter_by(status=status_filter)

    contacts = query.all()
    return render_template("admin_contacts.html", contacts=contacts, status_filter=status_filter)


@app.route("/admin/contacts/<int:contact_id>/status", methods=["POST"])
@login_required
def update_contact_status(contact_id):
    contact = Contact.query.get_or_404(contact_id)
    new_status = request.form.get("status", "Read")
    if new_status in ("New", "Read", "Replied"):
        contact.status = new_status
        db.session.commit()
        flash(f"Contact #{contact_id} marked as {new_status}.", "success")
    return redirect(url_for("admin_contacts"))


@app.route("/admin/contacts/<int:contact_id>/delete", methods=["POST"])
@login_required
def delete_contact(contact_id):
    contact = Contact.query.get_or_404(contact_id)
    db.session.delete(contact)
    db.session.commit()
    flash(f"Contact #{contact_id} deleted.", "info")
    return redirect(url_for("admin_contacts"))


@app.route("/admin/cars")
@login_required
def admin_cars():
    brand_filter = request.args.get("brand", "all")
    query = CarEvaluation.query.order_by(CarEvaluation.created_at.desc())

    if brand_filter and brand_filter != "all":
        query = query.filter_by(brand=brand_filter)

    cars = query.all()
    brands = sorted({c.brand for c in CarEvaluation.query.all()})
    return render_template("admin_cars.html", cars=cars, brands=brands, brand_filter=brand_filter)


@app.route("/admin/cars/<int:car_id>")
@login_required
def admin_car_detail(car_id):
    car = CarEvaluation.query.get_or_404(car_id)
    return render_template("admin_car_detail.html", car=car)


@app.route("/admin/cars/<int:car_id>/delete", methods=["POST"])
@login_required
def delete_car(car_id):
    car = CarEvaluation.query.get_or_404(car_id)
    db.session.delete(car)
    db.session.commit()
    flash(f"Car evaluation #{car_id} deleted.", "info")
    return redirect(url_for("admin_cars"))


# -------------------------------------------------
# INIT DB & RUN
# -------------------------------------------------
def init_db():
    with app.app_context():
        db.create_all()
        print("Database initialized: autoworth.db")


if __name__ == "__main__":
    init_db()
    print("=" * 50)
    print("  AutoWorth Backend Server")
    print("  Admin Panel : http://127.0.0.1:5000/admin/login")
    print("  Username    : admin")
    print("  Password    : admin123")
    print("  API Health  : http://127.0.0.1:5000/api/health")
    print("=" * 50)
    app.run(host="0.0.0.0", port=5000, debug=True)
