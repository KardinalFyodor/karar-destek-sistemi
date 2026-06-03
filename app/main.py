from __future__ import annotations

import os

from app.server import run_server


def main() -> None:
    host = os.getenv("HOST", "0.0.0.0")
    port = int(os.getenv("PORT", "8765"))
    run_server(host=host, port=port)


if __name__ == "__main__":
    main()
