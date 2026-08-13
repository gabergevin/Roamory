from dataclasses import dataclass
import json, sqlite3
from functools import lru_cache
from pathlib import Path
from .clustering import haversine_km

@dataclass(frozen=True, slots=True)
class Place:
    city: str
    region: str
    country: str
    latitude: float
    longitude: float
    radius_km: float = 60.0
    population: int = 0

EUROPE_2025_GAZETTEER = (
    Place("Prague", "Prague", "Czechia", 50.0755, 14.4378, 45),
    Place("Český Krumlov", "South Bohemia", "Czechia", 48.8127, 14.3175, 35),
    Place("Mauthausen", "Upper Austria", "Austria", 48.2411, 14.5169, 35),
    Place("Vienna", "Vienna", "Austria", 48.2082, 16.3738, 50),
    Place("Budapest", "Central Hungary", "Hungary", 47.4979, 19.0402, 55),
    Place("Karpacz", "Lower Silesia", "Poland", 50.7767, 15.7559, 40),
    Place("Hřensko", "Ústí nad Labem", "Czechia", 50.8736, 14.2378, 35),
)
MONTREAL_GAZETTEER = (
    Place("Montreal", "Quebec", "Canada", 45.5019, -73.5674, 45),
    Place("Saint-Agathe-des-Monts", "Quebec", "Canada", 46.0473, -74.2817, 35),
    Place("Mont-Tremblant", "Quebec", "Canada", 46.1185, -74.5962, 35),
    Place("Saint-Sauveur", "Quebec", "Canada", 45.8954, -74.1591, 25),
)
GEOGRAPHIC_AREAS = (
    Place("Gulf of St. Lawrence", "Quebec", "Canada", 49.2817, -63.2364, 140),
)
DEFAULT_GAZETTEER = EUROPE_2025_GAZETTEER + MONTREAL_GAZETTEER + GEOGRAPHIC_AREAS

@lru_cache(maxsize=1)
def load_world_places() -> tuple[Place, ...]:
    """Load the bundled GeoNames cities15k extract without any network access."""
    root=Path(__file__).with_name("data")/"geonames"
    countries={}
    for line in (root/"countryInfo.txt").read_text(encoding="utf-8").splitlines():
        if line and not line.startswith("#"):
            fields=line.split("\t");countries[fields[0]]=fields[4]
    regions={}
    for line in (root/"admin1CodesASCII.txt").read_text(encoding="utf-8").splitlines():
        fields=line.split("\t");regions[fields[0]]=fields[1]
    places=[]
    for line in (root/"cities15000.txt").read_text(encoding="utf-8").splitlines():
        fields=line.split("\t");country_code=fields[8];country=countries.get(country_code,country_code)
        places.append(Place(fields[1],regions.get(f"{country_code}.{fields[10]}",country),country,float(fields[4]),float(fields[5]),80,int(fields[14] or 0)))
    return tuple(places)

def resolve_local(latitude: float, longitude: float, gazetteer=EUROPE_2025_GAZETTEER) -> Place | None:
    candidates = [(haversine_km(latitude, longitude, p.latitude, p.longitude), p) for p in gazetteer]
    nearby=[item for item in candidates if item[0]<=20]
    distance, place = max(nearby,key=lambda item:(item[1].population,-item[0])) if nearby else min(candidates, default=(float("inf"), None), key=lambda item: item[0])
    return place if place and distance <= place.radius_km else None

def load_cached_places(database: Path) -> tuple[Place, ...]:
    db=sqlite3.connect(database)
    try:
        try: rows=db.execute("SELECT latitude_rounded,longitude_rounded,response_json FROM reverse_geocode_cache WHERE provider='nominatim'").fetchall()
        except sqlite3.OperationalError: return ()
    finally: db.close()
    places=[]
    for latitude,longitude,raw in rows:
        address=json.loads(raw).get("address",{}); city=next((address.get(k) for k in ("city","town","village","municipality","county") if address.get(k)),None)
        region=next((address.get(k) for k in ("state","region","county") if address.get(k)),None); country=address.get("country")
        if city and country: places.append(Place(city,region or country,country,latitude,longitude,60))
    return tuple(places)

def search_places(database: Path, query: str, limit: int = 8) -> list[dict]:
    needle=query.strip().casefold()
    if len(needle)<2: return []
    unique={}
    for place in DEFAULT_GAZETTEER+load_cached_places(database)+load_world_places(): unique.setdefault((place.city.casefold(),place.region.casefold(),place.country.casefold()),place)
    ranked=[]
    for place in unique.values():
        text=f"{place.city} {place.region} {place.country}".casefold()
        if needle in text: ranked.append((0 if place.city.casefold().startswith(needle) else 1 if needle in place.city.casefold() else 2,place.city.casefold(),place))
    return [{"city":p.city,"region":p.region,"country":p.country,"latitude":p.latitude,"longitude":p.longitude,"display_name":f"{p.city}, {p.region}, {p.country}","source":"offline_cache"} for _,_,p in sorted(ranked)[:limit]]
