from __future__ import annotations

import secrets
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Callable, Literal

from fastapi import Depends, FastAPI, HTTPException, Request, Response, status
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator
from sqlalchemy import select
from sqlalchemy.orm import Session
from starlette.middleware.sessions import SessionMiddleware

from .catalog import SONGS
from .config import (
    CSRF_COOKIE_MAX_AGE,
    CSRF_COOKIE_NAME,
    GUEST_COOKIE_MAX_AGE,
    GUEST_COOKIE_NAME,
    SESSION_HTTPS_ONLY,
    SESSION_MAX_AGE,
    SESSION_SECRET,
)
from .database import (
    Actor,
    ExcludedArtist,
    Feedback,
    GuestSession,
    Preference,
    RecommendationHistory,
    SavedSong,
    User,
    apply_owner,
    get_session,
    init_db,
    owner_filter,
    utc_now,
)
from .recommender import get_song, recommend, taste_summary
from .security import digest_guest_token, hash_password, rate_limiter, validate_password, verify_password


ROOT = Path(__file__).parent


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield


app = FastAPI(
    title="Music Discovery Studio",
    version="2.0.0",
    description="A demo, explainable music-discovery experience using a fictional catalog.",
    lifespan=lifespan,
)
app.add_middleware(
    SessionMiddleware,
    secret_key=SESSION_SECRET,
    session_cookie="md_session",
    same_site="lax",
    https_only=SESSION_HTTPS_ONLY,
    max_age=SESSION_MAX_AGE,
)
app.mount("/static", StaticFiles(directory=ROOT / "static"), name="static")
templates = Jinja2Templates(directory=ROOT / "templates")


@app.middleware("http")
async def add_security_headers_and_csrf_cookie(request: Request, call_next):
    response = await call_next(request)
    response.headers.setdefault("Content-Security-Policy", "default-src 'self'; base-uri 'self'; form-action 'self'; frame-ancestors 'none'; img-src 'self' data:; script-src 'self'; style-src 'self'; connect-src 'self'; font-src 'self'")
    response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    response.headers.setdefault("X-Frame-Options", "DENY")
    response.headers.setdefault("Permissions-Policy", "camera=(), microphone=(), geolocation=()")
    if SESSION_HTTPS_ONLY:
        response.headers.setdefault("Strict-Transport-Security", "max-age=31536000; includeSubDomains")
    if request.url.path.startswith("/api/"):
        response.headers.setdefault("Cache-Control", "no-store")
    if request.method in {"GET", "HEAD"} and not request.cookies.get(CSRF_COOKIE_NAME):
        response.set_cookie(
            CSRF_COOKIE_NAME,
            secrets.token_urlsafe(32),
            max_age=CSRF_COOKIE_MAX_AGE,
            httponly=False,
            secure=SESSION_HTTPS_ONLY,
            samesite="lax",
            path="/",
        )
    return response


class ApiModel(BaseModel):
    model_config = ConfigDict(extra="ignore", str_strip_whitespace=True)


class DiscoveryRequest(ApiModel):
    # visitor_id is ignored for backwards compatibility with the prototype API.
    visitor_id: str | None = Field(default=None, max_length=80)
    intent: str = Field(min_length=2, max_length=300)
    mood: str | None = Field(default=None, max_length=40)
    activity: str | None = Field(default=None, max_length=80)
    language: str | None = Field(default=None, max_length=40)
    discovery: int = Field(default=55, ge=0, le=100)
    refinements: list[str] = Field(default_factory=list, max_length=5)
    exclude_artist: str | None = Field(default=None, max_length=160)
    explicit_content: bool | None = None
    build_path: bool = True

    @field_validator("refinements")
    @classmethod
    def validate_refinements(cls, values: list[str]) -> list[str]:
        allowed = {"more energetic", "calmer", "more familiar", "more adventurous", "less mainstream"}
        invalid = [value for value in values if value.lower() not in allowed]
        if invalid:
            raise ValueError("Choose one of the available result refinements.")
        return list(dict.fromkeys(value.lower() for value in values))


class FeedbackRequest(ApiModel):
    # liked supports calls made by version 1 of the client; new clients send action.
    visitor_id: str | None = Field(default=None, max_length=80)
    song_id: str = Field(min_length=1, max_length=80)
    action: Literal["like", "dislike", "skip"] | None = None
    liked: bool | None = None


class PreferenceRequest(ApiModel):
    genres: list[str] = Field(default_factory=list, max_length=8)
    languages: list[str] = Field(default_factory=list, max_length=8)
    favorite_artists: list[str] = Field(default_factory=list, max_length=12)
    listening_goals: list[str] = Field(default_factory=list, max_length=8)
    discovery_level: int = Field(default=55, ge=0, le=100)
    explicit_content: bool | None = None

    @field_validator("genres", "languages", "favorite_artists", "listening_goals")
    @classmethod
    def clean_lists(cls, values: list[str]) -> list[str]:
        cleaned = [value.strip() for value in values if value and value.strip()]
        if any(len(value) > 100 for value in cleaned):
            raise ValueError("Keep each preference under 100 characters.")
        return list(dict.fromkeys(cleaned))


class SignupRequest(ApiModel):
    display_name: str = Field(min_length=2, max_length=80)
    email: EmailStr
    password: str = Field(min_length=10, max_length=128)
    password_confirmation: str = Field(min_length=10, max_length=128)
    migrate_guest: bool = True

    @field_validator("password")
    @classmethod
    def strong_password(cls, value: str) -> str:
        message = validate_password(value)
        if message:
            raise ValueError(message)
        return value


class LoginRequest(ApiModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)


class ChangePasswordRequest(ApiModel):
    current_password: str = Field(min_length=1, max_length=128)
    new_password: str = Field(min_length=10, max_length=128)

    @field_validator("new_password")
    @classmethod
    def strong_password(cls, value: str) -> str:
        message = validate_password(value)
        if message:
            raise ValueError(message)
        return value


class ArtistRequest(ApiModel):
    artist: str = Field(min_length=1, max_length=160)


def _user_payload(user: User) -> dict:
    return {"id": user.id, "display_name": user.display_name, "email": user.email, "onboarded": user.onboarded}


def _actor_from_request(request: Request, response: Response, db: Session) -> Actor:
    user_id = request.session.get("user_id")
    if user_id:
        user = db.get(User, user_id)
        if user:
            return Actor(user_id=user.id)
        request.session.clear()

    token = request.cookies.get(GUEST_COOKIE_NAME)
    guest = db.scalar(select(GuestSession).where(GuestSession.token_hash == digest_guest_token(token))) if token else None
    if guest:
        guest.last_seen_at = utc_now()
        return Actor(guest_session_id=guest.id)

    token = secrets.token_urlsafe(32)
    guest = GuestSession(token_hash=digest_guest_token(token))
    db.add(guest)
    db.commit()
    db.refresh(guest)
    response.set_cookie(
        GUEST_COOKIE_NAME,
        token,
        max_age=GUEST_COOKIE_MAX_AGE,
        httponly=True,
        secure=SESSION_HTTPS_ONLY,
        samesite="lax",
        path="/",
    )
    return Actor(guest_session_id=guest.id)


def get_actor(request: Request, response: Response, db: Session = Depends(get_session)) -> Actor:
    return _actor_from_request(request, response, db)


def require_user(request: Request, db: Session = Depends(get_session)) -> User:
    user_id = request.session.get("user_id")
    user = db.get(User, user_id) if user_id else None
    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Please sign in to access your account.")
    return user


def require_csrf(request: Request) -> None:
    cookie_token = request.cookies.get(CSRF_COOKIE_NAME)
    header_token = request.headers.get("X-CSRF-Token")
    if not cookie_token or not header_token or not secrets.compare_digest(cookie_token, header_token):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Your security token is missing or expired. Refresh the page and try again.")


def rate_limit(scope: str, limit: int, window_seconds: int) -> Callable[[Request], None]:
    def enforce(request: Request) -> None:
        client = request.client.host if request.client else "unknown"
        retry_after = rate_limiter.retry_after(f"{scope}:{client}", limit, window_seconds)
        if retry_after is not None:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="Too many attempts. Please wait a moment and try again.",
                headers={"Retry-After": str(retry_after)},
            )
    return enforce


register_rate_limit = rate_limit("register", limit=8, window_seconds=600)
login_rate_limit = rate_limit("login", limit=12, window_seconds=600)
password_rate_limit = rate_limit("password", limit=6, window_seconds=600)


def _preferences(db: Session, actor: Actor, create: bool = False) -> Preference | None:
    record = db.scalar(select(Preference).where(owner_filter(Preference, actor)))
    if record is None and create:
        record = Preference()
        apply_owner(record, actor)
        db.add(record)
        db.flush()
    return record


def _preference_payload(preference: Preference | None) -> dict:
    if preference is None:
        return {
            "genres": [], "languages": [], "favorite_artists": [], "listening_goals": [],
            "discovery_level": 55, "explicit_content": None,
        }
    return {
        "genres": preference.genres,
        "languages": preference.languages,
        "favorite_artists": preference.favorite_artists,
        "listening_goals": preference.listening_goals,
        "discovery_level": preference.discovery_level,
        "explicit_content": preference.explicit_content,
    }


def _feedback_sets(db: Session, actor: Actor) -> tuple[set[str], set[str]]:
    records = db.scalars(select(Feedback).where(owner_filter(Feedback, actor))).all()
    liked = {record.song_id for record in records if record.action == "like"}
    excluded = {record.song_id for record in records if record.action in {"dislike", "skip"}}
    return liked, excluded


def _excluded_artists(db: Session, actor: Actor) -> set[str]:
    return set(db.scalars(select(ExcludedArtist.artist).where(owner_filter(ExcludedArtist, actor))).all())


def _history_records(db: Session, actor: Actor, limit: int = 48) -> list[RecommendationHistory]:
    return db.scalars(
        select(RecommendationHistory)
        .where(owner_filter(RecommendationHistory, actor))
        .order_by(RecommendationHistory.created_at.desc())
        .limit(limit)
    ).all()


def _recent_song_ids(db: Session, actor: Actor, limit: int = 12) -> set[str]:
    recent: set[str] = set()
    for record in _history_records(db, actor, limit=limit * 2):
        recent.add(record.song_id)
        if len(recent) >= limit:
            break
    return recent


def _history_payload(db: Session, actor: Actor, limit: int = 18) -> dict:
    records = _history_records(db, actor, limit=max(limit * 3, 30))
    seen: set[str] = set()
    entries: list[dict] = []
    moments_by_intent: dict[str, dict] = {}
    for record in records:
        moment = moments_by_intent.get(record.intent)
        if moment is None:
            moment = {"intent": record.intent, "last_seen_at": record.created_at.isoformat(), "track_count": 0}
            moments_by_intent[record.intent] = moment
        moment["track_count"] += 1
        if record.song_id in seen or not (song := get_song(record.song_id)):
            continue
        seen.add(record.song_id)
        entries.append({**song, "intent": record.intent, "reason": record.reason, "seen_at": record.created_at.isoformat()})
        if len(entries) >= limit:
            break
    return {"songs": entries, "moments": list(moments_by_intent.values())[:6]}


def _prune_history(db: Session, actor: Actor, max_records: int = 240) -> None:
    stale_records = db.scalars(
        select(RecommendationHistory)
        .where(owner_filter(RecommendationHistory, actor))
        .order_by(RecommendationHistory.created_at.desc())
        .offset(max_records)
    ).all()
    for record in stale_records:
        db.delete(record)


def _profile_payload(db: Session, actor: Actor) -> dict:
    liked, _ = _feedback_sets(db, actor)
    summary = taste_summary(liked)
    preference = _preferences(db, actor)
    summary["preferences"] = _preference_payload(preference)
    summary["discovery_behavior"] = "adventurous" if (preference and preference.discovery_level >= 65) else "familiar-first" if (preference and preference.discovery_level <= 35) else "balanced"
    summary["liked_count"] = len(liked)
    summary["excluded_artists"] = sorted(_excluded_artists(db, actor))
    return summary


def _migrate_guest_data(db: Session, guest_id: int, user_id: int) -> None:
    """Transfer only the current browser's anonymous rows into the new account."""
    guest_pref = db.scalar(select(Preference).where(Preference.guest_session_id == guest_id))
    user_pref = db.scalar(select(Preference).where(Preference.user_id == user_id))
    if guest_pref and user_pref:
        for field in ("genres", "languages", "favorite_artists", "listening_goals"):
            setattr(user_pref, field, list(dict.fromkeys(getattr(user_pref, field) + getattr(guest_pref, field))))
        user_pref.discovery_level = guest_pref.discovery_level
        user_pref.explicit_content = guest_pref.explicit_content
        db.delete(guest_pref)
    elif guest_pref:
        guest_pref.guest_session_id = None
        guest_pref.user_id = user_id
    for model in (Feedback, SavedSong, RecommendationHistory, ExcludedArtist):
        records = db.scalars(select(model).where(model.guest_session_id == guest_id)).all()
        for record in records:
            record.guest_session_id = None
            record.user_id = user_id


def _song_or_404(song_id: str) -> dict:
    song = get_song(song_id)
    if song is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="That demo track is not in the catalog.")
    return song


@app.get("/", response_class=HTMLResponse)
def home(request: Request):
    return templates.TemplateResponse("index.html", {"request": request})


@app.get("/discover", response_class=HTMLResponse)
@app.get("/dashboard", response_class=HTMLResponse)
@app.get("/library", response_class=HTMLResponse)
@app.get("/account", response_class=HTMLResponse)
@app.get("/onboarding", response_class=HTMLResponse)
def application(request: Request):
    return templates.TemplateResponse("app.html", {"request": request, "page": request.url.path.strip("/") or "discover"})


@app.get("/sign-in", response_class=HTMLResponse)
@app.get("/sign-up", response_class=HTMLResponse)
def auth_page(request: Request):
    return templates.TemplateResponse("auth.html", {"request": request, "mode": "signup" if request.url.path == "/sign-up" else "login"})


@app.get("/health")
def health():
    return {"ok": True, "catalog": "fictional demo catalog"}


@app.get("/api/auth/status")
def auth_status(request: Request, response: Response, db: Session = Depends(get_session)):
    actor = _actor_from_request(request, response, db)
    user = db.get(User, actor.user_id) if actor.user_id else None
    return {
        "authenticated": bool(user),
        "user": _user_payload(user) if user else None,
        "mode": "member" if user else "guest",
        "guest_message": "Your discoveries are saved on this device." if not user else None,
    }


@app.post("/api/auth/register", status_code=status.HTTP_201_CREATED)
def register(
    payload: SignupRequest,
    request: Request,
    response: Response,
    _: None = Depends(require_csrf),
    __: None = Depends(register_rate_limit),
    db: Session = Depends(get_session),
):
    if request.session.get("user_id"):
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="You are already signed in.")
    if payload.password != payload.password_confirmation:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="Passwords do not match.")
    email = str(payload.email).lower()
    if db.scalar(select(User).where(User.email == email)):
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="An account already uses that email address.")

    actor = _actor_from_request(request, response, db)
    user = User(display_name=payload.display_name, email=email, password_hash=hash_password(payload.password))
    db.add(user)
    db.flush()
    if payload.migrate_guest and actor.is_guest and actor.guest_session_id:
        _migrate_guest_data(db, actor.guest_session_id, user.id)
    db.commit()
    request.session.clear()
    request.session["user_id"] = user.id
    response.delete_cookie(GUEST_COOKIE_NAME, path="/")
    return {"user": _user_payload(user), "message": "Your taste profile is ready to travel with you."}


@app.post("/api/auth/login")
def login(
    payload: LoginRequest,
    request: Request,
    response: Response,
    _: None = Depends(require_csrf),
    __: None = Depends(login_rate_limit),
    db: Session = Depends(get_session),
):
    user = db.scalar(select(User).where(User.email == str(payload.email).lower()))
    if not user or not verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Email or password is not correct.")
    request.session.clear()
    request.session["user_id"] = user.id
    response.delete_cookie(GUEST_COOKIE_NAME, path="/")
    return {"user": _user_payload(user), "message": f"Welcome back, {user.display_name}."}


@app.post("/api/auth/logout")
def logout(request: Request, response: Response, _: None = Depends(require_csrf)):
    request.session.clear()
    response.delete_cookie(GUEST_COOKIE_NAME, path="/")
    return {"ok": True}


@app.get("/api/account")
def account(user: User = Depends(require_user), db: Session = Depends(get_session)):
    actor = Actor(user_id=user.id)
    return {"user": _user_payload(user), "profile": _profile_payload(db, actor)}


@app.post("/api/account/password")
def change_password(
    payload: ChangePasswordRequest,
    _: None = Depends(require_csrf),
    __: None = Depends(password_rate_limit),
    user: User = Depends(require_user),
    db: Session = Depends(get_session),
):
    if not verify_password(payload.current_password, user.password_hash):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Your current password is not correct.")
    user.password_hash = hash_password(payload.new_password)
    db.commit()
    return {"ok": True, "message": "Password updated."}


@app.get("/api/preferences")
def get_preferences(actor: Actor = Depends(get_actor), db: Session = Depends(get_session)):
    return _preference_payload(_preferences(db, actor))


@app.put("/api/preferences")
def save_preferences(
    payload: PreferenceRequest,
    _: None = Depends(require_csrf),
    actor: Actor = Depends(get_actor),
    db: Session = Depends(get_session),
):
    preference = _preferences(db, actor, create=True)
    preference.genres = payload.genres
    preference.languages = payload.languages
    preference.favorite_artists = payload.favorite_artists
    preference.listening_goals = payload.listening_goals
    preference.discovery_level = payload.discovery_level
    preference.explicit_content = payload.explicit_content
    if actor.user_id:
        user = db.get(User, actor.user_id)
        if user:
            user.onboarded = True
    db.commit()
    return {"ok": True, "preferences": _preference_payload(preference)}


@app.post("/api/discover")
def discover(
    payload: DiscoveryRequest,
    _: None = Depends(require_csrf),
    actor: Actor = Depends(get_actor),
    db: Session = Depends(get_session),
):
    if payload.exclude_artist:
        artist_key = payload.exclude_artist.casefold()
        exists = db.scalar(select(ExcludedArtist).where(owner_filter(ExcludedArtist, actor), ExcludedArtist.artist_key == artist_key))
        if not exists:
            exclusion = ExcludedArtist(artist=payload.exclude_artist, artist_key=artist_key)
            apply_owner(exclusion, actor)
            db.add(exclusion)
            db.flush()

    liked, disliked = _feedback_sets(db, actor)
    preference = _preferences(db, actor)
    recently_seen = _recent_song_ids(db, actor)
    songs = recommend(
        payload.intent, payload.mood, payload.activity, payload.language, payload.discovery, liked, disliked,
        favorite_genres=preference.genres if preference else (),
        favorite_artists=preference.favorite_artists if preference else (),
        excluded_artists=_excluded_artists(db, actor),
        recent_song_ids=recently_seen,
        refinements=payload.refinements,
        build_path=payload.build_path,
    )
    for song in songs:
        history = RecommendationHistory(intent=payload.intent, song_id=song["id"], score=song["score"], reason=song["reason"])
        apply_owner(history, actor)
        db.add(history)
    db.flush()
    _prune_history(db, actor)
    db.commit()
    return {
        "songs": songs,
        "summary": f"A {len(songs)}-track path from familiar sounds to new discoveries.",
        "catalog_notice": "Recommendations use a small fictional demo catalog; no playback or external music API is connected.",
    }


@app.post("/api/feedback")
def feedback(
    payload: FeedbackRequest,
    _: None = Depends(require_csrf),
    actor: Actor = Depends(get_actor),
    db: Session = Depends(get_session),
):
    _song_or_404(payload.song_id)
    action = payload.action or ("like" if payload.liked is True else "dislike" if payload.liked is False else None)
    if action is None:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="Choose like, dislike, or skip.")
    record = db.scalar(select(Feedback).where(owner_filter(Feedback, actor), Feedback.song_id == payload.song_id))
    if record:
        record.action = action
    else:
        record = Feedback(song_id=payload.song_id, action=action)
        apply_owner(record, actor)
        db.add(record)
    db.commit()
    return {"ok": True, "song_id": payload.song_id, "action": action}


@app.post("/api/library/{song_id}")
def toggle_saved_song(
    song_id: str,
    _: None = Depends(require_csrf),
    actor: Actor = Depends(get_actor),
    db: Session = Depends(get_session),
):
    _song_or_404(song_id)
    saved = db.scalar(select(SavedSong).where(owner_filter(SavedSong, actor), SavedSong.song_id == song_id))
    if saved:
        db.delete(saved)
        is_saved = False
    else:
        saved = SavedSong(song_id=song_id)
        apply_owner(saved, actor)
        db.add(saved)
        is_saved = True
    db.commit()
    return {"ok": True, "song_id": song_id, "saved": is_saved}


@app.get("/api/library")
def library(actor: Actor = Depends(get_actor), db: Session = Depends(get_session)):
    records = db.scalars(select(SavedSong).where(owner_filter(SavedSong, actor)).order_by(SavedSong.created_at.desc())).all()
    songs = [{**song, "saved_at": record.created_at.isoformat()} for record in records if (song := get_song(record.song_id))]
    return {"songs": songs, "catalog_notice": "Saved from the fictional demo catalog."}


@app.post("/api/excluded-artists")
def exclude_artist(
    payload: ArtistRequest,
    _: None = Depends(require_csrf),
    actor: Actor = Depends(get_actor),
    db: Session = Depends(get_session),
):
    artist_key = payload.artist.casefold()
    existing = db.scalar(select(ExcludedArtist).where(owner_filter(ExcludedArtist, actor), ExcludedArtist.artist_key == artist_key))
    if not existing:
        record = ExcludedArtist(artist=payload.artist, artist_key=artist_key)
        apply_owner(record, actor)
        db.add(record)
        db.commit()
    return {"ok": True, "artist": payload.artist}


@app.delete("/api/excluded-artists/{artist_key}")
def remove_excluded_artist(
    artist_key: str,
    _: None = Depends(require_csrf),
    actor: Actor = Depends(get_actor),
    db: Session = Depends(get_session),
):
    record = db.scalar(
        select(ExcludedArtist).where(owner_filter(ExcludedArtist, actor), ExcludedArtist.artist_key == artist_key.casefold())
    )
    if record:
        db.delete(record)
        db.commit()
    return {"ok": True, "removed": bool(record)}


@app.get("/api/profile")
def profile(actor: Actor = Depends(get_actor), db: Session = Depends(get_session)):
    return _profile_payload(db, actor)


@app.get("/api/profile/{visitor_id}")
def deprecated_profile(visitor_id: str):
    # Keeping this route explicit prevents the old URL shape from becoming a data-leak primitive.
    raise HTTPException(status_code=status.HTTP_410_GONE, detail="Profile IDs are no longer accepted. Use /api/profile for the current session.")


@app.get("/api/history")
def history(actor: Actor = Depends(get_actor), db: Session = Depends(get_session)):
    return _history_payload(db, actor)


@app.delete("/api/history")
def clear_history(
    _: None = Depends(require_csrf),
    actor: Actor = Depends(get_actor),
    db: Session = Depends(get_session),
):
    records = _history_records(db, actor, limit=10000)
    for record in records:
        db.delete(record)
    db.commit()
    return {"ok": True, "cleared": len(records)}


@app.get("/api/dashboard")
def dashboard(actor: Actor = Depends(get_actor), db: Session = Depends(get_session)):
    preference = _preferences(db, actor)
    preference_data = _preference_payload(preference)
    liked, disliked = _feedback_sets(db, actor)
    excluded = _excluded_artists(db, actor)
    intent = " ".join(preference_data["listening_goals"] + preference_data["genres"]) or "fresh music for this moment"
    history_data = _history_payload(db, actor, limit=8)
    recently_seen = _recent_song_ids(db, actor)
    already_shown: set[str] = set()

    def picks(prompt: str, discovery: int, mood: str | None = None) -> list[dict]:
        songs = recommend(
            prompt, mood, None, preference_data["languages"][0] if preference_data["languages"] else None,
            discovery, liked, disliked, limit=4, favorite_genres=preference_data["genres"],
            favorite_artists=preference_data["favorite_artists"], excluded_artists=excluded,
            recent_song_ids=recently_seen | already_shown,
        )
        already_shown.update(song["id"] for song in songs)
        return songs

    for_you = picks(intent, preference_data["discovery_level"])
    recent = history_data["songs"][:4]
    if recent:
        already_shown.update(song["id"] for song in recent)
    return {
        "for_you": for_you,
        "continue_exploring": recent or picks("music adjacent to your recent discoveries", 55),
        "mood_shift": picks("a gentle change of pace", 50, "calm"),
        "hidden_gems": picks("less mainstream hidden gems", 92),
        "profile": _profile_payload(db, actor),
        "history": history_data,
    }


@app.get("/api/catalog")
def catalog():
    return {"songs": SONGS, "notice": "This is a small, fictional demo catalog."}
