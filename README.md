# AutoWorth – Full Backend + Admin Panel

Smart Car Evaluation System backend built with **Python Flask** and **SQLite**.

## Features

| Feature | Description |
|--------|-------------|
| **Contact API** | Stores messages from Contact page |
| **Car Evaluation API** | Calculates price + stores car details & estimated price |
| **Admin Panel** | View contacts, mark status, view all car valuations, delete records |
| **Price Engine** | Same calculation logic as frontend (brand, model, year, km, condition, etc.) |

---

## Quick Start

### 1. Install dependencies

```bash
cd backend
pip install -r requirements.txt
```

### 2. Run the server

```bash
python app.py
```

Server starts at: **http://127.0.0.1:5000**

### 3. Admin Panel

| URL | http://127.0.0.1:5000/admin/login |
|-----|----------------------------------|
| **Username** | `admin` |
| **Password** | `admin123` |

> Change the password in `app.py` before deploying to production.

---

## API Endpoints

### Health Check
```
GET /api/health
```

### Contact Form (from Contactpage.html)
```
POST /api/contact
Content-Type: application/json

{
  "name": "John Doe",
  "email": "john@example.com",
  "subject": "Question about pricing",
  "message": "Hello, I need help..."
}
```

### Car Evaluation (from formssssssss.html)
```
POST /api/evaluate
Content-Type: application/json

{
  "brand": "Maruti Suzuki",
  "model": "Swift",
  "year": "2019-2021",
  "kilometer": "20000-30000",
  "owners": "1",
  "fuel": "Petrol",
  "transmission": "Manual",
  "condition": "Good",
  "engineCondition": "Good",
  "insurance": "Comprehensive"
}
```

Response includes `min_price`, `max_price`, `average_price` and the record is saved in the database.

### Get Models by Brand
```
GET /api/models/Maruti%20Suzuki
```

---

## Admin Panel Pages

| Page | URL | Description |
|------|-----|-------------|
| Login | `/admin/login` | Admin login |
| Dashboard | `/admin/dashboard` | Stats + recent contacts & cars |
| Contacts | `/admin/contacts` | All contact messages (filter by status) |
| Car Evaluations | `/admin/cars` | All stored car valuations (filter by brand) |
| Car Detail | `/admin/cars/<id>` | Full details of one evaluation |

---

## Database

SQLite file: `instance/autoworth.db` (created automatically on first run)

### Tables

**contacts**
- id, name, email, subject, message, status (New/Read/Replied), created_at

**car_evaluations**
- id, brand, model, year, kilometer, owners, fuel, transmission
- condition, engine_condition, insurance
- min_price, max_price, average_price
- user_name, user_email, user_phone (optional)
- created_at

---

## Frontend Integration

1. **Contactpage.html** – already posts to `http://127.0.0.1:5000/api/contact`
2. **formssssssss.html** – updated to post to `http://127.0.0.1:5000/api/evaluate`  
   (falls back to client-side calculation if backend is offline)

Open the HTML files in a browser while the Flask server is running.

---

## Project Structure

```
backend/
├── app.py                 # Main Flask application
├── requirements.txt
├── README.md
├── formssssssss.html      # Car form (updated for API)
├── Contactpage.html
├── homedemo.html
├── About us.html
├── templates/
│   ├── base_admin.html
│   ├── admin_login.html
│   ├── admin_dashboard.html
│   ├── admin_contacts.html
│   ├── admin_cars.html
│   └── admin_car_detail.html
└── instance/
    └── autoworth.db       # Created on first run
```

---

## Security Notes

- Change `SECRET_KEY` and admin password before production use.
- For production, use a stronger database (PostgreSQL) and HTTPS.
- Consider adding rate limiting and CSRF protection for public APIs.
