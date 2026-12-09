"""Validation and short-code helpers (no Flask or database code here)."""

import ipaddress
import re
import secrets
import string
from urllib.parse import urlsplit

ALPHABET = string.ascii_letters + string.digits  # a-z A-Z 0-9 (62 characters)

ALIAS_PATTERN = re.compile(r"^[A-Za-z0-9_-]{3,30}$")
HOST_LABEL_PATTERN = re.compile(r"^(?!-)[a-z0-9-]{1,63}(?<!-)$", re.IGNORECASE)

# Words that would clash with the application's own routes.
RESERVED_CODES = {
    "api", "links", "shorten", "static", "health", "delete",
    "admin", "login", "logout", "about", "help", "favicon.ico",
}


class ValidationError(ValueError):
    """Raised when user input is not acceptable. The message is user-friendly."""


def generate_code(length=6):
    """Return a random, URL-safe short code using a cryptographically secure RNG."""
    return "".join(secrets.choice(ALPHABET) for _ in range(length))


def normalize_url(raw_url, max_length=2048):
    """Validate a URL typed by the user and return a clean version of it.

    * Surrounding spaces are removed.
    * If no scheme is given, ``https://`` is added (``example.com`` works).
    * Only http and https are allowed (blocks ``javascript:``, ``ftp:``, etc.).
    * The host must look like a real domain name or a public IP address.
    """
    if raw_url is None or not str(raw_url).strip():
        raise ValidationError("Please enter a URL.")

    url = str(raw_url).strip()

    if len(url) > max_length:
        raise ValidationError(f"That URL is too long (maximum {max_length} characters).")
    if re.search(r"\s", url):
        raise ValidationError("A URL cannot contain spaces.")

    if "://" in url:
        scheme = url.split("://", 1)[0].lower()
        if scheme not in ("http", "https"):
            raise ValidationError("Only http:// and https:// links can be shortened.")
    else:
        url = "https://" + url

    try:
        parts = urlsplit(url)
        _ = parts.port  # raises ValueError for an invalid port such as ":abc"
    except ValueError:
        raise ValidationError("That doesn't look like a valid web address.") from None

    host = parts.hostname
    if not host:
        raise ValidationError("That doesn't look like a valid web address.")
    if parts.username or parts.password:
        raise ValidationError("URLs containing a username or password are not allowed.")

    _validate_host(host)
    return url


def _validate_host(host):
    """Accept public IP addresses or well-formed domain names with a TLD."""
    try:
        ip = ipaddress.ip_address(host)
    except ValueError:
        ip = None

    if ip is not None:
        if not ip.is_global:
            raise ValidationError("Private or local network addresses can't be shortened.")
        return

    try:
        ascii_host = host.rstrip(".").encode("idna").decode("ascii")
    except UnicodeError:
        raise ValidationError("That domain name isn't valid.") from None

    labels = ascii_host.split(".")
    if len(ascii_host) > 253 or len(labels) < 2:
        raise ValidationError("That domain name isn't valid. Try something like example.com.")
    if not all(HOST_LABEL_PATTERN.match(label) for label in labels):
        raise ValidationError("That domain name contains invalid characters.")

    tld = labels[-1]
    if not (re.fullmatch(r"[a-z]{2,63}", tld, re.IGNORECASE) or tld.lower().startswith("xn--")):
        raise ValidationError("That domain name doesn't end in a valid extension like .com.")


def validate_alias(alias):
    """Validate an optional custom alias. Returns None when no alias was given."""
    if alias is None:
        return None
    alias = str(alias).strip()
    if not alias:
        return None
    if not ALIAS_PATTERN.match(alias):
        raise ValidationError(
            "Custom aliases must be 3-30 characters: letters, numbers, - or _."
        )
    if alias.lower() in RESERVED_CODES:
        raise ValidationError("That alias is reserved. Please choose another one.")
    return alias
