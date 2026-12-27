from uuid import uuid4
from sqlalchemy import Column,String,Integer,ForeignKey,UniqueConstraint,CheckConstraint
from sqlalchemy.dialects.postgresql import UUID
from backend.database import Base
class GroupSession(Base):
    __tablename__="group_sessions"
    id=Column(UUID(as_uuid=True),primary_key=True,default=uuid4)
    host_id=Column(UUID(as_uuid=True),ForeignKey("profiles.id",ondelete="CASCADE"),nullable=False)
    status=Column(String,nullable=False,default="OPEN")
class GroupMember(Base):
    __tablename__="group_members"
    group_id=Column(UUID(as_uuid=True),ForeignKey("group_sessions.id",ondelete="CASCADE"),primary_key=True)
    user_id=Column(UUID(as_uuid=True),ForeignKey("profiles.id",ondelete="CASCADE"),primary_key=True)
class GroupItem(Base):
    __tablename__="group_items"
    group_id=Column(UUID(as_uuid=True),ForeignKey("group_sessions.id",ondelete="CASCADE"),primary_key=True)
    user_id=Column(UUID(as_uuid=True),ForeignKey("profiles.id",ondelete="CASCADE"),primary_key=True)
    dish_id=Column(String,ForeignKey("dishes.id"),primary_key=True)
    quantity=Column(Integer,nullable=False,default=1)
    __table_args__=(CheckConstraint("quantity BETWEEN 1 AND 99",name="valid_group_qty"),)
