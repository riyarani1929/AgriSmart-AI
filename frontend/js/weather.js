(function () {
  window.AgriApp.initAppShell("weather");

  let forecastChart = null;

  const stateInput = document.getElementById("wxState");
  const stateDatalist = document.getElementById("stateSuggestions");
  const districtSelect = document.getElementById("wxDistrict");
  const cropInput = document.getElementById("wxCrop");
  const stateMap = window.INDIA_STATE_DISTRICTS || {};
  const stateNames = Object.keys(stateMap);

  // Populate state suggestions
  if (stateDatalist) {
    stateDatalist.innerHTML = stateNames
      .map((s) => `<option value="${s}"></option>`)
      .join("");
  }

  function resolveMatchedState(rawValue) {
    const val = (rawValue || "").trim().toLowerCase();
    if (!val) return null;
    const exact = stateNames.find((s) => s.toLowerCase() === val);
    if (exact) return exact;
    const prefixMatches = stateNames.filter((s) => s.toLowerCase().startsWith(val));
    if (prefixMatches.length === 1) return prefixMatches[0];
    return null;
  }

  function updateDistrictOptions() {
    const matchedState = resolveMatchedState(stateInput.value);
    if (!matchedState) {
      districtSelect.innerHTML = '<option value="">Enter a state first...</option>';
      return;
    }
    const districts = stateMap[matchedState] || [];
    districtSelect.innerHTML =
      `<option value="">Select District in ${matchedState} (${districts.length})...</option>` +
      districts.map((d) => `<option value="${d}">${d}</option>`).join("");
  }

  stateInput.addEventListener("input", updateDistrictOptions);
  stateInput.addEventListener("change", () => {
    const matched = resolveMatchedState(stateInput.value);
    if (matched) {
      stateInput.value = matched;
    }
    updateDistrictOptions();
  });

  function renderInitialPrompt() {
    document.getElementById("wxTemp").textContent = "--°C";
    document.getElementById("wxCondition").textContent = "Awaiting location";
    document.getElementById("wxHumidity").textContent = "--%";
    document.getElementById("wxRain").textContent = "--%";
    document.getElementById("wxWind").textContent = "-- km/h";
    document.getElementById("wxLocation").textContent = "Select State & District";
    document.getElementById("wxAlertsContainer").innerHTML =
      '<div class="alert-box alert-info"><span>🌦️</span><div>Enter a <strong>State</strong>, pick a <strong>District</strong>, and type any <strong>Vegetable / Crop</strong> above, then click <strong>Check Forecast</strong>.</div></div>';
    document.getElementById("wxAdvisoriesList").innerHTML = "";
    document.getElementById("wxForecastCards").innerHTML = "";
  }

  async function loadWeather() {
    const rawState = stateInput.value.trim();
    const matchedState = resolveMatchedState(rawState) || rawState;
    const district = districtSelect.value.trim();
    const crop = cropInput.value.trim();

    if (!matchedState) {
      window.AgriApp.toast("Please enter a state name.", true);
      stateInput.focus();
      return;
    }
    if (!district) {
      window.AgriApp.toast("Please select a district for the chosen state.", true);
      districtSelect.focus();
      return;
    }
    if (!crop) {
      window.AgriApp.toast("Please enter a vegetable or crop name.", true);
      cropInput.focus();
      return;
    }

    const farmerId = encodeURIComponent(window.AgriApp.getFarmerId());

    try {
      const url = `/api/weather?farmer_id=${farmerId}&state=${encodeURIComponent(matchedState)}&district=${encodeURIComponent(district)}&crop=${encodeURIComponent(crop)}`;
      const res = await window.AgriApp.apiFetch(url);
      const wx = res.weather;
      const c = wx.current;

      window.AgriApp.renderModeBadge(
        document.getElementById("weatherSourceBadge"),
        false,
        "",
        "Regional Weather Feed"
      );

      document.getElementById("wxTemp").textContent = `${c.temperature_c}°C`;
      document.getElementById("wxCondition").textContent = c.condition;
      document.getElementById("wxHumidity").textContent = `${c.humidity}%`;
      document.getElementById("wxRain").textContent = `${c.rainfall_probability}%`;
      document.getElementById("wxWind").textContent = `${c.wind_speed_kmh} km/h`;
      document.getElementById("wxLocation").textContent = wx.location;

      const alertsEl = document.getElementById("wxAlertsContainer");
      alertsEl.innerHTML = (wx.alerts || [])
        .map((a) => {
          const cls = a.severity === "high" ? "alert-danger" : a.severity === "moderate" ? "alert-warning" : "alert-success";
          return `<div class="alert-box ${cls}"><span>⚠️</span><div><strong>${a.title}</strong><div style="font-size:0.88rem;">${a.message}</div></div></div>`;
        })
        .join("");

      document.getElementById("wxAdvisoriesList").innerHTML = (wx.advisories || [])
        .map((adv) => `<li>${adv}</li>`)
        .join("");

      const fc = wx.forecast || [];
      document.getElementById("wxForecastCards").innerHTML = fc
        .map(
          (f) => `<div class="kpi-card">
            <div class="kpi-label">${f.date}</div>
            <div class="kpi-value" style="font-size:1.3rem;">${f.temp_c}°C</div>
            <div class="kpi-sub">${f.condition}</div>
            <div class="kpi-sub">Rain: ${f.rain_prob}% • RH: ${f.humidity}%</div>
          </div>`
        )
        .join("");

      if (forecastChart) forecastChart.destroy();
      forecastChart = new Chart(document.getElementById("wxForecastChart"), {
        type: "line",
        data: {
          labels: fc.map((f) => f.date),
          datasets: [
            { label: "Temp (°C)", data: fc.map((f) => f.temp_c), borderColor: "#1B5E35", tension: 0.3 },
            { label: "Rain Probability (%)", data: fc.map((f) => f.rain_prob), borderColor: "#1D6FA5", backgroundColor: "rgba(29,111,165,0.14)", fill: true, tension: 0.3 },
          ],
        },
        options: { responsive: true, plugins: { legend: { position: "bottom" } } },
      });
    } catch (err) {
      window.AgriApp.toast(err.message, true);
    }
  }

  document.getElementById("weatherFilterForm").addEventListener("submit", (e) => {
    e.preventDefault();
    loadWeather();
  });

  renderInitialPrompt();
})();
