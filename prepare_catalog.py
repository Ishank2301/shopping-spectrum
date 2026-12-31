"""Fit locally and export aggregate statistics without any customer or invoice records."""
import argparse
import shutil
import sqlite3
from contextlib import closing
from pathlib import Path

import numpy as np
from scipy.sparse import csr_matrix

from retail import create_rfm, load_and_clean_data, train_segmentation_model


def validate_scaler(scaler, centers):
    expected = ["Recency", "Frequency", "Monetary"]
    if list(scaler.feature_names_in_) != expected:
        raise ValueError("Unexpected RFM feature order")
    if (len(scaler.scale_) != 3 or len(scaler.mean_) != 3
            or not np.isfinite(scaler.mean_).all() or not np.isfinite(scaler.scale_).all()
            or not np.all(scaler.scale_ > 0)):
        raise ValueError("Invalid standardization parameters")
    if centers.ndim != 2 or centers.shape[1] != 3 or not np.isfinite(centers).all():
        raise ValueError("Invalid cluster centers")


def validate_catalog(rows, links):
    products = {product for product, _ in rows}
    if len(products) != len(rows) or len({name for _,name in rows}) != len(rows):
        raise ValueError("Duplicate product")
    seen = set()
    for source, peer, score in links:
        if source not in products or peer not in products or peer == source:
            raise ValueError("Invalid peer reference")
        if (source, peer) in seen or not 0 <= score <= 1:
            raise ValueError("Invalid product score or duplicate link")
        seen.add((source, peer))


def prepare(csv, destination):
    data, info = load_and_clean_data(csv)
    if data is None:
        raise ValueError(info["error"])
    print("Usable rows", info["clean_rows"], flush=True)
    model = train_segmentation_model(create_rfm(data))
    scaler = model["scaler"]
    validate_scaler(scaler, model["model"].cluster_centers_)
    print("RFM profiles", len(model["rfm"]), "clusters", model["model"].n_clusters, flush=True)
    pairs = data[["Description", "CustomerID"]].drop_duplicates()
    buyers = pairs.groupby("Description").size()
    eligible = buyers[buyers >= 10].sort_values(ascending=False)
    if len(eligible) < 6:
        raise ValueError("Insufficient products with ten or more distinct buyers")
    pairs = pairs[pairs.Description.isin(eligible.index)]
    i = eligible.index.get_indexer(pairs.Description)
    j = pairs.CustomerID.factorize()[0]
    matrix = csr_matrix((np.ones(len(i)), (i, j)))
    counts = np.sqrt(eligible.to_numpy(dtype=float))
    rows, links = [], []
    for first in range(0, len(counts), 128):
        overlap = (matrix[first:first+128] @ matrix.T).toarray()
        for offset, shared in enumerate(overlap):
            idx = first + offset
            shared[idx] = 0
            score = shared / np.sqrt(eligible.to_numpy(dtype=float) * eligible.iloc[idx])
            choices = [k for k in score.argsort()[::-1] if shared[k] >= 5][:5]
            rows.append((idx, str(eligible.index[idx])))
            links.extend((idx, int(k), float(score[k])) for k in choices)
    validate_catalog(rows, links)
    path = destination.with_suffix(".tmp")
    if path.exists():
        raise FileExistsError(path)
    with closing(sqlite3.connect(path)) as db, db:
        db.execute("PRAGMA foreign_keys=ON")
        db.executescript("""
        CREATE TABLE product(id INTEGER PRIMARY KEY, name TEXT UNIQUE NOT NULL);
        CREATE TABLE pairings(product INTEGER REFERENCES product, peer INTEGER REFERENCES product,
                              score REAL NOT NULL CHECK(score BETWEEN 0 AND 1), CHECK(product<>peer), PRIMARY KEY(product,peer));
        CREATE TABLE scaler(position INTEGER PRIMARY KEY, mean REAL, scale REAL);
        CREATE TABLE segment(name TEXT PRIMARY KEY, recency REAL, frequency REAL, monetary REAL);
        CREATE TABLE summary(start TEXT, end TEXT, profiles INTEGER, silhouette REAL);
        """)
        db.executemany("INSERT INTO product VALUES(?,?)", rows)
        db.executemany("INSERT INTO pairings VALUES(?,?,?)", links)
        db.executemany("INSERT INTO scaler VALUES(?,?,?)",
                       [(n, float(a), float(b)) for n, (a,b) in enumerate(zip(scaler.mean_,scaler.scale_))])
        db.executemany("INSERT INTO segment VALUES(?,?,?,?)",
                       [(model["label_map"][n], *map(float, centre))
                        for n, centre in enumerate(model["model"].cluster_centers_)])
        db.execute("INSERT INTO summary VALUES(?,?,?,?)",
                   (str(data.InvoiceDate.min().date()), str(data.InvoiceDate.max().date()),
                    len(model["rfm"]), model["silhouette"]))
        if db.execute("PRAGMA foreign_key_check").fetchall() or db.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
            raise ValueError("Invalid release catalog")
        print("Products",len(rows),"links",len(links),db.execute("SELECT * FROM summary").fetchone())
    path.replace(destination)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("csv", type=Path)
    args = parser.parse_args()
    root = Path(__file__).resolve().parent
    prepare(args.csv, root / "hosted" / "retail.sqlite")
    for file in ("app.js", "index.html", "style.css"):
        shutil.copyfile(root / "demo" / file, root / "hosted" / file)
