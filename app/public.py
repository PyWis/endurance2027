from datetime import datetime

import stripe
from flask import (Blueprint, abort, current_app, jsonify, redirect,
                   render_template, request, url_for)

from .config import AREAS
from .models import Page, Product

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
    if not p.is_active:
        abort(404)
    return render_template("page_mono.html" if p.kind == "mono" else "page_multi.html", page=p)


def _start_checkout(name, cents, image, page):
    cfg = current_app.config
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
            success_url=cfg["SITE_URL"] + url_for("public.success"),
            cancel_url=cfg["SITE_URL"] + url_for("public.page", area=page.area, slug=page.slug),
        )
    except stripe.StripeError as e:
        current_app.logger.error("Stripe: %s", e)
        abort(502, "Errore nel sistema di pagamento")
    return redirect(s.url, code=303)


@bp.route("/checkout/pagina/<int:page_id>", methods=["POST"])
def checkout_page(page_id):
    pg = Page.query.get_or_404(page_id)
    if pg.kind != "mono" or not pg.is_active:
        abort(410, "Prodotto non più disponibile")
    return _start_checkout(pg.title, pg.price_cents, pg.image, pg)


@bp.route("/checkout/<int:product_id>", methods=["POST"])
def checkout(product_id):
    prod = Product.query.get_or_404(product_id)
    if not prod.is_active or not prod.page.is_active:
        abort(410, "Prodotto non più disponibile")
    return _start_checkout(prod.name, prod.price_cents, prod.image, prod.page)


@bp.route("/grazie")
def success():
    return render_template("success.html")
