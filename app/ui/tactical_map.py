"""
app/ui/tactical_map.py
"""

from __future__ import annotations
import folium
from app.config import MAP


def build_tactical_map(telemetry: dict, critical: bool) -> folium.Map:
    # Use config center or fallbacks
    c_lat = getattr(MAP, "center_lat", 22.7196)
    c_lon = getattr(MAP, "center_lon", 75.8577)

    node_lat = c_lat + 0.005
    node_lon = c_lon - 0.005

    m = folium.Map(
        location=[c_lat, c_lon],
        zoom_start=getattr(MAP, "zoom_start", 14),
        tiles="OpenStreetMap",
        control_scale=True,
    )

    water_val = telemetry.get("water_depth_cm", 0.0)

    # Sensor Node Marker
    folium.Marker(
        [node_lat, node_lon],
        popup=f"Sensor Node: {water_val} cm",
        tooltip=f"Node 01: {'CRITICAL' if critical else 'NORMAL'}",
        icon=folium.Icon(color="red" if critical else "blue", icon="info-sign"),
    ).add_to(m)

    # If disaster triggers: Draw Red Flood Polygon & Green Alternate Route
    if critical:
        folium.Circle(
            location=[node_lat, node_lon],
            radius=getattr(MAP, "inundation_radius_m", 450),
            color="#FF0000",
            fill=True,
            fill_color="#FF2B2B",
            fill_opacity=0.45,
            popup="Hazard Red Zone: Culvert Flooded",
        ).add_to(m)

        evacuation_path = [
            [c_lat + 0.002, c_lon - 0.010],
            [c_lat - 0.002, c_lon - 0.008],
            [c_lat - 0.005, c_lon + 0.002],
        ]
        folium.PolyLine(
            evacuation_path,
            color="#00DD44",
            weight=6,
            opacity=0.9,
            tooltip="Active Tactical Safe Corridor",
        ).add_to(m)

    return m