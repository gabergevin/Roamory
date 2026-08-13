from __future__ import annotations
import json, sqlite3, time
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request, urlopen

@dataclass(frozen=True, slots=True)
class GeocodeResult:
    latitude: float
    longitude: float
    city: str | None
    region: str | None
    country: str | None
    display_name: str
    raw: dict

class NominatimGeocoder:
    def __init__(self, database: Path, user_agent="PhotoTrips-development/0.1 (local reverse-geocode evaluation)", delay_seconds=1.1, opener=urlopen):
        self.database = database; self.user_agent = user_agent; self.delay_seconds = delay_seconds; self.opener = opener
        db=sqlite3.connect(database)
        try: db.execute("CREATE TABLE IF NOT EXISTS reverse_geocode_cache (provider TEXT NOT NULL, latitude_rounded REAL NOT NULL, longitude_rounded REAL NOT NULL, response_json TEXT NOT NULL, fetched_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP, PRIMARY KEY(provider,latitude_rounded,longitude_rounded))"); db.commit()
        finally: db.close()
    @staticmethod
    def rounded(latitude, longitude): return round(latitude, 3), round(longitude, 3)
    def reverse(self, latitude, longitude):
        lat, lon = self.rounded(latitude, longitude)
        db=sqlite3.connect(self.database)
        try: row = db.execute("SELECT response_json FROM reverse_geocode_cache WHERE provider='nominatim' AND latitude_rounded=? AND longitude_rounded=?", (lat,lon)).fetchone()
        finally: db.close()
        if row: return self._parse(lat,lon,json.loads(row[0])), True
        query = urlencode({"lat":lat,"lon":lon,"format":"jsonv2","addressdetails":1,"zoom":10,"accept-language":"en"})
        request = Request(f"https://nominatim.openstreetmap.org/reverse?{query}", headers={"User-Agent":self.user_agent,"Accept":"application/json"})
        with self.opener(request, timeout=30) as response: payload=json.load(response)
        db=sqlite3.connect(self.database)
        try: db.execute("INSERT OR REPLACE INTO reverse_geocode_cache(provider,latitude_rounded,longitude_rounded,response_json) VALUES ('nominatim',?,?,?)", (lat,lon,json.dumps(payload,ensure_ascii=False))); db.commit()
        finally: db.close()
        if self.delay_seconds: time.sleep(self.delay_seconds)
        return self._parse(lat,lon,payload), False
    @staticmethod
    def _parse(lat,lon,payload):
        address=payload.get("address",{}); city=next((address.get(key) for key in ("city","town","village","municipality","county") if address.get(key)),None); region=next((address.get(key) for key in ("state","region","county") if address.get(key)),None)
        return GeocodeResult(lat,lon,city,region,address.get("country"),payload.get("display_name",f"{lat},{lon}"),payload)

def geocode_points(database: Path, points):
    geocoder=NominatimGeocoder(database); results=[]; network=0
    for latitude,longitude in points:
        result,cached=geocoder.reverse(latitude,longitude); network+=not cached
        results.append({"latitude":result.latitude,"longitude":result.longitude,"city":result.city,"region":result.region,"country":result.country,"display_name":result.display_name,"cached":cached})
    return {"point_count":len(results),"network_request_count":network,"results":results}
