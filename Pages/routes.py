"""Central route definitions for the UI layer."""

from __future__ import annotations

from typing import Dict

ROUTES: Dict[str, Dict[str, str]] = {
    "index": {
        "title": "Index",
        "module": "Pages.index",
        "callable": "main",
    },
    "login": {
        "title": "Login",
        "module": "Pages.login",
        "callable": "main",
    },
    "admin": {
        "title": "Admin",
        "module": "Pages.admin",
        "callable": "main",
    },
}

DEFAULT_ROUTE = "index"
