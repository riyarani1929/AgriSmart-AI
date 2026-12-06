(function () {
  window.AgriApp.initAppShell("profile");

  const farmerId = window.AgriApp.getFarmerId();

  function renderHistoryList(containerId, items, emptyText, renderBody, deletePrefix) {
    const container = document.getElementById(containerId);
    if (!items.length) {
      container.innerHTML = `<p class='kpi-sub'>${emptyText}</p>`;
      return;
    }
    container.innerHTML = items
      .map(
        (item) => `<div class="kpi-card" style="display:flex;justify-content:space-between;align-items:flex-start;gap:12px;">
          <div style="min-width:0;flex:1;">${renderBody(item)}</div>
          <button type="button" class="btn btn-danger-outline btn-sm" data-del-url="${deletePrefix}/${encodeURIComponent(item.id)}?farmer_id=${encodeURIComponent(farmerId)}">Delete</button>
        </div>`
      )
      .join("");

    container.querySelectorAll("[data-del-url]").forEach((btn) => {
      btn.addEventListener("click", () => {
        window.AgriApp.confirmAndDelete(btn.dataset.delUrl, "Delete this saved record?", loadProfileAndLogs);
      });
    });
  }

  async function loadProfileAndLogs() {
    try {
      const [profRes, disRes, senRes, chatRes] = await Promise.all([
        window.AgriApp.apiFetch(`/api/farmer-profile?farmer_id=${encodeURIComponent(farmerId)}`),
        window.AgriApp.apiFetch(`/api/disease-history?farmer_id=${encodeURIComponent(farmerId)}`),
        window.AgriApp.apiFetch(`/api/sensor-history?farmer_id=${encodeURIComponent(farmerId)}`),
        window.AgriApp.apiFetch(`/api/assistant/history?farmer_id=${encodeURIComponent(farmerId)}`),
      ]);

      const p = profRes.profile || {};
      document.getElementById("profName").value = p.full_name || "";
      document.getElementById("profMobile").value = p.mobile || "";
      document.getElementById("profState").value = p.state || "Maharashtra";
      document.getElementById("profDistrict").value = p.district || "Nashik";
      document.getElementById("profLang").value = p.preferred_language || "en";
      document.getElementById("profSize").value = p.farm_size_acres || 2.5;
      document.getElementById("profCrop").value = p.main_crop || "Tomato";
      document.getElementById("profSoil").value = p.soil_type || "Black Cotton / Loamy";

      const diseases = disRes.history || [];
      const sensors = (senRes.history || []).slice().reverse();
      const chats = (chatRes.history || []).slice().reverse();

      document.getElementById("profClearDiseaseBtn").disabled = !diseases.length;
      document.getElementById("profClearSensorBtn").disabled = !sensors.length;
      document.getElementById("profClearChatBtn").disabled = !chats.length;

      renderHistoryList(
        "profDiseaseList",
        diseases.slice(0, 12),
        "No disease scans saved.",
        (d) => `<strong>${d.prediction}</strong><div class="kpi-sub">${d.crop_type} • ${d.confidence}% • AI Screening</div>`,
        "/api/disease-history"
      );

      renderHistoryList(
        "profSensorList",
        sensors.slice(0, 12),
        "No sensor readings recorded.",
        (s) => `<strong>Moisture: ${s.soil_moisture}% | Temp: ${s.temperature}°C</strong><div class="kpi-sub">${s.crop} • ${s.soil_condition}</div>`,
        "/api/sensor-history"
      );

      renderHistoryList(
        "profChatList",
        chats.slice(0, 12),
        "No assistant conversations yet.",
        (c) => `<strong>Q: ${c.question}</strong><div class="kpi-sub" style="margin-top:4px;">${c.answer}</div>`,
        "/api/assistant/history"
      );
    } catch (err) {
      window.AgriApp.toast(err.message, true);
    }
  }

  document.getElementById("profClearDiseaseBtn").addEventListener("click", () => {
    window.AgriApp.confirmAndDelete(
      `/api/disease-history?farmer_id=${encodeURIComponent(farmerId)}`,
      "Delete ALL saved crop disease reports?",
      loadProfileAndLogs
    );
  });

  document.getElementById("profClearSensorBtn").addEventListener("click", () => {
    window.AgriApp.confirmAndDelete(
      `/api/sensor-history?farmer_id=${encodeURIComponent(farmerId)}`,
      "Delete ALL saved soil & sensor history?",
      loadProfileAndLogs
    );
  });

  document.getElementById("profClearChatBtn").addEventListener("click", () => {
    window.AgriApp.confirmAndDelete(
      `/api/assistant/history?farmer_id=${encodeURIComponent(farmerId)}`,
      "Delete ALL saved chatbot conversations?",
      loadProfileAndLogs
    );
  });

  document.getElementById("profileForm").addEventListener("submit", async (e) => {
    e.preventDefault();
    try {
      const payload = {
        farmer_id: farmerId,
        full_name: document.getElementById("profName").value.trim(),
        mobile: document.getElementById("profMobile").value.trim(),
        state: document.getElementById("profState").value.trim(),
        district: document.getElementById("profDistrict").value.trim(),
        preferred_language: document.getElementById("profLang").value,
        farm_size_acres: parseFloat(document.getElementById("profSize").value),
        main_crop: document.getElementById("profCrop").value,
        soil_type: document.getElementById("profSoil").value,
      };
      const res = await window.AgriApp.apiFetch("/api/farmer-profile", {
        method: "PUT",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });
      window.AgriApp.setSession(farmerId, res.profile);
      window.AgriApp.toast("Profile updated successfully!");
    } catch (err) {
      window.AgriApp.toast(err.message, true);
    }
  });

  loadProfileAndLogs();
})();
