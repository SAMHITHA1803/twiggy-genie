
import os

from dotenv import load_dotenv
from supabase import create_client

load_dotenv()

SUPABASE_URL = os.getenv("SUPABASE_URL")
SUPABASE_PUBLIC_KEY = os.getenv("SUPABASE_PUBLIC_KEY")
SUPABASE_SECRET_KEY = os.getenv("SUPABASE_SECRET_KEY")

if not all([
    SUPABASE_URL,
    SUPABASE_PUBLIC_KEY,
    SUPABASE_SECRET_KEY
]):
    raise RuntimeError("Supabase configuration is missing")


def get_auth_client():
    return create_client(
        SUPABASE_URL,
        SUPABASE_PUBLIC_KEY
    )


def get_admin_client():
    return create_client(
        SUPABASE_URL,
        SUPABASE_SECRET_KEY
    )
