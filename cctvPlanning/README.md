# CCTV planning

## Purpose

Suggests camera positions and directions around buildings and parking areas, shows what each camera would see, and totals the cost.

## Steps

1. Dissolve the buildings and take their corners as camera positions.
2. Merge buildings and parking, then buffer by about 30 m to get the area of interest.
3. Cover the area with a hexagon grid and take the hexagon centroids.
4. Keep the poles that fall inside the parking areas as extra camera positions.
5. Point each camera at its nearest hexagon centroid, then add the directions in the offset table.
6. Join the camera specifications and draw each field of view as a wedge.
7. Sum the camera count and cost.

`cctv2.model3` is the QGIS model and `cctv2_pipeline.py` is the Python version.

## Output

![Candidate cameras and their fields of view](images/output.png)

*Python version, run on OpenStreetMap buildings and parking with made-up poles and camera specifications.*
