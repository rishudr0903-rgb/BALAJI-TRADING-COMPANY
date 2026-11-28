import os
import sqlite3
from datetime import datetime
from PIL import Image, ImageDraw, ImageFont
from werkzeug.security import generate_password_hash

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data")
DB_PATH = os.path.join(DATA_DIR, "balaji.db")
UPLOAD_DIR = os.path.join(BASE_DIR, "static", "uploads")


def get_db(db_path=None):
    """Open a SQLite connection with row access by column name."""
    path = db_path or DB_PATH
    os.makedirs(os.path.dirname(path), exist_ok=True)
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def _create_sample_image(filename, bg_color, accent_color, label):
    """Generate a clean placeholder product image when seeding initial data."""
    os.makedirs(UPLOAD_DIR, exist_ok=True)
    filepath = os.path.join(UPLOAD_DIR, filename)
    if os.path.exists(filepath):
        return filename

    img = Image.new("RGB", (640, 480), bg_color)
    draw = ImageDraw.Draw(img)

    # Decorative geometric frame
    draw.rectangle([28, 28, 612, 452], outline=accent_color, width=4)
    draw.rounded_rectangle([180, 110, 460, 330], radius=24, fill=accent_color)
    draw.rounded_rectangle([205, 135, 435, 305], radius=16, fill=bg_color)

    font_title = ImageFont.load_default()
    draw.text((220, 210), label, fill=accent_color, font=font_title)
    draw.text((205, 370), "BALAJI TRADING COMPANY", fill=accent_color, font=font_title)
    img.save(filepath, format="PNG")
    return filename


def init_db(db_path=None, seed_samples=True):
    """Create tables and ensure default admin, settings, and sample catalog exist."""
    conn = get_db(db_path)
    try:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS admins (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT NOT NULL UNIQUE,
                password_hash TEXT NOT NULL,
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS settings (
                id INTEGER PRIMARY KEY CHECK (id = 1),
                company_name TEXT NOT NULL,
                tagline TEXT NOT NULL,
                whatsapp_number TEXT NOT NULL,
                display_phone TEXT NOT NULL,
                email TEXT NOT NULL,
                address TEXT NOT NULL,
                business_hours TEXT NOT NULL,
                show_prices_public INTEGER NOT NULL DEFAULT 0,
                site_url TEXT NOT NULL DEFAULT '',
                updated_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS products (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                sku TEXT NOT NULL DEFAULT '',
                category TEXT NOT NULL DEFAULT 'General',
                unit TEXT NOT NULL DEFAULT 'Per Unit',
                mrp_price REAL NOT NULL DEFAULT 0,
                discount_price REAL NOT NULL DEFAULT 0,
                stock_status TEXT NOT NULL DEFAULT 'In Stock',
                description TEXT NOT NULL DEFAULT '',
                image_filename TEXT NOT NULL DEFAULT '',
                is_active INTEGER NOT NULL DEFAULT 1,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            );
            """
        )

        # Lightweight migration: ensure site_url column exists on older DBs
        cols = {
            row["name"]
            for row in conn.execute("PRAGMA table_info(settings)").fetchall()
        }
        if "site_url" not in cols:
            conn.execute("ALTER TABLE settings ADD COLUMN site_url TEXT NOT NULL DEFAULT ''")

        now = datetime.utcnow().isoformat()

        # Default admin account if none exists
        admin_count = conn.execute("SELECT COUNT(*) FROM admins").fetchone()[0]
        if admin_count == 0:
            default_user = os.environ.get("ADMIN_USERNAME", "admin")
            default_pass = os.environ.get("ADMIN_PASSWORD", "admin123")
            conn.execute(
                "INSERT INTO admins (username, password_hash, created_at) VALUES (?, ?, ?)",
                (default_user, generate_password_hash(default_pass), now),
            )

        # Default site settings if none exist
        settings_row = conn.execute("SELECT id FROM settings WHERE id = 1").fetchone()
        if not settings_row:
            default_wa = os.environ.get("WHATSAPP_NUMBER", "919739397776")
            conn.execute(
                """
                INSERT INTO settings (
                    id, company_name, tagline, whatsapp_number, display_phone,
                    email, address, business_hours, show_prices_public, updated_at
                ) VALUES (1, ?, ?, ?, ?, ?, ?, ?, 0, ?)
                """,
                (
                    "BALAJI TRADING COMPANY",
                    "Quality Wholesale & Retail Supplies — Ask Best Price Directly on WhatsApp",
                    default_wa,
                    "+91 97393 97776",
                    "sales@balajitrading.example",
                    "Main Market Road, India",
                    "Mon - Sat: 9:30 AM - 8:00 PM",
                    now,
                ),
            )

        # Seed sample products on fresh database so the catalog is immediately demonstrative
        if seed_samples:
            product_count = conn.execute("SELECT COUNT(*) FROM products").fetchone()[0]
            if product_count == 0:
                samples = [
                    (
                        "Premium Packaging Tape Roll (48mm x 65m)",
                        "BTC-TAPE-48",
                        "Packaging Supplies",
                        "Box of 6 Rolls",
                        450.00,
                        360.00,
                        "In Stock",
                        "High-adhesion BOPP brown and transparent packaging tape suitable for heavy carton sealing.",
                        _create_sample_image("sample_tape.png", "#F4EFE6", "#1F3A5F", "PACKAGING TAPE"),
                    ),
                    (
                        "Heavy Duty Corrugated Shipping Boxes",
                        "BTC-BOX-12",
                        "Packaging Supplies",
                        "Bundle of 25",
                        1250.00,
                        990.00,
                        "In Stock",
                        "5-ply double-wall corrugated cartons designed for safe transit and warehouse storage.",
                        _create_sample_image("sample_box.png", "#EEF2F7", "#1F3A5F", "SHIPPING BOXES"),
                    ),
                    (
                        "Stainless Steel Utility Storage Container Set",
                        "BTC-STEEL-04",
                        "Home & Kitchen",
                        "Set of 4",
                        1800.00,
                        1399.00,
                        "In Stock",
                        "Food-grade rust-resistant stainless steel containers with airtight lids for bulk & retail.",
                        _create_sample_image("sample_steel.png", "#F3F4F6", "#0F766E", "STEEL CONTAINERS"),
                    ),
                    (
                        "Commercial Stretch Wrap Film Roll",
                        "BTC-WRAP-500",
                        "Industrial Goods",
                        "Per Roll (2.5 Kg)",
                        820.00,
                        675.00,
                        "Limited Stock",
                        "Clear stretch film for pallet wrapping, moisture protection, and secure bulk dispatch.",
                        _create_sample_image("sample_wrap.png", "#FFF7ED", "#B45309", "STRETCH FILM"),
                    ),
                ]
                for item in samples:
                    conn.execute(
                        """
                        INSERT INTO products (
                            name, sku, category, unit, mrp_price, discount_price,
                            stock_status, description, image_filename, is_active, created_at, updated_at
                        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 1, ?, ?)
                        """,
                        (*item, now, now),
                    )

        conn.commit()
    finally:
        conn.close()
