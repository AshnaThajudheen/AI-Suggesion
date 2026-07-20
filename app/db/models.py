from datetime import datetime
from typing import Optional
from sqlalchemy import String, Integer, BigInteger, Boolean, DateTime, Enum, text as sql_text, Text
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

class Base(DeclarativeBase):
    pass

class APIKey(Base):
    __tablename__ = "api_keys"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    app_name: Mapped[str] = mapped_column(String(100), nullable=False)
    api_key: Mapped[str] = mapped_column(String(64), nullable=False, unique=True, index=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, server_default=sql_text("1"))
    rate_limit: Mapped[int] = mapped_column(Integer, default=1000, server_default=sql_text("1000"))
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=sql_text("CURRENT_TIMESTAMP"))

class SuggestionData(Base):
    __tablename__ = "suggestion_data"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    text: Mapped[str] = mapped_column(Text, nullable=False)
    type: Mapped[str] = mapped_column(Enum("WORD", "SENTENCE", name="suggestion_type"), nullable=False)
    source: Mapped[str] = mapped_column(String(100), default="manual", server_default=sql_text("'manual'"))
    usage_count: Mapped[int] = mapped_column(Integer, default=0, server_default=sql_text("0"))
    last_used_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    embedding_status: Mapped[str] = mapped_column(
        Enum("PENDING", "PROCESSED", "FAILED", name="embedding_status_enum"),
        default="PENDING",
        server_default=sql_text("'PENDING'")
    )
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=sql_text("CURRENT_TIMESTAMP"))
    updated_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime,
        server_default=sql_text("CURRENT_TIMESTAMP"),
        nullable=True
    )
