# Speedmart site planning

## Purpose

Ranks 99 Speedmart outlets by how useful they are as cell site locations, based on the gaps between existing sites and nearby congestion. The ranking helps decide:

- which outlets suit a new cell site
- which iMacro cells already hosted by outlets should be removed

## Steps

1. Clean the site layer: remove sites already at a Speedmart, fix swapped coordinates and drop duplicates.
2. Mark outlets within 200 m of an existing site as **weak**, and sort them by revenue. An iMacro cell hosted here is a candidate for removal, because another site is already close by.
3. Find the centre of the gap between existing sites.
4. Mark the remaining outlets within 200 m of a gap centre as **strong**, and the rest as **medium**.
5. Flag outlets that have a congested sector within 1 km pointing at them.

The two models differ in step 3:

| Model | Gap centre |
|---|---|
| `speedmart_candidates.model3` | Centroid of each Voronoi polygon drawn around the sites |
| `speedmart_candidates_local_polygon.model3` | Centroid of the polygon joining the sites within 1 km of each outlet |

## Outputs

**`speedmart_candidates.model3`**

![Outlets ranked using Voronoi polygons](images/output.png)

**`speedmart_candidates_local_polygon.model3`**

![Outlets ranked using local site polygons](images/output_local_polygon.png)

*Both run on OpenStreetMap outlets with the same synthetic sites, congestion and revenue.*
