# config.py

# --- PROXY SETTINGS ---
# CRITICAL: You need rotating proxies for Stage 1 (GridScout).
# For now, if you have none, leave empty, but you will be rate-limited by Google quickly.
PROXY_CONFIG = {
    "server": "", # e.g., "http://brd.superproxy.io:22225"
    "username": "",
    "password": ""
}

# --- THRESHOLDS ---
MIN_RATING = 1.0     # Minimum stars to consider
MAX_RATING = 4.3     # Maximum stars (We don't target 4.9 stars)
MIN_REVIEWS = 5      # Must be an active business