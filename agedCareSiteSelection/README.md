# Aged care site selection

QGIS models that suggest where to place a one-stop centre for people aged 60 and over, built and tested for Ipoh, Malaysia with QGIS 3.40.

All three start the same way: lay a hexagon grid over the city, keep the hexagons that are dense in older people and short of care services, then pick places from unused land and government or community buildings.

| Model | Method |
|---|---|
| `A_dbscan_convex_hull.model3` | DBSCAN clusters the under-served hexagons; candidates are collected around the centroid of the polygon joining the cluster centres |
| `B_transit_equidistance.model3` | Finds bus stops with a balanced travel distance to every cluster along the bus network |
| `C_maximal_covering.model3` | Maximal covering location problem: picks sites that bring the most under-served people within reach |

## Steps

1. Lay a hexagon grid over the city and count the people aged 60 and over in each hexagon.
2. Keep the dense hexagons that are too far from a care centre, a clinic or hospital, and a day centre.
3. Pick locations with one of the models:
   - **A:** cluster the hexagons, join the cluster centres into a polygon and search around its centroid.
   - **B:** cluster the hexagons near the bus network, then search around the stops with the most balanced travel distance to every cluster.
   - **C:** choose the candidate sites that together reach the most under-served people.
4. For A and B, list the unused land and government or community buildings inside the search area.

## Outputs

**Model A**

![Model A result for Ipoh](images/modelA.png)

**Model B**

![Model B result for Ipoh](images/modelB.png)

**Model C**

![Model C result for Ipoh](images/modelC.png)

## Set up

1. Open **Processing > Toolbox**.
2. Python icon > **Add Script to Toolbox**: add both files in `scripts/`. Do this first, because models B and C use them.
3. Models icon > **Add Model to Toolbox**: add the three files in `models/`.

## Inputs

No data is included. Supply your own layers, in any coordinate system.

| Input | Geometry and fields | Models |
|---|---|---|
| City boundary | Polygon | A, B, C |
| Population points | Points with a number field for people aged 60+ (default `pop60`) | A, B, C |
| Senior care centres | Points | A, B, C |
| Clinics and hospitals | Points | A, B, C |
| Day or drop-off centres | Points | A, B, C |
| Candidate land and buildings | Points or polygons; `type` (`unused_land`, `disused`, `government`, `community`) and `area_m2` | A, B, C |
| Bus stops | Points; `stop_id` (integer), `name` | B |
| Bus links between stops | Lines; `from_id`, `to_id` (in the direction of travel), `metres` | B |
| Bus routes | Lines | B |
| Existing centres to discount | Points | C |

The models project to UTM zone 47N (EPSG:32647). For another zone, change the reprojection steps in the model designer.

## Limits

- Distances in models A and C are straight lines.
- Model B uses network distance only, not timetables or waiting time.
- The default hexagons are 132 m wide with a DBSCAN radius of 250 m. If you change one, change the other (about two hexagon widths).
- Research prototype, not validated. A suggested place says nothing about ownership or availability.
