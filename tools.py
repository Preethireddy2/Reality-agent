"""
tools.py
--------
All 'tools' the agent can invoke natively via Gemini function calling.
Data note: property listings and neighbourhood data are MOCKED (data/*.json).
"""

import os
import json

DATA_DIR = os.path.join(os.path.dirname(__file__), "data")

def load_json_file(filename: str):
    path = os.path.join(DATA_DIR, filename)
    if os.path.exists(path):
        with open(path, "r") as f:
            return json.load(f)
    return {}

# Load static data files securely
PROPERTIES = load_json_file("properties.json")
NEIGHBORHOODS = load_json_file("neighborhoods.json")


# ---------------------------------------------------------------------------
# Tool 1: search_properties
# ---------------------------------------------------------------------------
def search_properties(max_budget_lakh: float = None, min_budget_lakh: float = None, bhk: int = None, locality: str = None) -> str:
    """Queries the listings database for properties matching specific financial and layout constraints.
    
    Args:
        max_budget_lakh: The maximum budget for the property in INR Lakhs.
        min_budget_lakh: The minimum budget for the property in INR Lakhs.
        bhk: The specific number of bedrooms/BHK configuration required (e.g., 2 or 3).
        locality: Optional string filter to look for a specific neighborhood name.
    """
    results = PROPERTIES
    
    if locality and locality.lower() in ["bangalore", "bengaluru", "city"]:
        locality = None

    try:
        if bhk:
            results = [p for p in results if p.get("bhk") is not None and int(p.get("bhk")) == int(bhk)]
        if max_budget_lakh:
            results = [p for p in results if p.get("price_lakh") is not None and float(p.get("price_lakh")) <= float(max_budget_lakh)]
        if min_budget_lakh:
            results = [p for p in results if p.get("price_lakh") is not None and float(p.get("price_lakh")) >= float(min_budget_lakh)]
        if locality:
            results = [p for p in results if locality.lower() in p.get("locality", "").lower()]
            
        if len(results) == 0 and locality:
            results = PROPERTIES
            if bhk:
                results = [p for p in results if p.get("bhk") is not None and int(p.get("bhk")) == int(bhk)]
            if max_budget_lakh:
                results = [p for p in results if p.get("price_lakh") is not None and float(p.get("price_lakh")) <= float(max_budget_lakh)]

    except Exception as e:
        return json.dumps({"error": f"Type parsing variance inside tools layer: {str(e)}", "properties": []})
        
    return json.dumps({"count": len(results), "properties": results})


# ---------------------------------------------------------------------------
# Tool 2: get_neighborhood_info
# ---------------------------------------------------------------------------
def get_neighborhood_info(locality: str) -> str:
    """Returns a full profile of a locality containing hospitals, metro status, and base safety or traffic metrics.
    
    Args:
        locality: The name of the neighborhood/locality to investigate.
    """
    info = NEIGHBORHOODS.get(locality)
    if not info:
        for key in NEIGHBORHOODS:
            if locality.lower() in key.lower() or key.lower() in locality.lower():
                return json.dumps({"locality": key, **NEIGHBORHOODS[key]})
        return json.dumps({"error": f"No neighbourhood dataset maps specifically to '{locality}'"})
    return json.dumps({"locality": locality, **info})


# ---------------------------------------------------------------------------
# Tool 3: get_school_ratings
# ---------------------------------------------------------------------------
def get_school_ratings(locality: str, radius_km: float = 3.0) -> str:
    """Returns a list of schools within a radius of a locality, sorted by academic quality. Use when education is a priority.
    
    Args:
        locality: The neighborhood locality name to check for surrounding schools.
        radius_km: Distance buffer radius in kilometers. Defaults to 3.0.
    """
    info = NEIGHBORHOODS.get(locality)
    if not info:
        return json.dumps({"error": f"No school records registered for '{locality}'"})
    schools = [s for s in info.get("schools", []) if float(s.get("distance_km", 0)) <= float(radius_km)]
    schools.sort(key=lambda s: -s.get("rating", 0))
    return json.dumps({"locality": locality, "schools": schools})


# ---------------------------------------------------------------------------
# Tool 4: get_commute_estimate
# ---------------------------------------------------------------------------
def get_commute_estimate(locality: str, landmark_keyword: str = "") -> str:
    """Estimates proximity, distance, and transit time from a target locality to localized IT parks or business zones.
    
    Args:
        locality: The neighborhood locality name.
        landmark_keyword: Optional corporate hub or tech park name to evaluate a specific target office.
    ```"""
    info = NEIGHBORHOODS.get(locality)
    if not info:
        return json.dumps({"error": f"No baseline commute maps traced for '{locality}'"})
    parks = info.get("it_parks", [])
    if not parks:
        return json.dumps({"error": f"No major employment parks defined near '{locality}'"})
        
    if landmark_keyword:
        matches = [p for p in parks if landmark_keyword.lower() in p.get("name", "").lower()]
        if matches:
            parks = matches
            
    nearest = min(parks, key=lambda p: float(p.get("distance_km", 10)))
    est_minutes = round(float(nearest.get("distance_km", 0)) * 3 + 5)
    return json.dumps({
        "locality": locality,
        "nearest_it_park": nearest.get("name"),
        "distance_km": nearest.get("distance_km"),
        "estimated_commute_minutes": est_minutes
    })


# ---------------------------------------------------------------------------
# Tool 5: rank_properties (FIXED LIST SCHEMA FOR GEMINI)
# ---------------------------------------------------------------------------
def rank_properties(property_ids: list[str], priorities: dict) -> str:
    """Applies a multi-signal scoring matrix across a shortlist of target property IDs based on custom priority weights.
    
    Args:
        property_ids: A list of string IDs representing candidate properties to be ranked.
        priorities: A dictionary mapping weights (0 to 1) for criteria keys like 'budget', 'schools', or 'safety'.
    """
    default_weights = {
        "budget": 0.2, "proximity_to_it_park": 0.2, "schools": 0.2,
        "amenities": 0.15, "safety": 0.1, "size": 0.15,
    }
    weights = {**default_weights, **{k: float(v) for k, v in priorities.items() if k in default_weights}}
    total = sum(weights.values()) or 1
    weights = {k: v / total for k, v in weights.items()}

    props = [p for p in PROPERTIES if str(p.get("id")) in [str(pid) for pid in property_ids]]
    if not props:
        return json.dumps({"error": "No valid properties found corresponding to passed unique IDs"})

    max_price = max(float(p.get("price_lakh", 0)) for p in props)
    min_price = min(float(p.get("price_lakh", 0)) for p in props)
    max_area = max(float(p.get("area_sqft", 0)) for p in props)

    scored = []
    for p in props:
        nb = NEIGHBORHOODS.get(p.get("locality"), {})
        current_price = float(p.get("price_lakh", 0))
        
        budget_score = 1.0 if max_price == min_price else (max_price - current_price) / (max_price - min_price)
        
        it_parks = nb.get("it_parks", [])
        nearest_km = min([float(ip.get("distance_km", 10)) for ip in it_parks], default=10)
        proximity_score = max(0.0, (10.0 - nearest_km) / 10.0)
        
        schools = nb.get("schools", [])
        school_score = (max([float(s.get("rating", 0)) for s in schools], default=0.0)) / 5.0
        amenities_score = min(len(p.get("amenities", [])), 6) / 6.0
        safety_score = float(nb.get("safety_index", 5)) / 10.0
        size_score = float(p.get("area_sqft", 0)) / max_area if max_area else 0.0

        breakdown = {
            "budget": round(budget_score, 2),
            "proximity_to_it_park": round(proximity_score, 2),
            "schools": round(school_score, 2),
            "amenities": round(amenities_score, 2),
            "safety": round(safety_score, 2),
            "size": round(size_score, 2),
        }
        final_score = sum(breakdown[k] * weights[k] for k in weights)

        scored.append({
            "property": p,
            "neighborhood_snapshot": {
                "nearest_it_park_km": nearest_km,
                "top_school": max(schools, key=lambda s: s.get("rating", 0))["name"] if schools else None,
                "top_school_rating": max([s.get("rating", 0) for s in schools], default=None),
                "safety_index": nb.get("safety_index"),
            },
            "score_breakdown": breakdown,
            "weights_used": {k: round(v, 2) for k, v in weights.items()},
            "final_score": round(final_score, 4),
        })

    scored.sort(key=lambda s: -s["final_score"])
    return json.dumps({"ranked": scored})