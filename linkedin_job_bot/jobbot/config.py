"""Settings come from the project root .env; never put secrets here."""
import os
from pathlib import Path
from dotenv import load_dotenv
load_dotenv(Path(__file__).resolve().parents[2] / ".env")

settings = {name: os.getenv(name, "") for name in (
    "COHERE_API_KEY",
    "COHERE_API_KEY2",
    "COHERE_API_KEY3",
    "EMAIL_ADDRESS",
    "EMAIL_PASSWORD",
    "LINKEDIN_EMAIL",
    "LINKEDIN_PASSWORD",
)}
