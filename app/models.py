from datetime import datetime

from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import check_password_hash, generate_password_hash

db = SQLAlchemy()


class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(255), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    is_superadmin = db.Column(db.Boolean, default=False, nullable=False)
    must_change = db.Column(db.Boolean, default=True, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.now)

    def set_password(self, pw):
        self.password_hash = generate_password_hash(pw)

    def check_password(self, pw):
        return check_password_hash(self.password_hash, pw)


class Page(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    area = db.Column(db.String(30), nullable=False, index=True)
    kind = db.Column(db.String(10), nullable=False)  # "mono" | "multi"
    title = db.Column(db.String(200), nullable=False)
    slug = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text, default="")
    columns = db.Column(db.Integer, default=3)  # griglia pluriprodotto: 3-5
    # La pagina È il prodotto (monoprodotto): prezzo, immagine, scadenza stanno qui.
    # Per le pluriprodotto servono solo enabled/expires_at (visibilità nel menu).
    price_cents = db.Column(db.Integer, nullable=True)
    image = db.Column(db.String(255))
    enabled = db.Column(db.Boolean, default=True, nullable=False)
    expires_at = db.Column(db.DateTime, nullable=True)
    call_mode = db.Column(db.String(10), default="none", nullable=False)  # none|optional|required
    created_at = db.Column(db.DateTime, default=datetime.now)
    products = db.relationship("Product", backref="page", cascade="all, delete-orphan",
                               order_by="Product.id")
    __table_args__ = (db.UniqueConstraint("area", "slug"),)

    @property
    def active_products(self):
        return [p for p in self.products if p.is_active]

    @property
    def is_active(self):
        return self.enabled and (self.expires_at is None or self.expires_at > datetime.now())

    @property
    def is_visible(self):
        # una raccolta senza prodotti attivi non ha senso nel menu
        return self.is_active and (self.kind == "mono" or bool(self.active_products))

    @property
    def price(self):
        return f"{(self.price_cents or 0) / 100:.2f}".replace(".", ",")


class Product(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    page_id = db.Column(db.Integer, db.ForeignKey("page.id"), nullable=False)
    name = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text, default="")
    price_cents = db.Column(db.Integer, nullable=False)
    image = db.Column(db.String(255))
    enabled = db.Column(db.Boolean, default=True, nullable=False)
    expires_at = db.Column(db.DateTime, nullable=True)
    call_mode = db.Column(db.String(10), default="none", nullable=False)

    @property
    def is_active(self):
        return self.enabled and (self.expires_at is None or self.expires_at > datetime.now())

    @property
    def price(self):
        return f"{self.price_cents / 100:.2f}".replace(".", ",")
