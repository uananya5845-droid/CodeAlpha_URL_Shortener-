"""ShortLink - a simple URL shortener built with Flask and SQLite.

Run with:  python app.py
"""

import os
from datetime import datetime
from urllib.parse import urlsplit

from flask import (
    Flask, jsonify, redirect, render_template, request, url_for,
)

import database
import shortener
from config import Config
from utils import ValidationError, normalize_url, validate_alias


def create_app(test_config=None):
    """Application factory: builds and configures the Flask app."""
    app = Flask(__name__)
    app.config.from_object(Config)
    if test_config:
        app.config.update(test_config)

    database.init_app(app)

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------
    def short_url_for(code):
        return request.host_url + code

    def link_to_dict(row):
        return {
            "short_code": row["short_code"],
            "short_url": short_url_for(row["short_code"]),
            "original_url": row["original_url"],
            "clicks": row["clicks"],
            "custom_alias": bool(row["is_custom"]),
            "created_at": row["created_at"],
            "last_clicked": row["last_clicked"],
        }

    def process_submission(raw_url, raw_alias):
        """Validate input and create the link. Returns (row, created)."""
        url = normalize_url(raw_url, app.config["MAX_URL_LENGTH"])
        alias = validate_alias(raw_alias)

        # Don't allow shortening a link that already points at this service.
        if urlsplit(url).netloc.lower() == request.host.lower():
            raise ValidationError("That is already a short link from this site.")

        try:
            return shortener.create_short_url(
                url, alias, app.config["SHORT_CODE_LENGTH"]
            )
        except shortener.AliasTakenError:
            raise ValidationError(
                f"The alias “{alias}” is already taken. Please choose another one."
            ) from None

    @app.template_filter("datetime")
    def format_datetime(value):
        if not value:
            return "Never"
        return datetime.fromisoformat(value).strftime("%d %b %Y")

    @app.template_filter("host")
    def host_filter(value):
        return urlsplit(value).netloc

    @app.context_processor
    def inject_globals():
        return {"short_url_for": short_url_for}

    # ------------------------------------------------------------------
    # Web pages
    # ------------------------------------------------------------------
    @app.get("/")
    def index():
        created = None
        code = request.args.get("created")
        if code:
            created = shortener.get_by_code(code)
        recent = shortener.list_links(app.config["RECENT_LINKS_ON_HOME"])
        return render_template(
            "index.html",
            created=created,
            reused=request.args.get("reused") == "1",
            recent=recent,
            form={},
            error=None,
        )

    @app.route("/shorten", methods=["GET", "POST"])
    def shorten():
        if request.method == "GET":
            # Someone opened /shorten directly (or refreshed): send them home.
            return redirect(url_for("index"))
        raw_url = request.form.get("url", "")
        raw_alias = request.form.get("alias", "")
        try:
            row, was_created = process_submission(raw_url, raw_alias)
        except ValidationError as exc:
            recent = shortener.list_links(app.config["RECENT_LINKS_ON_HOME"])
            return (
                render_template(
                    "index.html",
                    created=None,
                    reused=False,
                    recent=recent,
                    form={"url": raw_url, "alias": raw_alias},
                    error=str(exc),
                ),
                400,
            )
        # Post/Redirect/Get: refreshing the page won't resubmit the form.
        return redirect(
            url_for("index", created=row["short_code"], reused=0 if was_created else 1)
        )

    @app.get("/links")
    def links():
        rows = shortener.list_links(app.config["LINKS_PER_PAGE"])
        total_links, total_clicks = shortener.count_links()
        return render_template(
            "links.html",
            links=rows,
            total_links=total_links,
            total_clicks=total_clicks,
            deleted=request.args.get("deleted"),
        )

    @app.post("/links/<code>/delete")
    def delete(code):
        removed = shortener.delete_link(code)
        return redirect(url_for("links", deleted=code if removed else None))

    # ------------------------------------------------------------------
    # JSON API
    # ------------------------------------------------------------------
    @app.post("/api/shorten")
    def api_shorten():
        data = request.get_json(silent=True)
        if not isinstance(data, dict):
            return jsonify(error="Send a JSON body like {\"url\": \"https://example.com\"}."), 400
        try:
            row, was_created = process_submission(data.get("url"), data.get("alias"))
        except ValidationError as exc:
            status = 409 if "already taken" in str(exc) else 400
            return jsonify(error=str(exc)), status
        return jsonify(link_to_dict(row)), (201 if was_created else 200)

    @app.get("/api/links/<code>")
    def api_link(code):
        row = shortener.get_by_code(code)
        if row is None:
            return jsonify(error="Short code not found."), 404
        return jsonify(link_to_dict(row))

    @app.get("/health")
    def health():
        return jsonify(status="ok")

    # ------------------------------------------------------------------
    # Redirect (must be registered last; static routes above win over it)
    # ------------------------------------------------------------------
    @app.get("/<code>")
    def follow(code):
        row = shortener.get_by_code(code)
        if row is None:
            return render_template("error.html", kind="unknown_code", code=code), 404
        if request.method == "GET":
            shortener.record_click(code)
        # 302 (temporary) so browsers don't cache it and every click is counted.
        return redirect(row["original_url"], code=302)

    # ------------------------------------------------------------------
    # Error handlers
    # ------------------------------------------------------------------
    @app.errorhandler(404)
    def not_found(_error):
        if request.path.startswith("/api/"):
            return jsonify(error="Not found."), 404
        return render_template("error.html", kind="not_found", code=None), 404

    @app.errorhandler(405)
    def method_not_allowed(_error):
        if request.path.startswith("/api/"):
            return jsonify(error="Method not allowed."), 405
        return render_template("error.html", kind="method", code=None), 405

    @app.errorhandler(500)
    def server_error(_error):
        if request.path.startswith("/api/"):
            return jsonify(error="Something went wrong on our side."), 500
        return render_template("error.html", kind="server", code=None), 500

    return app


if __name__ == "__main__":
    application = create_app()
    application.run(
        host=os.environ.get("HOST", "127.0.0.1"),
        port=int(os.environ.get("PORT", "5000")),
        debug=os.environ.get("FLASK_DEBUG", "0") == "1",
    )
