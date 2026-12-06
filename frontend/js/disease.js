(function () {
  window.AgriApp.initAppShell("disease");

  const dropzone = document.getElementById("dropzone");
  const fileInput = document.getElementById("leafFileInput");
  const previewContainer = document.getElementById("previewContainer");
  const previewImg = document.getElementById("leafPreviewImg");
  const cropInput = document.getElementById("cropTypeInput");
  const analyzeBtn = document.getElementById("analyzeLeafBtn");
  const askAssistantBtn = document.getElementById("askAssistantSolutionBtn");
  const errBox = document.getElementById("diseaseErrorBox");

  let selectedFile = null;
  let selectedSample = "";
  let lastAssistantPrompt = "";

  function showPreview(src) {
    previewImg.src = src;
    previewContainer.style.display = "flex";
    errBox.style.display = "none";
  }

  dropzone.addEventListener("click", () => fileInput.click());
  dropzone.addEventListener("dragover", (e) => {
    e.preventDefault();
    dropzone.classList.add("dragover");
  });
  dropzone.addEventListener("dragleave", () => dropzone.classList.remove("dragover"));
  dropzone.addEventListener("drop", (e) => {
    e.preventDefault();
    dropzone.classList.remove("dragover");
    if (e.dataTransfer.files && e.dataTransfer.files[0]) {
      handleFileSelection(e.dataTransfer.files[0]);
    }
  });

  fileInput.addEventListener("change", (e) => {
    if (e.target.files && e.target.files[0]) {
      handleFileSelection(e.target.files[0]);
    }
  });

  function handleFileSelection(file) {
    selectedFile = file;
    selectedSample = "";
    const reader = new FileReader();
    reader.onload = (ev) => showPreview(ev.target.result);
    reader.readAsDataURL(file);
  }

  document.querySelectorAll(".sample-tile").forEach((btn) => {
    btn.addEventListener("click", () => {
      selectedFile = null;
      selectedSample = btn.dataset.sample;
      if (!cropInput.value.trim() && btn.dataset.crop) {
        cropInput.value = btn.dataset.crop;
      }
      showPreview(`/assets/samples/${selectedSample}`);
    });
  });

  async function loadHistory() {
    try {
      const farmerId = encodeURIComponent(window.AgriApp.getFarmerId());
      const res = await window.AgriApp.apiFetch(`/api/disease-history?farmer_id=${farmerId}`);
      const tbody = document.getElementById("diseaseHistoryBody");
      const clearBtn = document.getElementById("clearDiseaseHistoryBtn");
      if (clearBtn) clearBtn.disabled = !res.history.length;

      if (!res.history.length) {
        tbody.innerHTML = '<tr><td colspan="6">No leaf scans recorded yet.</td></tr>';
        return;
      }
      tbody.innerHTML = res.history
        .map((r) => {
          const dt = r.timestamp ? new Date(r.timestamp).toLocaleString() : "-";
          const badge = '<span class="badge badge-live">AI Screening</span>';
          return `<tr>
            <td>${dt}</td>
            <td>${r.crop_type}</td>
            <td><strong>${r.prediction}</strong></td>
            <td>${r.confidence}%</td>
            <td>${badge}</td>
            <td><button type="button" class="btn btn-danger-outline btn-sm" data-delete-disease="${r.id}">Delete</button></td>
          </tr>`;
        })
        .join("");

      tbody.querySelectorAll("[data-delete-disease]").forEach((btn) => {
        btn.addEventListener("click", () => {
          const id = encodeURIComponent(btn.dataset.deleteDisease);
          window.AgriApp.confirmAndDelete(
            `/api/disease-history/${id}?farmer_id=${farmerId}`,
            "Delete this crop disease report?",
            loadHistory
          );
        });
      });
    } catch (_) {}
  }

  const clearDiseaseBtn = document.getElementById("clearDiseaseHistoryBtn");
  if (clearDiseaseBtn) {
    clearDiseaseBtn.addEventListener("click", () => {
      const farmerId = encodeURIComponent(window.AgriApp.getFarmerId());
      window.AgriApp.confirmAndDelete(
        `/api/disease-history?farmer_id=${farmerId}`,
        "Delete ALL saved crop disease detection history?",
        loadHistory
      );
    });
  }

  analyzeBtn.addEventListener("click", async () => {
    errBox.style.display = "none";
    const cropName = (cropInput.value || "").trim();
    if (!cropName) {
      errBox.textContent = "Please enter the vegetable or crop name (e.g., Tomato, Brinjal, Okra, Spinach).";
      errBox.style.display = "flex";
      cropInput.focus();
      return;
    }
    if (!selectedFile && !selectedSample) {
      errBox.textContent = "Please upload a vegetable leaf photograph or select a symptom reference image first.";
      errBox.style.display = "flex";
      return;
    }

    analyzeBtn.disabled = true;
    analyzeBtn.innerHTML = '<span class="spinner"></span> Analyzing Leaf...';

    try {
      const formData = new FormData();
      formData.append("crop_type", cropName);
      formData.append("farmer_id", window.AgriApp.getFarmerId());
      if (selectedFile) {
        formData.append("image", selectedFile);
      } else {
        formData.append("sample_image", selectedSample);
      }

      const data = await window.AgriApp.apiFetch("/api/detect-disease", {
        method: "POST",
        body: formData,
      });

      const r = data.result;
      document.getElementById("diseaseResultPlaceholder").style.display = "none";
      document.getElementById("diseaseResultContent").style.display = "block";
      document.getElementById("resPredictionName").textContent = r.prediction;
      document.getElementById("resConfidence").textContent = `${r.confidence}%`;
      document.getElementById("resExpertNotice").textContent = r.expert_verification_notice;
      lastAssistantPrompt = r.assistant_prompt || `My ${r.crop_type} leaf shows ${r.prediction}. What is the solution?`;

      window.AgriApp.renderModeBadge(
        document.getElementById("predictionModeBadge"),
        false,
        "",
        "AI Screening Complete"
      );

      document.getElementById("resSymptoms").innerHTML = (r.symptoms || []).map((s) => `<li>${s}</li>`).join("");
      document.getElementById("resRecommendations").innerHTML = (r.recommendations || []).map((rec) => `<li>${rec}</li>`).join("");

      const fert = r.organic_bio_fertilizers || {};
      document.getElementById("fertBoxTitle").textContent = `🌱 Suitable Organic & Bio-Fertilizers for ${r.crop_type}`;
      document.getElementById("fertGroupBadge").textContent = fert.group || "Organic Nutrition";
      document.getElementById("resOrganicList").innerHTML = (fert.organic_inputs || []).map((x) => `<li>${x}</li>`).join("");
      document.getElementById("resBioList").innerHTML = (fert.bio_fertilizers || []).map((x) => `<li>${x}</li>`).join("");
      document.getElementById("resFertNote").textContent = fert.application_note || "";

      window.AgriApp.toast("Leaf analysis complete and saved to history.");
      loadHistory();
    } catch (err) {
      errBox.textContent = err.message;
      errBox.style.display = "flex";
    } finally {
      analyzeBtn.disabled = false;
      analyzeBtn.textContent = "Analyze Leaf Health";
    }
  });

  if (askAssistantBtn) {
    askAssistantBtn.addEventListener("click", () => {
      if (!lastAssistantPrompt) return;
      window.location.href = `/assistant.html?q=${encodeURIComponent(lastAssistantPrompt)}`;
    });
  }

  loadHistory();
})();
