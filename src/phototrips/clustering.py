from __future__ import annotations
import math
from dataclasses import dataclass, field
from datetime import datetime
from typing import Iterable

@dataclass(frozen=True, slots=True)
class KnownPlace:
    name: str
    latitude: float
    longitude: float
    radius_km: float
    category: str
    region: str | None = None
    country: str | None = None
    force_trip: bool = False

@dataclass(frozen=True, slots=True)
class LocatedAsset:
    asset_id: int
    captured_at: datetime
    latitude: float
    longitude: float
    country: str | None = None
    region: str | None = None
    city: str | None = None

@dataclass(slots=True)
class Stay:
    assets: list[LocatedAsset]
    latitude: float
    longitude: float
    country: str | None
    region: str | None
    city: str | None
    known_place: KnownPlace | None
    confidence: float
    evidence: list[str] = field(default_factory=list)
    @property
    def start(self): return self.assets[0].captured_at
    @property
    def end(self): return self.assets[-1].captured_at

@dataclass(slots=True)
class EventProposal:
    event_type: str
    proposed_name: str
    start: datetime
    end: datetime
    confidence: float
    evidence: list[str]
    asset_ids: list[int]
    country: str | None = None
    region: str | None = None
    city: str | None = None
    children: list["EventProposal"] = field(default_factory=list)

@dataclass(frozen=True, slots=True)
class ClusteringConfig:
    home: KnownPlace
    known_places: tuple[KnownPlace, ...] = ()
    stay_radius_km: float = 35.0
    stay_gap_hours: float = 30.0
    burst_gap_minutes: float = 10.0
    burst_radius_km: float = 0.25
    regional_merge_km: float = 75.0
    preferred_regions: tuple[str, ...] = ("Laurentides",)
    trip_gap_hours: float = 168.0

def haversine_km(a_lat, a_lon, b_lat, b_lon):
    radius = 6371.0088; p1, p2 = math.radians(a_lat), math.radians(b_lat); dp = p2-p1; dl = math.radians(b_lon-a_lon)
    value = math.sin(dp/2)**2 + math.cos(p1)*math.cos(p2)*math.sin(dl/2)**2
    return 2 * radius * math.asin(math.sqrt(value))

def _known(asset: LocatedAsset, config: ClusteringConfig) -> KnownPlace | None:
    matches = [(haversine_km(asset.latitude, asset.longitude, p.latitude, p.longitude), p) for p in (config.home, *config.known_places)]
    eligible = [(distance, place) for distance, place in matches if distance <= place.radius_km]
    return min(eligible, default=(0, None), key=lambda item: item[0])[1]

def _same_stay(previous: LocatedAsset, current: LocatedAsset, config: ClusteringConfig) -> bool:
    gap = (current.captured_at - previous.captured_at).total_seconds() / 3600
    if gap > config.stay_gap_hours: return False
    p_place, c_place = _known(previous, config), _known(current, config)
    if p_place and p_place.force_trip and p_place.region == current.region and current.region in config.preferred_regions:
        return haversine_km(previous.latitude, previous.longitude, current.latitude, current.longitude) <= config.regional_merge_km
    if c_place and c_place.force_trip and c_place.region == previous.region and previous.region in config.preferred_regions:
        return haversine_km(previous.latitude, previous.longitude, current.latitude, current.longitude) <= config.regional_merge_km
    if p_place or c_place: return p_place == c_place and p_place is not None
    if previous.region and previous.region == current.region and previous.region in config.preferred_regions:
        return haversine_km(previous.latitude, previous.longitude, current.latitude, current.longitude) <= config.regional_merge_km
    if previous.city and current.city: return previous.city == current.city and previous.country == current.country
    return haversine_km(previous.latitude, previous.longitude, current.latitude, current.longitude) <= config.stay_radius_km

def detect_stays(assets: Iterable[LocatedAsset], config: ClusteringConfig) -> list[Stay]:
    ordered = sorted(assets, key=lambda asset: (asset.captured_at, asset.asset_id)); bursts: list[list[LocatedAsset]] = []
    for asset in ordered:
        close_burst = bursts and (asset.captured_at-bursts[-1][-1].captured_at).total_seconds()/60 <= config.burst_gap_minutes and haversine_km(bursts[-1][-1].latitude, bursts[-1][-1].longitude, asset.latitude, asset.longitude) <= config.burst_radius_km
        if close_burst: bursts[-1].append(asset)
        else: bursts.append([asset])
    grouped_bursts: list[list[list[LocatedAsset]]] = []
    for burst in bursts:
        if not grouped_bursts or not _same_stay(grouped_bursts[-1][-1][-1], burst[0], config): grouped_bursts.append([burst])
        else: grouped_bursts[-1].append(burst)
    stays = []
    for burst_group in grouped_bursts:
        group = [asset for burst in burst_group for asset in burst]
        place = _known(group[len(group)//2], config); countries = [a.country for a in group if a.country]; regions = [a.region for a in group if a.region]; cities = [a.city for a in group if a.city]
        country = place.country if place and place.country else (max(set(countries), key=countries.count) if countries else None)
        region = place.region if place and place.region else (max(set(regions), key=regions.count) if regions else None)
        distinct_cities = set(cities); city = place.name if place else (None if region in config.preferred_regions and len(distinct_cities) > 1 else (max(distinct_cities, key=cities.count) if cities else None))
        confidence = 0.98 if place else (0.94 if city and country else 0.75)
        burst_centroids = [(sum(a.latitude for a in burst)/len(burst), sum(a.longitude for a in burst)/len(burst)) for burst in burst_group]
        evidence = [f"{len(group)} chronological GPS asset(s) aggregated into {len(burst_group)} anchor burst(s)", f"centroid continuity within {config.stay_radius_km:g} km"]
        if place: evidence.append(f"inside configured {place.category} place: {place.name}")
        elif city: evidence.append(f"consistent normalized locality: {city}")
        elif region in config.preferred_regions: evidence.append(f"merged nearby localities in preferred region: {region}")
        stays.append(Stay(group, sum(p[0] for p in burst_centroids)/len(burst_centroids), sum(p[1] for p in burst_centroids)/len(burst_centroids), country, region, city, place, confidence, evidence))
    return stays

def _stay_event(stay: Stay) -> EventProposal:
    name = stay.known_place.region if stay.known_place and stay.known_place.force_trip and stay.known_place.region else (stay.city or stay.region or stay.country or f"Location {stay.latitude:.2f}, {stay.longitude:.2f}")
    return EventProposal("city_stay", name, stay.start, stay.end, stay.confidence, list(stay.evidence), [a.asset_id for a in stay.assets], stay.country, stay.region, stay.city)

def _trip(stays: list[Stay], dominant_destination: str | None = None) -> EventProposal:
    countries = list(dict.fromkeys(s.country for s in stays if s.country)); all_assets = [a.asset_id for s in stays for a in s.assets]
    forced = next((s.known_place for s in stays if s.known_place and s.known_place.force_trip), None)
    stay_events = [_stay_event(stay) for stay in stays]
    for event in stay_events:
        if len(event.asset_ids) == 1 and sum(other.proposed_name == event.proposed_name for other in stay_events) > 1:
            event.event_type = "travel_leg"; event.evidence.append("single GPS observation duplicates another stay; retained internally but omitted from folder hierarchy")
    meaningful_events = [event for event in stay_events if event.event_type != "travel_leg"]
    if not meaningful_events: name, children = stay_events[0].proposed_name, []
    elif forced: name, children = forced.region or forced.name, meaningful_events if len(meaningful_events) > 1 else []
    elif dominant_destination:
        name=dominant_destination;children=meaningful_events if len(meaningful_events)>1 else []
    elif len(countries) > 1:
        name = dominant_destination or " & ".join(countries); children = []
        for country in countries:
            members = [event for event in meaningful_events if event.country == country]; ids = [i for event in members for i in event.asset_ids]
            if not members: continue
            children.append(EventProposal("country_segment", country, members[0].start, members[-1].end, min(e.confidence for e in members), [f"country segment contains {len(members)} stay(s)"], ids, country=country, children=members))
    else:
        distinct = list(dict.fromkeys(event.proposed_name for event in meaningful_events)); name = countries[0] if len(distinct) > 1 and countries else distinct[0]; children = meaningful_events if len(distinct) > 1 else []
    confidence = min(s.confidence for s in stays)
    evidence = ["bounded by configured Home observations or library edge", f"continuous away-from-home sequence containing {len(stays)} stay(s)"]
    if forced: evidence.append(f"configured recurring destination is always a trip: {forced.name}")
    if len(countries) > 1: evidence.append(f"cross-country travel: {', '.join(countries)}")
    if dominant_destination: evidence.append(f"split into a dominant destination phase: at least 7 observed days in {dominant_destination}")
    return EventProposal("travel_episode", name, stays[0].start, stays[-1].end, confidence, evidence, all_assets, country=dominant_destination if dominant_destination else None, children=children)

def _destination_phases(stays: list[Stay], minimum_days: float = 7.0) -> list[tuple[list[Stay], str | None]]:
    """Split long away episodes when two countries are substantial destinations.

    Brief airport/border observations stay attached to the closest substantial
    destination. A multi-country tour with no two week-scale residence blocks
    remains one trip.
    """
    seconds={}
    for stay in stays:
        if stay.country: seconds[stay.country]=seconds.get(stay.country,0)+(stay.end-stay.start).total_seconds()
    anchors=[country for country,total in seconds.items() if total>=minimum_days*86400]
    ordered=[]
    for country in anchors:
        index=next((i for i,stay in enumerate(stays) if stay.country==country),None)
        if index is not None: ordered.append((index,country))
    ordered.sort()
    if len(ordered)<2:return [(stays,None)]
    groups=[]
    for position,(anchor_index,country) in enumerate(ordered):
        left=0 if position==0 else (ordered[position-1][0]+anchor_index+1)//2
        right=len(stays) if position==len(ordered)-1 else (anchor_index+ordered[position+1][0]+1)//2
        groups.append((stays[left:right],country))
    return [(group,country) for group,country in groups if group]

def propose_trips_from_stays(stays: list[Stay], config: ClusteringConfig) -> list[EventProposal]:
    trips, current = [], []
    for stay in stays:
        is_home = stay.known_place == config.home
        if is_home:
            if current:
                trips.extend(_trip(group,destination) for group,destination in _destination_phases(current)); current = []
        else:
            if current and (stay.start-current[-1].end).total_seconds()/3600 > config.trip_gap_hours:
                trips.extend(_trip(group,destination) for group,destination in _destination_phases(current)); current = []
            current.append(stay)
    if current: trips.extend(_trip(group,destination) for group,destination in _destination_phases(current))
    return trips

def propose_trips(assets: Iterable[LocatedAsset], config: ClusteringConfig) -> list[EventProposal]:
    return propose_trips_from_stays(detect_stays(assets, config), config)

def default_montreal_config() -> ClusteringConfig:
    home = KnownPlace("Montréal", 45.5019, -73.5674, 30, "home", "Montréal", "Canada")
    parents = KnownPlace("Saint-Agathe-des-Monts", 46.0500, -74.2820, 18, "parents", "Laurentides", "Canada", True)
    return ClusteringConfig(home, (parents,))

def proposal_to_dict(event: EventProposal) -> dict:
    return {"event_type": event.event_type, "proposed_name": event.proposed_name, "start": event.start.isoformat(), "end": event.end.isoformat(), "confidence": round(event.confidence, 3), "evidence": event.evidence, "asset_ids": event.asset_ids, "country": event.country, "region": event.region, "city": event.city, "children": [proposal_to_dict(child) for child in event.children]}
