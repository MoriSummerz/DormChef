import os


# Keep tests deterministic when local env is missing.
os.environ.setdefault("DATABASE_URL", "sqlite:///./test.db")
