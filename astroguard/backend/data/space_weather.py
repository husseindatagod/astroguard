"""
Real-time space weather data ingestion from NOAA and NASA DONKI APIs.
All endpoints are free and public — no auth required for NOAA.
"""
import httpx
import asyncio
from datetime import datetime, timedelta
from typing import Any
import structlog
from core.config import settings

logger = structlog.get_logger()


class SpaceWeatherClient:
    def __init__(self):
        self.noaa = settings.noaa_base_url
        self.donki = settings.nasa_donki_url
        self.nasa_key = settings.nasa_api_key

    async def get_solar_wind(self) -> dict[str, Any]:
        """NOAA real-time solar wind plasma (ACE/DSCOVR satellite)."""
        url = f"{self.noaa}/products/solar-wind/plasma-7-day.json"
        async with httpx.AsyncClient(timeout=15) as client:
            r = await client.get(url)
            r.raise_for_status()
            data = r.json()
            # Last entry is most recent
            latest = data[-1] if data else {}
            return {
                "density": float(latest.get("density", 0) or 0),
                "speed": float(latest.get("speed", 0) or 0),
                "temperature": float(latest.get("temperature", 0) or 0),
                "timestamp": latest.get("time_tag", ""),
                "raw_series": data[-48:],  # Last 48 data points (6 hrs @ 5min)
            }

    async def get_magnetic_field(self) -> dict[str, Any]:
        """NOAA interplanetary magnetic field (Bz component)."""
        url = f"{self.noaa}/products/solar-wind/mag-7-day.json"
        async with httpx.AsyncClient(timeout=15) as client:
            r = await client.get(url)
            r.raise_for_status()
            data = r.json()
            latest = data[-1] if data else {}
            return {
                "bz": float(latest.get("bz_gsm", 0) or 0),
                "bt": float(latest.get("bt", 0) or 0),
                "bx": float(latest.get("bx_gsm", 0) or 0),
                "by": float(latest.get("by_gsm", 0) or 0),
                "timestamp": latest.get("time_tag", ""),
                "raw_series": data[-48:],
            }

    async def get_kp_index(self) -> dict[str, Any]:
        """NOAA 3-day Kp index (geomagnetic activity)."""
        url = f"{self.noaa}/products/noaa-planetary-k-index.json"
        async with httpx.AsyncClient(timeout=15) as client:
            r = await client.get(url)
            r.raise_for_status()
            data = r.json()
            # Skip header row
            entries = [e for e in data if e[0] != "time_tag"]
            latest = entries[-1] if entries else []
            kp_val = float(latest[1]) if len(latest) > 1 else 0.0
            return {
                "kp": kp_val,
                "kp_fraction": float(latest[2]) if len(latest) > 2 else kp_val,
                "timestamp": latest[0] if latest else "",
                "status": _kp_to_status(kp_val),
                "series": entries[-16:],  # Last 2 days
            }

    async def get_xray_flux(self) -> dict[str, Any]:
        """NOAA X-ray flux for solar flare detection (GOES satellite)."""
        url = f"{self.noaa}/json/goes/primary/xrays-7-day.json"
        async with httpx.AsyncClient(timeout=15) as client:
            r = await client.get(url)
            r.raise_for_status()
            data = r.json()
            latest = data[-1] if data else {}
            flux = float(latest.get("flux", 0) or 0)
            return {
                "flux": flux,
                "flare_class": _flux_to_class(flux),
                "timestamp": latest.get("time_tag", ""),
                "series": data[-288:],  # Last 24hrs at 5min resolution
            }

    async def get_alerts(self) -> list[dict]:
        """NOAA active space weather alerts and watches."""
        url = f"{self.noaa}/products/alerts.json"
        async with httpx.AsyncClient(timeout=15) as client:
            r = await client.get(url)
            r.raise_for_status()
            data = r.json()
            return [
                {
                    "product_id": a.get("product_id", ""),
                    "issue_time": a.get("issue_time", ""),
                    "message": a.get("message", ""),
                    "severity": _parse_alert_severity(a.get("message", "")),
                }
                for a in (data if isinstance(data, list) else [])
            ][:10]  # Top 10 most recent

    async def get_cme_events(self) -> list[dict]:
        """NASA DONKI Coronal Mass Ejection events (last 7 days)."""
        start = (datetime.utcnow() - timedelta(days=7)).strftime("%Y-%m-%d")
        end = datetime.utcnow().strftime("%Y-%m-%d")
        url = f"{self.donki}/CME?startDate={start}&endDate={end}&api_key={self.nasa_key}"
        try:
            async with httpx.AsyncClient(timeout=15) as client:
                r = await client.get(url)
                r.raise_for_status()
                data = r.json() or []
                return [
                    {
                        "activity_id": c.get("activityID", ""),
                        "start_time": c.get("startTime", ""),
                        "note": c.get("note", ""),
                        "source_location": c.get("sourceLocation", ""),
                        "speed_km_s": _extract_cme_speed(c),
                        "type": c.get("cmeAnalyses", [{}])[0].get("type", "S") if c.get("cmeAnalyses") else "S",
                    }
                    for c in data
                ]
        except Exception as e:
            logger.warning("cme_fetch_failed", error=str(e))
            return []

    async def get_geomagnetic_forecast(self) -> dict[str, Any]:
        """NOAA 3-day geomagnetic activity forecast."""
        url = f"{self.noaa}/products/noaa-geomagnetic-forecast.json"
        try:
            async with httpx.AsyncClient(timeout=15) as client:
                r = await client.get(url)
                r.raise_for_status()
                return r.json()
        except Exception:
            return {}

    async def get_all_current(self) -> dict[str, Any]:
        """Fetch all current space weather data concurrently."""
        results = await asyncio.gather(
            self.get_solar_wind(),
            self.get_magnetic_field(),
            self.get_kp_index(),
            self.get_xray_flux(),
            self.get_alerts(),
            self.get_cme_events(),
            return_exceptions=True,
        )
        keys = ["solar_wind", "magnetic_field", "kp_index", "xray_flux", "alerts", "cme_events"]
        out = {}
        for k, v in zip(keys, results):
            if isinstance(v, Exception):
                logger.error("fetch_error", key=k, error=str(v))
                out[k] = {} if k != "alerts" and k != "cme_events" else []
            else:
                out[k] = v
        out["fetched_at"] = datetime.utcnow().isoformat()
        return out


# ─── helpers ─────────────────────────────────────────────────────────────────

def _kp_to_status(kp: float) -> str:
    if kp < 4: return "quiet"
    if kp < 5: return "unsettled"
    if kp < 6: return "active"
    if kp < 7: return "minor_storm"
    if kp < 8: return "moderate_storm"
    if kp < 9: return "strong_storm"
    return "extreme_storm"


def _flux_to_class(flux: float) -> str:
    if flux < 1e-7: return "A"
    if flux < 1e-6: return "B"
    if flux < 1e-5: return "C"
    if flux < 1e-4: return "M"
    return "X"


def _parse_alert_severity(message: str) -> str:
    msg = message.upper()
    if "EXTREME" in msg or "X5" in msg or "G5" in msg: return "extreme"
    if "SEVERE" in msg or "G4" in msg or "S4" in msg: return "high"
    if "STRONG" in msg or "G3" in msg or "S3" in msg: return "moderate"
    if "MODERATE" in msg or "G2" in msg: return "moderate"
    return "low"


def _extract_cme_speed(cme: dict) -> float:
    analyses = cme.get("cmeAnalyses", [])
    if analyses:
        return float(analyses[0].get("speed", 0) or 0)
    return 0.0


space_weather_client = SpaceWeatherClient()
