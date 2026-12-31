"""Optional cross-check against the operator's Japan OSM services."""

import argparse
import json
import urllib.parse
import urllib.request

from .maps import read_towns


def check(tiles, nominatim, osrm):
    def get(base, path):
        with urllib.request.urlopen(base.rstrip("/") + path, timeout=30) as response:
            return json.load(response)

    meta = get(tiles, "/data/v3.json")
    required = {"place", "water", "transportation"}
    if not required <= {layer["id"] for layer in meta["vector_layers"]}:
        raise ValueError("Missing JP vector tile layers")
    print("JP vector tiles OK", meta["bounds"])
    towns = {t["name"]: t for t in read_towns()}
    points = []
    for city in ["Tokyo", "Nagoya", "Osaka"]:
        t = towns[city]
        points.append(f"{t['lon']},{t['lat']}")
        query = urllib.parse.urlencode({"lat": t["lat"], "lon": t["lon"], "format": "jsonv2", "zoom": 10})
        place = get(nominatim, "/reverse?" + query)
        if place.get("address", {}).get("country_code") != "jp":
            raise ValueError(f"{city} coordinate unresolved in Japan")
        print(city, place["display_name"])
    route = get(osrm, "/route/v1/driving/" + ";".join(points) + "?overview=false&steps=false")
    if route["code"] != "Ok":
        raise ValueError(route["code"])
    print("Tokyo - Nagoya - Osaka, OSRM route (km)", round(route["routes"][0]["distance"] / 1000))


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for name in ("tiles", "nominatim", "osrm"):
        cli.add_argument("--" + name, required=True)
    check(**vars(cli.parse_args()))
