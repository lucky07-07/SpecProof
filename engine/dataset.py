"""Prepare independent supplier documents. No model predictions are used for selection."""
import json, gzip, hashlib, re, html, urllib.request, random
from pathlib import Path
from specproof.data import read, save, DATA, ROOT

BASE=ROOT/'engine'
ART=BASE/'reports'
WORK=BASE/'work'
NEW=BASE/'data'
URL='https://raw.githubusercontent.com/BestBuyAPIs/open-data-set/master/products.json.gz'
PIN='a53b42e3e215c5ee29321e5d2054f0761cee2c42ba41fac9478763dcdd745b33'
KEYS=['Brand','Color(s)','Manufacturer Stock Number','Pack Quantity','Page Yield']
def norm(s):return re.sub('[^a-z0-9]','',s.lower())
