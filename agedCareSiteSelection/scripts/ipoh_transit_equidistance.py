"""Processing script used by model B: pick bus stops that are evenly far from every demand cluster along the network.

score(s) = (1 - balance) * longest distance + balance * (longest - shortest), over all clusters that can join the
network. Distances are metres: walk from a cluster hexagon to a stop, then bus links and walking transfers (Dijkstra).
Mirrors the "distance" measure of the web app. All layers must be in a metre-based CRS.
"""
import heapq
import math

from qgis.PyQt.QtCore import QCoreApplication, QVariant
from qgis.core import (QgsFeature, QgsFeatureSink, QgsField, QgsFields, QgsGeometry, QgsProcessing, QgsProcessingAlgorithm,
                       QgsProcessingException, QgsProcessingParameterFeatureSink, QgsProcessingParameterFeatureSource,
                       QgsProcessingParameterNumber, QgsWkbTypes)


class IpohTransitEquidistance(QgsProcessingAlgorithm):
    def name(self):
        return "ipoh_transitequidistance"

    def displayName(self):
        return "Transit-network equidistance stops"

    def group(self):
        return "Ipoh site selection"

    def groupId(self):
        return "ipohsites"

    def createInstance(self):
        return IpohTransitEquidistance()

    def shortHelpString(self):
        return QCoreApplication.translate("ipoh", "Scores every bus stop by how close, and how evenly far, it is from all demand clusters along the bus network, and selects the best stops.")

    def initAlgorithm(self, config=None):
        pts, lines = [QgsProcessing.TypeVectorPoint], [QgsProcessing.TypeVectorLine]
        self.addParameter(QgsProcessingParameterFeatureSource("CLUSTERS", "Demand points with CLUSTER_ID", pts))
        self.addParameter(QgsProcessingParameterFeatureSource("STOPS", "Bus stops (stop_id)", pts))
        self.addParameter(QgsProcessingParameterFeatureSource("LINKS", "Bus links (from_id, to_id, metres)", lines))
        num = QgsProcessingParameterNumber
        for key, label, default, kind in (("ACCESS", "Longest walk from a cluster to a stop (m)", 600, num.Double),
                                          ("TRANSFER", "Longest walk between stops to change buses (m)", 300, num.Double),
                                          ("BALANCE", "Balance: 0 shortest longest trip, 1 most equal", 0.5, num.Double),
                                          ("NSTOPS", "Number of stops to select", 3, num.Integer),
                                          ("SPACING", "Minimum spacing between selected stops (m)", 1000, num.Double)):
            self.addParameter(num(key, label, kind, default, minValue=0))
        self.addParameter(QgsProcessingParameterFeatureSink("SELECTED", "Selected stops", QgsProcessing.TypeVectorPoint))
        self.addParameter(QgsProcessingParameterFeatureSink("SCORES", "All scored stops", QgsProcessing.TypeVectorPoint))

    def processAlgorithm(self, parameters, context, feedback):
        clusters = self.parameterAsSource(parameters, "CLUSTERS", context)
        stops_src = self.parameterAsSource(parameters, "STOPS", context)
        links = self.parameterAsSource(parameters, "LINKS", context)
        access = self.parameterAsDouble(parameters, "ACCESS", context)
        transfer = self.parameterAsDouble(parameters, "TRANSFER", context)
        balance = min(1.0, self.parameterAsDouble(parameters, "BALANCE", context))
        wanted = self.parameterAsInt(parameters, "NSTOPS", context)
        spacing = self.parameterAsDouble(parameters, "SPACING", context)
        if clusters.fields().indexOf("CLUSTER_ID") < 0:
            raise QgsProcessingException("The demand layer needs a CLUSTER_ID field (run DBSCAN first).")

        stops = {}
        for f in stops_src.getFeatures():
            p = f.geometry().asPoint()
            stops[int(f["stop_id"])] = (p.x(), p.y(), f)
        graph = {s: [] for s in stops}
        for f in links.getFeatures():
            a, b = int(f["from_id"]), int(f["to_id"])
            if a in graph and b in graph:
                graph[a].append((b, float(f["metres"])))

        def grid(size):
            cells = {}
            for s, (x, y, _) in stops.items():
                cells.setdefault((int(x // size), int(y // size)), []).append(s)
            return cells

        def near(cells, size, x, y, radius):
            n = int(math.ceil(radius / size))
            i, j = int(x // size), int(y // size)
            for a in range(i - n, i + n + 1):
                for b in range(j - n, j + n + 1):
                    for s in cells.get((a, b), []):
                        d = math.hypot(stops[s][0] - x, stops[s][1] - y)
                        if d <= radius:
                            yield s, d

        if transfer > 0:
            cells = grid(max(transfer, 100))
            for s, (x, y, _) in stops.items():
                for t, d in near(cells, max(transfer, 100), x, y, transfer):
                    if t != s:
                        graph[s].append((t, d))

        members = {}
        for f in clusters.getFeatures():
            c = f["CLUSTER_ID"]
            if c is None or (isinstance(c, QVariant) and c.isNull()):
                continue
            p = f.geometry().centroid().asPoint()
            members.setdefault(int(c), []).append((p.x(), p.y()))

        size = max(access, 100)
        cells = grid(size)
        reach = {}
        for c, pts in sorted(members.items()):
            if feedback.isCanceled():
                return {}
            dist = {}
            for x, y in pts:
                for s, d in near(cells, size, x, y, access):
                    if d < dist.get(s, math.inf):
                        dist[s] = d
            if not dist:
                feedback.pushWarning(f"Cluster {c} has no stop within the walking limit and is left out.")
                continue
            heap = [(d, s) for s, d in dist.items()]
            heapq.heapify(heap)
            while heap:
                d, s = heapq.heappop(heap)
                if d > dist[s]:
                    continue
                for t, w in graph[s]:
                    nd = d + w
                    if nd < dist.get(t, math.inf):
                        dist[t] = nd
                        heapq.heappush(heap, (nd, t))
            reach[c] = dist

        rows = []
        for s in stops:
            ds = [reach[c][s] for c in reach if s in reach[c]]
            if ds:
                rows.append((s, ds))
        required = max((len(ds) for _, ds in rows), default=0)
        if required and required < len(reach):
            feedback.pushWarning(f"No stop is reachable from every cluster; using stops reachable from {required} of {len(reach)}.")
        scored = []
        for s, ds in rows:
            if len(ds) != required:
                continue
            hi, lo = max(ds), min(ds)
            scored.append(((1 - balance) * hi + balance * (hi - lo), hi, s, lo, sum(ds) / len(ds)))
        scored.sort()

        fields = QgsFields()
        for name, kind in (("rank", QVariant.Int), ("stop_id", QVariant.Int), ("name", QVariant.String), ("score", QVariant.Double), ("longest_m", QVariant.Double), ("shortest_m", QVariant.Double), ("average_m", QVariant.Double), ("clusters", QVariant.Int)):
            fields.append(QgsField(name, kind))
        sel_sink, sel_id = self.parameterAsSink(parameters, "SELECTED", context, fields, QgsWkbTypes.Point, stops_src.sourceCrs())
        all_sink, all_id = self.parameterAsSink(parameters, "SCORES", context, fields, QgsWkbTypes.Point, stops_src.sourceCrs())
        chosen = []
        for rank, (score, hi, s, lo, mean) in enumerate(scored, 1):
            x, y, src = stops[s]
            f = QgsFeature(fields)
            f.setGeometry(QgsGeometry(src.geometry()))
            f.setAttributes([rank, s, src["name"], score, hi, lo, mean, required])
            all_sink.addFeature(f, QgsFeatureSink.FastInsert)
            if len(chosen) < wanted and all(math.hypot(x - cx, y - cy) >= spacing for cx, cy in chosen):
                chosen.append((x, y))
                sel_sink.addFeature(QgsFeature(f), QgsFeatureSink.FastInsert)
        feedback.pushInfo(f"{len(reach)} clusters join the network; {len(scored)} stops scored; {len(chosen)} selected.")
        return {"SELECTED": sel_id, "SCORES": all_id}


def classFactory():  # lets "Add script to toolbox" load the class
    return IpohTransitEquidistance()
