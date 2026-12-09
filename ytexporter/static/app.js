(() => {
  const I18N = {
    en: {
      authChecking: "Checking account…",
      authConnected: "YouTube connected",
      authSignedOut: "Not signed in",
      signInGoogle: "Sign in with Google",
      openingBrowser: "Opening browser…",
      speedLabel: "Speed",
      speedTooltip: "Combined upload speed across active streams",
      quotaLabel: "Quota",
      quotaTooltip: "Default YouTube Data API v3 quota: 6 uploads/day, resets at midnight Pacific Time",
      streamsLabel: "Streams",
      settings: "Settings",
      secretsMissingTitle: "client_secrets.json not found",
      secretsMissingDesc: "Place your OAuth Desktop client JSON from Google Cloud Console in the project root (see README.md), then reload the page.",
      quotaExhaustedTitle: "Daily YouTube API quota reached",
      quotaExhaustedDefault: "Queue will resume automatically after quota resets at midnight Pacific Time.",
      quotaResumeIn: (dur) => `Queue will resume automatically in ${dur} (midnight Pacific Time).`,
      channelLimitTitle: "Daily channel upload limit reached",
      channelLimitResumeIn: (dur) => `YouTube enforces a rolling 24-hour upload limit on this channel (not midnight PT). Next automatic retry in ${dur}.`,
      tryNow: "Try now",
      folderPlaceholder: "Path to video folder, e.g. D:\\Videos\\Captures",
      chooseFolder: "Choose folder",
      scan: "Scan",
      scanning: "Scanning…",
      includeSubfolders: "Include subfolders",
      archivedTotal: "Archived total:",
      freedOnDisk: "Freed on disk:",
      activeUploads: "Active uploads",
      pauseAll: "Pause all",
      resumeQueue: "Resume queue",
      queuePausedHint: "Queue is paused. Click «Resume queue» to continue uploading.",
      tabAll: "All",
      tabNew: "New",
      tabWorking: "In progress",
      tabUploaded: "Uploaded",
      tabErrors: "Errors",
      searchPlaceholder: "Search by filename…",
      selectAllNew: "Select all new",
      clearSelection: "Clear selection",
      nothingSelected: "Nothing selected",
      selectedCount: (n, size) => `Selected: ${n} (${size})`,
      uploadSelected: "Start upload",
      uploadSelectedCount: (n) => `Start upload (${n})`,
      emptyInitialTitle: "Choose a folder and click Scan",
      emptyInitialSub: "YTExporter will check your local database and show what is already on YouTube and what is ready to upload.",
      emptyFilterTitle: "No files match this filter",
      emptyFilterSub: "Try switching tabs or clearing the search box.",
      eventLog: "Event log",
      noEvents: "No events yet.",
      settingsTitle: "Upload settings",
      privacyLabel: "Visibility for new uploads",
      privacyPrivate: "Private (personal archive)",
      privacyUnlisted: "Unlisted",
      privacyPublic: "Public",
      privacyHint: "Unverified YouTube API projects keep uploaded videos locked as private.",
      chunkLabel: "Chunk size",
      chunk16: "16 MB (saves progress more frequently)",
      chunk32: "32 MB (recommended for 1–5h videos)",
      chunk64: "64 MB (maximum throughput on fast links)",
      chunkHint: "Upload session and byte offset are saved after each chunk so restarts never lose progress.",
      defaultDescLabel: "Default description",
      defaultDescPlaceholder: "Used when a video has no custom description",
      defaultTagsLabel: "Default tags",
      tagsPlaceholder: "archive, gameplay, uncut (comma-separated)",
      tagsHint: "Comma-separated tags (up to 500 characters total).",
      metaModalTitle: "Video metadata",
      videoTitleLabel: "Title",
      videoDescLabel: "Description",
      videoDescPlaceholder: "Leave empty to use default description",
      editMeta: "Edit",
      toastMetaSaved: "Metadata saved",
      signOut: "Sign out",
      cancel: "Cancel",
      save: "Save",
      deleteModalTitle: "Delete local file from PC?",
      deleteModalLead: "This video is already on YouTube. Open the preview to verify it before removing the local copy.",
      deleteFreeSize: (size) => `Will free on disk: ${size}`,
      openOnYouTube: "Open on YouTube",
      checkInStudio: "Check in Studio",
      deleteFromPc: "Delete from PC",
      deletedFromPc: "Deleted from PC",
      preview: "Preview",
      studio: "Studio",
      pause: "Pause",
      pausing: "Pausing…",
      resume: "Resume",
      addToQueue: "Queue",
      fileRecording: "Still recording",
      fileMissing: "File missing",
      statusRecording: "Recording",
      statusNew: "New",
      statusQueued: "Queued",
      statusUploading: (pct) => `Uploading ${pct}%`,
      statusPaused: (pct) => (pct > 0 ? `Paused ${pct}%` : "Paused"),
      statusUploaded: "Uploaded",
      statusError: "Error",
      etaLeft: (dur) => `${dur} left`,
      etaCalc: "calculating…",
      toastEnterFolder: "Enter a folder path first",
      toastScanned: (total, fresh) => `Found ${total} videos (${fresh} new)`,
      toastQueued: (n) => `Added to queue: ${n}`,
      toastSignedIn: "Signed in to Google",
      toastSignedOut: "Signed out",
      toastStreams: (n) => `Concurrent streams: ${n}`,
      toastSaved: "Settings saved",
      toastPausedAll: "Queue paused",
      toastResumedAll: "Queue resumed",
      toastRetryingQuota: "Trying to resume queue…",
      toastDeleted: (name, size) => `Deleted from PC: ${name} (${size})`,
      toastServerError: (msg) => `Failed to reach local server: ${msg}`,
      units: ["B", "KB", "MB", "GB", "TB"],
      speedUnit: "MB/s",
      durH: "h",
      durM: "m",
      durS: "s",
      locale: "en-US",
    },
    ru: {
      authChecking: "Проверка аккаунта…",
      authConnected: "YouTube подключён",
      authSignedOut: "Не авторизован",
      signInGoogle: "Войти через Google",
      openingBrowser: "Открываю браузер…",
      speedLabel: "Скорость",
      speedTooltip: "Суммарная скорость всех активных потоков",
      quotaLabel: "Квота",
      quotaTooltip: "Стандартная дневная квота YouTube Data API v3: 6 загрузок в сутки, сброс в полночь по Pacific Time",
      streamsLabel: "Потоки",
      settings: "Настройки",
      secretsMissingTitle: "Не найден файл client_secrets.json",
      secretsMissingDesc: "Положи OAuth-клиент из Google Cloud Console рядом с программой (смотри инструкцию в README.md), затем обнови страницу.",
      quotaExhaustedTitle: "Дневная квота YouTube API исчерпана",
      quotaExhaustedDefault: "Очередь автоматически продолжится после сброса квоты в полночь по Pacific Time.",
      quotaResumeIn: (dur) => `Очередь автоматически продолжится через ${dur} (полночь по Pacific Time).`,
      channelLimitTitle: "Достигнут суточный лимит загрузок канала",
      channelLimitResumeIn: (dur) => `У канала действует скользящий 24-часовой лимит YouTube (не полночь PT). Следующая автопопытка через ${dur}.`,
      tryNow: "Попробовать сейчас",
      folderPlaceholder: "Путь к папке с записями, например D:\\Videos\\Captures",
      chooseFolder: "Выбрать папку",
      scan: "Сканировать",
      scanning: "Сканирую…",
      includeSubfolders: "Включая подпапки",
      archivedTotal: "Загружено в архив:",
      freedOnDisk: "Освобождено на ПК:",
      activeUploads: "Активные загрузки",
      pauseAll: "Пауза всех",
      resumeQueue: "Продолжить очередь",
      queuePausedHint: "Очередь поставлена на паузу. Нажми «Продолжить очередь», чтобы возобновить загрузку.",
      tabAll: "Все",
      tabNew: "Новые",
      tabWorking: "В работе",
      tabUploaded: "Загружено",
      tabErrors: "Ошибки",
      searchPlaceholder: "Поиск по имени файла…",
      selectAllNew: "Выбрать все новые",
      clearSelection: "Снять выбор",
      nothingSelected: "Ничего не выбрано",
      selectedCount: (n, size) => `Выбрано: ${n} (${size})`,
      uploadSelected: "Отправить в путь",
      uploadSelectedCount: (n) => `Отправить в путь (${n})`,
      emptyInitialTitle: "Укажи папку и нажми «Сканировать»",
      emptyInitialSub: "Скрипт сверит файлы с локальной базой и покажет, что уже на YouTube, а что можно отправить в очередь.",
      emptyFilterTitle: "По этому фильтру ничего нет",
      emptyFilterSub: "Попробуй переключить вкладку или очистить поиск.",
      eventLog: "Журнал событий",
      noEvents: "Событий пока нет.",
      settingsTitle: "Настройки загрузки",
      privacyLabel: "Доступ для новых видео",
      privacyPrivate: "Приватное (личный архив)",
      privacyUnlisted: "По ссылке (unlisted)",
      privacyPublic: "Открытое (public)",
      privacyHint: "Без прохождения аудита YouTube API видео автоматически остаются приватными.",
      chunkLabel: "Размер чанка",
      chunk16: "16 МБ (чаще сохраняет прогресс)",
      chunk32: "32 МБ (рекомендуется для 1–5 ч видео)",
      chunk64: "64 МБ (максимальный поток на быстром канале)",
      chunkHint: "Прогресс и сессия докачки сохраняются после каждого чанка — перезапуск ПК не сбросит загрузку.",
      defaultDescLabel: "Описание по умолчанию",
      defaultDescPlaceholder: "Используется, если у видео не задано своё описание",
      defaultTagsLabel: "Теги по умолчанию",
      tagsPlaceholder: "архив, геймплей, запись (через запятую)",
      tagsHint: "Теги через запятую (до 500 символов суммарно).",
      metaModalTitle: "Метаданные видео",
      videoTitleLabel: "Заголовок",
      videoDescLabel: "Описание",
      videoDescPlaceholder: "Оставь пустым, чтобы взять описание по умолчанию",
      editMeta: "Инфо",
      toastMetaSaved: "Метаданные сохранены",
      signOut: "Выйти из Google",
      cancel: "Отмена",
      save: "Сохранить",
      deleteModalTitle: "Удалить файл с компьютера?",
      deleteModalLead: "Видео уже загружено на YouTube. Убедись, что предпросмотр открывается, прежде чем удалять оригинал.",
      deleteFreeSize: (size) => `Освободится на диске: ${size}`,
      openOnYouTube: "Открыть на YouTube",
      checkInStudio: "Проверить в Studio",
      deleteFromPc: "Удалить с ПК",
      deletedFromPc: "Удалено с ПК",
      preview: "Предпросмотр",
      studio: "Studio",
      pause: "Пауза",
      pausing: "Пауза…",
      resume: "Продолжить",
      addToQueue: "В очередь",
      fileRecording: "Файл ещё пишется",
      fileMissing: "Файл не найден",
      statusRecording: "Записывается",
      statusNew: "Новое",
      statusQueued: "В очереди",
      statusUploading: (pct) => `Загружается ${pct}%`,
      statusPaused: (pct) => (pct > 0 ? `Пауза ${pct}%` : "Пауза"),
      statusUploaded: "Загружено",
      statusError: "Ошибка",
      etaLeft: (dur) => `осталось ${dur}`,
      etaCalc: "расчёт…",
      toastEnterFolder: "Укажи путь к папке с видео",
      toastScanned: (total, fresh) => `Найдено видео: ${total}, новых: ${fresh}`,
      toastQueued: (n) => `Отправлено в очередь: ${n}`,
      toastSignedIn: "Вход в Google выполнен",
      toastSignedOut: "Выход из аккаунта выполнен",
      toastStreams: (n) => `Потоков загрузки: ${n}`,
      toastSaved: "Настройки сохранены",
      toastPausedAll: "Очередь поставлена на паузу",
      toastResumedAll: "Очередь возобновлена",
      toastRetryingQuota: "Пробую продолжить очередь…",
      toastDeleted: (name, size) => `Удалено с ПК: ${name} (${size})`,
      toastServerError: (msg) => `Не удалось подключиться к серверу: ${msg}`,
      units: ["Б", "КБ", "МБ", "ГБ", "ТБ"],
      speedUnit: "МБ/с",
      durH: "ч",
      durM: "м",
      durS: "с",
      locale: "ru-RU",
    },
  };

  const state = {
    lang: localStorage.getItem("ytexporter_lang") || "en",
    langPromptShown: false,
    snapshot: null,
    videos: [],
    selected: new Set(),
    filter: "all",
    search: "",
    pendingDeleteId: null,
    editingMetaId: null,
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
    quotaBannerTitle: document.getElementById("quotaBannerTitle"),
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
    langModal: document.getElementById("langModal"),
    privacySelect: document.getElementById("privacySelect"),
    chunkSelect: document.getElementById("chunkSelect"),
    defaultDescInput: document.getElementById("defaultDescInput"),
    defaultTagsInput: document.getElementById("defaultTagsInput"),
    saveSettingsBtn: document.getElementById("saveSettingsBtn"),
    logoutBtn: document.getElementById("logoutBtn"),
    metaModal: document.getElementById("metaModal"),
    metaTitleInput: document.getElementById("metaTitleInput"),
    metaDescInput: document.getElementById("metaDescInput"),
    metaTagsInput: document.getElementById("metaTagsInput"),
    saveMetaBtn: document.getElementById("saveMetaBtn"),
    deleteModal: document.getElementById("deleteModal"),
    deleteFilename: document.getElementById("deleteFilename"),
    deletePath: document.getElementById("deletePath"),
    deleteSize: document.getElementById("deleteSize"),
    deletePreviewLink: document.getElementById("deletePreviewLink"),
    deleteStudioLink: document.getElementById("deleteStudioLink"),
    confirmDeleteBtn: document.getElementById("confirmDeleteBtn"),
    toastContainer: document.getElementById("toastContainer"),
  };

  function dict() {
    return I18N[state.lang] || I18N.en;
  }

  function t(key, ...args) {
    const val = dict()[key];
    return typeof val === "function" ? val(...args) : val ?? key;
  }

  function applyStaticTranslations() {
    document.documentElement.lang = state.lang;
    document.querySelectorAll("[data-i18n]").forEach((el) => {
      const key = el.dataset.i18n;
      const val = dict()[key];
      if (typeof val === "string") el.textContent = val;
    });
    document.querySelectorAll("[data-i18n-placeholder]").forEach((el) => {
      const key = el.dataset.i18nPlaceholder;
      const val = dict()[key];
      if (typeof val === "string") el.placeholder = val;
    });
    document.querySelectorAll("[data-i18n-title]").forEach((el) => {
      const key = el.dataset.i18nTitle;
      const val = dict()[key];
      if (typeof val === "string") el.title = val;
    });
    document.querySelectorAll(".seg-lang").forEach((btn) => {
      btn.classList.toggle("active", btn.dataset.lang === state.lang);
    });
  }

  async function setLanguage(lang, persist = true) {
    if (lang !== "en" && lang !== "ru") return;
    state.lang = lang;
    localStorage.setItem("ytexporter_lang", lang);
    applyStaticTranslations();
    if (state.snapshot) applySnapshot(state.snapshot);
    renderVideoList();
    els.langModal.classList.add("hidden");
    if (persist) {
      try {
        await api("/api/config", {
          method: "POST",
          body: JSON.stringify({ language: lang }),
        });
      } catch (_) {}
    }
  }

  function formatBytes(bytes) {
    const units = dict().units;
    if (!bytes || bytes <= 0) return `0 ${units[0]}`;
    let val = bytes;
    let i = 0;
    while (val >= 1024 && i < units.length - 1) {
      val /= 1024;
      i += 1;
    }
    return `${val >= 100 ? val.toFixed(0) : val >= 10 ? val.toFixed(1) : val.toFixed(2)} ${units[i]}`;
  }

  function formatSpeed(bps) {
    const unit = dict().speedUnit;
    if (!bps || bps < 1024) return `0 ${unit}`;
    const mbps = bps / (1024 * 1024);
    return `${mbps >= 100 ? mbps.toFixed(0) : mbps.toFixed(1)} ${unit}`;
  }

  function formatDuration(sec) {
    if (sec === null || sec === undefined || sec < 0) return "—";
    const d = dict();
    const h = Math.floor(sec / 3600);
    const m = Math.floor((sec % 3600) / 60);
    const s = Math.floor(sec % 60);
    if (h > 0) return `${h}${d.durH} ${m}${d.durM}`;
    if (m > 0) return `${m}${d.durM} ${s}${d.durS}`;
    return `${s}${d.durS}`;
  }

  function formatDate(unixSec) {
    if (!unixSec) return "";
    const d = new Date(unixSec * 1000);
    return d.toLocaleDateString(dict().locale, {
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
      throw new Error(data.detail || `HTTP ${resp.status}`);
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

    // Language sync & first-run prompt
    const cfg = snap.config || {};
    if (cfg.language && (cfg.language === "en" || cfg.language === "ru")) {
      if (state.lang !== cfg.language) {
        state.lang = cfg.language;
        localStorage.setItem("ytexporter_lang", cfg.language);
        applyStaticTranslations();
      }
    } else if (!state.langPromptShown && !localStorage.getItem("ytexporter_lang")) {
      state.langPromptShown = true;
      els.langModal.classList.remove("hidden");
    }

    // Auth
    const auth = snap.auth || {};
    els.secretsBanner.classList.toggle("hidden", Boolean(auth.has_secrets));
    if (auth.authenticated) {
      els.authBadge.classList.add("ok");
      els.authLabel.textContent = auth.channel?.title || t("authConnected");
      els.authActionBtn.classList.add("hidden");
      els.logoutBtn.classList.remove("hidden");
    } else {
      els.authBadge.classList.remove("ok");
      els.authLabel.textContent = auth.error || t("authSignedOut");
      els.authActionBtn.classList.toggle("hidden", !auth.has_secrets);
      els.logoutBtn.classList.add("hidden");
    }

    // Config
    if (document.activeElement !== els.folderInput && !els.folderInput.value && cfg.watch_folder) {
      els.folderInput.value = cfg.watch_folder;
    }
    els.recursiveCheckbox.checked = Boolean(cfg.recursive_scan);
    document.querySelectorAll(".seg-btn[data-threads]").forEach((btn) => {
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
      if (live.quota_pause_kind === "channel_limit") {
        els.quotaBannerTitle.textContent = t("channelLimitTitle");
        els.quotaBannerText.textContent = t("channelLimitResumeIn", formatDuration(live.quota_paused_seconds));
      } else {
        els.quotaBannerTitle.textContent = t("quotaExhaustedTitle");
        els.quotaBannerText.textContent = t("quotaResumeIn", formatDuration(live.quota_paused_seconds));
      }
    } else {
      els.quotaBanner.classList.add("hidden");
    }

    // Stats
    const stats = snap.stats || {};
    els.statUploadedBytes.textContent = formatBytes(stats.uploaded_bytes || 0);
    els.statFreedBytes.textContent = formatBytes(stats.freed_bytes || 0);

    // Active uploads & events
    renderActiveUploads(live);
    renderEvents(snap.events || []);

    // Refresh video list on status transitions
    const currActive = live.active_count ?? 0;
    const currUploaded = stats.counts?.uploaded ?? 0;
    if (currActive !== prevActive || currUploaded !== prevUploaded) {
      refreshVideos();
    } else if (live.active && live.active.length > 0) {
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
        ? `<div class="empty-sub" style="text-align:left;margin:0">${escapeHtml(t("queuePausedHint"))}</div>`
        : "";
      return;
    }

    els.activeList.innerHTML = active
      .map((item) => {
        const eta = item.eta_seconds !== null ? t("etaLeft", formatDuration(item.eta_seconds)) : t("etaCalc");
        return `
          <div class="active-card">
            <div class="active-card-top">
              <div class="active-name" title="${escapeHtml(item.filename)}">${escapeHtml(item.filename)}</div>
              <div class="active-metrics tabular">
                <span>${formatBytes(item.bytes_uploaded)} / ${formatBytes(item.total_size)}</span>
                <span>${formatSpeed(item.speed_bps)}</span>
                <span>${escapeHtml(eta)}</span>
                <span class="active-percent">${item.percent.toFixed(1)}%</span>
                <button class="btn btn-secondary btn-xs" data-pause-id="${item.id}" type="button" ${item.pausing ? "disabled" : ""}>
                  ${escapeHtml(item.pausing ? t("pausing") : t("pause"))}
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
      els.eventsList.innerHTML = `<div class="event-item">${escapeHtml(t("noEvents"))}</div>`;
      return;
    }
    els.eventsList.innerHTML = events
      .map((ev) => {
        const tm = new Date(ev.ts).toLocaleTimeString(dict().locale, {
          hour: "2-digit",
          minute: "2-digit",
          second: "2-digit",
        });
        return `
          <div class="event-item level-${escapeHtml(ev.level)}">
            <span class="event-ts tabular">${tm}</span>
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
    const validIds = new Set(state.videos.filter(isSelectable).map((v) => v.id));
    for (const id of [...state.selected]) {
      if (!validIds.has(id)) state.selected.delete(id);
    }

    const selectedVideos = state.videos.filter((v) => state.selected.has(v.id));
    const count = selectedVideos.length;
    const totalBytes = selectedVideos.reduce((acc, v) => acc + (v.size || 0), 0);

    if (count === 0) {
      els.selectionSummary.textContent = t("nothingSelected");
      els.enqueueSelectedBtn.textContent = t("uploadSelected");
      els.enqueueSelectedBtn.disabled = true;
      els.clearSelectionBtn.classList.add("hidden");
    } else {
      els.selectionSummary.textContent = t("selectedCount", count, formatBytes(totalBytes));
      els.enqueueSelectedBtn.textContent = t("uploadSelectedCount", count);
      els.enqueueSelectedBtn.disabled = false;
      els.clearSelectionBtn.classList.remove("hidden");
    }
  }

  function statusBadgeHtml(v) {
    if (v.is_recording) {
      return `<span class="status-badge status-recording">${escapeHtml(t("statusRecording"))}</span>`;
    }
    const pct = v.size > 0 ? Math.min(100, Math.round((v.bytes_uploaded / v.size) * 100)) : 0;
    switch (v.status) {
      case "new":
        return `<span class="status-badge status-new">${escapeHtml(t("statusNew"))}</span>`;
      case "queued":
        return `<span class="status-badge status-queued">${escapeHtml(t("statusQueued"))}</span>`;
      case "uploading":
        return `<span class="status-badge status-uploading tabular">${escapeHtml(t("statusUploading", pct))}</span>`;
      case "paused":
        return `<span class="status-badge status-paused tabular">${escapeHtml(t("statusPaused", pct))}</span>`;
      case "uploaded":
        return `<span class="status-badge status-uploaded">${escapeHtml(t("statusUploaded"))}</span>`;
      case "error":
        return `<span class="status-badge status-error">${escapeHtml(t("statusError"))}</span>`;
      default:
        return `<span class="status-badge">${escapeHtml(v.status)}</span>`;
    }
  }

  function rowActionsHtml(v) {
    if (v.is_recording) {
      return `<span class="deleted-tag">${escapeHtml(t("fileRecording"))}</span>`;
    }
    if (v.status === "uploaded" && v.youtube_id) {
      const watchUrl = `https://youtu.be/${encodeURIComponent(v.youtube_id)}`;
      const studioUrl = `https://studio.youtube.com/video/${encodeURIComponent(v.youtube_id)}/edit`;
      const deletePart =
        v.exists_on_disk && !v.local_deleted
          ? `<button class="btn btn-danger btn-xs" data-delete-id="${v.id}" type="button">${escapeHtml(t("deleteFromPc"))}</button>`
          : `<span class="deleted-tag">${escapeHtml(t("deletedFromPc"))}</span>`;
      return `
        <a class="btn btn-secondary btn-xs" href="${watchUrl}" target="_blank" rel="noopener">${escapeHtml(t("preview"))}</a>
        <a class="btn btn-ghost btn-xs" href="${studioUrl}" target="_blank" rel="noopener">${escapeHtml(t("studio"))}</a>
        ${deletePart}
      `;
    }
    if (v.status === "uploading" || v.status === "queued") {
      return `<button class="btn btn-secondary btn-xs" data-pause-id="${v.id}" type="button">${escapeHtml(t("pause"))}</button>`;
    }
    if (!v.exists_on_disk) {
      return `<span class="deleted-tag">${escapeHtml(t("fileMissing"))}</span>`;
    }
    const label = v.bytes_uploaded > 0 ? t("resume") : t("addToQueue");
    return `
      <button class="btn btn-ghost btn-xs" data-edit-id="${v.id}" type="button">${escapeHtml(t("editMeta"))}</button>
      <button class="btn btn-secondary btn-xs" data-queue-id="${v.id}" type="button">${escapeHtml(label)}</button>
    `;
  }

  function renderVideoList() {
    updateCounts();
    updateSelectionBar();

    const list = filteredVideos();
    if (!list.length) {
      els.videoList.innerHTML = `
        <div class="empty-state">
          <p class="empty-title">${escapeHtml(state.videos.length ? t("emptyFilterTitle") : t("emptyInitialTitle"))}</p>
          <p class="empty-sub">${escapeHtml(state.videos.length ? t("emptyFilterSub") : t("emptyInitialSub"))}</p>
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
        if (v.tags) {
          subParts.push(`#${v.tags.split(",").map((s) => s.trim()).filter(Boolean).slice(0, 4).join(" #")}`);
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
      toast(t("toastEnterFolder"), true);
      els.folderInput.focus();
      return;
    }
    els.scanBtn.disabled = true;
    els.scanBtn.textContent = t("scanning");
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
      toast(t("toastScanned", state.videos.length, newCount));
    } catch (err) {
      toast(err.message, true);
    } finally {
      els.scanBtn.disabled = false;
      els.scanBtn.textContent = t("scan");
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
      toast(t("toastQueued", res.queued));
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
    els.deleteSize.textContent = t("deleteFreeSize", formatBytes(v.size));
    els.deletePreviewLink.href = `https://youtu.be/${encodeURIComponent(v.youtube_id || "")}`;
    els.deleteStudioLink.href = `https://studio.youtube.com/video/${encodeURIComponent(v.youtube_id || "")}/edit`;
    els.deleteModal.classList.remove("hidden");
  }

  function openMetaModal(videoId) {
    const v = state.videos.find((item) => item.id === videoId);
    if (!v) return;
    state.editingMetaId = videoId;
    els.metaTitleInput.value = v.title || "";
    els.metaDescInput.value = v.description || "";
    els.metaTagsInput.value = v.tags || "";
    els.metaModal.classList.remove("hidden");
  }

  function closeModal(id) {
    document.getElementById(id)?.classList.add("hidden");
    if (id === "deleteModal") state.pendingDeleteId = null;
    if (id === "metaModal") state.editingMetaId = null;
  }

  // Event bindings
  document.querySelectorAll("[data-pick-lang]").forEach((btn) => {
    btn.addEventListener("click", () => setLanguage(btn.dataset.pickLang, true));
  });

  document.querySelectorAll(".seg-lang").forEach((btn) => {
    btn.addEventListener("click", () => setLanguage(btn.dataset.lang, true));
  });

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
    els.authActionBtn.textContent = t("openingBrowser");
    try {
      await api("/api/auth/login", { method: "POST" });
      toast(t("toastSignedIn"));
      applySnapshot(await api("/api/state"));
    } catch (err) {
      toast(err.message, true);
    } finally {
      els.authActionBtn.disabled = false;
      els.authActionBtn.textContent = t("signInGoogle");
    }
  });

  els.logoutBtn.addEventListener("click", async () => {
    try {
      await api("/api/auth/logout", { method: "POST" });
      closeModal("settingsModal");
      toast(t("toastSignedOut"));
      applySnapshot(await api("/api/state"));
    } catch (err) {
      toast(err.message, true);
    }
  });

  document.querySelectorAll(".seg-btn[data-threads]").forEach((btn) => {
    btn.addEventListener("click", async () => {
      const threads = Number(btn.dataset.threads);
      try {
        await api("/api/config", {
          method: "POST",
          body: JSON.stringify({ max_concurrent: threads }),
        });
        toast(t("toastStreams", threads));
      } catch (err) {
        toast(err.message, true);
      }
    });
  });

  els.settingsBtn.addEventListener("click", () => {
    const cfg = state.snapshot?.config || {};
    els.privacySelect.value = cfg.privacy_status || "private";
    els.chunkSelect.value = String(cfg.chunk_size_mb || 32);
    els.defaultDescInput.value = cfg.default_description || "";
    els.defaultTagsInput.value = cfg.default_tags || "";
    els.settingsModal.classList.remove("hidden");
  });

  els.saveSettingsBtn.addEventListener("click", async () => {
    try {
      await api("/api/config", {
        method: "POST",
        body: JSON.stringify({
          privacy_status: els.privacySelect.value,
          chunk_size_mb: Number(els.chunkSelect.value),
          default_description: els.defaultDescInput.value,
          default_tags: els.defaultTagsInput.value,
        }),
      });
      closeModal("settingsModal");
      toast(t("toastSaved"));
    } catch (err) {
      toast(err.message, true);
    }
  });

  els.saveMetaBtn.addEventListener("click", async () => {
    const id = state.editingMetaId;
    if (!id) return;
    els.saveMetaBtn.disabled = true;
    try {
      await api(`/api/videos/${id}/metadata`, {
        method: "POST",
        body: JSON.stringify({
          title: els.metaTitleInput.value,
          description: els.metaDescInput.value,
          tags: els.metaTagsInput.value,
        }),
      });
      closeModal("metaModal");
      toast(t("toastMetaSaved"));
      await refreshVideos();
    } catch (err) {
      toast(err.message, true);
    } finally {
      els.saveMetaBtn.disabled = false;
    }
  });

  document.querySelectorAll("[data-close-modal]").forEach((el) => {
    el.addEventListener("click", () => closeModal(el.dataset.closeModal));
  });

  els.pauseAllBtn.addEventListener("click", async () => {
    await api("/api/pause-all", { method: "POST" });
    toast(t("toastPausedAll"));
  });

  els.resumeAllBtn.addEventListener("click", async () => {
    await api("/api/resume-all", { method: "POST" });
    toast(t("toastResumedAll"));
  });

  els.resumeQuotaBtn.addEventListener("click", async () => {
    await api("/api/resume-all", { method: "POST" });
    toast(t("toastRetryingQuota"));
  });

  document.querySelectorAll(".tab").forEach((tab) => {
    tab.addEventListener("click", () => {
      document.querySelectorAll(".tab").forEach((item) => item.classList.remove("active"));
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
    const editBtn = e.target.closest("[data-edit-id]");
    if (editBtn) {
      openMetaModal(Number(editBtn.dataset.editId));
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
      toast(t("toastDeleted", res.filename, formatBytes(res.freed_bytes)));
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
    applyStaticTranslations();
    try {
      const snap = await api("/api/state");
      applySnapshot(snap);
      await refreshVideos();
      connectSSE();
    } catch (err) {
      toast(t("toastServerError", err.message), true);
    }
  }

  init();
})();
