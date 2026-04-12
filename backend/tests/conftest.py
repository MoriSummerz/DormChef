import os

# Set env vars before any app modules are imported so Settings() initialises correctly.
os.environ.setdefault("DATABASE_URL", "sqlite:///./test.db")
