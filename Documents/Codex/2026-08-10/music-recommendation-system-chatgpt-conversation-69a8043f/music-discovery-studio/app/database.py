from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any

from sqlalchemy import Boolean, CheckConstraint, DateTime, ForeignKey, Index, Integer, JSON, String, Text, UniqueConstraint, create_engine, inspect, select, text
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column, sessionmaker

from .config import DATABASE_URL
from .security import digest_guest_token


engine_options: dict[str, Any] = {"pool_pre_ping": True}
if DATABASE_URL.startswith("sqlite"):
    engine_options["connect_args"] = {"check_same_thread": False}
engine = create_engine(DATABASE_URL, **engine_options)
SessionLocal = sessionmaker(bind=engine, autocommit=False, autoflush=False, expire_on_commit=False)


def utc_now() -> datetime:
    """Use a UTC value without the soon-to-be-removed naive utcnow() helper."""
    return datetime.now(UTC).replace(tzinfo=None)


class Base(DeclarativeBase):
    pass


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    display_name: Mapped[str] = mapped_column(String(80), nullable=False)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True, nullable=False)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    onboarded: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utc_now, nullable=False)


class GuestSession(Base):
    __tablename__ = "guest_sessions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    token_hash: Mapped[str] = mapped_column(String(64), unique=True, index=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utc_now, nullable=False)
    last_seen_at: Mapped[datetime] = mapped_column(DateTime, default=utc_now, nullable=False)


class Preference(Base):
    __tablename__ = "preferences"
    __table_args__ = (
        CheckConstraint("(user_id IS NOT NULL) != (guest_session_id IS NOT NULL)", name="ck_preferences_one_owner"),
        UniqueConstraint("user_id", name="uq_preferences_user"),
        UniqueConstraint("guest_session_id", name="uq_preferences_guest"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), index=True)
    guest_session_id: Mapped[int | None] = mapped_column(ForeignKey("guest_sessions.id"), index=True)
    genres: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    languages: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    favorite_artists: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    listening_goals: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    discovery_level: Mapped[int] = mapped_column(Integer, default=55, nullable=False)
    explicit_content: Mapped[bool | None] = mapped_column(Boolean, nullable=True)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=utc_now, onupdate=utc_now, nullable=False)


class Feedback(Base):
    __tablename__ = "feedback"
    __table_args__ = (
        CheckConstraint("(user_id IS NOT NULL) != (guest_session_id IS NOT NULL)", name="ck_feedback_one_owner"),
        CheckConstraint("action IN ('like', 'dislike', 'skip')", name="ck_feedback_action"),
        UniqueConstraint("user_id", "song_id", name="uq_feedback_user_song"),
        UniqueConstraint("guest_session_id", "song_id", name="uq_feedback_guest_song"),
        Index("ix_feedback_user_updated", "user_id", "updated_at"),
        Index("ix_feedback_guest_updated", "guest_session_id", "updated_at"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), index=True)
    guest_session_id: Mapped[int | None] = mapped_column(ForeignKey("guest_sessions.id"), index=True)
    song_id: Mapped[str] = mapped_column(String(80), index=True, nullable=False)
    action: Mapped[str] = mapped_column(String(16), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utc_now, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=utc_now, onupdate=utc_now, nullable=False)


class SavedSong(Base):
    __tablename__ = "saved_songs"
    __table_args__ = (
        CheckConstraint("(user_id IS NOT NULL) != (guest_session_id IS NOT NULL)", name="ck_saved_songs_one_owner"),
        UniqueConstraint("user_id", "song_id", name="uq_saved_songs_user_song"),
        UniqueConstraint("guest_session_id", "song_id", name="uq_saved_songs_guest_song"),
        Index("ix_saved_songs_user_created", "user_id", "created_at"),
        Index("ix_saved_songs_guest_created", "guest_session_id", "created_at"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), index=True)
    guest_session_id: Mapped[int | None] = mapped_column(ForeignKey("guest_sessions.id"), index=True)
    song_id: Mapped[str] = mapped_column(String(80), index=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utc_now, nullable=False)


class RecommendationHistory(Base):
    __tablename__ = "recommendation_history"
    __table_args__ = (
        CheckConstraint("(user_id IS NOT NULL) != (guest_session_id IS NOT NULL)", name="ck_history_one_owner"),
        Index("ix_history_user_created", "user_id", "created_at"),
        Index("ix_history_guest_created", "guest_session_id", "created_at"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), index=True)
    guest_session_id: Mapped[int | None] = mapped_column(ForeignKey("guest_sessions.id"), index=True)
    song_id: Mapped[str] = mapped_column(String(80), index=True, nullable=False)
    intent: Mapped[str] = mapped_column(String(300), nullable=False)
    score: Mapped[float] = mapped_column(nullable=False)
    reason: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utc_now, nullable=False)


class ExcludedArtist(Base):
    __tablename__ = "excluded_artists"
    __table_args__ = (
        CheckConstraint("(user_id IS NOT NULL) != (guest_session_id IS NOT NULL)", name="ck_excluded_artists_one_owner"),
        UniqueConstraint("user_id", "artist_key", name="uq_excluded_artists_user_key"),
        UniqueConstraint("guest_session_id", "artist_key", name="uq_excluded_artists_guest_key"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), index=True)
    guest_session_id: Mapped[int | None] = mapped_column(ForeignKey("guest_sessions.id"), index=True)
    artist: Mapped[str] = mapped_column(String(160), nullable=False)
    artist_key: Mapped[str] = mapped_column(String(160), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utc_now, nullable=False)


@dataclass(frozen=True)
class Actor:
    user_id: int | None = None
    guest_session_id: int | None = None

    @property
    def is_guest(self) -> bool:
        return self.user_id is None


def owner_filter(model: Any, actor: Actor):
    """Every actor-scoped query uses this predicate to prevent cross-account access."""
    if actor.user_id is not None:
        return model.user_id == actor.user_id
    return model.guest_session_id == actor.guest_session_id


def apply_owner(instance: Any, actor: Actor) -> None:
    if actor.user_id is not None:
        instance.user_id = actor.user_id
    else:
        instance.guest_session_id = actor.guest_session_id


def _legacy_feedback_table() -> bool:
    inspector = inspect(engine)
    if "feedback" not in inspector.get_table_names():
        return False
    return "visitor_id" in {column["name"] for column in inspector.get_columns("feedback")}


def _migrate_legacy_feedback() -> None:
    """Preserve the original prototype's feedback when its single-owner table is upgraded."""
    if not _legacy_feedback_table():
        Base.metadata.create_all(bind=engine)
        return
    if not DATABASE_URL.startswith("sqlite"):
        raise RuntimeError("Legacy schema detected. Run the documented migration before using PostgreSQL.")

    with engine.begin() as connection:
        connection.execute(text("ALTER TABLE feedback RENAME TO feedback_legacy"))
    Base.metadata.create_all(bind=engine)

    with SessionLocal() as session:
        rows = session.execute(text("SELECT visitor_id, song_id, liked, created_at FROM feedback_legacy")).mappings().all()
        sessions: dict[str, GuestSession] = {}
        for row in rows:
            legacy_id = str(row["visitor_id"])
            guest = sessions.get(legacy_id)
            if guest is None:
                guest = GuestSession(token_hash=digest_guest_token(f"legacy:{legacy_id}"))
                session.add(guest)
                session.flush()
                sessions[legacy_id] = guest
            session.add(Feedback(
                guest_session_id=guest.id,
                song_id=str(row["song_id"]),
                action="like" if row["liked"] else "dislike",
                created_at=row["created_at"] or utc_now(),
            ))
        session.commit()


def _deduplicate_actor_rows() -> None:
    """Keep the newest feedback and one copy of other actor-owned records before unique indexes are added."""
    with SessionLocal() as session:
        models_and_keys = (
            (Preference, lambda row: (row.user_id, row.guest_session_id), True),
            (Feedback, lambda row: (row.user_id, row.guest_session_id, row.song_id), True),
            (SavedSong, lambda row: (row.user_id, row.guest_session_id, row.song_id), False),
            (ExcludedArtist, lambda row: (row.user_id, row.guest_session_id, (row.artist_key or row.artist).casefold()), False),
        )
        for model, key_for, keep_newest in models_and_keys:
            retained: dict[tuple, Any] = {}
            for row in session.scalars(select(model).order_by(model.id)).all():
                key = key_for(row)
                previous = retained.get(key)
                if previous is None:
                    retained[key] = row
                    continue
                if keep_newest:
                    session.delete(previous)
                    retained[key] = row
                else:
                    session.delete(row)
        session.commit()


def _upgrade_integrity_schema() -> None:
    """Apply non-destructive indexes and the one new normalized column to existing local databases."""
    Base.metadata.create_all(bind=engine)
    inspector = inspect(engine)
    if "excluded_artists" in inspector.get_table_names():
        columns = {column["name"] for column in inspector.get_columns("excluded_artists")}
        if "artist_key" not in columns:
            with engine.begin() as connection:
                connection.execute(text("ALTER TABLE excluded_artists ADD COLUMN artist_key VARCHAR(160)"))
                connection.execute(text("UPDATE excluded_artists SET artist_key = LOWER(artist) WHERE artist_key IS NULL"))
        else:
            with engine.begin() as connection:
                connection.execute(text("UPDATE excluded_artists SET artist_key = LOWER(artist) WHERE artist_key IS NULL"))

    _deduplicate_actor_rows()
    index_statements = (
        "CREATE UNIQUE INDEX IF NOT EXISTS uq_preferences_user ON preferences (user_id)",
        "CREATE UNIQUE INDEX IF NOT EXISTS uq_preferences_guest ON preferences (guest_session_id)",
        "CREATE UNIQUE INDEX IF NOT EXISTS uq_feedback_user_song ON feedback (user_id, song_id)",
        "CREATE UNIQUE INDEX IF NOT EXISTS uq_feedback_guest_song ON feedback (guest_session_id, song_id)",
        "CREATE UNIQUE INDEX IF NOT EXISTS uq_saved_songs_user_song ON saved_songs (user_id, song_id)",
        "CREATE UNIQUE INDEX IF NOT EXISTS uq_saved_songs_guest_song ON saved_songs (guest_session_id, song_id)",
        "CREATE UNIQUE INDEX IF NOT EXISTS uq_excluded_artists_user_key ON excluded_artists (user_id, artist_key)",
        "CREATE UNIQUE INDEX IF NOT EXISTS uq_excluded_artists_guest_key ON excluded_artists (guest_session_id, artist_key)",
        "CREATE INDEX IF NOT EXISTS ix_feedback_user_updated ON feedback (user_id, updated_at)",
        "CREATE INDEX IF NOT EXISTS ix_feedback_guest_updated ON feedback (guest_session_id, updated_at)",
        "CREATE INDEX IF NOT EXISTS ix_saved_songs_user_created ON saved_songs (user_id, created_at)",
        "CREATE INDEX IF NOT EXISTS ix_saved_songs_guest_created ON saved_songs (guest_session_id, created_at)",
        "CREATE INDEX IF NOT EXISTS ix_history_user_created ON recommendation_history (user_id, created_at)",
        "CREATE INDEX IF NOT EXISTS ix_history_guest_created ON recommendation_history (guest_session_id, created_at)",
    )
    with engine.begin() as connection:
        for statement in index_statements:
            connection.execute(text(statement))


def init_db() -> None:
    _migrate_legacy_feedback()
    _upgrade_integrity_schema()


def get_session():
    with SessionLocal() as session:
        yield session
