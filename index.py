"""
Entry point for Vercel's Python runtime.

IMPORTANT CAVEAT: Vercel functions are serverless and stateless - the
filesystem is read-only except for /tmp, and /tmp itself is wiped whenever
a new "cold start" happens (which can be every few minutes of inactivity,
or whenever traffic scales to a new instance). That means:
  - Every cold start = a brand new empty database (all accounts, progress,
    certificates, forum posts, etc. from before are gone).
  - Two concurrent visitors can even hit two different instances with two
    different databases at the same time.

This is fine for a quick demo/click-through, but NOT suitable for a real
multi-user deployment. For a working, persistent deployment, use Render or
Railway instead (see README.md -> "Deploying this app"), which run Flask
as a normal always-on process with a real writable filesystem.
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
os.environ.setdefault("DB_PATH", "/tmp/securex.db")

from app import app  # noqa: E402

# Vercel's Python runtime looks for a WSGI-callable named `app`.