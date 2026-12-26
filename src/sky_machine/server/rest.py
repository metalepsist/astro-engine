"""REST API (FastAPI) for the engine.

Run ``sky-machine-api`` (or ``uvicorn sky_machine.server.rest:app``).
Requires the ``api`` extra: ``pip install 'sky-machine[api]'``.

Free by default. Environment:
  ASTRO_API_KEY=sk_live_xxx        → require this key (``Authorization`` header) on data endpoints
  ASTRO_RATE_LIMIT=100             → max requests per IP per window (0 = unlimited)
  ASTRO_RATE_WINDOW=3600           → rate-limit window in seconds
  ASTRO_PROFILE_DIR=/data/profiles → where saved profiles are persisted (container-safe)
  ASTRO_LOG_LEVEL=INFO             → log level
  PORT=8000                        → listen port for ``sky-machine-api``

The MCP server is also mounted: SSE at ``/mcp/sse`` and a minimal JSON-RPC
shim (initialize, tools/list) at ``/streamable-mcp``.
"""

from __future__ import annotations

import logging
import os
import secrets
import time
import uuid
from collections import defaultdict, deque
from threading import Lock
from typing import Literal, Optional

from fastapi import Depends, FastAPI, HTTPException, Request, Response, Security
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.security.api_key import APIKeyHeader
from pydantic import BaseModel, ConfigDict, Field

from .. import __version__
from ..inputs import InputError
from ..profile import MODES, NATIVE_MODES, SKY_MODES, calculate_full_profile
from . import mcp_server as _mcp_mod
from .common import geocode as _geocode
from .common import load_profiles, read_reference, save_profiles

VERSION = __version__

# ── Logging ──────────────────────────────────────────────────────────────────
logging.basicConfig(
    level=os.getenv("ASTRO_LOG_LEVEL", "INFO").upper(),
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
log = logging.getLogger("astrology-api")

# ── App ──────────────────────────────────────────────────────────────────────
app = FastAPI(
    title="Sky Machine API",
    description=(
        "Trustworthy multi-tradition astrology. Deterministic ephemeris engine. "
        "37 modes: natal, transit, synastry, compatibility, composite, astrocartography, "
        "horary, event, solar_return, lunar_return, planetary_return, navamsa, varga, "
        "panchang, moon_phase, progressions, planetary_hours, transit_natal_aspects, "
        "tibetan, tibetan_year, tibetan_compatibility, ziwei, ziwei_year, ziwei_compatibility, "
        "bazhai, flying_stars, purple_white, qimen, profections, solar_arc, firdaria, "
        "zodiacal_releasing, davison, draconic, "
        "date_search, eclipses, retrogrades. "
        "7 traditions: Western tropical, Vedic/Jyotisha, Chinese BaZi, Tibetan elemental, Zi Wei Dou Shu, "
        "feng shui, Qimen Dunjia. "
        "Free by default. Set ASTRO_API_KEY to monetize."
    ),
    version=VERSION,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=[
        "X-Request-Id",
        "X-RateLimit-Limit",
        "X-RateLimit-Remaining",
        "X-RateLimit-Reset",
        "X-Tool-Price",
        "X-Tool-Name",
        "X-API-Version",
    ],
)

# ── Feature Flags ────────────────────────────────────────────────────────────
EXPECTED_API_KEY = os.getenv("ASTRO_API_KEY")  # unset = free
RATE_LIMIT = int(os.getenv("ASTRO_RATE_LIMIT", "0"))  # 0 = unlimited
RATE_WINDOW_SEC = int(os.getenv("ASTRO_RATE_WINDOW", "3600"))  # default 1h
BILLING_ENABLED = True  # price headers always on
PROFILE_DIR = os.getenv("ASTRO_PROFILE_DIR", os.path.expanduser("~"))
PROFILE_PATH = os.path.join(PROFILE_DIR, ".astro_profiles.json")
os.makedirs(PROFILE_DIR, exist_ok=True)

API_KEY_NAME = "Authorization"
api_key_header = APIKeyHeader(name=API_KEY_NAME, auto_error=False)


# ── Rate limiter (in-process, per-IP) ───────────────────────────────────────
class RateLimiter:
    """Sliding-window per-IP counter. Thread-safe; resets on process restart.

    For multi-instance deploys, swap for Redis (REDIS_URL env var)."""

    def __init__(self, limit: int, window_sec: int):
        self.limit = limit
        self.window = window_sec
        self.buckets: dict[str, deque] = defaultdict(deque)
        self.lock = Lock()
        self.stats = {"allowed": 0, "blocked": 0, "since_reset": time.time()}

    def check(self, ip: str) -> tuple[bool, int, int]:
        """Return (allowed, remaining, reset_in_sec)."""
        if self.limit <= 0:
            return True, -1, -1
        now = time.time()
        cutoff = now - self.window
        with self.lock:
            q = self.buckets[ip]
            while q and q[0] < cutoff:
                q.popleft()
            if len(q) >= self.limit:
                reset_in = int(q[0] + self.window - now) + 1
                self.stats["blocked"] += 1
                return False, 0, reset_in
            q.append(now)
            self.stats["allowed"] += 1
            return True, self.limit - len(q), int(q[0] + self.window - now)


rate_limiter = RateLimiter(RATE_LIMIT, RATE_WINDOW_SEC)


# ── Middleware: request id, rate limit, logging ──────────────────────────────
@app.middleware("http")
async def add_request_context(request: Request, call_next):
    request_id = request.headers.get("X-Request-Id") or uuid.uuid4().hex[:16]
    client_ip = request.client.host if request.client else "unknown"
    if request.headers.get("X-Forwarded-For"):
        client_ip = request.headers["X-Forwarded-For"].split(",")[0].strip()

    # Public paths skip rate limit and auth entirely
    public_paths = {
        "/",
        "/health",
        "/ready",
        "/pricing",
        "/version",
        "/metrics",
        "/docs",
        "/openapi.json",
        "/redoc",
    }
    is_public = request.url.path in public_paths

    # Rate limit
    if not is_public:
        allowed, remaining, reset_in = rate_limiter.check(client_ip)
        if not allowed:
            return JSONResponse(
                status_code=429,
                content={
                    "error": "rate_limited",
                    "detail": f"Limit {RATE_LIMIT}/{RATE_WINDOW_SEC}s exceeded.",
                    "retry_after_sec": reset_in,
                },
                headers={"Retry-After": str(reset_in), "X-Request-Id": request_id},
            )

    started = time.time()
    try:
        response = await call_next(request)
    except Exception as exc:
        log.exception("Unhandled error in %s %s", request.method, request.url.path)
        return JSONResponse(
            status_code=500,
            content={
                "error": "internal_server_error",
                "detail": str(exc),
                "request_id": request_id,
            },
            headers={"X-Request-Id": request_id},
        )
    duration_ms = int((time.time() - started) * 1000)

    response.headers["X-Request-Id"] = request_id
    response.headers["X-API-Version"] = VERSION
    if not is_public and RATE_LIMIT > 0:
        response.headers["X-RateLimit-Limit"] = str(RATE_LIMIT)
        response.headers["X-RateLimit-Remaining"] = str(max(0, remaining))
        response.headers["X-RateLimit-Reset"] = str(reset_in)
    log.info(
        "%s %s %d %dms ip=%s req_id=%s",
        request.method,
        request.url.path,
        response.status_code,
        duration_ms,
        client_ip,
        request_id,
    )
    return response


# ── Auth ────────────────────────────────────────────────────────────────────
async def get_api_key(api_key_header: str = Security(api_key_header)):
    if not EXPECTED_API_KEY:
        return None  # free mode, no key required
    if api_key_header:
        sent = api_key_header.removeprefix("Bearer ").encode()
        if secrets.compare_digest(sent, EXPECTED_API_KEY.encode()):
            return api_key_header
    raise HTTPException(
        status_code=403,
        detail=(
            "Invalid or missing API key. Set ASTRO_API_KEY to enable monetization, or remove it to run free."
        ),
    )


# ── Models ──────────────────────────────────────────────────────────────────
class BirthData(BaseModel):
    year: int
    month: int
    day: int
    hour: int = 12
    minute: int = 0
    lat: float = 0.0
    lng: float = 0.0
    tz: str = "UTC"
    time_known: bool = False
    systems: Optional[list[str]] = None
    gender: Optional[str] = None
    mode: str = "natal"
    transit_date: Optional[str] = None
    target_year: Optional[int] = None
    target_month: Optional[int] = None
    target_age: Optional[int] = None
    planet: Optional[str] = None
    varga: Optional[str] = None
    bazi_late_zi: Optional[Literal["same_day", "next_day"]] = None
    tibetan_year_basis: Optional[Literal["month_11", "losar"]] = None
    ziwei_leap_month: Optional[Literal["split", "next_month"]] = None
    ziwei_late_zi: Optional[Literal["next_day", "same_day"]] = None
    ziwei_geng: Optional[Literal["yin_tong", "tong_yin"]] = None
    ziwei_ren: Optional[Literal["zuo_fu", "tian_fu"]] = None
    facing: Optional[float | str] = None
    magnetic_declination: Optional[float] = None
    utc_offset: Optional[float] = None
    question: Optional[str] = None
    question_time: Optional[str] = None
    subject: Optional[str] = None
    kind: Optional[str] = None
    place: Optional[str] = None


class PartnerData(BaseModel):
    year: int
    month: int
    day: int
    hour: int = 12
    minute: int = 0
    lat: float = 0.0
    lng: float = 0.0
    tz: str = "UTC"
    time_known: bool = True
    gender: Optional[str] = None
    utc_offset: Optional[float] = None


class PartnerRequest(BirthData):
    partner: Optional[PartnerData] = None


class OpenPartner(PartnerData):
    model_config = ConfigDict(extra="allow")


class NativeRequest(BirthData):
    """For the modes that refuse to guess. Leave out what is unknown: no default hour, place or zone is
    used. Fields that do not exist come back in `ignored_fields`."""

    model_config = ConfigDict(extra="allow")

    target_date: Optional[str] = Field(None, description="YYYY-MM-DD. Default: today")
    profection_from: Optional[str] = Field(
        None, description="ascendant (default), sun, moon, fortune or midheaven"
    )
    profection_houses: Optional[str] = Field(None, description="whole_sign (default) or equal")
    start_date: Optional[str] = Field(None, description="Solar arc: YYYY-MM-DD. Default: today")
    end_date: Optional[str] = Field(None, description="Solar arc: YYYY-MM-DD. Default: three years later")
    solar_arc_rate: Optional[str] = Field(None, description="true (default), naibod or degree")
    solar_arc_aspects: Optional[str] = Field(None, description="hard (default) or major")
    birth_sect: Optional[str] = Field(None, description="Firdaria: day or night, if the time is unknown")
    releasing_from: Optional[str] = Field(None, description="both (default), spirit or fortune")
    releasing_year: str | float | None = Field(None, description="Days: 360 (default) or 365.25")
    releasing_capricorn: str | int | None = Field(None, description="Years: 27 (default) or 30")
    releasing_loosing: Optional[str] = Field(None, description="opposite (default) or none")
    releasing_same_sign: Optional[str] = Field(None, description="next_sign (default) or keep")
    davison_method: Optional[str] = Field(
        None, description="uncorrected (default), corrected, spherical or reference_place"
    )
    davison_lat: Optional[float] = Field(None, description="Only for reference_place")
    davison_lng: Optional[float] = Field(None, description="Only for reference_place")
    draconic_node: Optional[str] = Field(None, description="mean (default) or true")
    firdaria_nodes: Optional[str] = Field(None, description="end (default), after_mars or none")


class ChartRequest(NativeRequest):
    partner: Optional[OpenPartner] = None


class EclipsesRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    start_date: Optional[str] = Field(None, description="YYYY-MM-DD (UTC), 1600 to 2200. Default: today")
    end_date: Optional[str] = Field(None, description="YYYY-MM-DD (UTC). Default: a year after start_date")
    kind: Literal["all", "solar", "lunar"] = "all"


class RetrogradesRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    start_date: Optional[str] = Field(None, description="YYYY-MM-DD (UTC), 1600 to 2200. Default: today")
    end_date: Optional[str] = Field(None, description="YYYY-MM-DD (UTC). Default: a year after start_date")
    planet: Optional[str] = Field(None, description="Mercury to Pluto. Default: all of them")


class SkyCondition(BaseModel):
    """Two `planets` with an `aspect` and `orb`, or one `planet` with a `sign`."""

    model_config = ConfigDict(extra="forbid")

    planets: Optional[list[str]] = None
    aspect: Optional[float | str] = Field(None, description="Name, or an angle from 0 to 180")
    orb: Optional[float] = Field(None, description="Degrees, up to 10. Default: 1")
    planet: Optional[str] = None
    sign: Optional[str] = None


class DateSearchRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    start_date: str = Field(..., description="YYYY-MM-DD (UTC), 1600 to 2200")
    end_date: str = Field(..., description="YYYY-MM-DD (UTC)")
    conditions: list[SkyCondition]


class ProfileRequest(BaseModel):
    name: str
    year: int
    month: int
    day: int
    hour: int = 12
    minute: int = 0
    lat: float = 0.0
    lng: float = 0.0
    tz: str = "UTC"


class InteractMessage(BaseModel):
    role: str = Field(..., description="'user' or 'assistant'")
    content: str


class InteractRequest(BaseModel):
    """Chat-style interaction. The model calls this to 'poke' the engine with
    natural-language questions and get structured chart data + grounded context.
    Supports multi-turn via the `messages` list and an optional `profile`
    to avoid re-passing birth data every turn."""

    messages: list[InteractMessage] = Field(..., min_length=1, max_length=50)
    profile: Optional[BirthData] = Field(
        None,
        description="Birth data context. If omitted, the last profile for this session_id is used.",
    )
    session_id: Optional[str] = Field(None, description="Opaque session id. Auto-generated if absent.")
    max_context_tokens: int = Field(4000, ge=500, le=16000)


# ── Pricing ────────────────────────────────────────────────────────────────
TOOL_PRICING = {
    "natal": "$0.02",
    "transit": "$0.02",
    "synastry": "$0.05",
    "compatibility": "$0.05",
    "composite": "$0.05",
    "astrocartography": "$0.03",
    "horary": "$0.03",
    "event": "$0.02",
    "solar_return": "$0.03",
    "lunar_return": "$0.03",
    "planetary_return": "$0.03",
    "navamsa": "$0.02",
    "varga": "$0.02",
    "panchang": "$0.02",
    "moon_phase": "$0.01",
    "progressions": "$0.03",
    "planetary_hours": "$0.01",
    "transit_natal_aspects": "$0.03",
    "tibetan": "$0.02",
    "tibetan_year": "$0.02",
    "tibetan_compatibility": "$0.05",
    "ziwei": "$0.02",
    "ziwei_year": "$0.02",
    "ziwei_compatibility": "$0.05",
    "bazhai": "$0.02",
    "flying_stars": "$0.02",
    "purple_white": "$0.02",
    "qimen": "$0.02",
    "profections": "$0.02",
    "solar_arc": "$0.03",
    "firdaria": "$0.02",
    "zodiacal_releasing": "$0.03",
    "davison": "$0.03",
    "draconic": "$0.02",
    "date_search": "$0.03",
    "eclipses": "$0.01",
    "retrogrades": "$0.01",
    "profile": "$0.00",
    "geocode": "$0.00",
    "reference": "$0.00",
    "interact": "$0.05",
}


def _billing_header(mode: str):
    return {
        "X-Tool-Price": TOOL_PRICING.get(mode, "$0.00"),
        "X-Tool-Name": mode,
    }


# ── Profile session store (for /interact) ──────────────────────────────────
_profile_sessions: dict[str, dict] = {}
_session_lock = Lock()


def _drop_default_hour(request: BirthData, params: dict) -> dict:
    """For Zi Wei Dou Shu and Qimen Dunjia, leave out an hour the client did not send.

    The models default it to 12, and those charts must refuse an unknown time instead of using noon.
    The modes that read the birth themselves get none of the defaults.
    """
    mode = params.get("mode", "")
    partner = getattr(request, "partner", None)
    if mode in NATIVE_MODES:
        if partner is not None:
            params["partner"] = partner.model_dump(exclude_unset=True, exclude_none=True)
        return {k: v for k, v in params.items() if k in request.model_fields_set or k in ("mode", "systems")}
    if "ziwei" in mode or mode == "qimen" or "ziwei" in params.get("systems", []):
        if "hour" not in request.model_fields_set:
            params.pop("hour", None)
        if partner is not None and "hour" not in partner.model_fields_set:
            params["partner"].pop("hour", None)
    return params


def _run(data: dict):
    if data.get("systems") is None:
        data["systems"] = ["western", "vedic", "bazi"]
    try:
        return calculate_full_profile(data)
    except KeyError as e:
        raise HTTPException(status_code=400, detail=f"Missing required field: {e}") from e
    except InputError as e:
        raise HTTPException(status_code=400, detail=str(e)) from e
    except Exception as e:
        log.exception("Engine error in mode=%s", data.get("mode"))
        raise HTTPException(status_code=500, detail=str(e)) from e


def _params(request: BirthData) -> dict:
    """The fields the client sent, ready for the engine."""
    params = request.model_dump(exclude_none=True)
    if isinstance(request, ChartRequest) and request.mode not in NATIVE_MODES:
        for name in request.model_extra or {}:  # the other modes never saw unknown fields
            params.pop(name, None)
        for name in (request.partner.model_extra or {}) if request.partner else {}:
            params["partner"].pop(name, None)
    sent: list[tuple[BaseModel, dict]] = [(request, params)]
    if isinstance(request, (PartnerRequest, ChartRequest)) and request.partner:
        sent.append((request.partner, params["partner"]))
    for model, values in sent:  # the default tz must not override an offset
        if "utc_offset" in values and "tz" not in model.model_fields_set:
            values.pop("tz", None)
    return _drop_default_hour(request, params)


def _chart(mode: str, request: BirthData, response: Response, systems: Optional[list[str]] = None):
    """Run one mode for a chart endpoint, whatever ``mode`` the body names."""
    params = _params(request)
    params["mode"] = mode
    if systems:
        params["systems"] = systems
    response.headers.update(_billing_header(mode))
    return _run(_drop_default_hour(request, params))


def _sky(mode: str, request: BaseModel, response: Response):
    """Run one of the modes that need no birth data."""
    response.headers.update(_billing_header(mode))
    return _run({**request.model_dump(exclude_none=True), "mode": mode})


# ── Routes ──────────────────────────────────────────────────────────────────
@app.get("/")
async def root():
    return {
        "name": "Sky Machine API",
        "version": VERSION,
        "docs": "/docs",
        "openapi": "/openapi.json",
        "health": "/health",
        "pricing": "/pricing",
        "modes": len(MODES),
        "auth_required": EXPECTED_API_KEY is not None,
        "rate_limit": f"{RATE_LIMIT}/{RATE_WINDOW_SEC}s" if RATE_LIMIT else "unlimited",
    }


@app.get("/health")
async def health():
    """Liveness probe. Always 200 if the process is up."""
    return {
        "status": "ok",
        "version": VERSION,
        "modes": len(MODES),
        "tools": 36,
        "endpoints": 45,
        "auth_required": EXPECTED_API_KEY is not None,
        "rate_limit_per_window": RATE_LIMIT or "unlimited",
        "billing": "active" if BILLING_ENABLED else "disabled",
    }


@app.get("/ready")
async def ready():
    """Readiness probe. Verifies engine can be loaded."""
    try:
        # Sanity check: a quick no-op calculation
        calculate_full_profile(
            {
                "year": 2000,
                "month": 1,
                "day": 1,
                "hour": 12,
                "minute": 0,
                "lat": 0,
                "lng": 0,
                "tz": "UTC",
                "time_known": True,
                "systems": ["western"],
                "mode": "moon_phase",
            }
        )
        return {"status": "ready", "engine": "loaded"}
    except Exception as exc:
        return JSONResponse(status_code=503, content={"status": "not_ready", "error": str(exc)})


@app.get("/version")
async def version():
    return {"version": VERSION, "engine": "sky_machine"}


@app.get("/metrics")
async def metrics():
    """Operational metrics. Counters only — no PII, no per-user tracking."""
    return {
        "rate_limit": {
            "limit": RATE_LIMIT,
            "window_sec": RATE_WINDOW_SEC,
            "allowed": rate_limiter.stats["allowed"],
            "blocked": rate_limiter.stats["blocked"],
            "active_ips": len(rate_limiter.buckets),
            "uptime_sec": int(time.time() - rate_limiter.stats["since_reset"]),
        },
        "interact_sessions": len(_profile_sessions),
    }


@app.get("/pricing")
async def pricing():
    return {
        "currency": "USD",
        "per_call": TOOL_PRICING,
        "current_mode": "free" if not EXPECTED_API_KEY else "metered",
    }


# ── Chart endpoints (44) ───────────────────────────────────────────────────
@app.post("/chart", dependencies=[Depends(get_api_key)])
async def generic_chart(request: ChartRequest, response: Response):
    """Universal endpoint — accepts any mode. Set `mode` in the request body."""
    params = _params(request)
    mode = params.get("mode", "natal")
    if mode in SKY_MODES:
        path = "/" + mode.replace("_", "-")
        raise HTTPException(status_code=400, detail=f"mode {mode!r} takes no birth data; use POST {path}")
    response.headers.update(_billing_header(mode))
    return _run(params)


@app.post("/chart/natal", dependencies=[Depends(get_api_key)])
async def natal_chart(request: BirthData, response: Response):
    """Full natal chart(s).

    Auto-includes aspect patterns, Arabic Parts, fixed stars, dignities, BML, doshas.
    """
    return _chart("natal", request, response)


@app.post("/chart/transit", dependencies=[Depends(get_api_key)])
async def transit_chart(request: BirthData, response: Response):
    """Current sky vs natal chart. Set transit_date or defaults to today."""
    return _chart("transit", request, response)


@app.post("/chart/synastry", dependencies=[Depends(get_api_key)])
async def synastry_chart(request: PartnerRequest, response: Response):
    """Relationship comparison between two charts."""
    return _chart("synastry", request, response)


@app.post("/chart/compatibility", dependencies=[Depends(get_api_key)])
async def compatibility(request: PartnerRequest, response: Response):
    """0-100 compatibility scoring with 5 subscores + synastry aspects."""
    return _chart("compatibility", request, response)


@app.post("/chart/composite", dependencies=[Depends(get_api_key)])
async def composite_chart(request: PartnerRequest, response: Response):
    """Midpoint composite chart — the relationship as a third entity."""
    return _chart("composite", request, response)


@app.post("/chart/solar-return", dependencies=[Depends(get_api_key)])
async def solar_return_chart(request: BirthData, response: Response):
    """Annual solar return chart. Set target_year or defaults to next birthday."""
    return _chart("solar_return", request, response)


@app.post("/chart/lunar-return", dependencies=[Depends(get_api_key)])
async def lunar_return_chart(request: BirthData, response: Response):
    """Monthly lunar return chart. Set target_year and target_month."""
    return _chart("lunar_return", request, response)


@app.post("/chart/planetary-return", dependencies=[Depends(get_api_key)])
async def planetary_return_chart(request: BirthData, response: Response):
    """Return chart for any planet. Set planet (e.g. Jupiter, Saturn) and target_year."""
    return _chart("planetary_return", request, response)


@app.post("/chart/navamsa", dependencies=[Depends(get_api_key)])
async def navamsa_chart(request: BirthData, response: Response):
    """Vedic D9 Navamsa chart with vargottama detection."""
    return _chart("navamsa", request, response, systems=["vedic"])


@app.post("/chart/varga", dependencies=[Depends(get_api_key)])
async def varga_chart(request: BirthData, response: Response):
    """Any Vedic divisional chart (D2-D60). Set varga field (e.g. D10, D12)."""
    return _chart("varga", request, response, systems=["vedic"])


@app.post("/chart/progressions", dependencies=[Depends(get_api_key)])
async def progressions_chart(request: BirthData, response: Response):
    """Secondary progressions (1 day = 1 year). Set target_age."""
    return _chart("progressions", request, response)


@app.post("/chart/transit-aspects", dependencies=[Depends(get_api_key)])
async def transit_natal_aspects(request: BirthData, response: Response):
    """Detailed transit-to-natal aspects with impact ratings."""
    return _chart("transit_natal_aspects", request, response)


@app.post("/chart/tibetan", dependencies=[Depends(get_api_key)])
async def tibetan_birth_chart(request: BirthData, response: Response):
    """Tibetan birth year: five forces, animal sign, gender, mewa.

    The year changes at Tibetan month 11; set tibetan_year_basis to "losar" for the civil New Year.
    """
    return _chart("tibetan", request, response)


@app.post("/chart/tibetan-year", dependencies=[Depends(get_api_key)])
async def tibetan_year_chart(request: BirthData, response: Response):
    """Tibetan yearly reading. Set target_year or defaults to the current Tibetan year."""
    return _chart("tibetan_year", request, response)


@app.post("/chart/tibetan-compatibility", dependencies=[Depends(get_api_key)])
async def tibetan_compatibility_chart(request: PartnerRequest, response: Response):
    """Tibetan marriage comparison in both directions, without a total score."""
    return _chart("tibetan_compatibility", request, response)


@app.post("/chart/ziwei", dependencies=[Depends(get_api_key)])
async def ziwei_birth_chart(request: BirthData, response: Response):
    """Zi Wei Dou Shu birth chart on the Korean lunar calendar (1939-12-11 to 2050-12-13).

    Needs `hour` and `time_known: true`. The `ziwei_*` fields choose between schools.
    """
    return _chart("ziwei", request, response)


@app.post("/chart/ziwei-year", dependencies=[Depends(get_api_key)])
async def ziwei_year_chart(request: BirthData, response: Response):
    """Zi Wei Dou Shu yearly chart. target_year is a lunar year; it defaults to the current one.

    Needs `hour` and `time_known: true`, like the birth chart.
    """
    return _chart("ziwei_year", request, response)


@app.post("/chart/ziwei-compatibility", dependencies=[Depends(get_api_key)])
async def ziwei_compatibility_chart(request: PartnerRequest, response: Response):
    """Zi Wei Dou Shu comparison: partner's birth year in each chart, star groups. No score.

    Needs the birth time of at least one person.
    """
    return _chart("ziwei_compatibility", request, response)


@app.post("/chart/bazhai", dependencies=[Depends(get_api_key)])
async def bazhai(request: BirthData, response: Response):
    """Eight Mansions: life trigram and the eight directions. `facing` adds the house trigram."""
    return _chart("bazhai", request, response)


@app.post("/chart/flying-stars", dependencies=[Depends(get_api_key)])
async def flying_stars(request: BirthData, response: Response):
    """Flying star house chart. The date is that of completion or moving in, not a birth date.

    Needs `facing`: compass degrees or one of the 24 mountains. `target_year` sets the yearly stars.
    """
    return _chart("flying_stars", request, response)


@app.post("/chart/purple-white", dependencies=[Depends(get_api_key)])
async def purple_white_stars(request: BirthData, response: Response):
    """Purple-white stars of the year and solar month in which the given date falls."""
    return _chart("purple_white", request, response)


@app.post("/chart/qimen", dependencies=[Depends(get_api_key)])
async def qimen(request: BirthData, response: Response):
    """Qimen Dunjia hour chart for the given local date and time (usually the moment of a question).

    Needs `hour` and `time_known: true`, because the chart changes every two hours.
    """
    return _chart("qimen", request, response)


@app.post("/chart/profections", dependencies=[Depends(get_api_key)])
async def profections_chart(request: NativeRequest, response: Response):
    """Annual profections: the sign, house and lord of a year of life. Needs the birth time and place."""
    return _chart("profections", request, response)


@app.post("/chart/solar-arc", dependencies=[Depends(get_api_key)])
async def solar_arc_dates(request: NativeRequest, response: Response):
    """Dates of exact solar arc directions. Without a birth time, the angles and the Moon are left out."""
    return _chart("solar_arc", request, response)


@app.post("/chart/firdaria", dependencies=[Depends(get_api_key)])
async def firdaria_periods(request: NativeRequest, response: Response):
    """Firdaria periods. Needs the birth time and place, or `birth_sect`: day or night."""
    return _chart("firdaria", request, response)


@app.post("/chart/zodiacal-releasing", dependencies=[Depends(get_api_key)])
async def zodiacal_releasing_periods(request: NativeRequest, response: Response):
    """Zodiacal releasing from Fortune and Spirit. Needs the birth time and place."""
    return _chart("zodiacal_releasing", request, response)


@app.post("/chart/davison", dependencies=[Depends(get_api_key)])
async def davison_chart(request: ChartRequest, response: Response):
    """Davison relationship chart. Needs `partner`; without both birth times there are no houses."""
    return _chart("davison", request, response)


@app.post("/chart/draconic", dependencies=[Depends(get_api_key)])
async def draconic_chart(request: NativeRequest, response: Response):
    """Draconic positions and their contacts with the natal chart."""
    return _chart("draconic", request, response)


@app.post("/astrocartography", dependencies=[Depends(get_api_key)])
async def astrocartography_chart(request: BirthData, response: Response):
    """Planet lines on the globe for relocation analysis."""
    return _chart("astrocartography", request, response)


@app.post("/horary", dependencies=[Depends(get_api_key)])
async def horary_chart(request: BirthData, response: Response):
    """Chart of the moment for a specific question. Set `question_time` (local) or defaults to now."""
    return _chart("horary", request, response)


@app.post("/panchang", dependencies=[Depends(get_api_key)])
async def panchang(request: BirthData, response: Response):
    """Complete Vedic Panchang: Tithi, Nakshatra, Yoga, Karana."""
    return _chart("panchang", request, response, systems=["vedic"])


@app.post("/moon-phase", dependencies=[Depends(get_api_key)])
async def moon_phase(request: BirthData, response: Response):
    """Moon phase with illumination %, age, and upcoming phases."""
    return _chart("moon_phase", request, response)


@app.post("/planetary-hours", dependencies=[Depends(get_api_key)])
async def planetary_hours(request: BirthData, response: Response):
    """Chaldean planetary hours for the day."""
    return _chart("planetary_hours", request, response)


@app.post("/date-search", dependencies=[Depends(get_api_key)])
def date_search(request: DateSearchRequest, response: Response):
    """When aspects are exact, signs change, or several such conditions hold at once. No birth data."""
    return _sky("date_search", request, response)


@app.post("/eclipses", dependencies=[Depends(get_api_key)])
def eclipses(request: EclipsesRequest, response: Response):
    """Solar and lunar eclipses in a period. No birth data; local visibility is not computed."""
    return _sky("eclipses", request, response)


@app.post("/retrogrades", dependencies=[Depends(get_api_key)])
def retrogrades(request: RetrogradesRequest, response: Response):
    """Retrogrades with their shadow periods. No birth data."""
    return _sky("retrogrades", request, response)


@app.post("/profile", dependencies=[Depends(get_api_key)])
async def save_profile(request: ProfileRequest, response: Response):
    """Save a user's birth profile to PROFILE_DIR for future sessions."""
    try:
        profiles = load_profiles(PROFILE_PATH)
        profiles[request.name] = request.model_dump()
        save_profiles(PROFILE_PATH, profiles)
        response.headers.update(_billing_header("profile"))
        return {
            "status": "success",
            "message": f"Profile '{request.name}' saved.",
            "path": PROFILE_PATH,
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e)) from e


@app.get("/profile/{name}", dependencies=[Depends(get_api_key)])
async def load_profile(name: str, response: Response):
    """Retrieve a saved birth profile."""
    try:
        profiles = load_profiles(PROFILE_PATH)
        if name in profiles:
            response.headers.update(_billing_header("profile"))
            return profiles[name]
        raise HTTPException(status_code=404, detail=f"Profile '{name}' not found.")
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e)) from e


@app.delete("/profile/{name}", dependencies=[Depends(get_api_key)])
async def delete_profile(name: str, response: Response):
    """Delete a saved profile. GDPR-friendly."""
    try:
        profiles = load_profiles(PROFILE_PATH)
        if name in profiles:
            del profiles[name]
            save_profiles(PROFILE_PATH, profiles)
            response.headers.update(_billing_header("profile"))
            return {"status": "deleted", "name": name}
        raise HTTPException(status_code=404, detail=f"Profile '{name}' not found.")
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e)) from e


@app.get("/geocode", dependencies=[Depends(get_api_key)])
async def geocode(city: str, response: Response):
    """Retrieve latitude, longitude, and timezone for a city name.

    Uses the public open-meteo geocoding API. If the network is unavailable
    in your environment, pass lat/lng directly to chart endpoints instead."""
    try:
        found = _geocode(city, user_agent="Sky-Machine-API", timeout=5)
    except Exception as e:
        raise HTTPException(status_code=503, detail=f"Geocoding service unavailable: {e}") from e
    if found is None:
        raise HTTPException(status_code=404, detail=f"City '{city}' not found.")
    response.headers.update(_billing_header("geocode"))
    return found


@app.get("/reference/{system}", dependencies=[Depends(get_api_key)])
async def get_reference(system: str, response: Response):
    """Retrieve interpretation guidelines for a given astrological system."""
    allowed = [
        "bazi",
        "consultation",
        "fengshui",
        "health",
        "qimen",
        "specialty-systems",
        "synastry-and-timing",
        "tibetan",
        "vedic",
        "western",
        "western-timing",
        "ziwei",
    ]
    if system not in allowed:
        raise HTTPException(status_code=400, detail=f"System must be one of {allowed}")
    try:
        content = read_reference(system)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error reading reference: {e}") from e
    response.headers.update(_billing_header("reference"))
    return {"content": content}


# ── /interact — chat-style poke endpoint ───────────────────────────────────
INTENT_KEYWORDS = {
    "profections": ["profection", "lord of the year", "프로펙션"],
    "solar_arc": ["solar arc", "솔라 아크"],
    "firdaria": ["firdaria", "firdar", "피르다리아"],
    "zodiacal_releasing": ["zodiacal releasing", "aphesis", "조디아컬 릴리징"],
    "davison": ["davison", "데이비슨"],
    "draconic": ["draconic", "드라코닉"],
    # first, so that "my Tibetan birth chart" or "my Zi Wei chart" is not taken for a natal chart
    "tibetan_year": ["tibetan year", "lungta", "wind horse", "windhorse", "obstacle year"],
    "tibetan": ["tibetan", "byung-rtsis", "mewa", "parkha"],
    "ziwei_year": ["zi wei year", "ziwei year", "purple star year", "紫微流年", "자미두수 유년"],
    "ziwei": ["zi wei", "ziwei", "purple star", "紫微", "자미두수"],
    "bazhai": ["eight mansions", "bazhai", "ba zhai", "kua number", "gua number", "八宅", "팔택", "본명궁"],
    "natal": ["natal", "birth chart", "my chart", "born", "birthday", "who am i"],
    "transit": [
        "transit",
        "what's happening",
        "current sky",
        "today's sky",
        "this week",
        "this month",
    ],
    "synastry": ["synastry", "compare", "between us", "my partner and i"],
    "compatibility": [
        "compatible",
        "compatibility",
        "love match",
        "relationship score",
        "should we",
    ],
    "composite": ["composite", "relationship chart", "us as one"],
    "solar_return": ["solar return", "year ahead", "birthday forecast", "next year"],
    "lunar_return": ["lunar return", "monthly forecast", "next month"],
    "planetary_return": [
        "saturn return",
        "jupiter return",
        "chiron return",
        "uranus return",
        "neptune return",
        "pluto return",
    ],
    "navamsa": ["navamsa", "d9", "d-9", "vargottama"],
    "varga": ["d10", "d12", "d60", "divisional", "varga", "dashamsa", "dwadashamsa"],
    "astrocartography": [
        "astrocartography",
        "relocate",
        "where should i live",
        "planet lines",
    ],
    "horary": ["horary", "should i", "is it a good time", "when should i"],
    "panchang": ["panchang", "tithi", "nakshatra today", "muhurta"],
    "moon_phase": ["moon phase", "moon today", "full moon", "new moon", "illumination"],
    "progressions": ["progressed", "progressions", "secondary progression"],
    "planetary_hours": ["planetary hour", "chaldean", "electional", "best time to"],
    "transit_natal_aspects": [
        "transit aspects",
        "aspects to my",
        "what's hitting my chart",
    ],
}


def _detect_intent(text: str) -> Optional[str]:
    t = text.lower()
    for mode, kws in INTENT_KEYWORDS.items():
        for kw in kws:
            if kw in t:
                return mode
    return None


def _suggest_mode(text: str, profile: dict) -> dict:
    """Given a user message + their birth profile, return a structured
    `engine_actions` list the model can execute to answer the question.
    This is the *grounding* step: the model calls the engine, then
    interprets the structured output."""
    text_lc = text.lower()
    mode = _detect_intent(text_lc)
    actions = []
    rationale_parts = []

    if mode is None:
        # No clear mode → natal + current transits as a safe default
        mode = "transit"
        actions.append({"mode": "natal", "params": profile})
        rationale_parts.append(
            "No specific mode detected; defaulting to natal + current transits for a general reading."
        )
    else:
        actions.append({"mode": mode, "params": profile})

    if (
        "transit" not in mode
        and "return" not in mode
        and "phase" not in mode
        and "hour" not in mode
        and "tibetan" not in mode
        and "ziwei" not in mode
        and "bazhai" not in mode
    ):
        actions.append({"mode": "transit_natal_aspects", "params": profile})
        rationale_parts.append("Added transit-to-natal aspects for live timing context.")

    return {
        "detected_mode": mode,
        "actions": actions,
        "rationale": " ".join(rationale_parts) or f"Single action for mode '{mode}'.",
    }


def _summarize_messages(messages: list[InteractMessage], max_chars: int = 8000) -> str:
    out = []
    total = 0
    for m in messages[::-1]:
        chunk = f"[{m.role}] {m.content}\n"
        if total + len(chunk) > max_chars:
            break
        out.append(chunk)
        total += len(chunk)
    return "".join(reversed(out))


@app.post("/interact", dependencies=[Depends(get_api_key)])
async def interact(request: InteractRequest, response: Response):
    """Chat-style poke/interaction endpoint.

    The host LLM (or any client) sends a natural-language question plus the
    user's birth profile. The endpoint:
      1. Detects the right engine mode(s) from the question
      2. Runs the deterministic engine for each action
      3. Returns structured chart data + a `grounding_packet` the model
         uses to interpret, plus a `mode_used` so the host knows what was
         actually computed.

    This is the endpoint to call when a user "pokes" the agent with a
    follow-up question during a session. The model never has to guess
    positions — it interprets this structured output."""
    # Session handling
    session_id = request.session_id or secrets.token_urlsafe(12)
    if request.profile is not None:
        with _session_lock:
            _profile_sessions[session_id] = request.profile.model_dump(exclude_none=True, exclude_unset=True)
    else:
        with _session_lock:
            stored = _profile_sessions.get(session_id)
        if stored is None:
            raise HTTPException(
                status_code=400,
                detail=(
                    "No profile in request and no prior session found. Pass `profile` on the first "
                    "call or set session_id after a profile-bearing call."
                ),
            )
        request.profile = BirthData(**stored)

    last_user_msg = next((m.content for m in reversed(request.messages) if m.role == "user"), "")
    if not last_user_msg:
        raise HTTPException(status_code=400, detail="At least one user message is required.")

    plan = _suggest_mode(last_user_msg, request.profile.model_dump(exclude_none=True))
    results = []
    errors = []
    for action in plan["actions"]:
        try:
            result = _run(_drop_default_hour(request.profile, {**action["params"], "mode": action["mode"]}))
            results.append({"mode": action["mode"], "ok": True, "data": result})
        except HTTPException as exc:
            errors.append({"mode": action["mode"], "error": exc.detail})
            results.append({"mode": action["mode"], "ok": False, "error": exc.detail})
        except Exception as exc:
            log.exception("interact action failed: %s", action["mode"])
            errors.append({"mode": action["mode"], "error": str(exc)})
            results.append({"mode": action["mode"], "ok": False, "error": str(exc)})

    response.headers.update(_billing_header("interact"))

    return {
        "session_id": session_id,
        "detected_mode": plan["detected_mode"],
        "rationale": plan["rationale"],
        "actions_run": [a["mode"] for a in plan["actions"]],
        "results": results,
        "errors": errors,
        "conversation_excerpt": _summarize_messages(request.messages),
        "grounding_packet": {
            "instruction": (
                "Interpret the structured chart data above. Do NOT invent positions, "
                "aspects, or houses. Use the references at /reference/{system} to ground "
                "your language. If a mode returned no usable data, say so honestly."
            ),
            "available_references": [
                "western",
                "western-timing",
                "vedic",
                "bazi",
                "tibetan",
                "ziwei",
                "fengshui",
                "qimen",
                "health",
                "synastry-and-timing",
                "consultation",
            ],
        },
    }


@app.delete("/interact/{session_id}", dependencies=[Depends(get_api_key)])
async def clear_interact_session(session_id: str):
    """Clear an interact session. GDPR-friendly."""
    with _session_lock:
        existed = _profile_sessions.pop(session_id, None)
    return {
        "status": "cleared" if existed else "no_such_session",
        "session_id": session_id,
    }


# ── MCP endpoints ────────────────────────────────────────────────────────────
_mcp_sse_app = _mcp_mod.mcp.sse_app()
app.mount("/mcp", _mcp_sse_app)
log.info("MCP SSE endpoint mounted at /mcp/sse")


@app.post("/streamable-mcp")
@app.options("/streamable-mcp")
async def mcp_streamable_http(request: Request):
    if request.method == "OPTIONS":
        return JSONResponse({"status": "ok"})
    try:
        body = await request.json()
    except Exception:
        return JSONResponse(
            {
                "jsonrpc": "2.0",
                "id": None,
                "error": {"code": -32700, "message": "Parse error"},
            },
            status_code=400,
        )
    method = body.get("method")
    req_id = body.get("id")
    if method == "initialize":
        return JSONResponse(
            {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "protocolVersion": "2024-11-05",
                    "capabilities": {
                        "tools": {"listChanged": False},
                    },
                    "serverInfo": {"name": "Sky Machine", "version": VERSION},
                },
            }
        )
    if method == "notifications/initialized":
        return Response(status_code=204)
    if method == "tools/list":
        _tool_defs = []
        for _t in _mcp_mod.mcp._tool_manager._tools.values():
            _tool_defs.append(
                {
                    "name": _t.name,
                    "description": _t.description,
                    "inputSchema": _t.parameters,
                }
            )
        return JSONResponse({"jsonrpc": "2.0", "id": req_id, "result": {"tools": _tool_defs}})
    return JSONResponse(
        {
            "jsonrpc": "2.0",
            "id": req_id,
            "error": {"code": -32601, "message": f"Unknown method: {method}"},
        },
        status_code=400,
    )


# ── Entrypoint ──────────────────────────────────────────────────────────────
def main() -> None:
    """Console entry point: serve on 0.0.0.0:$PORT (default 8000)."""
    import uvicorn

    port = int(os.getenv("PORT", "8000"))
    uvicorn.run(
        app,
        host="0.0.0.0",
        port=port,
        log_level=os.getenv("ASTRO_LOG_LEVEL", "info").lower(),
    )


if __name__ == "__main__":
    main()
