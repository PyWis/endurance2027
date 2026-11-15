import stripe
from flask import (Blueprint, abort, current_app, redirect, render_template,
                   request, url_for)

from .config import AREAS
from .models import Page, Product, db

bp = Blueprint("public", __name__)


@bp.route("/")
def home():
    return render_template("home.html")


@bp.route("/area/<area>")
def area(area):
    if area not in AREAS:
        abort(404)
    pages = [p for p in Page.query.filter_by(area=area).order_by(Page.title) if p.is_visible]
    return render_template("area.html", area=area, pages=pages)


@bp.route("/area/<area>/<slug>")
def page(area, slug):
    p = Page.query.filter_by(area=area, slug=slug).first_or_404()
    if not p.is_visible:
        abort(404)
    return render_template("page_mono.html" if p.kind == "mono" else "page_multi.html", page=p)


def _start_checkout(name, cents, image, page, item_kind, item_id, call_mode):
    cfg = current_app.config
    if call_mode == "required":
        # acquisto possibile solo dopo la call: niente pagamento diretto
        abort(403, "Per questo prodotto è necessario prenotare prima una call.")
    if not cfg["STRIPE_SECRET_KEY"]:
        abort(503, "Pagamenti non configurati")
    stripe.api_key = cfg["STRIPE_SECRET_KEY"]
    product_data = {"name": name}
    if image:
        product_data["images"] = [cfg["SITE_URL"] + url_for("static", filename="uploads/" + image)]
    try:
        s = stripe.checkout.Session.create(
            mode="payment",
            line_items=[{"quantity": 1, "price_data": {
                "currency": cfg["CURRENCY"], "unit_amount": cents, "product_data": product_data}}],
            metadata={"item_kind": item_kind, "item_id": str(item_id)},
            success_url=cfg["SITE_URL"] + url_for("public.success") + "?session_id={CHECKOUT_SESSION_ID}",
            cancel_url=cfg["SITE_URL"] + url_for("public.page", area=page.area, slug=page.slug),
        )
    except stripe.StripeError as e:
        current_app.logger.error("Stripe: %s", e)
        abort(502, "Errore nel sistema di pagamento")
    return redirect(s.url, code=303)


@bp.route("/checkout/pagina/<int:page_id>", methods=["POST"])
def checkout_page(page_id):
    pg = db.get_or_404(Page, page_id)
    if pg.kind != "mono" or not pg.is_active or not pg.price_cents:
        abort(410)
    return _start_checkout(pg.title, pg.price_cents, pg.image, pg, "page", pg.id, pg.call_mode)


@bp.route("/checkout/<int:product_id>", methods=["POST"])
def checkout(product_id):
    prod = db.get_or_404(Product, product_id)
    if not prod.is_active or not prod.page.is_active:
        abort(410)
    return _start_checkout(prod.name, prod.price_cents, prod.image, prod.page,
                           "product", prod.id, prod.call_mode)


def _paid_item(session_id):
    """Verifica su Stripe la sessione di checkout e ritorna (nome, call_mode) se pagata."""
    key = current_app.config["STRIPE_SECRET_KEY"]
    if not session_id or not key:
        return None
    stripe.api_key = key
    try:
        s = stripe.checkout.Session.retrieve(session_id)
    except stripe.StripeError:
        return None
    if s.payment_status != "paid":
        return None
    md = s.metadata or {}
    model = {"page": Page, "product": Product}.get(md.get("item_kind"))
    try:
        item = db.session.get(model, int(md.get("item_id", 0))) if model else None
    except ValueError:
        item = None
    if not item:
        return {"name": None, "call_mode": "none"}
    return {"name": getattr(item, "title", None) or item.name, "call_mode": item.call_mode}


@bp.route("/grazie")
def success():
    return render_template("success.html", paid=_paid_item(request.args.get("session_id", "")))
