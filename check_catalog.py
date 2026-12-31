"""Compare the offline export with freshly trained scikit-learn predictions."""
from pathlib import Path
import sys

import numpy as np
import pandas as pd
from sklearn.metrics.pairwise import cosine_similarity

from hosted.main import Profile, analyse, catalog, health
from retail import create_rfm, load_and_clean_data, train_segmentation_model


def check(path):
    data, report = load_and_clean_data(path)
    assert data is not None, report
    trained = train_segmentation_model(create_rfm(data))
    assert trained["model"].n_clusters == health()["segments"]
    assert len(trained["rfm"]) == catalog()["profiles"]
    products = {row["id"]: row["name"] for row in catalog()["products"]}
    people = data.groupby("Description")["CustomerID"].agg(set)
    assert all(len(people[product]) >= 10 for product in products.values())
    key = next((key for key in products if analyse(Profile(days=1, orders=1, spend=0, product=key))["matches"]), next(iter(products)))
    item = products[key]
    for days, orders, spend in [(3,18,1800), (300,1,50), (55,4,900), (2,1,5)]:
        values = pd.DataFrame([[days,orders,spend]], columns=["Recency","Frequency","Monetary"])
        features = trained["scaler"].transform(np.log1p(values))
        segment = trained["model"].predict(features)[0]
        result = analyse(Profile(days=days,orders=orders,spend=spend,product=key))
        print(days,orders,spend,result["segment"],flush=True)
        assert result["segment"] == trained["label_map"][segment]
        assert np.isclose(result["distance"], trained["model"].transform(features).min())
        for match in result["matches"]:
            a,b = people[item],people[match["name"]]
            assert len(a & b) >= 5
            matrix = np.array([[x in buyers for x in a | b] for buyers in (a,b)])
            assert np.isclose(match["score"],cosine_similarity(matrix)[0,1])


if __name__ == "__main__":
    check(Path(sys.argv[1]))
