from pathlib import Path


BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
DATABASE_PATH = DATA_DIR / "smart_library.db"
DAILY_FINE_RATE = 10.0
DEFAULT_LOAN_DAYS = 14
MAX_ACTIVE_LOANS_PER_STUDENT = 5

