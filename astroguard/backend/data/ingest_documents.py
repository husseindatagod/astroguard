"""
Seeds the RAG knowledge base with curated space weather and satellite operations documents.
Run once: python -m data.ingest_documents
"""
import asyncio
from core.database import AsyncSessionLocal, init_db
from core.rag import add_document

DOCUMENTS = [
    {
        "title": "Solar Flare Classification and Satellite Impact Guide",
        "source": "NOAA/SWPC",
        "doc_type": "manual",
        "content": """Solar flares are classified by peak X-ray flux measured by GOES satellites.
A-class flares: < 10^-7 W/m² — background level, no operational impact.
B-class flares: 10^-7 to 10^-6 W/m² — minor, negligible satellite effects.
C-class flares: 10^-6 to 10^-5 W/m² — small impact, possible weak radio blackouts on sunlit hemisphere.
M-class flares: 10^-5 to 10^-4 W/m² — medium, can cause brief radio blackouts and increase radiation dose.
X-class flares: > 10^-4 W/m² — extreme, causes strong radio blackouts, satellite orientation errors, increased drag in LEO.

X-class subclassification: X1 through X10+. X10 is 10x stronger than X1.
Notable events: X28 flare in November 2003, the strongest ever recorded, saturated GOES instruments.

LEO satellites at 400–800 km altitude experience the most severe drag increases during X-class events due to thermosphere heating. A strong X flare can increase atmospheric density at 400 km by 2-3 orders of magnitude within hours, significantly increasing orbital decay rates.

Solar proton events (SPEs) associated with X-class flares and CMEs can deposit radiation doses that cause single-event upsets (SEUs) in electronics, particularly in polar-orbiting spacecraft at inclinations > 60°.""",
    },
    {
        "title": "Geomagnetic Storm Effects on Satellite Operations",
        "source": "ESA Space Weather Service",
        "doc_type": "manual",
        "content": """Geomagnetic storms are classified by the planetary K-index (Kp):
- G1 (Kp=5): Minor storm. Weak power grid fluctuations, minor satellite orientation errors.
- G2 (Kp=6): Moderate storm. High-latitude power problems, satellite drag noticeable in LEO.
- G3 (Kp=7): Strong storm. Intermittent satellite navigation problems, surface charging begins.
- G4 (Kp=8): Severe storm. Satellite navigation degraded for hours, possible loss of tracking. Induced currents damage spacecraft solar arrays.
- G5 (Kp=9): Extreme storm. Widespread satellite navigation and communication failure. GPS position errors up to 15 meters. Extreme satellite drag at LEO altitudes.

The Dst index (disturbance storm time) measures the ring current injection. Values below -100 nT indicate severe storms; below -200 nT are extreme events.

Surface charging: During G3+ storms, spacecraft surfaces can accumulate differential charges of kilovolts, causing electrostatic discharge (ESD) events that damage electronics or cause attitude control errors.

GEO satellites are particularly vulnerable to deep dielectric charging during sustained energetic electron events following the main phase of geomagnetic storms. The recovery phase (24-72 hours post-storm) often has the highest relativistic electron flux.""",
    },
    {
        "title": "Coronal Mass Ejection Transit Times and Impact Assessment",
        "source": "NASA CCMC",
        "doc_type": "manual",
        "content": """Coronal Mass Ejections (CMEs) are magnetized plasma clouds ejected from the solar corona.

Transit times to Earth depend on speed:
- Slow CME (< 400 km/s): 3–5 days transit time
- Moderate CME (400–800 km/s): 2–3 days transit time
- Fast CME (800–1500 km/s): 1–2 days transit time
- Extreme CME (> 2000 km/s): < 20 hours (rare; Carrington-class events)

Impact severity factors:
1. Speed: Higher speed → stronger shock → larger Kp index
2. Bz orientation: Southward Bz (negative) connects to Earth's magnetosphere, causing geomagnetic storms. Northward Bz has little effect.
3. CME type: Halo CMEs (full-disk on coronagraph) indicate Earth-directed events.

Halo or partial-halo CMEs with speeds > 800 km/s and negative Bz have historically produced G3+ storms.

Forecast uncertainty: CME Bz orientation cannot be reliably predicted until the cloud passes the L1 Lagrange point (DSCOVR satellite), approximately 15–60 minutes before Earth arrival. This is the primary limitation of space weather forecasting.

Historical benchmark events: March 1989 storm (Kp=9, Quebec blackout), Halloween 2003 storms, September 2017 X9.3 flare with associated CME caused GPS positioning errors across the dayside ionosphere.""",
    },
    {
        "title": "Low Earth Orbit Atmospheric Drag During Solar Activity",
        "source": "NASA Goddard Space Flight Center",
        "doc_type": "manual",
        "content": """Atmospheric drag in LEO is strongly modulated by solar activity through EUV heating of the upper atmosphere.

Solar EUV flux increases the thermosphere temperature and expands the atmosphere upward. This directly increases atmospheric density at orbital altitudes.

F10.7 index (a proxy for solar EUV flux, measured in solar flux units, SFU):
- F10.7 = 70 SFU: Solar minimum conditions
- F10.7 = 150 SFU: Moderate solar activity
- F10.7 = 200+ SFU: High solar activity
- F10.7 = 300+ SFU: Extreme solar activity

Drag force: F = 0.5 × Cd × A × ρ × v²
At 400 km altitude, density during solar maximum can be 10-100x higher than solar minimum.

ISS orbit: Requires regular reboost maneuvers; frequency doubles during solar maximum.
Starlink constellation (550 km): SpaceX lost ~40 satellites in February 2022 due to a geomagnetic storm increasing drag following a CME impact within 24 hours of launch.

For mission planning: satellites at < 600 km with area-to-mass ratio > 0.01 m²/kg should plan for 30-50% orbital lifetime reduction during solar maximum. Geomagnetic storms add impulsive drag events lasting 6-48 hours on top of the secular solar activity background.""",
    },
    {
        "title": "GPS and Navigation System Degradation from Ionospheric Scintillation",
        "source": "USCG Navigation Center / NOAA",
        "doc_type": "manual",
        "content": """Space weather causes GPS degradation through two primary mechanisms:

1. Ionospheric Scintillation:
Rapid fluctuations in signal amplitude and phase caused by irregularities in the ionosphere.
Peak occurrence: equatorial regions (±20° magnetic latitude) after sunset, and high latitudes during geomagnetic storms.
Severity scale: S1 (minor) through S5 (extreme).
S4 index > 0.5 indicates strong scintillation; GPS receivers may lose lock.

2. Total Electron Content (TEC) gradients:
Solar flares produce sudden increases in EUV/X-ray ionization on the sunlit hemisphere (Solar Flare Radio Blackouts, R-scale).
R1 (M1-class flare): Minor degradation, 15 min
R2 (M5): Moderate, 30 min
R3 (X1): Strong, 1 hour
R4 (X10): Severe, 2-3 hours
R5 (X20+): Extreme, hours to days

During G4-G5 geomagnetic storms, GPS positioning errors at mid-latitudes have reached 15-50 meters for single-frequency receivers. Dual-frequency receivers are more resilient but not immune.

Satellite navigation systems (GPS, GLONASS, Galileo) upload updated ionospheric correction models every 2 hours under normal conditions; during storms, corrections lag reality, increasing position error.""",
    },
    {
        "title": "Satellite Power System and Solar Array Vulnerability Assessment",
        "source": "Aerospace Corporation",
        "doc_type": "manual",
        "content": """Solar arrays and spacecraft power systems face multiple space weather threats:

1. Radiation Damage to Solar Cells:
Total Ionizing Dose (TID) from trapped radiation belt protons and electrons degrades solar cell efficiency.
GEO satellites: Receive ~5-10 krad/year. After 15 years, solar cells may be at 70-80% of beginning-of-life power.
During solar proton events (SPEs): acute dose rates can reach 10-100 krad/hour. SPEs are associated with fast CMEs and X-class flares.
MEO orbits (navigation satellite altitude, 20,000 km): Highest trapped radiation environment; solar cells degrade 2-3x faster than GEO.

2. Single Event Effects (SEEs):
High-energy particles cause bit flips (SEUs), latch-up (SEL), and burnout (SEB) in electronics.
Power system components are particularly vulnerable: power conditioning units, battery charge controllers.
CMOS devices are most sensitive; radiation-hardened components have 10-100x better tolerance.

3. Electrostatic Discharge (ESD):
Deep dielectric charging from MeV electrons (2-5 day enhancement following geomagnetic storms).
GEO belt: Most severe. Electrons with E > 2 MeV penetrate spacecraft shielding and charge internal dielectrics.
Mitigation: avoid turning on new circuits during electron flux enhancements; monitor internal charging monitors.""",
    },
    {
        "title": "Spacecraft Communications Interference from Solar Radio Bursts",
        "source": "NOAA Space Weather Prediction Center",
        "doc_type": "manual",
        "content": """Solar radio bursts can directly interfere with spacecraft command uplink and downlink frequencies.

Type II radio burst: Shock-associated, slowly drifting, frequency 1-500 MHz. Warn of approaching CME shocks.
Type III radio burst: Electron beam-associated, fast drift, broad frequency range. Accompany flares.
Type IV radio burst: Post-flare, broadband, can last hours. Most operationally disruptive.

GPS L1 (1575.42 MHz) and L2 (1227.60 MHz) are vulnerable to solar radio noise.
Events above 10,000 SFU at L-band can completely block GPS signal acquisition for 10-30 minutes.
S-band uplinks (2-4 GHz) used for satellite command: vulnerable to Type IV bursts above 100,000 SFU.

Satellite operators should pre-plan command-free windows during active flare periods.
Frequency diversity and spread-spectrum modulation provide some mitigation.

Solar noise storms (Type I): Long-duration emission from active regions. Can persist for days.
Impact: Increased noise floor reduces link margin; may require higher transmit power or lower data rates.""",
    },
    {
        "title": "Historical Space Weather Events and Operational Lessons Learned",
        "source": "ESA / NASA Joint Workshop Proceedings",
        "doc_type": "event",
        "content": """Key historical space weather events and their operational impacts:

MARCH 1989 GEOMAGNETIC STORM (Kp=9):
- Hydro-Quebec power grid collapsed for 9 hours.
- Several satellites lost attitude control due to torquer saturation.
- GOES-7 lost 50% of solar cell capacity permanently.
- Navigation satellite timing errors disrupted US Navy operations.

HALLOWEEN STORMS (October-November 2003):
- X17 and X28 flares produced R4-R5 radio blackouts.
- Nozomi Mars spacecraft permanently disabled by solar proton event.
- 28 satellites reported anomalies; ADEOS-2 lost permanently.
- Increased drag at LEO caused station-keeping issues for hundreds of satellites.

JULY 2012 CARRINGTON-CLASS CME (Missed Earth):
- Estimated Kp would have been 9+ if Earth-directed.
- Estimated economic damage $0.6-2.6 trillion if it had hit.
- Fastest solar wind speed ever recorded at L1: 3100 km/s.

FEBRUARY 2022 GEOMAGNETIC STORM:
- Followed X-class solar flare by 2 days.
- SpaceX lost 40 of 49 newly launched Starlink satellites due to atmospheric drag increase.
- Storm occurred just 24 hours after launch, before satellites could raise orbit.

SEPTEMBER 2017 EVENTS:
- X9.3 flare (largest of Cycle 24) caused R3 radio blackout.
- GPS positioning errors exceeded 5 meters across dayside.
- Ground-based HF communications disrupted across polar regions for 8 hours.""",
    },
]


async def seed():
    await init_db()
    async with AsyncSessionLocal() as db:
        for doc in DOCUMENTS:
            await add_document(
                db=db,
                title=doc["title"],
                content=doc["content"],
                source=doc["source"],
                doc_type=doc["doc_type"],
            )
            print(f"  ✓ {doc['title'][:60]}")
    print(f"\nSeeded {len(DOCUMENTS)} documents into knowledge base.")


if __name__ == "__main__":
    asyncio.run(seed())
