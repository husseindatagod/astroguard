from fastapi import APIRouter
from data.space_weather import space_weather_client

router = APIRouter()


@router.get("/current")
async def current_solar_conditions():
    """Real-time solar weather conditions from NOAA."""
    data = await space_weather_client.get_all_current()
    return data


@router.get("/kp")
async def kp_index():
    return await space_weather_client.get_kp_index()


@router.get("/flares")
async def xray_flux():
    return await space_weather_client.get_xray_flux()


@router.get("/wind")
async def solar_wind():
    return await space_weather_client.get_solar_wind()


@router.get("/alerts")
async def alerts():
    return await space_weather_client.get_alerts()


@router.get("/cme")
async def cme_events():
    return await space_weather_client.get_cme_events()
