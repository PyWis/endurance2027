import os
import re
import secrets
import string
import uuid
from datetime import datetime
from functools import wraps

from flask import (Blueprint, abort, current_app, flash, g, redirect,
                   render_template, request, session, url_for)
from werkzeug.utils import secure_filename

from .config import AREAS
from .mailer import send_password_email
from .models import Page, Product, User, db

bp = Blueprint("admin", __name__)
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
ALLOWED_IMG = {"png", "jpg", "jpeg", "webp", "gif"}


# ---------- helpers ----------
def slugify(s):
    s = re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")
    return s or "pagina"


def random_password(n=14):
    alphabet = string.ascii_letters + string.digits
    return "".join(secrets.choice(alphabet) for _ in range(n))


def save_image(file):
    if not file or not file.filename:
        return None
    ext = secure_filename(file.filename).rsplit(".", 1)[-1].lower()
    if ext not in ALLOWED_IMG:
        flash("Formato immagine non valido (png, jpg, webp, gif).", "error")
        return None
    name = f"{uuid.uuid4().hex}.{ext}"
    file.save(os.path.join(current_app.config["UPLOAD_FOLDER"], name))
    return name


def delete_image(name):
    if name:
        try:
            os.remove(os.path.join(current_app.config["UPLOAD_FOLDER"], name))
        except OSError:
            pass


def parse_price(v):
    try:
        cents = round(float(v.replace(",", ".")) * 100)
        return cents if cents >= 50 else None  # minimo Stripe
    except ValueError:
        return None


def parse_dt(v):
    return datetime.strptime(v, "%Y-%m-%dT%H:%M") if v else None


def login_required(superadmin=False):
    def deco(f):
        @wraps(f)
        def w(*a, **kw):
            if not g.user:
                return redirect(url_for("admin.login"))
            if g.user.must_change and request.endpoint != "admin.change_credentials":
                return redirect(url_for("admin.change_credentials"))
            if superadmin and not g.user.is_superadmin:
                abort(403)
            return f(*a, **kw)
        return w
    return deco


@bp.before_request
def load_user():
    g.user = db.session.get(User, session["uid"]) if "uid" in session else None


# ---------- auth ----------
@bp.route("/", methods=["GET", "POST"])
def login():
    if g.user:
        return redirect(url_for("admin.dashboard"))
    if request.method == "POST":
        u = User.query.filter_by(email=request.form.get("email", "").strip().lower()).first()
        if u and u.check_password(request.form.get("password", "")):
            session.clear()
            session["uid"] = u.id
            return redirect(url_for("admin.dashboard"))
        flash("Credenziali non valide.", "error")
    return render_template("admin/login.html")


@bp.route("/logout", methods=["POST"])
def logout():
    session.clear()
    return redirect(url_for("admin.login"))


@bp.route("/credenziali", methods=["GET", "POST"])
@login_required()
def change_credentials():
    u = g.user
    if request.method == "POST":
        pw, pw2 = request.form.get("password", ""), request.form.get("password2", "")
        email = request.form.get("email", u.email).strip().lower() if u.is_superadmin else u.email
        err = None
        if not EMAIL_RE.match(email):
            err = "Email non valida."
        elif u.must_change and u.is_superadmin and email == u.email:
            err = "Al primo accesso devi impostare una nuova email."
        elif email != u.email and User.query.filter_by(email=email).first():
            err = "Email già in uso."
        elif len(pw) < 10:
            err = "La password deve avere almeno 10 caratteri."
        elif pw != pw2:
            err = "Le password non coincidono."
        elif u.check_password(pw):
            err = "La nuova password deve essere diversa da quella attuale."
        if err:
            flash(err, "error")
        else:
            u.email, u.must_change = email, False
            u.set_password(pw)
            db.session.commit()
            flash("Credenziali aggiornate.", "ok")
            return redirect(url_for("admin.dashboard"))
    return render_template("admin/credentials.html")


# ---------- dashboard / admins ----------
@bp.route("/dashboard")
@login_required()
def dashboard():
    pages = Page.query.order_by(Page.area, Page.title).all()
    return render_template("admin/dashboard.html", pages=pages)


@bp.route("/admins", methods=["GET", "POST"])
@login_required(superadmin=True)
def admins():
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        if not EMAIL_RE.match(email):
            flash("Email non valida.", "error")
        elif User.query.filter_by(email=email).first():
            flash("Email già presente.", "error")
        else:
            pw = random_password()
            u = User(email=email, is_superadmin=False, must_change=True)
            u.set_password(pw)
            db.session.add(u)
            db.session.commit()
            url = current_app.config["SITE_URL"] + url_for("admin.login")
            if send_password_email(email, pw, url):
                flash(f"Admin creato. Password inviata a {email}.", "ok")
            else:
                flash("Admin creato ma l'email NON è stata inviata (controlla BREVO_API_KEY). "
                      "Usa «Reinvia password» dopo aver configurato Brevo.", "error")
        return redirect(url_for("admin.admins"))
    return render_template("admin/admins.html", users=User.query.order_by(User.id).all())


@bp.route("/admins/<int:uid>/reset", methods=["POST"])
@login_required(superadmin=True)
def admin_reset(uid):
    u = db.get_or_404(User, uid)
    if u.is_superadmin:
        abort(403)
    pw = random_password()
    u.set_password(pw)
    u.must_change = True
    db.session.commit()
    url = current_app.config["SITE_URL"] + url_for("admin.login")
    ok = send_password_email(u.email, pw, url)
    flash("Nuova password inviata." if ok else "Password rigenerata ma email NON inviata.",
          "ok" if ok else "error")
    return redirect(url_for("admin.admins"))


@bp.route("/admins/<int:uid>/delete", methods=["POST"])
@login_required(superadmin=True)
def admin_delete(uid):
    u = db.get_or_404(User, uid)
    if u.is_superadmin:
        abort(403)
    db.session.delete(u)
    db.session.commit()
    flash("Admin eliminato.", "ok")
    return redirect(url_for("admin.admins"))


# ---------- pagine ----------
def fill_page(p):
    f = request.form
    title = f.get("title", "").strip()
    area, kind = f.get("area"), f.get("kind")
    if not title or area not in AREAS or kind not in ("mono", "multi"):
        flash("Titolo, area e tipo sono obbligatori.", "error")
        return False
    slug = slugify(f.get("slug") or title)
    dup = Page.query.filter_by(area=area, slug=slug).first()
    if dup and dup.id != p.id:
        flash("Esiste già una pagina con questo indirizzo in quest'area.", "error")
        return False
    p.title, p.area, p.slug = title, area, slug
    if p.id is None:
        p.kind = kind
    p.description = f.get("description", "").strip()
    try:
        exp = parse_dt(f.get("expires_at", ""))
    except ValueError:
        flash("Scadenza non valida.", "error")
        return False
    p.expires_at = exp
    p.enabled = f.get("enabled") == "on"
    cents = parse_price(f.get("price", "")) if f.get("price", "").strip() else None
    if kind == "mono" and cents is None:
        flash("Per la pagina monoprodotto serve un prezzo valido (min 0,50).", "error")
        return False
    p.price_cents = cents if kind == "mono" else None
    img = save_image(request.files.get("image"))
    if img:
        delete_image(p.image)
        p.image = img
    try:
        p.columns = min(5, max(3, int(f.get("columns", 3))))
    except ValueError:
        p.columns = 3
    return True


@bp.route("/pagine/nuova", methods=["GET", "POST"])
@login_required()
def page_new():
    if request.method == "POST":
        p = Page()
        if fill_page(p):
            db.session.add(p)
            db.session.commit()
            flash("Pagina creata e già disponibile nel menu." if p.is_active else "Pagina creata (non attiva).", "ok")
            return redirect(url_for("admin.page_edit", pid=p.id))
    return render_template("admin/page_form.html", page=None)


@bp.route("/pagine/<int:pid>", methods=["GET", "POST"])
@login_required()
def page_edit(pid):
    p = db.get_or_404(Page, pid)
    if request.method == "POST":
        if fill_page(p):
            db.session.commit()
            flash("Pagina salvata.", "ok")
            return redirect(url_for("admin.page_edit", pid=p.id))
    return render_template("admin/page_form.html", page=p)


@bp.route("/pagine/<int:pid>/delete", methods=["POST"])
@login_required()
def page_delete(pid):
    p = db.get_or_404(Page, pid)
    for pr in p.products:
        delete_image(pr.image)
    delete_image(p.image)
    db.session.delete(p)
    db.session.commit()
    flash("Pagina eliminata.", "ok")
    return redirect(url_for("admin.dashboard"))


# ---------- prodotti ----------
@bp.route("/pagine/<int:pid>/prodotti/nuovo", methods=["GET", "POST"])
@bp.route("/prodotti/<int:prid>", methods=["GET", "POST"])
@login_required()
def product_edit(pid=None, prid=None):
    prod = db.get_or_404(Product, prid) if prid else None
    page = prod.page if prod else db.get_or_404(Page, pid)
    if page.kind != "multi":
        flash("Nella pagina monoprodotto la pagina stessa è il prodotto.", "error")
        return redirect(url_for("admin.page_edit", pid=page.id))
    if request.method == "POST":
        f = request.form
        name = f.get("name", "").strip()
        cents = parse_price(f.get("price", ""))
        try:
            exp = parse_dt(f.get("expires_at", ""))
        except ValueError:
            exp = "bad"
        if not name or cents is None or exp == "bad":
            flash("Nome, prezzo valido (min 0,50) e scadenza corretta sono richiesti.", "error")
        else:
            if not prod:
                prod = Product(page_id=page.id)
                db.session.add(prod)
            prod.name, prod.price_cents, prod.expires_at = name, cents, exp
            prod.description = f.get("description", "").strip()
            prod.enabled = f.get("enabled") == "on"
            img = save_image(request.files.get("image"))
            if img:
                delete_image(prod.image)
                prod.image = img
            db.session.commit()
            flash("Prodotto salvato.", "ok")
            return redirect(url_for("admin.page_edit", pid=page.id))
    return render_template("admin/product_form.html", page=page, prod=prod)


@bp.route("/prodotti/<int:prid>/delete", methods=["POST"])
@login_required()
def product_delete(prid):
    prod = db.get_or_404(Product, prid)
    pid = prod.page_id
    delete_image(prod.image)
    db.session.delete(prod)
    db.session.commit()
    flash("Prodotto eliminato.", "ok")
    return redirect(url_for("admin.page_edit", pid=pid))
