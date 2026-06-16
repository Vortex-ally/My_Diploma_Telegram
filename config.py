import os
from dotenv import load_dotenv

load_dotenv()

BOT_TOKEN: str = os.environ["BOT_TOKEN"]
DATABASE_URL: str = os.getenv(
    "DATABASE_URL", "postgresql://postgres@localhost:5432/volunteer_db"
)
DJANGO_API_URL: str = os.getenv("DJANGO_API_URL", "http://localhost:8000")
NOTIFICATION_POLL_INTERVAL: float = 4.0  # seconds
