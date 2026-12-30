"""Build reproducible synthetic purchases and a four-cluster RFM demo."""
import csv
from datetime import date, timedelta
import json
import math
from pathlib import Path
import random
from statistics import mean, pstdev

base = Path(__file__).resolve().parent
rng = random.Random(132)
products = ["Linen apron", "Tea towel", "Stoneware mug", "Glass teapot",
            "Cotton throw", "Oak tray", "Ceramic vase", "Linen cushion",
            "Desk lamp", "Pencil cup", "Paper notebook", "Brass ruler"]
audiences = {name: set() for name in products}
customers = []
with (base / "sample.csv").open("w", encoding="utf8", newline="") as output:
    writer = csv.writer(output)
    writer.writerow("InvoiceNo StockCode Description Quantity InvoiceDate UnitPrice CustomerID Country".split())
    for i in range(80):
        group = i % 4
        days = [1, 12, 42, 150][group] + rng.randrange(6)
        purchases = [18, 9, 3, 2][group] + rng.randrange(2)
        total = 0
        for j in range(purchases):
            invoice_date = date(2025, 1, 1) - timedelta(days=days + j * 5)
            picks = {rng.randrange(4) + i % 3 * 4, rng.randrange(len(products))}
            for product in sorted(picks):
                price = rng.randint(5, 28)
                quantity = 4 - group
                total += price * quantity
                audiences[products[product]].add(i)
                writer.writerow([f"{i}-{j}", product, products[product], quantity,
                                 invoice_date, price, i, "Sample"])
        customers.append([days, purchases, total])

# Fit K-means to standardized log RFM values, with one seed per synthetic cohort.
rows = [[math.log1p(value) for value in row] for row in customers]
means = list(map(mean, zip(*rows)))
scales = list(map(pstdev, zip(*rows)))
rows = [[(v - m) / scale for v, m, scale in zip(row, means, scales)] for row in rows]
centers = rows[:4]
for iteration in range(100):
    groups = [[] for _ in centers]
    for row in rows:
        groups[min(range(4), key=lambda k: math.dist(centers[k], row))].append(row)
    updated = [list(map(mean, zip(*group))) for group in groups]
    if centers == updated:
        break
    centers = updated

assert all(len(group) > 0 for group in groups)
centers.sort(key=lambda c: c[0])
neighbors = {}
for product, people in audiences.items():
    matches = [[other, len(people & buyers) / math.sqrt(len(people) * len(buyers))]
               for other, buyers in audiences.items() if other != product and people & buyers]
    neighbors[product] = sorted(matches, key=lambda item: -item[1])[:5]
payload = dict(means=means, scales=scales, centers=centers, neighbors=neighbors)
(base / "sample-fixture.js").write_text("const data = " + json.dumps(payload, indent=2) + ";\n", encoding="utf8")
