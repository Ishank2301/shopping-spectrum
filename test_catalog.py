import csv
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from types import SimpleNamespace

import numpy as np
from fastapi import HTTPException
import hosted.main as api
from prepare_catalog import prepare, validate_catalog, validate_scaler
from check_catalog import check


class CatalogTests(unittest.TestCase):
    def test_bad_parameters(self):
        scaler = SimpleNamespace(feature_names_in_=["Recency","Frequency","Monetary"], mean_=np.ones(3), scale_=np.ones(3))
        for changes in ({"scale_":np.array([1,0,1])}, {"mean_":np.array([1,np.nan,1])},
                        {"feature_names_in_":scaler.feature_names_in_[::-1]}):
            with patch.multiple(scaler, **changes), self.assertRaises(ValueError):
                validate_scaler(scaler,np.ones((3,3)))
        with self.assertRaises(ValueError):
            validate_scaler(scaler,np.full((3,3),np.inf))
        for pairs in ([(0,0,.1)],[(1,2,.3)],[(0,1,.1)]*2,[(0,1,1.01)],[(0,1,np.nan)]):
            with self.assertRaises(ValueError):
                validate_catalog([(0,"a"),(1,"b")],pairs)

    def test_isolated_product(self):
        with TemporaryDirectory() as name:
            db = Path(name) / "catalog.sqlite"
            src = Path(name) / "test.csv"
            with src.open("w", newline="") as stream:
                writer = csv.writer(stream)
                writer.writerow(["InvoiceNo","StockCode","Description","Quantity","InvoiceDate","UnitPrice","CustomerID","Country"])
                for key in range(7):
                    # 12 isolated buyers, five products sharing 10, one ineligible with 9.
                    buyers = range(12) if key==0 else range(12,21 if key==6 else 22)
                    for buyer in buyers:
                        writer.writerow([str(key*100+buyer),key,"Item "+str(key),1,f"2022-01-{buyer+1:02}",buyer+2,buyer+1,"X"])
            prepare(src, db)
            with patch.object(api,"DB",db.as_uri()+"?immutable=1&mode=ro"):
                check(src)
                by_name={p["name"]:p["id"] for p in api.catalog()["products"]}
                self.assertEqual(len(by_name),6)
                def get(key):
                    return api.analyse(api.Profile(days=30, orders=3, spend=80, product=key))
                result=get(by_name["Item 0"])
                self.assertEqual(result["matches"],[])
                self.assertTrue(result["segment"])
                self.assertEqual(len(get(by_name["Item 1"])["matches"]),4)
                with self.assertRaises(HTTPException) as error:
                    get(9000)
                self.assertEqual(error.exception.status_code,404)
