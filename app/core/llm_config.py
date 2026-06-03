from __future__ import annotations

import os


GEMINI_API_KEY = (os.getenv("FDSS_GEMINI_API_KEY") or os.getenv("GEMINI_API_KEY") or "").strip()
GEMINI_MODEL = os.getenv("FDSS_GEMINI_MODEL", "gemini-2.5-flash").strip() or "gemini-2.5-flash"
