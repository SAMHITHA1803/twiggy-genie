from sqlalchemy import text
from backend.database import engine,Base
from backend.group_models import GroupSession,GroupMember,GroupItem
from backend import models
with engine.begin() as conn:
    Base.metadata.create_all(conn,tables=[GroupSession.__table__,GroupMember.__table__,GroupItem.__table__])
    for table in ("group_sessions","group_members","group_items"):
        conn.execute(text(f"ALTER TABLE public.{table} ENABLE ROW LEVEL SECURITY"))
print("Group tables ready")
