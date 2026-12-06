(function () {
  window.AgriApp.initAppShell("irrigation");

  let moistureChart = null;
  let waterChart = null;

  function updateGauge(moisture, crop) {
    const clamped = Math.max(0, Math.min(100, Number(moisture) || 0));
    const deg = Math.round((clamped / 100) * 360);
    const ringColor = clamped < 32 ? "#C53030" : clamped < 45 ? "#F4C95D" : "#70AD47";
    const ring = document.getElementById("moistureGaugeRing");
    ring.style.background = `conic-gradient(${ringColor} ${deg}deg, #E2ECE3 ${deg}deg)`;
    document.getElementById("gaugePercent").textContent = `${clamped}%`;
    document.getElementById("gaugeCrop").textContent = crop || "--";
  }

  function renderEvaluation(evalData, latest) {
    updateGauge(evalData.soil_moisture, evalData.crop);
    document.getElementById("sensorTemp").textContent = `${evalData.temperature}°C`;
    document.getElementById("soilCond").textContent = evalData.soil_condition;
    document.getElementById("irrStatus").textContent = evalData.irrigation_status;
    document.getElementById("irrRecText").innerHTML = `<strong>${evalData.irrigation_status}:</strong> ${evalData.recommendation}<br><small>${evalData.advisory_only_note}</small>`;

    const box = document.getElementById("irrRecBox");
    box.className = `alert-box ${evalData.urgency === "high" ? "alert-danger" : evalData.urgency === "medium" ? "alert-warning" : "alert-success"}`;

    document.getElementById("irrReasonsList").innerHTML = (evalData.explanation_reasons || [])
      .map((r) => `<li>${r}</li>`)
      .join("");

    if (latest && latest.timestamp) {
      document.getElementById("lastSensorUpdate").textContent = `Updated: ${new Date(latest.timestamp).toLocaleString()}`;
      window.AgriApp.renderModeBadge(
        document.getElementById("irrigationDataBadge"),
        false,
        "",
        "Soil Telemetry Active"
      );
    }
  }

  function resetEmptyState() {
    updateGauge(0, "No Data");
    document.getElementById("gaugePercent").textContent = "--%";
    document.getElementById("sensorTemp").textContent = "--°C";
    document.getElementById("soilCond").textContent = "No Data";
    document.getElementById("irrStatus").textContent = "No Readings";
    document.getElementById("lastSensorUpdate").textContent = "Updated: --";
    const box = document.getElementById("irrRecBox");
    box.className = "alert-box alert-info";
    document.getElementById("irrRecText").innerHTML =
      "No soil sensor readings recorded yet. Send an ESP32 reading or use the simulator below to analyze soil moisture.";
    document.getElementById("irrReasonsList").innerHTML = "";
  }

  async function loadSensorHistory() {
    try {
      const farmerId = encodeURIComponent(window.AgriApp.getFarmerId());
      const res = await window.AgriApp.apiFetch(`/api/sensor-history?farmer_id=${farmerId}`);
      if (res.evaluation) {
        renderEvaluation(res.evaluation, res.latest);
      } else {
        resetEmptyState();
      }

      const history = res.history || [];
      const clearBtn = document.getElementById("clearSensorHistoryBtn");
      if (clearBtn) clearBtn.disabled = !history.length;

      const tbody = document.getElementById("sensorHistoryBody");
      if (tbody) {
        if (!history.length) {
          tbody.innerHTML = '<tr><td colspan="7">No soil sensor readings recorded yet.</td></tr>';
        } else {
          const newestFirst = history.slice().reverse();
          tbody.innerHTML = newestFirst
            .map((h) => {
              const dt = h.timestamp ? new Date(h.timestamp).toLocaleString() : "-";
              const srcBadge = '<span class="badge badge-live">IoT Sensor</span>';
              return `<tr>
                <td>${dt}</td>
                <td>${h.crop || "-"}</td>
                <td><strong>${h.soil_moisture}%</strong></td>
                <td>${h.temperature}°C</td>
                <td>${h.soil_condition || "-"}</td>
                <td>${srcBadge}</td>
                <td><button type="button" class="btn btn-danger-outline btn-sm" data-delete-sensor="${h.id}">Delete</button></td>
              </tr>`;
            })
            .join("");

          tbody.querySelectorAll("[data-delete-sensor]").forEach((btn) => {
            btn.addEventListener("click", () => {
              const id = encodeURIComponent(btn.dataset.deleteSensor);
              window.AgriApp.confirmAndDelete(
                `/api/sensor-history/${id}?farmer_id=${farmerId}`,
                "Delete this soil sensor reading?",
                loadSensorHistory
              );
            });
          });
        }
      }

      const labels = history.map((h) => (h.timestamp ? h.timestamp.slice(5, 16).replace("T", " ") : "-"));
      const moistures = history.map((h) => h.soil_moisture);
      const temps = history.map((h) => h.temperature);
      const waterEst = history.map((h) => h.water_liters_estimated || 0);

      if (moistureChart) moistureChart.destroy();
      moistureChart = new Chart(document.getElementById("irrMoistureChart"), {
        type: "line",
        data: {
          labels,
          datasets: [
            { label: "Soil Moisture (%)", data: moistures, borderColor: "#1B5E35", backgroundColor: "rgba(112,173,71,0.18)", fill: true, tension: 0.3 },
            { label: "Temp (°C)", data: temps, borderColor: "#E09F1F", tension: 0.3 },
          ],
        },
        options: { responsive: true, plugins: { legend: { position: "bottom" } } },
      });

      if (waterChart) waterChart.destroy();
      waterChart = new Chart(document.getElementById("irrWaterChart"), {
        type: "bar",
        data: {
          labels,
          datasets: [
            { label: "Estimated Drip Allocation (L/acre)", data: waterEst, backgroundColor: "#70AD47", borderRadius: 6 },
          ],
        },
        options: { responsive: true, plugins: { legend: { position: "bottom" } } },
      });
    } catch (err) {
      window.AgriApp.toast(err.message, true);
    }
  }

  const clearSensorBtn = document.getElementById("clearSensorHistoryBtn");
  if (clearSensorBtn) {
    clearSensorBtn.addEventListener("click", () => {
      const farmerId = encodeURIComponent(window.AgriApp.getFarmerId());
      window.AgriApp.confirmAndDelete(
        `/api/sensor-history?farmer_id=${farmerId}`,
        "Delete ALL saved soil & sensor history?",
        loadSensorHistory
      );
    });
  }

  document.getElementById("sensorSimForm").addEventListener("submit", async (e) => {
    e.preventDefault();
    const cropVal = (document.getElementById("simCrop").value || "").trim();
    if (!cropVal) {
      window.AgriApp.toast("Please enter a vegetable or crop name.", true);
      document.getElementById("simCrop").focus();
      return;
    }
    const btn = document.getElementById("simSubmitBtn");
    btn.disabled = true;
    try {
      const payload = {
        farmer_id: window.AgriApp.getFarmerId(),
        soil_moisture: parseFloat(document.getElementById("simMoisture").value),
        temperature: parseFloat(document.getElementById("simTemp").value),
        crop: cropVal,
        is_demo: true,
      };
      await window.AgriApp.apiFetch("/api/sensor-data", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });
      window.AgriApp.toast("Sensor reading logged via POST /api/sensor-data.");
      loadSensorHistory();
    } catch (err) {
      window.AgriApp.toast(err.message, true);
    } finally {
      btn.disabled = false;
    }
  });

  loadSensorHistory();
})();
