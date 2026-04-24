from __future__ import annotations

import json
import os
from pathlib import Path

from dotenv import load_dotenv
from pymongo import MongoClient

load_dotenv()

MONGODB_URI = os.getenv("MONGODB_URI", "mongodb://localhost:27017")
MONGODB_DB = os.getenv("MONGODB_DB", "pricemap")

client = MongoClient(MONGODB_URI)
db = client[MONGODB_DB]

users_collection = db["users"]
stores_collection = db["stores"]
purchases_collection = db["purchases"]
price_history_collection = db["price_history"]


def seed_stores_if_needed(data_file: Path) -> None:
    if stores_collection.count_documents({}) > 0:
        return

    with data_file.open("r", encoding="utf-8") as file:
        payload = json.load(file)

    stores = payload.get("stores", [])
    if stores:
        stores_collection.insert_many(stores)
