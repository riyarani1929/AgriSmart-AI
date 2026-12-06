"""Smart irrigation & soil monitoring service combining agronomic rules and ML estimation."""
from typing import Any, Dict, List
import numpy as np
from sklearn.tree import DecisionTreeRegressor

from backend.config import Config


class IrrigationService:
    """Computes explainable irrigation recommendations and water usage estimates."""

    def __init__(self):
        # Train a small, transparent DecisionTreeRegressor on agronomic moisture-temp-water rules
        # Features: [moisture_deficit_pct, temperature_c] -> recommended liters per acre (drip estimate)
        X = np.array([
            [0, 22], [0, 30], [0, 38],
            [5, 25], [10, 28], [15, 30],
            [20, 32], [25, 35], [30, 38],
        ], dtype=float)
        y = np.array([0, 0, 0, 180, 260, 340, 420, 510, 620], dtype=float)
        self._water_model = DecisionTreeRegressor(max_depth=4, random_state=42)
        self._water_model.fit(X, y)

    def _resolve_thresholds(self, crop: str) -> Dict[str, int]:
        crop_lower = crop.strip().lower()
        for key, band in Config.CROP_THRESHOLDS.items():
            if key.lower() == crop_lower or key.lower() in crop_lower:
                return band.copy()
        return {"min_optimal": 45, "max_optimal": 70, "critical_low": 30}

    def evaluate_reading(
        self,
        soil_moisture: float,
        temperature: float,
        crop: str = "Vegetable",
        soil_type: str = "Loamy",
        humidity: float = 60.0,
    ) -> Dict[str, Any]:
        crop = " ".join(str(crop or "Vegetable").strip().split()).title()
        thresholds = self._resolve_thresholds(crop)

        # Adjust threshold slightly by soil water retention
        soil_note = "Standard loamy retention."
        if "sandy" in soil_type.lower():
            thresholds["min_optimal"] += 5
            thresholds["critical_low"] += 5
            soil_note = "Sandy soil drains quickly (+5% moisture threshold applied)."
        elif "clay" in soil_type.lower() or "black" in soil_type.lower():
            thresholds["min_optimal"] -= 3
            soil_note = "Clay/Black cotton soil retains water longer (-3% moisture threshold applied)."

        # Adjust for high evaporation temperatures
        heat_note = ""
        if temperature >= 34:
            thresholds["min_optimal"] += 3
            heat_note = f"High ambient temperature ({temperature}°C) increases evapotranspiration."

        min_opt = thresholds["min_optimal"]
        max_opt = thresholds["max_optimal"]
        crit_low = thresholds["critical_low"]

        reasons: List[str] = [
            f"Target soil moisture range for {crop}: {min_opt}%-{max_opt}% (critical low: {crit_low}%).",
            soil_note,
        ]
        if heat_note:
            reasons.append(heat_note)

        if soil_moisture < crit_low:
            status = "Critical Low"
            irrigation_status = "Irrigation Needed Urgently"
            urgency = "high"
            recommendation = (
                f"Soil moisture ({soil_moisture}%) is below the critical threshold ({crit_low}%) for {crop}. "
                "Recommend starting drip or root-zone irrigation early in the morning or evening to prevent wilt."
            )
            reasons.append(f"Measured moisture ({soil_moisture}%) is {round(min_opt - soil_moisture, 1)}% below optimal minimum.")
        elif soil_moisture < min_opt:
            status = "Slightly Dry"
            irrigation_status = "Irrigation Recommended"
            urgency = "medium"
            recommendation = (
                f"Soil moisture ({soil_moisture}%) is below optimal ({min_opt}%). "
                "Schedule a controlled morning irrigation cycle and apply organic mulch to conserve soil water."
            )
            reasons.append(f"Measured moisture ({soil_moisture}%) is {round(min_opt - soil_moisture, 1)}% below optimal minimum.")
        elif soil_moisture <= max_opt:
            status = "Optimal"
            irrigation_status = "No Irrigation Needed"
            urgency = "low"
            recommendation = (
                f"Soil moisture ({soil_moisture}%) is within the ideal {min_opt}%-{max_opt}% band for {crop}. "
                "Hold irrigation today to conserve water and prevent root rot."
            )
            reasons.append("Moisture is in the optimal target zone.")
        else:
            status = "Over-Saturated"
            irrigation_status = "Pause Irrigation & Check Drainage"
            urgency = "medium"
            recommendation = (
                f"Soil moisture ({soil_moisture}%) exceeds the optimal ceiling ({max_opt}%). "
                "Pause watering immediately and ensure excess water can drain to protect roots from fungal stress."
            )
            reasons.append(f"Measured moisture ({soil_moisture}%) is {round(soil_moisture - max_opt, 1)}% above optimal maximum.")

        deficit = max(0.0, min_opt - soil_moisture)
        est_liters_per_acre = float(self._water_model.predict(np.array([[deficit, temperature]]))[0])

        return {
            "crop": crop,
            "soil_type": soil_type,
            "soil_moisture": round(float(soil_moisture), 1),
            "temperature": round(float(temperature), 1),
            "humidity": round(float(humidity), 1),
            "soil_condition": status,
            "irrigation_status": irrigation_status,
            "urgency": urgency,
            "recommendation": recommendation,
            "explanation_reasons": reasons,
            "thresholds": thresholds,
            "estimated_water_liters_per_acre": round(est_liters_per_acre),
            "sustainability_tip": (
                "Using drip irrigation with crop-residue mulching can reduce water evaporation by 25-35% "
                "compared to flood irrigation."
            ),
            "advisory_only_note": "Decision support only — AgriSmart AI provides recommendations and does not trigger automated valves.",
        }


irrigation_service = IrrigationService()
