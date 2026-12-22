# Illegal BTC mining

## Purpose

Narrows down where an illegal Bitcoin mining operation could be, using two or three cell sites linked to the suspect.

## Steps

1. Select two or three cell sites.
2. Find the midpoint (two sites) or the centroid of the triangle (three sites).
3. Buffer that point out to the farthest selected site to get the search area.
4. Extract the commercial buildings inside the search area and measure their distance to the centre.
5. Find the nearest substation, since mining needs a large power supply.

`2point.model3` and `3point.model3` are the QGIS models. `miner_hunter.html` is an interactive map version.

## Output

**Two sites**

![Two-point analysis](images/2point.png)

**Three sites**

![Three-point analysis](images/3point.png)

*Interactive map, run with made-up cell sites and OpenStreetMap buildings and substations.*
