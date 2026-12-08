(() => {
  const state = {
    snapshot: null,
    videos: [],
    selected: new Set(),
    filter: "all",
    search: "",
    pendingDeleteId: null,
  };

  const els = {
    authBadge: document.getElementById("authBadge"),
    authLabel: document.getElementById("authLabel"),
    authActionBtn: document.getElementById("authActionBtn"),
    totalSpeed: document.getElementById("totalSpeed"),
    quotaValue: document.getElementById("quotaValue"),
    quotaReset: document.getElementById("quotaReset"),
    secretsBanner: document.getElementById("secretsBanner"),
    quotaBanner: document.getElementById("quotaBanner"),
    quotaBannerText: document.getElementById("quotaBannerText"),
    resumeQuotaBtn: document.getElementById("resumeQuotaBtn"),
    folderInput: document.getElementById("folderInput"),
    recursiveCheckbox: document.getElementById("recursiveCheckbox"),
    pickFolderBtn: document.getElementById("pickFolderBtn"),
    scanBtn: document.getElementById("scanBtn"),
    statUploadedBytes: document.getElementById("statUploadedBytes"),
    statFreedBytes: document.getElementById("statFreedBytes"),
    activeSection: document.getElementById("activeSection"),
    activeCountBadge: document.getElementById("activeCountBadge"),
    activeList: document.getElementById("activeList"),
    pauseAllBtn: document.getElementById("pauseAllBtn"),
    resumeAllBtn: document.getElementById("resumeAllBtn"),
    videoList: document.getElementById("videoList"),
    searchInput: document.getElementById("searchInput"),
    selectNewBtn: document.getElementById("selectNewBtn"),
    clearSelectionBtn: document.getElementById("clearSelectionBtn"),
    selectionSummary: document.getElementById("selectionSummary"),
    enqueueSelectedBtn: document.getElementById("enqueueSelectedBtn"),
    eventsList: document.getElementById("eventsList"),
    eventsCount: document.getElementById("eventsCount"),
    settingsBtn: document.getElementById("settingsBtn"),
    settingsModal: document.getElementById("settingsModal"),
    privacySelect: document.getElementById("privacySelect"),
    chunkSelect: document.getElementById("chunkSelect"),
    saveSettingsBtn: document.getElementById("saveSettingsBtn"),
    logoutBtn: document.getElementById("logoutBtn"),
    deleteModal: document.getElementById("deleteModal"),
    deleteFilename: document.getElementById("deleteFilename"),
    deletePath: document.getElementById("deletePath"),
    deleteSize: document.getElementById("deleteSize"),
    deletePreviewLink: document.getElementById("deletePreviewLink"),
    deleteStudioLink: document.getElementById("deleteStudioLink"),
    confirmDeleteBtn: document.getElementById("confirmDeleteBtn"),
    toastContainer: document.getElementById("toastContainer"),
  };

  function formatBytes(bytes) {
    if (!bytes || bytes <= 0) return "0 Б";
    const units = ["Б", "КБ", "МБ", "ГБ", "ТБ"];
    let val = bytes;
    let i = 0;
    while (val >= 1024 && i < units.length - 1) {
      val /= 1024;
      i += 1;
    }
    return `${val >= 100 ? val.toFixed(0) : val >= 10 ? val.toFixed(1) : val.toFixed(2)} ${units[i]}`;
  }

  function formatSpeed(bps) {
    if (!bps || bps < 1024) return "0 МБ/с";
    const mbps = bps / (1024 * 1024);
    return `${mbps >= 100 ? mbps.toFixed(0) : mbps.toFixed(1)} МБ/с`;
  }

  function formatDuration(sec) {
    if (sec === null || sec === undefined || sec < 0) return "—";
    const h = Math.floor(sec / 3600);
    const m = Math.floor((sec % 3600) / 60);
    const s = Math.floor(sec % 60);
    if (h > 0) return `${h}ч ${m}м`;
    if (m > 0) return `${m}м ${s}с`;
    return `${s}с`;
  }

  function formatDate(unixSec) {
    if (!unixSec) return "";
    const d = new Date(unixSec * 1000);
    return d.toLocaleDateString("ru-RU", {
      day: "2-digit",
      month: "2-digit",
      year: "numeric",
    });
  }

  function escapeHtml(str) {
    return String(str ?? "")
      .replaceAll("&", "&amp;")
      .replaceAll("<", "&lt;")
      .replaceAll(">", "&gt;")
      .replaceAll('"', "&quot;");
  }

  function toast(message, isError = false) {
    const el = document.createElement("div");
    el.className = `toast${isError ? " error" : ""}`;
    el.textContent = message;
    els.toastContainer.appendChild(el);
    setTimeout(() => {
      el.remove();
    }, 4200);
  }

  async function api(url, options = {}) {
    const resp = await fetch(url, {
      headers: { "Content-Type": "application/json" },
      ...options,
    });
    let data = {};
    try {
      data = await resp.json();
    } catch (_) {}
    if (!resp.ok) {
      throw new Error(data.detail || `Ошибка HTTP ${resp.status}`);
    }
    return data;
  }

  function isSelectable(v) {
    if (v.is_recording) return false;
    if (!v.exists_on_disk) return false;
    return v.status === "new" || v.status === "paused" || v.status === "error";
  }

  function applySnapshot(snap) {
    const prevActive = state.snapshot?.live?.active_count ?? 0;
    const prevUploaded = state.snapshot?.stats?.counts?.uploaded ?? 0;
    state.snapshot = snap;

    // Auth
    const auth = snap.auth || {};
    els.secretsBanner.classList.toggle("hidden", Boolean(auth.has_secrets));
    if (auth.authenticated) {
      els.authBadge.classList.add("ok");
      els.authLabel.textContent = auth.channel?.title || "YouTube подключён";
      els.authActionBtn.classList.add("hidden");
      els.logoutBtn.classList.remove("hidden");
    } else {
      els.authBadge.classList.remove("ok");
      els.authLabel.textContent = auth.error || "Не авторизован";
      els.authActionBtn.classList.toggle("hidden", !auth.has_secrets);
      els.logoutBtn.classList.add("hidden");
    }

    // Config
    const cfg = snap.config || {};
    if (document.activeElement !== els.folderInput && !els.folderInput.value && cfg.watch_folder) {
      els.folderInput.value = cfg.watch_folder;
    }
    els.recursiveCheckbox.checked = Boolean(cfg.recursive_scan);
    document.querySelectorAll(".seg-btn").forEach((btn) => {
      btn.classList.toggle("active", Number(btn.dataset.threads) === cfg.max_concurrent);
    });

    // Quota & speed
    const live = snap.live || {};
    els.totalSpeed.textContent = formatSpeed(live.total_speed_bps);

    const quota = snap.quota || {};
    els.quotaValue.textContent = `${quota.uploads_today ?? 0} / ${quota.max_uploads_per_day ?? 6}`;
    els.quotaReset.textContent = quota.seconds_to_reset ? `· ${formatDuration(quota.seconds_to_reset)}` : "";

    if (live.quota_paused_seconds) {
      els.quotaBanner.classList.remove("hidden");
      els.quotaBannerText.textContent = `Очередь автоматически продолжится через ${formatDuration(live.quota_paused_seconds)} (полночь по Pacific Time).`;
    } else {
      els.quotaBanner.classList.add("hidden");
    }

    // Stats
    const stats = snap.stats || {};
    els.statUploadedBytes.textContent = formatBytes(stats.uploaded_bytes || 0);
    els.statFreedBytes.textContent = formatBytes(stats.freed_bytes || 0);

    // Active uploads
    renderActiveUploads(live);

    // Events
    renderEvents(snap.events || []);

    // Refresh video list when status transitions happen
    const currActive = live.active_count ?? 0;
    const currUploaded = stats.counts?.uploaded ?? 0;
    if (currActive !== prevActive || currUploaded !== prevUploaded) {
      refreshVideos();
    } else if (live.active && live.active.length > 0) {
      // Patch in-memory progress for active rows so catalog stays live too
      const byId = new Map(live.active.map((a) => [a.id, a]));
      let touched = false;
      for (const v of state.videos) {
        const a = byId.get(v.id);
        if (a) {
          v.status = "uploading";
          v.bytes_uploaded = a.bytes_uploaded;
          touched = true;
        }
      }
      if (touched) renderVideoList();
    }
  }

  function renderActiveUploads(live) {
    const active = live.active || [];
    const show = active.length > 0 || live.global_paused;
    els.activeSection.classList.toggle("hidden", !show);
    els.activeCountBadge.textContent = String(active.length);
    els.pauseAllBtn.classList.toggle("hidden", Boolean(live.global_paused));
    els.resumeAllBtn.classList.toggle("hidden", !live.global_paused);

    if (active.length === 0) {
      els.activeList.innerHTML = live.global_paused
        ? `<div class="empty-sub" style="text-align:left;margin:0">Очередь поставлена на паузу. Нажми «Продолжить очередь», чтобы возобновить загрузку.</div>`
        : "";
      return;
    }

    els.activeList.innerHTML = active
      .map((item) => {
        const eta = item.eta_seconds !== null ? `осталось ${formatDuration(item.eta_seconds)}` : "расчёт…";
        return `
          <div class="active-card">
            <div class="active-card-top">
              <div class="active-name" title="${escapeHtml(item.filename)}">${escapeHtml(item.filename)}</div>
              <div class="active-metrics tabular">
                <span>${formatBytes(item.bytes_uploaded)} / ${formatBytes(item.total_size)}</span>
                <span>${formatSpeed(item.speed_bps)}</span>
                <span>${eta}</span>
                <span class="active-percent">${item.percent.toFixed(1)}%</span>
                <button class="btn btn-secondary btn-xs" data-pause-id="${item.id}" type="button" ${item.pausing ? "disabled" : ""}>
                  ${item.pausing ? "Пауза…" : "Пауза"}
                </button>
              </div>
            </div>
            <div class="progress-track">
              <div class="progress-fill" style="width: ${Math.min(100, item.percent)}%"></div>
            </div>
          </div>
        `;
      })
      .join("");
  }

  function renderEvents(events) {
    els.eventsCount.textContent = String(events.length);
    if (!events.length) {
      els.eventsList.innerHTML = `<div class="event-item">Событий пока нет.</div>`;
      return;
    }
    els.eventsList.innerHTML = events
      .map((ev) => {
        const t = new Date(ev.ts).toLocaleTimeString("ru-RU", {
          hour: "2-digit",
          minute: "2-digit",
          second: "2-digit",
        });
        return `
          <div class="event-item level-${escapeHtml(ev.level)}">
            <span class="event-ts tabular">${t}</span>
            <span>${escapeHtml(ev.message)}</span>
          </div>
        `;
      })
      .join("");
  }

  function filteredVideos() {
    const q = state.search.trim().toLowerCase();
    return state.videos.filter((v) => {
      if (q && !v.filename.toLowerCase().includes(q) && !v.title.toLowerCase().includes(q)) {
        return false;
      }
      if (state.filter === "new") return v.status === "new" && v.exists_on_disk;
      if (state.filter === "working") {
        return v.status === "queued" || v.status === "uploading" || v.status === "paused";
      }
      if (state.filter === "uploaded") return v.status === "uploaded";
      if (state.filter === "error") return v.status === "error";
      return true;
    });
  }

  function updateCounts() {
    const counts = {
      all: state.videos.length,
      new: state.videos.filter((v) => v.status === "new" && v.exists_on_disk).length,
      working: state.videos.filter((v) => ["queued", "uploading", "paused"].includes(v.status)).length,
      uploaded: state.videos.filter((v) => v.status === "uploaded").length,
      error: state.videos.filter((v) => v.status === "error").length,
    };
    document.querySelectorAll("[data-count]").forEach((el) => {
      const key = el.dataset.count;
      el.textContent = String(counts[key] ?? 0);
    });
  }

  function updateSelectionBar() {
    // Drop invalid selections
    const validIds = new Set(state.videos.filter(isSelectable).map((v) => v.id));
    for (const id of [...state.selected]) {
      if (!validIds.has(id)) state.selected.delete(id);
    }

    const selectedVideos = state.videos.filter((v) => state.selected.has(v.id));
    const count = selectedVideos.length;
    const totalBytes = selectedVideos.reduce((acc, v) => acc + (v.size || 0), 0);

    if (count === 0) {
      els.selectionSummary.textContent = "Ничего не выбрано";
      els.enqueueSelectedBtn.textContent = "Отправить в путь";
      els.enqueueSelectedBtn.disabled = true;
      els.clearSelectionBtn.classList.add("hidden");
    } else {
      els.selectionSummary.textContent = `Выбрано: ${count} (${formatBytes(totalBytes)})`;
      els.enqueueSelectedBtn.textContent = `Отправить в путь (${count})`;
      els.enqueueSelectedBtn.disabled = false;
      els.clearSelectionBtn.classList.remove("hidden");
    }
  }

  function statusBadgeHtml(v) {
    if (v.is_recording) {
      return `<span class="status-badge status-recording">Записывается</span>`;
    }
    const pct = v.size > 0 ? Math.min(100, Math.round((v.bytes_uploaded / v.size) * 100)) : 0;
    switch (v.status) {
      case "new":
        return `<span class="status-badge status-new">Новое</span>`;
      case "queued":
        return `<span class="status-badge status-queued">В очереди</span>`;
      case "uploading":
        return `<span class="status-badge status-uploading tabular">Загружается ${pct}%</span>`;
      case "paused":
        return `<span class="status-badge status-paused tabular">Пауза${pct > 0 ? ` ${pct}%` : ""}</span>`;
      case "uploaded":
        return `<span class="status-badge status-uploaded">Загружено</span>`;
      case "error":
        return `<span class="status-badge status-error">Ошибка</span>`;
      default:
        return `<span class="status-badge">${escapeHtml(v.status)}</span>`;
    }
  }

  function rowActionsHtml(v) {
    if (v.is_recording) {
      return `<span class="deleted-tag">Файл ещё пишется</span>`;
    }
    if (v.status === "uploaded" && v.youtube_id) {
      const watchUrl = `https://youtu.be/${encodeURIComponent(v.youtube_id)}`;
      const studioUrl = `https://studio.youtube.com/video/${encodeURIComponent(v.youtube_id)}/edit`;
      const deletePart =
        v.exists_on_disk && !v.local_deleted
          ? `<button class="btn btn-danger btn-xs" data-delete-id="${v.id}" type="button">Удалить с ПК</button>`
          : `<span class="deleted-tag">Удалено с ПК</span>`;
      return `
        <a class="btn btn-secondary btn-xs" href="${watchUrl}" target="_blank" rel="noopener">Предпросмотр</a>
        <a class="btn btn-ghost btn-xs" href="${studioUrl}" target="_blank" rel="noopener">Studio</a>
        ${deletePart}
      `;
    }
    if (v.status === "uploading" || v.status === "queued") {
      return `<button class="btn btn-secondary btn-xs" data-pause-id="${v.id}" type="button">Пауза</button>`;
    }
    if (!v.exists_on_disk) {
      return `<span class="deleted-tag">Файл не найден</span>`;
    }
    const label = v.bytes_uploaded > 0 ? "Продолжить" : "В очередь";
    return `<button class="btn btn-secondary btn-xs" data-queue-id="${v.id}" type="button">${label}</button>`;
  }

  function renderVideoList() {
    updateCounts();
    updateSelectionBar();

    const list = filteredVideos();
    if (!list.length) {
      els.videoList.innerHTML = `
        <div class="empty-state">
          <p class="empty-title">${state.videos.length ? "По этому фильтру ничего нет" : "Список видео пуст"}</p>
          <p class="empty-sub">${
            state.videos.length
              ? "Попробуй переключить вкладку или очистить поиск."
              : "Укажи путь к папке с видео и нажми «Сканировать»."
          }</p>
        </div>
      `;
      return;
    }

    els.videoList.innerHTML = list
      .map((v) => {
        const selectable = isSelectable(v);
        const checked = state.selected.has(v.id);
        const subParts = [formatDate(v.mtime)];
        if (v.rel_path && v.rel_path !== v.filename) {
          subParts.push(v.rel_path);
        }
        return `
          <div class="video-row${checked ? " is-selected" : ""}">
            <div>
              <input
                class="row-checkbox"
                type="checkbox"
                data-select-id="${v.id}"
                ${checked ? "checked" : ""}
                ${selectable ? "" : "disabled"}
              />
            </div>
            <div class="video-main">
              <div class="video-title" title="${escapeHtml(v.path)}">${escapeHtml(v.filename)}</div>
              <div class="video-sub">${escapeHtml(subParts.filter(Boolean).join(" · "))}</div>
              ${v.error ? `<div class="video-error">${escapeHtml(v.error)}</div>` : ""}
            </div>
            <div class="video-size tabular">${formatBytes(v.size)}</div>
            <div>${statusBadgeHtml(v)}</div>
            <div class="video-actions">${rowActionsHtml(v)}</div>
          </div>
        `;
      })
      .join("");
  }

  async function refreshVideos() {
    try {
      const data = await api("/api/videos");
      state.videos = data.videos || [];
      renderVideoList();
    } catch (err) {
      toast(err.message, true);
    }
  }

  async function runScan() {
    const folder = els.folderInput.value.trim();
    if (!folder) {
      toast("Укажи путь к папке с видео", true);
      els.folderInput.focus();
      return;
    }
    els.scanBtn.disabled = true;
    els.scanBtn.textContent = "Сканирую…";
    try {
      const data = await api("/api/scan", {
        method: "POST",
        body: JSON.stringify({
          folder,
          recursive: els.recursiveCheckbox.checked,
        }),
      });
      els.folderInput.value = data.folder;
      state.videos = data.videos || [];
      state.selected.clear();
      renderVideoList();
      const newCount = state.videos.filter((v) => v.status === "new" && v.exists_on_disk).length;
      toast(`Найдено видео: ${state.videos.length}, новых: ${newCount}`);
    } catch (err) {
      toast(err.message, true);
    } finally {
      els.scanBtn.disabled = false;
      els.scanBtn.textContent = "Сканировать";
    }
  }

  async function enqueueIds(ids) {
    if (!ids.length) return;
    try {
      const res = await api("/api/queue", {
        method: "POST",
        body: JSON.stringify({ video_ids: ids }),
      });
      for (const id of ids) state.selected.delete(id);
      toast(`Отправлено в очередь: ${res.queued}`);
      await refreshVideos();
    } catch (err) {
      toast(err.message, true);
    }
  }

  function openDeleteModal(videoId) {
    const v = state.videos.find((item) => item.id === videoId);
    if (!v) return;
    state.pendingDeleteId = videoId;
    els.deleteFilename.textContent = v.filename;
    els.deletePath.textContent = v.path;
    els.deleteSize.textContent = `Освободится на диске: ${formatBytes(v.size)}`;
    els.deletePreviewLink.href = `https://youtu.be/${encodeURIComponent(v.youtube_id || "")}`;
    els.deleteStudioLink.href = `https://studio.youtube.com/video/${encodeURIComponent(v.youtube_id || "")}/edit`;
    els.deleteModal.classList.remove("hidden");
  }

  function closeModal(id) {
    document.getElementById(id)?.classList.add("hidden");
    if (id === "deleteModal") state.pendingDeleteId = null;
  }

  // Event bindings
  els.scanBtn.addEventListener("click", runScan);
  els.folderInput.addEventListener("keydown", (e) => {
    if (e.key === "Enter") runScan();
  });

  els.pickFolderBtn.addEventListener("click", async () => {
    try {
      const res = await api("/api/pick-folder", { method: "POST" });
      if (res.folder) {
        els.folderInput.value = res.folder;
        await runScan();
      }
    } catch (err) {
      toast(err.message, true);
    }
  });

  els.authActionBtn.addEventListener("click", async () => {
    els.authActionBtn.disabled = true;
    els.authActionBtn.textContent = "Открываю браузер…";
    try {
      await api("/api/auth/login", { method: "POST" });
      toast("Вход в Google выполнен");
      const snap = await api("/api/state");
      applySnapshot(snap);
    } catch (err) {
      toast(err.message, true);
    } finally {
      els.authActionBtn.disabled = false;
      els.authActionBtn.textContent = "Войти через Google";
    }
  });

  els.logoutBtn.addEventListener("click", async () => {
    try {
      await api("/api/auth/logout", { method: "POST" });
      closeModal("settingsModal");
      toast("Выход из аккаунта выполнен");
      applySnapshot(await api("/api/state"));
    } catch (err) {
      toast(err.message, true);
    }
  });

  document.querySelectorAll(".seg-btn").forEach((btn) => {
    btn.addEventListener("click", async () => {
      const threads = Number(btn.dataset.threads);
      try {
        await api("/api/config", {
          method: "POST",
          body: JSON.stringify({ max_concurrent: threads }),
        });
        toast(`Потоков загрузки: ${threads}`);
      } catch (err) {
        toast(err.message, true);
      }
    });
  });

  els.settingsBtn.addEventListener("click", () => {
    const cfg = state.snapshot?.config || {};
    els.privacySelect.value = cfg.privacy_status || "private";
    els.chunkSelect.value = String(cfg.chunk_size_mb || 32);
    els.settingsModal.classList.remove("hidden");
  });

  els.saveSettingsBtn.addEventListener("click", async () => {
    try {
      await api("/api/config", {
        method: "POST",
        body: JSON.stringify({
          privacy_status: els.privacySelect.value,
          chunk_size_mb: Number(els.chunkSelect.value),
        }),
      });
      closeModal("settingsModal");
      toast("Настройки сохранены");
    } catch (err) {
      toast(err.message, true);
    }
  });

  document.querySelectorAll("[data-close-modal]").forEach((el) => {
    el.addEventListener("click", () => closeModal(el.dataset.closeModal));
  });

  els.pauseAllBtn.addEventListener("click", async () => {
    await api("/api/pause-all", { method: "POST" });
    toast("Очередь поставлена на паузу");
  });

  els.resumeAllBtn.addEventListener("click", async () => {
    await api("/api/resume-all", { method: "POST" });
    toast("Очередь возобновлена");
  });

  els.resumeQuotaBtn.addEventListener("click", async () => {
    await api("/api/resume-all", { method: "POST" });
    toast("Пробую продолжить очередь…");
  });

  document.querySelectorAll(".tab").forEach((tab) => {
    tab.addEventListener("click", () => {
      document.querySelectorAll(".tab").forEach((t) => t.classList.remove("active"));
      tab.classList.add("active");
      state.filter = tab.dataset.filter;
      renderVideoList();
    });
  });

  els.searchInput.addEventListener("input", () => {
    state.search = els.searchInput.value;
    renderVideoList();
  });

  els.selectNewBtn.addEventListener("click", () => {
    for (const v of filteredVideos()) {
      if (v.status === "new" && isSelectable(v)) {
        state.selected.add(v.id);
      }
    }
    renderVideoList();
  });

  els.clearSelectionBtn.addEventListener("click", () => {
    state.selected.clear();
    renderVideoList();
  });

  els.enqueueSelectedBtn.addEventListener("click", () => {
    enqueueIds([...state.selected]);
  });

  els.videoList.addEventListener("change", (e) => {
    const cb = e.target.closest("[data-select-id]");
    if (!cb) return;
    const id = Number(cb.dataset.selectId);
    if (cb.checked) state.selected.add(id);
    else state.selected.delete(id);
    renderVideoList();
  });

  document.addEventListener("click", async (e) => {
    const queueBtn = e.target.closest("[data-queue-id]");
    if (queueBtn) {
      await enqueueIds([Number(queueBtn.dataset.queueId)]);
      return;
    }
    const pauseBtn = e.target.closest("[data-pause-id]");
    if (pauseBtn) {
      const id = Number(pauseBtn.dataset.pauseId);
      try {
        await api(`/api/videos/${id}/pause`, { method: "POST" });
        await refreshVideos();
      } catch (err) {
        toast(err.message, true);
      }
      return;
    }
    const delBtn = e.target.closest("[data-delete-id]");
    if (delBtn) {
      openDeleteModal(Number(delBtn.dataset.deleteId));
    }
  });

  els.confirmDeleteBtn.addEventListener("click", async () => {
    const id = state.pendingDeleteId;
    if (!id) return;
    els.confirmDeleteBtn.disabled = true;
    try {
      const res = await api(`/api/videos/${id}/delete-local`, { method: "POST" });
      closeModal("deleteModal");
      toast(`Удалено с ПК: ${res.filename} (${formatBytes(res.freed_bytes)})`);
      await refreshVideos();
    } catch (err) {
      toast(err.message, true);
    } finally {
      els.confirmDeleteBtn.disabled = false;
    }
  });

  function connectSSE() {
    const es = new EventSource("/api/events");
    es.onmessage = (event) => {
      try {
        applySnapshot(JSON.parse(event.data));
      } catch (_) {}
    };
    es.onerror = () => {
      es.close();
      setTimeout(connectSSE, 2500);
    };
  }

  async function init() {
    try {
      const snap = await api("/api/state");
      applySnapshot(snap);
      await refreshVideos();
      connectSSE();
    } catch (err) {
      toast(`Не удалось подключиться к серверу: ${err.message}`, true);
    }
  }

  init();
})();
