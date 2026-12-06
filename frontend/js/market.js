(function () {
  window.AgriApp.initAppShell("market");

  let trendChart = null;

  const stateInput = document.getElementById("mktState");
  const stateDatalist = document.getElementById("stateSuggestions");
  const districtDatalist = document.getElementById("mktDistrictSuggestions");
  const stateMap = window.INDIA_STATE_DISTRICTS || {};
  const stateNames = Object.keys(stateMap);

  if (stateDatalist) {
    stateDatalist.innerHTML = stateNames
      .map((s) => `<option value="${s}"></option>`)
      .join("");
  }

  function updateMarketDistrictSuggestions() {
    if (!districtDatalist || !stateInput) return;
    const val = stateInput.value.trim().toLowerCase();
    const matched = stateNames.find((s) => s.toLowerCase() === val);
    const districts = matched ? stateMap[matched] : [];
    districtDatalist.innerHTML = districts
      .map((d) => `<option value="${d}"></option>`)
      .join("");
  }

  if (stateInput) {
    stateInput.addEventListener("input", updateMarketDistrictSuggestions);
    stateInput.addEventListener("change", updateMarketDistrictSuggestions);
  }

  function renderEmptyMarketState() {
    document.getElementById("mktPricesBody").innerHTML =
      '<tr><td colspan="5">Enter any vegetable or crop above and click <strong>Compare Mandis</strong> to view APMC prices.</td></tr>';
  }

  async function loadMarketPrices() {
    const crop = document.getElementById("mktCrop").value.trim();
    const state = document.getElementById("mktState").value.trim();
    const district = document.getElementById("mktDistrict").value.trim();

    if (!crop) {
      window.AgriApp.toast("Please enter a vegetable or crop name.", true);
      document.getElementById("mktCrop").focus();
      return;
    }

    try {
      const url = `/api/market-prices?crop=${encodeURIComponent(crop)}&state=${encodeURIComponent(state)}&district=${encodeURIComponent(district)}`;
      const res = await window.AgriApp.apiFetch(url);
      const md = res.market_data;

      window.AgriApp.renderModeBadge(
        document.getElementById("marketSourceBadge"),
        false,
        "",
        "APMC Mandi Rates"
      );

      const rows = md.markets || [];
      document.getElementById("mktPricesBody").innerHTML = rows.length
        ? rows
            .map(
              (m) => `<tr>
                <td><strong>${m.market}</strong></td>
                <td>${m.district}, ${m.state}</td>
                <td>₹${m.min_price}</td>
                <td>₹${m.max_price}</td>
                <td><strong>₹${m.modal_price}</strong></td>
              </tr>`
            )
            .join("")
        : '<tr><td colspan="5">No mandi entries matched your filter.</td></tr>';

      const trend = md.historical_trend || [];
      if (trendChart) trendChart.destroy();
      trendChart = new Chart(document.getElementById("mktTrendChart"), {
        type: "line",
        data: {
          labels: trend.map((t) => t.label),
          datasets: [
            {
              label: `${md.crop} Modal Price (₹/Quintal)`,
              data: trend.map((t) => t.modal_price),
              borderColor: "#1B5E35",
              backgroundColor: "rgba(112, 173, 71, 0.16)",
              fill: true,
              tension: 0.3,
            },
          ],
        },
        options: { responsive: true, plugins: { legend: { position: "bottom" } } },
      });
    } catch (err) {
      window.AgriApp.toast(err.message, true);
    }
  }

  async function loadProduceListings() {
    try {
      const res = await window.AgriApp.apiFetch("/api/produce-listings");
      const grid = document.getElementById("produceListingsGrid");
      const items = res.listings || [];
      const currentFarmerId = window.AgriApp.getFarmerId();
      grid.innerHTML = items.length
        ? items
            .map((item) => {
              const delBtn =
                item.farmer_id === currentFarmerId
                  ? `<button type="button" class="btn btn-danger-outline btn-sm" style="margin-top:10px;" data-del-listing="${item.id}">Delete Listing</button>`
                  : "";
              return `<div class="kpi-card">
                <div class="card-header" style="margin-bottom:6px;">
                  <strong>${item.crop} (${item.variety || "Standard"})</strong>
                  <span class="badge badge-success">AVAILABLE</span>
                </div>
                <div class="kpi-sub">Farmer: ${item.farmer_name} • ${item.district}, ${item.state}</div>
                <div style="margin-top:8px;">Qty: <strong>${item.quantity_quintals} qtl</strong> • Expected: <strong>₹${item.expected_price_per_quintal}/qtl</strong></div>
                ${delBtn}
              </div>`;
            })
            .join("")
        : "<p>No produce listings published yet.</p>";

      grid.querySelectorAll("[data-del-listing]").forEach((btn) => {
        btn.addEventListener("click", () => {
          const id = encodeURIComponent(btn.dataset.delListing);
          window.AgriApp.confirmAndDelete(
            `/api/produce-listings/${id}?farmer_id=${encodeURIComponent(currentFarmerId)}`,
            "Delete this produce listing?",
            loadProduceListings
          );
        });
      });
    } catch (_) {}
  }

  document.getElementById("marketFilterForm").addEventListener("submit", (e) => {
    e.preventDefault();
    loadMarketPrices();
  });

  document.getElementById("produceForm").addEventListener("submit", async (e) => {
    e.preventDefault();
    const prodCrop = document.getElementById("prodCrop").value.trim();
    if (!prodCrop) {
      window.AgriApp.toast("Please enter the vegetable or crop name.", true);
      document.getElementById("prodCrop").focus();
      return;
    }
    try {
      await window.AgriApp.apiFetch("/api/produce-listings", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          farmer_id: window.AgriApp.getFarmerId(),
          crop: prodCrop,
          variety: document.getElementById("prodVariety").value.trim(),
          quantity_quintals: parseFloat(document.getElementById("prodQty").value),
          expected_price_per_quintal: parseFloat(document.getElementById("prodPrice").value),
          state: document.getElementById("prodState").value.trim(),
          district: document.getElementById("prodDistrict").value.trim(),
        }),
      });
      window.AgriApp.toast("Produce listing published!");
      e.target.reset();
      loadProduceListings();
    } catch (err) {
      window.AgriApp.toast(err.message, true);
    }
  });

  document.getElementById("enquiryForm").addEventListener("submit", async (e) => {
    e.preventDefault();
    try {
      await window.AgriApp.apiFetch("/api/buyer-enquiries", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          farmer_id: window.AgriApp.getFarmerId(),
          buyer_name: document.getElementById("enqBuyerName").value.trim(),
          buyer_contact: document.getElementById("enqContact").value.trim(),
          crop: document.getElementById("enqCrop").value.trim(),
          required_quantity_quintals: parseFloat(document.getElementById("enqQty").value),
          notes: document.getElementById("enqNotes").value.trim(),
        }),
      });
      window.AgriApp.toast("Buyer enquiry submitted!");
      e.target.reset();
    } catch (err) {
      window.AgriApp.toast(err.message, true);
    }
  });

  renderEmptyMarketState();
  loadProduceListings();
})();
