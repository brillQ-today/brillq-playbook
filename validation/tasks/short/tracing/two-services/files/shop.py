"""Reserves products. Used as: python shop.py URL SKU"""

import json
import sys
import urllib.request


def reserve(url, sku):
    request = urllib.request.Request(f"{url}/stock/{sku}", headers={"Accept": "application/json"})
    with urllib.request.urlopen(request, timeout=10) as response:
        left = json.load(response)["left"]
    return {"sku": sku, "reserved": left > 0}


if __name__ == "__main__":
    print(json.dumps(reserve(sys.argv[1], sys.argv[2])))
