from __future__ import annotations

from collections import defaultdict
from datetime import datetime, timedelta, timezone
import json
import os
from pathlib import Path
from urllib import error, request

from bson import ObjectId
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from database import price_history_collection, purchases_collection, seed_stores_if_needed, stores_collection, users_collection
from schemas import ChatRequest, LoginRequest, ParseGroceriesRequest, PlanRequest, RegisterRequest, SavePurchaseRequest

app = FastAPI(title="PriceMap API", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


def _serialize_doc(doc: dict) -> dict:
    doc["id"] = str(doc.pop("_id"))
    return doc


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _parse_grocery_text_with_gemini(text: str) -> list[dict]:
    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    if not api_key:
        raise HTTPException(status_code=500, detail="Missing GEMINI_API_KEY")

    configured_model = os.getenv("GEMINI_MODEL", "gemini-2.5-flash-lite").strip() or "gemini-2.5-flash-lite"
    fallback_models = [configured_model, "gemini-2.5-flash-lite", "gemini-2.5-flash", "gemini-1.5-flash"]
    models_to_try: list[str] = []
    for model_name in fallback_models:
        if model_name not in models_to_try:
            models_to_try.append(model_name)

    prompt = (
        "Convert the user's grocery text into strict JSON only. "
        "Return an array where each item is {\"name\": string, \"quantity\": integer}. "
        "Do not include markdown. Do not include any explanation. "
        f"User text: {text}"
    )

    payload = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {
            "responseMimeType": "application/json",
            "temperature": 0,
        },
    }

    raw = None
    last_error_detail = ""
    for model in models_to_try:
        endpoint = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={api_key}"
        req = request.Request(
            endpoint,
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )

        try:
            with request.urlopen(req, timeout=20) as resp:
                raw = json.loads(resp.read().decode("utf-8"))
                break
        except error.HTTPError as exc:
            detail = exc.read().decode("utf-8", errors="ignore")
            last_error_detail = detail
            model_unavailable = exc.code == 404 and ("no longer available" in detail.lower() or "not found" in detail.lower())
            if model_unavailable:
                continue
            raise HTTPException(status_code=502, detail=f"Gemini API error: {detail}") from exc
        except error.URLError as exc:
            raise HTTPException(status_code=502, detail=f"Gemini unavailable: {exc.reason}") from exc

    if raw is None:
        raise HTTPException(status_code=502, detail=f"Gemini API error: {last_error_detail}")

    candidates = raw.get("candidates", [])
    if not candidates:
        raise HTTPException(status_code=502, detail="Gemini returned no candidates")

    parts = candidates[0].get("content", {}).get("parts", [])
    if not parts or "text" not in parts[0]:
        raise HTTPException(status_code=502, detail="Gemini returned empty content")

    try:
        parsed = json.loads(parts[0]["text"])
    except json.JSONDecodeError as exc:
        raise HTTPException(status_code=502, detail="Gemini returned invalid JSON") from exc

    if not isinstance(parsed, list):
        raise HTTPException(status_code=502, detail="Gemini output must be a JSON array")

    normalized = []
    for entry in parsed:
        if not isinstance(entry, dict):
            continue
        name = str(entry.get("name", "")).strip()
        quantity = entry.get("quantity", 1)
        if not name:
            continue
        try:
            qty = max(1, int(quantity))
        except (TypeError, ValueError):
            qty = 1
        normalized.append({"name": name, "quantity": qty})

    return normalized


def _chat_with_gemini(message: str) -> str:
    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    if not api_key:
        raise HTTPException(status_code=500, detail="Missing GEMINI_API_KEY")

    configured_model = os.getenv("GEMINI_MODEL", "gemini-2.5-flash-lite").strip() or "gemini-2.5-flash-lite"
    fallback_models = [configured_model, "gemini-2.5-flash-lite", "gemini-2.5-flash", "gemini-1.5-flash"]
    models_to_try: list[str] = []
    for model_name in fallback_models:
        if model_name not in models_to_try:
            models_to_try.append(model_name)

    stores = list(stores_collection.find())
    summary_rows: list[dict] = []
    for store in stores:
        for item in store.get("inventory", []):
            summary_rows.append(
                {
                    "store": store.get("name", ""),
                    "address": store.get("address", ""),
                    "itemId": item.get("id", ""),
                    "itemName": item.get("name", ""),
                    "price": item.get("price", 0),
                }
            )

    summary_rows.sort(key=lambda row: (row["itemName"], row["price"]))
    context_rows = summary_rows[:220]

    prompt = (
        "You are a grocery pricing assistant for South Florida. Use ONLY the provided database snapshot. "
        "If information is missing, say that clearly. Be concise and practical.\n\n"
        f"Database snapshot (JSON rows): {json.dumps(context_rows)}\n\n"
        f"User question: {message}"
    )

    payload = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {"temperature": 0.2},
    }

    raw = None
    last_error_detail = ""
    for model in models_to_try:
        endpoint = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={api_key}"
        req = request.Request(
            endpoint,
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )

        try:
            with request.urlopen(req, timeout=20) as resp:
                raw = json.loads(resp.read().decode("utf-8"))
                break
        except error.HTTPError as exc:
            detail = exc.read().decode("utf-8", errors="ignore")
            last_error_detail = detail
            model_unavailable = exc.code == 404 and ("no longer available" in detail.lower() or "not found" in detail.lower())
            if model_unavailable:
                continue
            raise HTTPException(status_code=502, detail=f"Gemini API error: {detail}") from exc
        except error.URLError as exc:
            raise HTTPException(status_code=502, detail=f"Gemini unavailable: {exc.reason}") from exc

    if raw is None:
        raise HTTPException(status_code=502, detail=f"Gemini API error: {last_error_detail}")

    candidates = raw.get("candidates", [])
    if not candidates:
        raise HTTPException(status_code=502, detail="Gemini returned no candidates")

    parts = candidates[0].get("content", {}).get("parts", [])
    if not parts or "text" not in parts[0]:
        raise HTTPException(status_code=502, detail="Gemini returned empty content")

    return parts[0]["text"].strip()


def _seed_price_history_if_needed() -> None:
    if price_history_collection.count_documents({}) > 0:
        return

    stores = list(stores_collection.find())
    today = datetime.now(timezone.utc).date()
    docs: list[dict] = []

    for days_ago in range(0, 14):
        snapshot_day = today - timedelta(days=days_ago)
        snapshot_time = datetime(snapshot_day.year, snapshot_day.month, snapshot_day.day, tzinfo=timezone.utc).isoformat()
        for store in stores:
            store_id = str(store["_id"])
            for item in store.get("inventory", []):
                key = f"{store_id}:{item.get('id', '')}:{days_ago}"
                # Stable +/- 6% synthetic fluctuation for demo history.
                drift = ((sum(ord(ch) for ch in key) % 13) - 6) / 100
                base_price = float(item.get("price", 0))
                simulated_price = round(max(0.5, base_price * (1 + drift)), 2)
                docs.append(
                    {
                        "storeId": store_id,
                        "storeName": store.get("name", ""),
                        "storeAddress": store.get("address", ""),
                        "itemId": item.get("id", ""),
                        "itemName": item.get("name", ""),
                        "price": simulated_price,
                        "capturedAt": snapshot_time,
                    }
                )

    if docs:
        price_history_collection.insert_many(docs)


def _catalog_index(stores: list[dict]) -> dict[str, dict]:
    catalog: dict[str, dict] = {}
    for store in stores:
        for item in store.get("inventory", []):
            item_id = item["id"]
            if item_id not in catalog:
                catalog[item_id] = {
                    "id": item_id,
                    "name": item["name"],
                    "category": item.get("category", "Other"),
                    "image": item.get("image", ""),
                }
    return catalog


def _best_plan(stores: list[dict], requested_items: list[dict]) -> dict:
    item_choices = []
    grouped_stores: dict[str, dict] = defaultdict(lambda: {"items": [], "subtotal": 0.0})
    mixed_total = 0.0
    stores_by_id = {str(store["_id"]): store for store in stores}

    # Build cheapest-per-item mixed strategy.
    for requested in requested_items:
        best_option = None
        for store in stores:
            for inv in store.get("inventory", []):
                if inv["id"] != requested["itemId"]:
                    continue
                if not inv.get("inStock", True):
                    continue

                line_total = inv["price"] * requested["quantity"]
                candidate = {
                    "storeId": str(store["_id"]),
                    "storeName": store["name"],
                    "itemId": inv["id"],
                    "itemName": inv["name"],
                    "price": inv["price"],
                    "quantity": requested["quantity"],
                    "lineTotal": round(line_total, 2),
                }
                if best_option is None or candidate["lineTotal"] < best_option["lineTotal"]:
                    best_option = candidate

        if best_option is None:
            raise HTTPException(status_code=400, detail=f"Item not available: {requested['itemId']}")

        item_choices.append(best_option)
        mixed_total += best_option["lineTotal"]
        grouped = grouped_stores[best_option["storeId"]]
        grouped["storeName"] = best_option["storeName"]
        grouped["address"] = stores_by_id[best_option["storeId"]].get("address", "")
        grouped["lat"] = stores_by_id[best_option["storeId"]].get("lat")
        grouped["lng"] = stores_by_id[best_option["storeId"]].get("lng")
        grouped["items"].append(best_option)
        grouped["subtotal"] += best_option["lineTotal"]

    # Build single-store baseline strategy.
    best_single_store = None
    for store in stores:
        store_total = 0.0
        all_found = True
        for requested in requested_items:
            match = next((inv for inv in store.get("inventory", []) if inv["id"] == requested["itemId"] and inv.get("inStock", True)), None)
            if match is None:
                all_found = False
                break
            store_total += match["price"] * requested["quantity"]

        if all_found:
            candidate = {
                "storeId": str(store["_id"]),
                "storeName": store["name"],
                "total": round(store_total, 2),
            }
            if best_single_store is None or candidate["total"] < best_single_store["total"]:
                best_single_store = candidate

    mixed_total = round(mixed_total, 2)
    single_total = best_single_store["total"] if best_single_store else mixed_total
    savings = round(max(0, single_total - mixed_total), 2)

    route_stops = [
        {
            "storeId": store_id,
            "storeName": payload["storeName"],
            "address": payload.get("address", ""),
            "subtotal": round(payload["subtotal"], 2),
            "lat": payload.get("lat"),
            "lng": payload.get("lng"),
        }
        for store_id, payload in grouped_stores.items()
    ]

    return {
        "items": item_choices,
        "mixedTotal": mixed_total,
        "singleStoreBest": best_single_store,
        "savings": savings,
        "routeStops": route_stops,
    }


@app.on_event("startup")
def startup_seed_data() -> None:
    data_file = Path(__file__).parent / "data" / "mock_groceries.json"
    seed_stores_if_needed(data_file)
    _seed_price_history_if_needed()


@app.get("/health")
def health() -> dict:
    return {"status": "ok", "time": _utc_now()}


@app.post("/api/auth/register")
def register(payload: RegisterRequest) -> dict:
    existing = users_collection.find_one({"email": payload.email.lower()})
    if existing:
        raise HTTPException(status_code=400, detail="Email already registered")

    result = users_collection.insert_one(
        {
            "name": payload.name,
            "email": payload.email.lower(),
            "password": payload.password,
            "homeAddress": payload.home_address,
            "preferredStores": [],
            "createdAt": _utc_now(),
        }
    )

    user = users_collection.find_one({"_id": result.inserted_id})
    if not user:
        raise HTTPException(status_code=500, detail="Unable to create user")

    user.pop("password", None)
    return {"user": _serialize_doc(user)}


@app.post("/api/auth/login")
def login(payload: LoginRequest) -> dict:
    user = users_collection.find_one({"email": payload.email.lower(), "password": payload.password})
    if not user:
        raise HTTPException(status_code=401, detail="Invalid email or password")

    user.pop("password", None)
    return {"user": _serialize_doc(user)}


@app.get("/api/stores")
def stores() -> dict:
    docs = [_serialize_doc(doc) for doc in stores_collection.find()]
    return {"stores": docs}


@app.get("/api/catalog")
def catalog() -> dict:
    stores = list(stores_collection.find())
    items = list(_catalog_index(stores).values())
    items.sort(key=lambda item: item["name"])
    return {"items": items}


@app.post("/api/ai/parse-groceries")
def parse_groceries(payload: ParseGroceriesRequest) -> dict:
    parsed_items = _parse_grocery_text_with_gemini(payload.text)
    return {"items": parsed_items}


@app.post("/api/ai/chat")
def chat(payload: ChatRequest) -> dict:
    answer = _chat_with_gemini(payload.message)
    return {"answer": answer}


@app.post("/api/plan")
def plan(payload: PlanRequest) -> dict:
    if not ObjectId.is_valid(payload.user_id):
        raise HTTPException(status_code=400, detail="Invalid user id")

    user = users_collection.find_one({"_id": ObjectId(payload.user_id)})
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    stores = list(stores_collection.find())
    requested_items = [{"itemId": item.item_id, "quantity": item.quantity} for item in payload.items]
    plan_result = _best_plan(stores, requested_items)

    return {
        "user": {
            "id": str(user["_id"]),
            "name": user["name"],
            "homeAddress": user.get("homeAddress", ""),
            "preferredStores": user.get("preferredStores", []),
        },
        "plan": plan_result,
    }


@app.post("/api/purchases")
def save_purchase(payload: SavePurchaseRequest) -> dict:
    if not ObjectId.is_valid(payload.user_id):
        raise HTTPException(status_code=400, detail="Invalid user id")

    user = users_collection.find_one({"_id": ObjectId(payload.user_id)})
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    result = purchases_collection.insert_one(
        {
            "userId": payload.user_id,
            "plan": payload.plan,
            "startLocation": payload.start_location,
            "createdAt": _utc_now(),
        }
    )

    return {"id": str(result.inserted_id)}


@app.get("/api/purchases/{user_id}")
def purchase_history(user_id: str) -> dict:
    if not ObjectId.is_valid(user_id):
        raise HTTPException(status_code=400, detail="Invalid user id")

    cursor = purchases_collection.find({"userId": user_id}).sort("createdAt", -1)
    history = [_serialize_doc(doc) for doc in cursor]
    return {"history": history}


@app.get("/api/purchase/{purchase_id}")
def purchase_detail(purchase_id: str) -> dict:
    if not ObjectId.is_valid(purchase_id):
        raise HTTPException(status_code=400, detail="Invalid purchase id")

    purchase = purchases_collection.find_one({"_id": ObjectId(purchase_id)})
    if not purchase:
        raise HTTPException(status_code=404, detail="Purchase not found")

    return {"purchase": _serialize_doc(purchase)}


@app.get("/api/price-history/{item_id}")
def price_history(item_id: str) -> dict:
    cursor = (
        price_history_collection.find({"itemId": item_id}, {"_id": 0})
        .sort([("capturedAt", 1), ("price", 1)])
        .limit(300)
    )
    rows = list(cursor)
    return {"rows": rows}
