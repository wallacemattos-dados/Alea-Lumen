from __future__ import annotations

import sys
from pathlib import Path


def _ensure_project_root_on_path() -> None:
    root = Path(__file__).resolve().parent
    root_str = str(root)
    if root_str not in sys.path:
        sys.path.insert(0, root_str)


def main() -> None:
    _ensure_project_root_on_path()
    from ui.chat_ui import main as chat_main

    chat_main()


if __name__ == "__main__":
    main()
