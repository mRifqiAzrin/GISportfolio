# Genset

## Purpose

Finds the electrical substations within 2 km of a cell site by road, and the route to each to determine if it's possible to switch from generator to grid.

## Steps

1. Take the cell site and the substations around it.
2. Load the road network.
3. Snap the site and substations to the network.
4. Calculate the shortest road distance to each substation.
5. Drop any substation more than 2 km away.
6. Rank the rest by distance.

`genset.model3` is the QGIS model (needs the QNEAT3 plugin) and keeps only the nearest substation per site. `genset_pipeline.py` is the Python version and returns every substation within 2 km.

## Output

![Road routes from a cell site to nearby substations](images/output.png)

*Python version, run on OpenStreetMap roads and substations with a made-up cell site.*
