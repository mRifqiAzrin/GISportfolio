# Coverage hole clustering

## Purpose

Groups weak-signal measurement points into coverage holes because weak-signals in close proximity tend to be caused by single source and estimates how many people live inside each one.

## Steps

1. Load the measurement points, region polygons and population grid from PostGIS.
2. Cluster the points with DBSCAN (0.002° radius, at least 15 points) and drop the noise.
3. Draw a convex hull around each cluster.
4. Intersect the hulls with the regions.
5. For the Central region, intersect the hulls with the population grid.
6. Scale each grid cell's population by the share of its area inside the hull.

## Output

![Coverage hole clusters with estimated population](images/output.png)

*Run on synthetic points and population.*
