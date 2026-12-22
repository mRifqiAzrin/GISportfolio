# Speedmart site planning

## Purpose

Ranks 99 Speedmart outlets as possible locations for new cell sites, based on the gaps between existing sites and nearby congestion.

## Steps

1. Clean the site layer: remove sites already at a Speedmart, fix swapped coordinates and drop duplicates.
2. Mark outlets within 200 m of an existing site as **weak**, and sort them by revenue.
3. Find the centre of the gap between existing sites.
4. Mark the remaining outlets within 200 m of a gap centre as **strong**, and the rest as **medium**.
5. Flag outlets that have a congested sector within 1 km pointing at them.

The two models differ in step 3:

| Model | Gap centre |
|---|---|
| `speedmart_candidates.model3` | Centroid of each Voronoi polygon drawn around the sites |
| `speedmart_candidates_local_polygon.model3` | Centroid of the polygon joining the sites within 1 km of each outlet |

## Output

![Speedmart outlets ranked as strong, medium or weak](images/output.png)

*`speedmart_candidates.model3`, run on OpenStreetMap outlets with synthetic sites, congestion and revenue.*
