"""Small synthetic catalog for CI only."""
import csv
import sys

with open(sys.argv[1], "w", newline="") as f:
    writer = csv.writer(f)
    writer.writerow(["InvoiceNo", "StockCode", "Description", "Quantity", "InvoiceDate",
                     "UnitPrice", "CustomerID", "Country"])
    for item in range(6):
        for buyer in (range(12) if item == 0 else range(12, 22)):
            writer.writerow([str(item*100+buyer), item, "Item "+str(item), 1,
                             f"2022-01-{buyer+1:02}", buyer+2, buyer+1, "X"])
