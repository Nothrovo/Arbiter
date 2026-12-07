import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

# Database configuration
DATABASE_URL = os.getenv("DATABASE_URL", "postgresql://arbiter@127.0.0.1:5432/abuseip")
REMOTE_DATABASE_URL = os.getenv("REMOTE_DATABASE_URL", os.getenv("INTEL_DATABASE_URL", "postgresql://arbiter@192.168.1.50:5432/abuseip"))
ACTIVE_DB_PROFILE = os.getenv("ACTIVE_DB_PROFILE", "local")
PORT = int(os.getenv("PORT", "8000"))
HOST = os.getenv("HOST", "0.0.0.0")
ABUSEIPDB_API_KEY = os.getenv("ABUSEIPDB_API_KEY", "")
VIRUSTOTAL_API_KEY = os.getenv("VIRUSTOTAL_API_KEY", "")
INTEL_SIDECAR_URL = os.getenv("INTEL_SIDECAR_URL", "")
