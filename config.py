"""Application configuration.

Values can be overridden with environment variables, which keeps secrets and
machine-specific settings out of the source code.
"""

import os

BASE_DIR = os.path.abspath(os.path.dirname(__file__))


class Config:
    # SQLite database file. Stored in the Flask "instance" folder by default.
    DATABASE = os.environ.get("DATABASE_PATH") or os.path.join(
        BASE_DIR, "instance", "urls.db"
    )

    # Length of automatically generated short codes (62^6 = ~56 billion combos).
    SHORT_CODE_LENGTH = int(os.environ.get("SHORT_CODE_LENGTH", "6"))

    # Longest URL we accept (2048 is the common browser/server limit).
    MAX_URL_LENGTH = 2048

    # How many links are listed on the "My links" page / home page.
    LINKS_PER_PAGE = 50
    RECENT_LINKS_ON_HOME = 5
