"""Processing script used by model C: maximal covering location problem (Church and ReVelle, 1974).

Chooses up to p candidate sites so that the weight of demand within a straight-line limit of a chosen site is largest,
with chosen sites at least `spacing` apart. Greedy additions, then single exchanges (Teitz and Bart, 1968): a heuristic.
Mirrors the web app. All layers must be in a metre-based CRS.
"""
import math

from qgis.PyQt.QtCore import QCoreApplication, QVariant
from qgis.core import (QgsFeature, QgsFeatureSink, QgsField, QgsFields, QgsGeometry, QgsProcessing, QgsProcessingAlgorithm,
                       QgsProcessingParameterFeatureSink, QgsProcessingParameterFeatureSource, QgsProcessingParameterField,
                       QgsProcessingParameterNumber, QgsWkbTypes)


class IpohMaximalCovering(QgsProcessingAlgorithm):
    def name(self):
        return "ipoh_maximalcovering"

    def displayName(self):
        return "Maximal covering location (MCLP)"

    def group(self):
        return "Ipoh site selection"

    def groupId(self):
        return "ipohsites"

    def createInstance(self):
        return IpohMaximalCovering()

    def shortHelpString(self):
        return QCoreApplication.translate("ipoh", "Chooses the candidate sites that together cover the most demand within a straight-line travel limit.")

    def initAlgorithm(self, config=None):
        pts = [QgsProcessing.TypeVectorPoint]
        self.addParameter(QgsProcessingParameterFeatureSource("DEMAND", "Demand points", pts))
        self.addParameter(QgsProcessingParameterField("WEIGHT", "Weight field", "weight", "DEMAND", QgsProcessingParameterField.Numeric))
        self.addParameter(QgsProcessingParameterField("PEOPLE", "People field", "p_sum", "DEMAND", QgsProcessingParameterField.Numeric))
        self.addParameter(QgsProcessingParameterFeatureSource("SITES", "Candidate sites", pts))
        num = QgsProcessingParameterNumber
        self.addParameter(num("LIMIT", "Travel limit, straight line (m)", num.Double, 2000, minValue=1))
        self.addParameter(num("NSITES", "Number of centres", num.Integer, 3, minValue=1))
        self.addParameter(num("SPACING", "Minimum spacing between centres (m)", num.Double, 1000, minValue=0))
        for key, label in (("CHOSEN", "Chosen centres"), ("RANKING", "Every candidate on its own"), ("COVERAGE", "Demand with reached flag")):
            self.addParameter(QgsProcessingParameterFeatureSink(key, label, QgsProcessing.TypeVectorPoint))

    def processAlgorithm(self, parameters, context, feedback):
        demand_src = self.parameterAsSource(parameters, "DEMAND", context)
        site_src = self.parameterAsSource(parameters, "SITES", context)
        wf = self.parameterAsString(parameters, "WEIGHT", context)
        pf = self.parameterAsString(parameters, "PEOPLE", context)
        limit = self.parameterAsDouble(parameters, "LIMIT", context)
        p = self.parameterAsInt(parameters, "NSITES", context)
        spacing = self.parameterAsDouble(parameters, "SPACING", context)

        demand = list(demand_src.getFeatures())
        sites = list(site_src.getFeatures())
        dxy = [(f.geometry().centroid().asPoint().x(), f.geometry().centroid().asPoint().y()) for f in demand]
        sxy = [(f.geometry().centroid().asPoint().x(), f.geometry().centroid().asPoint().y()) for f in sites]
        weight = [float(f[wf] or 0) for f in demand]
        people = [float(f[pf] or 0) for f in demand]

        size = max(100.0, min(1000.0, limit))
        cells = {}
        for i, (x, y) in enumerate(dxy):
            cells.setdefault((int(x // size), int(y // size)), []).append(i)
        covers = []
        reach = int(math.ceil(limit / size))
        for x, y in sxy:
            got = {}
            a0, b0 = int(x // size), int(y // size)
            for a in range(a0 - reach, a0 + reach + 1):
                for b in range(b0 - reach, b0 + reach + 1):
                    for i in cells.get((a, b), []):
                        d = math.hypot(dxy[i][0] - x, dxy[i][1] - y)
                        if d <= limit:
                            got[i] = d
            covers.append(got)

        def score(chosen):
            best = {}
            for j in chosen:
                for i, d in covers[j].items():
                    if d < best.get(i, math.inf):
                        best[i] = d
            return sum(weight[i] for i in best), sum(weight[i] * d for i, d in best.items())

        def better(a, b):
            return b is None or a[0] > b[0] + 1e-9 or (abs(a[0] - b[0]) <= 1e-9 and a[1] < b[1] - 1e-6)

        def apart(j, others):
            return all(math.hypot(sxy[j][0] - sxy[k][0], sxy[j][1] - sxy[k][1]) >= spacing for k in others)

        chosen, best = [], None
        while len(chosen) < p:
            pick, pick_score = None, None
            for j in range(len(sites)):
                if j in chosen or not apart(j, chosen):
                    continue
                s = score(chosen + [j])
                if better(s, pick_score):
                    pick, pick_score = j, s
            if pick is None or pick_score[0] <= (best[0] if best else 0) + 1e-9:
                break
            chosen.append(pick)
            best = pick_score
        for _ in range(30):
            moved = False
            for k in range(len(chosen)):
                if feedback.isCanceled():
                    return {}
                for j in range(len(sites)):
                    others = chosen[:k] + chosen[k + 1:]
                    if j in chosen or not apart(j, others):
                        continue
                    trial = chosen[:k] + [j] + chosen[k + 1:]
                    s = score(trial)
                    if better(s, best):
                        chosen, best, moved = trial, s, True
            if not moved:
                break

        reached = set()
        for j in chosen:
            reached.update(covers[j])
        total = sum(people)
        got = sum(people[i] for i in reached)
        feedback.pushInfo(f"Demand {total:.0f}; reached {got:.0f} ({100 * got / total if total else 0:.0f}%) by {len(chosen)} centre(s).")

        def sink(key, source, extra):
            fields = QgsFields(source.fields())
            for name, kind in extra:
                fields.append(QgsField(name, kind))
            s, i = self.parameterAsSink(parameters, key, context, fields, QgsWkbTypes.Point, source.sourceCrs())
            return s, i, fields

        extra = [("rank", QVariant.Int), ("people_in_reach", QVariant.Double), ("chosen", QVariant.Bool)]
        csink, cid, cfields = sink("CHOSEN", site_src, extra)
        rsink, rid, rfields = sink("RANKING", site_src, extra)
        order = sorted(range(len(sites)), key=lambda j: (-sum(weight[i] for i in covers[j]), -sum(people[i] for i in covers[j])))
        rank_of = {j: r for r, j in enumerate(order, 1)}
        for out, fields, items in ((rsink, rfields, order), (csink, cfields, chosen)):
            for j in items:
                f = QgsFeature(fields)
                f.setGeometry(QgsGeometry(sites[j].geometry()))
                f.setAttributes(sites[j].attributes() + [rank_of[j], sum(people[i] for i in covers[j]), j in chosen])
                out.addFeature(f, QgsFeatureSink.FastInsert)
        vsink, vid, vfields = sink("COVERAGE", demand_src, [("reached", QVariant.Bool)])
        for i, f0 in enumerate(demand):
            f = QgsFeature(vfields)
            f.setGeometry(QgsGeometry(f0.geometry()))
            f.setAttributes(f0.attributes() + [i in reached])
            vsink.addFeature(f, QgsFeatureSink.FastInsert)
        return {"CHOSEN": cid, "RANKING": rid, "COVERAGE": vid}


def classFactory():
    return IpohMaximalCovering()
