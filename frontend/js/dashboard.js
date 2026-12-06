(function () {
  window.AgriApp.initAppShell("dashboard");

  let moistureChart = null;
  let healthChart = null;

  async function loadDashboard() {
    try {
      const farmerId = encodeURIComponent(window.AgriApp.getFarmerId());
      const data = await window.AgriApp.apiFetch(`/api/dashboard?farmer_id=${farmerId}`);

      const p = data.profile || {};
      document.getElementById("dashFarmerName").textContent = p.full_name || "Farmer";
      document.getElementById("dashLocationMeta").textContent = `${p.district || "Nashik"}, ${p.state || "Maharashtra"} • Crop: ${p.main_crop || "Tomato"} • Farm Size: ${p.farm_size_acres || 2.5} acres`;

      const irr = data.irrigation;
      document.getElementById("kpiMoisture").textContent = irr ? `${irr.soil_moisture}%` : "--%";
      document.getElementById("kpiIrrigationStatus").textContent = irr ? irr.irrigation_status : "No sensor readings yet";
      window.AgriApp.renderModeBadge(
        document.getElementById("sensorBadge"),
        false,
        "",
        data.latest_sensor ? "IoT Telemetry" : "No Sensor Data"
      );

      const wx = data.weather || {};
      const curWx = wx.current || {};
      document.getElementById("kpiTemp").textContent = `${curWx.temperature_c ?? "--"}°C`;
      document.getElementById("kpiWeatherCond").textContent = `${curWx.condition || "--"} • Rain ${curWx.rainfall_probability ?? "--"}%`;
      window.AgriApp.renderModeBadge(
        document.getElementById("weatherBadge"),
        false,
        "",
        "Regional Forecast"
      );

      const hs = data.crop_health_summary || {};
      document.getElementById("kpiScans").textContent = `${hs.total_scans ?? 0} Scans`;
      document.getElementById("kpiHealthSub").textContent = `${hs.healthy_scans ?? 0} Healthy • ${hs.alert_scans ?? 0} Disease Alerts`;

      const mh = data.market_highlight || {};
      const firstMkt = (mh.markets && mh.markets[0]) || null;
      document.getElementById("kpiMarketPrice").textContent = firstMkt ? `₹${firstMkt.modal_price}/qtl` : "N/A";
      document.getElementById("kpiMarketName").textContent = firstMkt ? `${mh.crop} @ ${firstMkt.market}` : "Check Market page";
      window.AgriApp.renderModeBadge(
        document.getElementById("marketBadge"),
        false,
        "",
        "APMC Mandi"
      );

      // Alerts
      const alertsBox = document.getElementById("dashAlertsList");
      alertsBox.innerHTML = "";
      (wx.alerts || []).forEach((al) => {
        const cls = al.severity === "high" ? "alert-danger" : al.severity === "moderate" ? "alert-warning" : "alert-success";
        const div = document.createElement("div");
        div.className = `alert-box ${cls}`;
        div.innerHTML = `<span>🔔</span><div><strong>${al.title}</strong><div style="font-size:0.88rem;">${al.message}</div></div>`;
        alertsBox.appendChild(div);
      });

      // Market list
      const mktBox = document.getElementById("dashMarketList");
      mktBox.innerHTML = "";
      (mh.markets || []).forEach((m) => {
        const div = document.createElement("div");
        div.className = "kpi-card";
        div.innerHTML = `<strong>${m.market}</strong><div class="kpi-sub">${m.district}, ${m.state}</div><div style="margin-top:6px;">Modal: <strong>₹${m.modal_price}/qtl</strong> (Min ₹${m.min_price} - Max ₹${m.max_price})</div>`;
        mktBox.appendChild(div);
      });

      // Moisture Trend Chart
      const trend = data.sensor_trend || [];
      const labels = trend.map((r) => (r.timestamp ? r.timestamp.slice(5, 10) : "Now"));
      const mVals = trend.map((r) => r.soil_moisture);
      const tVals = trend.map((r) => r.temperature);

      if (moistureChart) moistureChart.destroy();
      moistureChart = new Chart(document.getElementById("dashMoistureChart"), {
        type: "line",
        data: {
          labels,
          datasets: [
            {
              label: "Soil Moisture (%)",
              data: mVals,
              borderColor: "#1B5E35",
              backgroundColor: "rgba(112, 173, 71, 0.18)",
              fill: true,
              tension: 0.32,
            },
            {
              label: "Temperature (°C)",
              data: tVals,
              borderColor: "#E09F1F",
              backgroundColor: "transparent",
              tension: 0.32,
            },
          ],
        },
        options: { responsive: true, plugins: { legend: { position: "bottom" } } },
      });

      // Health Doughnut Chart
      if (healthChart) healthChart.destroy();
      const healthy = hs.healthy_scans || 0;
      const alerts = hs.alert_scans || 0;
      healthChart = new Chart(document.getElementById("dashHealthChart"), {
        type: "doughnut",
        data: {
          labels: ["Healthy Scans", "Disease Alerts"],
          datasets: [
            {
              data: healthy + alerts > 0 ? [healthy, alerts] : [1, 0],
              backgroundColor: ["#70AD47", "#F4C95D"],
              borderWidth: 0,
            },
          ],
        },
        options: { responsive: true, plugins: { legend: { position: "bottom" } } },
      });
    } catch (err) {
      window.AgriApp.toast(err.message, true);
    }
  }

  loadDashboard();
})();
