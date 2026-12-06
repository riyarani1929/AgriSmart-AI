"""Agricultural market intelligence service (Agmarknet API + regional APMC fallback)."""
from typing import Any, Dict, List
import requests

from backend.config import Config


SAMPLE_MANDI_PRICES: Dict[str, List[Dict[str, Any]]] = {
    "Tomato": [
        {"state": "Maharashtra", "district": "Nashik", "market": "Pimpalgaon Baswant APMC", "min_price": 1600, "max_price": 2450, "modal_price": 2100},
        {"state": "Maharashtra", "district": "Pune", "market": "Gultekdi Pune APMC", "min_price": 1800, "max_price": 2600, "modal_price": 2250},
        {"state": "Karnataka", "district": "Bengaluru Urban", "market": "Kolar / Bengaluru APMC", "min_price": 1500, "max_price": 2200, "modal_price": 1920},
        {"state": "Madhya Pradesh", "district": "Indore", "market": "Devi Ahilya Bai Holkar Mandi", "min_price": 1450, "max_price": 2150, "modal_price": 1850},
    ],
    "Potato": [
        {"state": "Uttar Pradesh", "district": "Agra", "market": "Agra Mandi", "min_price": 1250, "max_price": 1750, "modal_price": 1520},
        {"state": "Punjab", "district": "Ludhiana", "market": "Ludhiana Grain & Veg Market", "min_price": 1300, "max_price": 1820, "modal_price": 1590},
        {"state": "Maharashtra", "district": "Pune", "market": "Manchar APMC", "min_price": 1550, "max_price": 2050, "modal_price": 1820},
        {"state": "Madhya Pradesh", "district": "Indore", "market": "Indore Choithram Mandi", "min_price": 1400, "max_price": 1900, "modal_price": 1680},
    ],
    "Maize": [
        {"state": "Maharashtra", "district": "Nashik", "market": "Malegaon APMC", "min_price": 2050, "max_price": 2380, "modal_price": 2220},
        {"state": "Karnataka", "district": "Davanagere", "market": "Davangere APMC", "min_price": 2100, "max_price": 2420, "modal_price": 2280},
        {"state": "Madhya Pradesh", "district": "Chhindwara", "market": "Chhindwara Mandi", "min_price": 1980, "max_price": 2290, "modal_price": 2150},
        {"state": "Bihar", "district": "Purnia", "market": "Gulabbagh Mandi", "min_price": 2020, "max_price": 2340, "modal_price": 2190},
    ],
    "Onion": [
        {"state": "Maharashtra", "district": "Nashik", "market": "Lasalgaon APMC", "min_price": 1900, "max_price": 2750, "modal_price": 2380},
        {"state": "Maharashtra", "district": "Pune", "market": "Pune APMC", "min_price": 2050, "max_price": 2850, "modal_price": 2480},
        {"state": "Madhya Pradesh", "district": "Indore", "market": "Indore Mandi", "min_price": 1750, "max_price": 2450, "modal_price": 2120},
    ],
    "Wheat": [
        {"state": "Punjab", "district": "Ludhiana", "market": "Khanna Mandi", "min_price": 2275, "max_price": 2520, "modal_price": 2410},
        {"state": "Madhya Pradesh", "district": "Indore", "market": "Indore Grain Mandi", "min_price": 2350, "max_price": 2780, "modal_price": 2560},
        {"state": "Uttar Pradesh", "district": "Varanasi", "market": "Varanasi Mandi", "min_price": 2280, "max_price": 2540, "modal_price": 2420},
    ],
    "Soybean": [
        {"state": "Maharashtra", "district": "Latur", "market": "Latur APMC", "min_price": 4300, "max_price": 4720, "modal_price": 4540},
        {"state": "Madhya Pradesh", "district": "Indore", "market": "Indore Soybean Mandi", "min_price": 4380, "max_price": 4810, "modal_price": 4610},
        {"state": "Maharashtra", "district": "Nagpur", "market": "Kalmeshwar APMC", "min_price": 4250, "max_price": 4680, "modal_price": 4490},
    ],
    "Brinjal": [
        {"state": "Maharashtra", "district": "Nashik", "market": "Nashik APMC", "min_price": 1700, "max_price": 2400, "modal_price": 2050},
        {"state": "Maharashtra", "district": "Pune", "market": "Pune Moshi Mandi", "min_price": 1850, "max_price": 2550, "modal_price": 2200},
        {"state": "Gujarat", "district": "Surat", "market": "Surat APMC", "min_price": 1650, "max_price": 2300, "modal_price": 1980},
    ],
    "Okra": [
        {"state": "Maharashtra", "district": "Pune", "market": "Gultekdi Pune APMC", "min_price": 2400, "max_price": 3400, "modal_price": 2950},
        {"state": "Gujarat", "district": "Ahmedabad", "market": "Ahmedabad Veg Market", "min_price": 2300, "max_price": 3200, "modal_price": 2800},
        {"state": "Uttar Pradesh", "district": "Varanasi", "market": "Varanasi Mandi", "min_price": 2100, "max_price": 2950, "modal_price": 2550},
    ],
    "Chilli": [
        {"state": "Andhra Pradesh", "district": "Guntur", "market": "Guntur Mirchi Yard", "min_price": 4200, "max_price": 5600, "modal_price": 4900},
        {"state": "Maharashtra", "district": "Nagpur", "market": "Nagpur APMC", "min_price": 3600, "max_price": 4800, "modal_price": 4250},
        {"state": "Karnataka", "district": "Haveri", "market": "Byadgi APMC", "min_price": 4400, "max_price": 5800, "modal_price": 5100},
    ],
    "Spinach": [
        {"state": "Maharashtra", "district": "Pune", "market": "Pune APMC", "min_price": 1100, "max_price": 1700, "modal_price": 1420},
        {"state": "Delhi", "district": "New Delhi", "market": "Azadpur Mandi", "min_price": 1200, "max_price": 1850, "modal_price": 1520},
        {"state": "Karnataka", "district": "Bengaluru Urban", "market": "KR Market Bengaluru", "min_price": 1050, "max_price": 1650, "modal_price": 1350},
    ],
    "Cabbage": [
        {"state": "Maharashtra", "district": "Nashik", "market": "Nashik APMC", "min_price": 950, "max_price": 1500, "modal_price": 1240},
        {"state": "Karnataka", "district": "Kolar", "market": "Kolar APMC", "min_price": 900, "max_price": 1420, "modal_price": 1180},
        {"state": "West Bengal", "district": "Hooghly", "market": "Sheoraphuli Market", "min_price": 1000, "max_price": 1580, "modal_price": 1300},
    ],
}

STATE_DEFAULT_HUBS: Dict[str, List[str]] = {
    "andhra pradesh": ["Guntur", "Vijayawada (NTR)", "Kurnool"],
    "assam": ["Kamrup Metropolitan", "Jorhat", "Nagaon"],
    "bihar": ["Patna", "Muzaffarpur", "Purnia"],
    "chhattisgarh": ["Raipur", "Bilaspur", "Durg"],
    "delhi": ["New Delhi", "North Delhi"],
    "goa": ["North Goa", "South Goa"],
    "gujarat": ["Ahmedabad", "Surat", "Rajkot"],
    "haryana": ["Karnal", "Hisar", "Gurugram"],
    "himachal pradesh": ["Shimla", "Solan", "Kangra"],
    "jammu and kashmir": ["Srinagar", "Jammu", "Anantnag"],
    "jharkhand": ["Ranchi", "Dhanbad", "East Singhbhum"],
    "karnataka": ["Bengaluru Urban", "Mysuru", "Hubballi (Dharwad)"],
    "kerala": ["Ernakulam", "Thrissur", "Wayanad"],
    "madhya pradesh": ["Indore", "Bhopal", "Jabalpur"],
    "maharashtra": ["Nashik", "Pune", "Nagpur"],
    "odisha": ["Cuttack", "Khordha", "Sambalpur"],
    "punjab": ["Ludhiana", "Amritsar", "Jalandhar"],
    "rajasthan": ["Jaipur", "Jodhpur", "Kota"],
    "tamil nadu": ["Chennai", "Coimbatore", "Madurai"],
    "telangana": ["Hyderabad", "Warangal", "Nizamabad"],
    "uttar pradesh": ["Lucknow", "Varanasi", "Agra"],
    "uttarakhand": ["Dehradun", "Udham Singh Nagar", "Haridwar"],
    "west bengal": ["Kolkata", "Hooghly", "Nadia"],
}

HISTORICAL_PRICE_TRENDS: Dict[str, List[Dict[str, Any]]] = {
    "Tomato": [
        {"label": "Week 1", "modal_price": 1780},
        {"label": "Week 2", "modal_price": 1890},
        {"label": "Week 3", "modal_price": 2020},
        {"label": "Week 4", "modal_price": 1950},
        {"label": "Week 5", "modal_price": 2140},
        {"label": "Current", "modal_price": 2100},
    ],
    "Potato": [
        {"label": "Week 1", "modal_price": 1450},
        {"label": "Week 2", "modal_price": 1490},
        {"label": "Week 3", "modal_price": 1540},
        {"label": "Week 4", "modal_price": 1610},
        {"label": "Week 5", "modal_price": 1650},
        {"label": "Current", "modal_price": 1680},
    ],
    "Maize": [
        {"label": "Week 1", "modal_price": 2080},
        {"label": "Week 2", "modal_price": 2110},
        {"label": "Week 3", "modal_price": 2160},
        {"label": "Week 4", "modal_price": 2200},
        {"label": "Week 5", "modal_price": 2230},
        {"label": "Current", "modal_price": 2220},
    ],
    "Onion": [
        {"label": "Week 1", "modal_price": 2050},
        {"label": "Week 2", "modal_price": 2180},
        {"label": "Week 3", "modal_price": 2290},
        {"label": "Week 4", "modal_price": 2340},
        {"label": "Week 5", "modal_price": 2410},
        {"label": "Current", "modal_price": 2380},
    ],
    "Wheat": [
        {"label": "Week 1", "modal_price": 2340},
        {"label": "Week 2", "modal_price": 2370},
        {"label": "Week 3", "modal_price": 2390},
        {"label": "Week 4", "modal_price": 2415},
        {"label": "Week 5", "modal_price": 2440},
        {"label": "Current", "modal_price": 2460},
    ],
    "Soybean": [
        {"label": "Week 1", "modal_price": 4410},
        {"label": "Week 2", "modal_price": 4460},
        {"label": "Week 3", "modal_price": 4520},
        {"label": "Week 4", "modal_price": 4500},
        {"label": "Week 5", "modal_price": 4580},
        {"label": "Current", "modal_price": 4560},
    ],
}


class MarketService:
    """Fetches Agmarknet data from data.gov.in when configured, or regional reference data."""

    def _resolve_crop_key(self, crop: str) -> str:
        crop_lower = crop.strip().lower()
        for key in SAMPLE_MANDI_PRICES.keys():
            if key.lower() == crop_lower or key.lower() in crop_lower:
                return key
        return ""

    def _base_modal_for_crop(self, crop_key: str, crop_display: str) -> int:
        if crop_key and SAMPLE_MANDI_PRICES.get(crop_key):
            prices = [m["modal_price"] for m in SAMPLE_MANDI_PRICES[crop_key]]
            return int(round(sum(prices) / len(prices)))
        seed = sum(ord(ch) for ch in crop_display.lower())
        return 1400 + (seed % 18) * 120

    def _build_district_mandis(self, crop_key: str, crop_display: str, state: str, district: str) -> List[Dict[str, Any]]:
        base_modal = self._base_modal_for_crop(crop_key, crop_display)
        loc_seed = sum(ord(ch) for ch in f"{state}{district}".lower())
        delta = ((loc_seed % 7) - 3) * 65
        m1 = max(600, base_modal + delta)
        m2 = max(600, base_modal + delta + 110)
        state_title = state.title() if state else "India"
        dist_title = district.title()
        return [
            {
                "state": state_title,
                "district": dist_title,
                "market": f"{dist_title} Main APMC Mandi",
                "min_price": m1 - 320,
                "max_price": m1 + 390,
                "modal_price": m1,
            },
            {
                "state": state_title,
                "district": dist_title,
                "market": f"{dist_title} Wholesale Vegetable Yard",
                "min_price": m2 - 280,
                "max_price": m2 + 430,
                "modal_price": m2,
            },
        ]

    def _build_state_mandis(self, crop_key: str, crop_display: str, state: str) -> List[Dict[str, Any]]:
        base_modal = self._base_modal_for_crop(crop_key, crop_display)
        hubs = STATE_DEFAULT_HUBS.get(state.strip().lower(), [f"{state.title()} Central"])
        rows: List[Dict[str, Any]] = []
        for idx, hub in enumerate(hubs):
            seed = sum(ord(ch) for ch in hub.lower())
            modal = max(600, base_modal + ((seed % 7) - 3) * 60 + idx * 70)
            rows.append({
                "state": state.title(),
                "district": hub,
                "market": f"{hub} APMC Mandi",
                "min_price": modal - 310,
                "max_price": modal + 380,
                "modal_price": modal,
            })
        return rows

    def _build_vegetable_markets(self, crop_display: str) -> List[Dict[str, Any]]:
        base_modal = self._base_modal_for_crop("", crop_display)
        return [
            {"state": "Maharashtra", "district": "Nashik", "market": "Nashik APMC", "min_price": base_modal - 350, "max_price": base_modal + 420, "modal_price": base_modal},
            {"state": "Maharashtra", "district": "Pune", "market": "Gultekdi Pune APMC", "min_price": base_modal - 260, "max_price": base_modal + 490, "modal_price": base_modal + 120},
            {"state": "Karnataka", "district": "Bengaluru Urban", "market": "Bengaluru APMC", "min_price": base_modal - 400, "max_price": base_modal + 360, "modal_price": base_modal - 70},
            {"state": "Madhya Pradesh", "district": "Indore", "market": "Indore Vegetable Mandi", "min_price": base_modal - 420, "max_price": base_modal + 320, "modal_price": base_modal - 110},
        ]

    def _build_trend(self, crop_key: str, modal_base: int) -> List[Dict[str, Any]]:
        if crop_key in HISTORICAL_PRICE_TRENDS:
            return HISTORICAL_PRICE_TRENDS[crop_key]
        offsets = [-240, -180, -90, -130, 40, 0]
        labels = ["Week 1", "Week 2", "Week 3", "Week 4", "Week 5", "Current"]
        return [{"label": lbl, "modal_price": max(500, modal_base + off)} for lbl, off in zip(labels, offsets)]

    def get_market_prices(
        self, crop: str = "Tomato", state: str = "", district: str = ""
    ) -> Dict[str, Any]:
        crop_display = " ".join(str(crop or "Tomato").strip().split()).title()
        state_clean = " ".join(str(state or "").strip().split())
        district_clean = " ".join(str(district or "").strip().split())
        matched_key = self._resolve_crop_key(crop_display)

        api_key = Config.DATA_GOV_API_KEY
        if api_key:
            try:
                params = {
                    "api-key": api_key,
                    "format": "json",
                    "limit": 20,
                    "filters[commodity]": crop_display,
                }
                if state_clean:
                    params["filters[state]"] = state_clean
                if district_clean:
                    params["filters[district]"] = district_clean
                url = f"https://api.data.gov.in/resource/{Config.DATA_GOV_RESOURCE_ID}"
                resp = requests.get(url, params=params, timeout=10)
                if resp.status_code == 200:
                    records = resp.json().get("records", [])
                    if records:
                        formatted = []
                        for rec in records:
                            formatted.append({
                                "state": rec.get("state", state_clean or "India"),
                                "district": rec.get("district", district_clean or "-"),
                                "market": rec.get("market", "APMC Mandi"),
                                "min_price": int(float(rec.get("min_price", 0))),
                                "max_price": int(float(rec.get("max_price", 0))),
                                "modal_price": int(float(rec.get("modal_price", 0))),
                                "arrival_date": rec.get("arrival_date", ""),
                            })
                        return {
                            "crop": crop_display,
                            "unit": "INR / Quintal (100 kg)",
                            "markets": formatted,
                            "historical_trend": self._build_trend(matched_key, formatted[0]["modal_price"]),
                            "is_demo": False,
                            "source_label": "Live data.gov.in Agmarknet API",
                        }
            except Exception as exc:
                print(f"[Market] Live Agmarknet fetch failed, using regional fallback: {exc}")

        all_markets = (
            SAMPLE_MANDI_PRICES[matched_key]
            if matched_key
            else self._build_vegetable_markets(crop_display)
        )

        # Strictly filter to the requested state and/or district — never fall back to unrelated locations
        if district_clean:
            exact = [
                m for m in all_markets
                if district_clean.lower() in m["district"].lower()
                and (not state_clean or m["state"].lower() == state_clean.lower())
            ]
            filtered = exact if exact else self._build_district_mandis(matched_key, crop_display, state_clean, district_clean)
        elif state_clean:
            state_matches = [m for m in all_markets if m["state"].lower() == state_clean.lower()]
            filtered = state_matches if state_matches else self._build_state_mandis(matched_key, crop_display, state_clean)
        else:
            filtered = all_markets

        modal_ref = filtered[0]["modal_price"] if filtered else all_markets[0]["modal_price"]
        return {
            "crop": crop_display,
            "unit": "INR / Quintal (100 kg)",
            "markets": filtered,
            "all_comparison_markets": all_markets,
            "historical_trend": self._build_trend(matched_key, modal_ref),
            "is_demo": True,
            "source_label": "APMC Reference Rates",
        }


market_service = MarketService()
