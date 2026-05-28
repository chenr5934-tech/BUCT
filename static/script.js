/**
 * 诗境 — 前端交互逻辑
 */

// ============================================================
//  状态
// ============================================================
const state = {
  sessionId: null,
  elements: [],
  poemLines: [],
  audio: null,
  isPlaying: false,
  fusionTags: [],
  style: "auto",
  loadingTimer: null,
  fallbackMode: false,
  searchOffset: 0,
  searchQuery: "",
  hasMore: false,
  currentPoemId: 0,
  currentPoemTitle: "",
  currentPoet: "",
  userToken: localStorage.getItem("shijing_token") || "",
  userName: localStorage.getItem("shijing_username") || "",
  currentPage: "create",
  postImages: [],
};

// ============================================================
//  DOM 引用
// ============================================================
const $ = (sel) => document.querySelector(sel);
const $$ = (sel) => document.querySelectorAll(sel);

const dom = {
  moodInput: $("#moodInput"),
  generateBtn: $("#generateBtn"),
  loading: $("#loading"),
  result: $("#result"),
  paintingImg: $("#paintingImg"),
  paintingContainer: $("#paintingContainer"),
  hotspots: $("#hotspots"),
  poemTitle: $("#poemTitle"),
  poemAuthor: $("#poemAuthor"),
  poemText: $("#poemText"),
  poemAnnotation: $("#poemAnnotation"),
  audioPlayer: $("#audioPlayer"),
  playBtn: $("#playBtn"),
  audioProgressBar: $("#audioProgressBar"),
  audioTime: $("#audioTime"),
  fusionInput: $("#fusionInput"),
  fusionBtn: $("#fusionBtn"),
  popup: $("#popup"),
  popupName: $("#popupName"),
  popupLine: $("#popupLine"),
  popupAnnotation: $("#popupAnnotation"),
  statusBar: $("#statusBar"),
  aiBadge: $("#aiBadge"),
  loadingText: $("#loadingText"),
  loadSteps: ["step1", "step2", "step3", "step4"].map(id => $("#" + id)),
  // Search
  searchInput: $("#searchInput"),
  searchBtn: $("#searchBtn"),
  searchResult: $("#searchResult"),
  searchCount: $("#searchCount"),
  searchBadge: $("#searchBadge"),
  searchList: $("#searchList"),
  fallbackToggle: $("#fallbackToggle"),
  // Detail modal
  detailModal: $("#detailModal"),
  detailOverlay: document.querySelector(".detail-overlay"),
  detailClose: $("#detailClose"),
  detailHeader: document.querySelector(".detail-header"),
  detailTitle: $("#detailTitle"),
  detailMeta: $("#detailMeta"),
  detailLoading: $("#detailLoading"),
  detailBody: $("#detailBody"),
  detailPoemSection: $("#detailPoemSection"),
  detailPoemText: $("#detailPoemText"),
  detailTransSection: $("#detailTransSection"),
  detailTranslation: $("#detailTranslation"),
  detailApprSection: $("#detailApprSection"),
  detailAppreciation: $("#detailAppreciation"),
  detailPoetBio: $("#detailPoetBio"),
};

// ============================================================
//  初始化
// ============================================================
function init() {
  // 生成按钮
  dom.generateBtn.addEventListener("click", () => handleGenerate());
  dom.moodInput.addEventListener("keydown", (e) => {
    // Ctrl+Enter or just Enter (since it's a textarea, Enter alone submits)
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      handleGenerate();
    }
  });

  // 诗体选择
  $$(".style-opt").forEach((opt) => {
    opt.addEventListener("click", () => {
      $$(".style-opt").forEach(o => o.classList.remove("active"));
      opt.classList.add("active");
      state.style = opt.dataset.style;
    });
  });

  // 快捷意象
  $$(".tag").forEach((tag) => {
    tag.addEventListener("click", () => {
      dom.moodInput.value = tag.dataset.mood;
      handleGenerate();
    });
  });

  // 融合
  dom.fusionBtn.addEventListener("click", () => handleFusion());
  dom.fusionInput.addEventListener("keydown", (e) => {
    if (e.key === "Enter") handleFusion();
  });

  // 音频
  dom.playBtn.addEventListener("click", toggleAudio);

  // 弹窗关闭
  dom.popup.addEventListener("click", (e) => {
    if (e.target === dom.popup) closePopup();
  });

  // 详情弹窗关闭
  dom.detailClose.addEventListener("click", closeDetail);
  dom.detailOverlay.addEventListener("click", closeDetail);
  document.addEventListener("keydown", (e) => {
    if (e.key === "Escape") { closePopup(); closeDetail(); }
  });

  // 点击搜索结果区域 → 事件委托
  dom.searchList.addEventListener("click", (e) => {
    // 主题标签点击 → 按标签搜索
    if (e.target.classList.contains("theme-tag")) {
      e.stopPropagation();
      searchByTag(e.target.textContent);
      return;
    }
    // 诗人链接 → 查诗人全集
    if (e.target.classList.contains("poet-link")) {
      e.stopPropagation();
      searchByPoet(e.target.dataset.poet);
      return;
    }
    // 朗读按钮
    if (e.target.classList.contains("btn-card-play")) {
      e.stopPropagation();
      const text = decodeURIComponent(e.target.dataset.text || "");
      if (text) playTTS(text);
      return;
    }
    // 卡片 → 查看详情
    const card = e.target.closest(".result-card");
    if (!card) return;
    const id = card.dataset.id, title = card.dataset.title, poet = card.dataset.poet;
    if (title) openDetail(title, poet, id);
  });

  // 加载更多
  $("#loadMoreBtn")?.addEventListener("click", loadMore);

  // 标签切换 — 同步到底部导航
  $$(".tab").forEach((tab) => {
    tab.addEventListener("click", () => {
      const panel = tab.dataset.tab;
      switchPage(panel === "create" ? "create" : "search");
    });
  });

  // 离线模式
  dom.fallbackToggle.addEventListener("change", () => {
    state.fallbackMode = dom.fallbackToggle.checked;
    if (state.fallbackMode) {
      setStatus("⚡ 离线模式 — AI 创作已禁用，仅可检索诗词");
      $("#createPanel").classList.add("hidden");
      $$(".tab").forEach(t => t.classList.remove("active"));
      $$(".tab")[1].classList.add("active");
      $("#searchPanel").classList.remove("hidden");
      dom.searchInput.focus();
    } else {
      setStatus("🌐 在线模式 — AI 大模型创作 + 云端绘画");
      $("#createPanel").classList.remove("hidden");
    }
  });

  // 搜索
  dom.searchBtn.addEventListener("click", () => handleSearch());
  dom.searchInput.addEventListener("keydown", (e) => {
    if (e.key === "Enter") handleSearch();
  });

  $$(".search-tag").forEach((tag) => {
    tag.addEventListener("click", () => {
      dom.searchInput.value = tag.dataset.query;
      handleSearch();
    });
  });

  // 随机推荐
  $("#randomBtn").addEventListener("click", handleRandom);

  // 初始化 TTS 播放器
  initTTSPlayer();

  // 底部导航
  $$(".nav-item").forEach(nav => {
    nav.addEventListener("click", () => switchPage(nav.dataset.page));
  });

  // 登录/注册
  $("#loginBtn").addEventListener("click", handleLogin);
  $("#showRegister").addEventListener("click", toggleAuthMode);
  $("#profileLogout")?.addEventListener("click", handleLogout);
  $("#profileFavs")?.addEventListener("click", () => showSidePanel("favorites"));
  $("#profileHistory")?.addEventListener("click", () => showSidePanel("history"));
  // 头像上传
  $("#profileAvatarPlaceholder")?.addEventListener("click", () => $("#avatarInput").click());
  $("#profileAvatar")?.addEventListener("click", () => $("#avatarInput").click());
  const avInput = $("#avatarInput");
  if (avInput) avInput.addEventListener("change", handleAvatarUpload);
  // 编辑资料
  const editBtn = $("#editProfile");
  if (editBtn) editBtn.addEventListener("click", () => {
    const name = prompt("昵称：", $("#profileName").textContent);
    if (name && state.userToken) {
      fetch("/api/profile", {
        method: "POST", headers: {"Content-Type":"application/json"},
        body: JSON.stringify({action:"update", token:state.userToken, display_name:name}),
      }).then(r => r.json()).then(() => loadProfile());
    }
  });

  // 社区
  $("#fabPost").addEventListener("click", () => $("#postModal").classList.remove("hidden"));
  $("#postClose").addEventListener("click", () => $("#postModal").classList.add("hidden"));
  $("#postSubmit").addEventListener("click", handlePostSubmit);
  $("#postImgInput").addEventListener("change", handleImageSelect);

  // 历史/收藏按钮
  $("#historyBtn").addEventListener("click", () => showSidePanel("history"));
  $("#favListBtn").addEventListener("click", () => showSidePanel("favorites"));
  $("#sidePanelClose").addEventListener("click", () => $("#sidePanel").classList.add("hidden"));
  $("#sidePanelList").addEventListener("click", (e) => {
    const card = e.target.closest(".result-card");
    if (!card) return;
    const title = card.dataset.title, poet = card.dataset.poet, id = parseInt(card.dataset.id) || 0;
    $("#sidePanel").classList.add("hidden");
    if (title) openDetail(title, poet, id);
  });

  // 初始状态
  setStatus("描述心中画面，AI 为你原创诗词");
}

// ============================================================
//  生成
// ============================================================
async function handleGenerate() {
  const mood = dom.moodInput.value.trim();
  if (!mood) return;

  state.fusionTags = [];
  dom.fusionInput.value = "";
  dom.fusionInput.placeholder = "添加意象……（如：远山、归雁）";

  await requestGenerate(mood, []);
}

async function handleFusion() {
  const tag = dom.fusionInput.value.trim();
  if (!tag) return;

  state.fusionTags.push(tag);
  dom.fusionInput.value = "";
  dom.fusionInput.placeholder = `已添加：${state.fusionTags.join("、")}  |  继续添加或点融合`;

  const mood = dom.moodInput.value.trim() || state.fusionTags[0];
  await requestGenerate(mood, state.fusionTags);
}

async function requestGenerate(mood, fusion) {
  showLoading(true);
  dom.result.classList.add("hidden");
  closePopup();
  stopAudio();
  startLoadingSteps();

  try {
    const resp = await fetch("/api/generate", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ mood, fusion, style: state.style, fallback: state.fallbackMode }),
    });

    if (!resp.ok) {
      const err = await resp.json();
      throw new Error(err.error || "生成失败");
    }

    const data = await resp.json();
    renderResult(data);

    const tag = data.fallback ? " (降级模式)" : "";
    setStatus(`✓ 生成完成 — ${data.poem.title}${tag}`);
  } catch (err) {
    setStatus(`✗ ${err.message}`);
    console.error(err);
  } finally {
    showLoading(false);
  }
}

// ============================================================
//  渲染
// ============================================================
function renderResult(data) {
  state.sessionId = data.session_id;
  state.elements = data.elements || [];

  // 画
  dom.paintingImg.src = data.image.url;
  dom.paintingImg.alt = data.poem.title;

  // 重设热点
  renderHotspots();

  // AI 原创标识
  if (data.fallback) {
    dom.aiBadge.textContent = "经典匹配";
    dom.aiBadge.className = "ai-badge fallback";
  } else {
    dom.aiBadge.textContent = "AI 原创";
    dom.aiBadge.className = "ai-badge original";
  }

  // 诗
  dom.poemTitle.textContent = data.poem.title;
  dom.poemAuthor.textContent =
    `${data.poem.author_style || ""}`;

  const lines = data.poem.lines || data.poem.text.split("\n");
  dom.poemText.innerHTML = lines
    .map(
      (line, i) =>
        `<div class="poem-line" style="animation-delay:${i * 0.15}s">${line}</div>`
    )
    .join("");

  dom.poemAnnotation.textContent = data.annotation || "";

  // 音频
  if (data.audio && data.audio.url) {
    dom.audioPlayer.classList.remove("hidden");
    loadAudio(data.audio.url);
  } else {
    dom.audioPlayer.classList.add("hidden");
  }

  // 显示
  dom.result.classList.remove("hidden");
  dom.result.scrollIntoView({ behavior: "smooth", block: "start" });
}

// ============================================================
//  交互热点
// ============================================================
function renderHotspots() {
  dom.hotspots.innerHTML = "";

  state.elements.forEach((el) => {
    const dot = document.createElement("div");
    dot.className = "hotspot";
    dot.style.left = `${el.x}%`;
    dot.style.top = `${el.y}%`;
    dot.title = el.name;
    dot.innerHTML = `
      <div class="hotspot-pulse"></div>
      <div class="hotspot-dot"></div>
    `;
    dot.addEventListener("click", (e) => {
      e.stopPropagation();
      showPopup(el);
    });
    dom.hotspots.appendChild(dot);
  });
}

// ============================================================
//  典故弹窗
// ============================================================
function showPopup(el) {
  dom.popupName.textContent = el.name;
  dom.popupLine.textContent = `「${el.line_ref || ""}」`;
  dom.popupAnnotation.textContent = el.annotation || "";
  dom.popup.classList.remove("hidden");
}

function closePopup() {
  dom.popup.classList.add("hidden");
}

document.addEventListener("keydown", (e) => {
  if (e.key === "Escape") closePopup();
});

// ============================================================
//  音频
// ============================================================
function loadAudio(url) {
  if (state.audio) {
    state.audio.pause();
    state.audio = null;
  }

  state.audio = new Audio(url);
  state.audio.addEventListener("loadedmetadata", () => {
    const mins = Math.floor(state.audio.duration / 60);
    const secs = Math.floor(state.audio.duration % 60);
    dom.audioTime.textContent = `${mins}:${String(secs).padStart(2, "0")}`;
  });
  state.audio.addEventListener("timeupdate", updateProgress);
  state.audio.addEventListener("ended", () => {
    state.isPlaying = false;
    dom.playBtn.classList.remove("playing");
    dom.playBtn.innerHTML =
      '<svg width="20" height="20" viewBox="0 0 24 24" fill="currentColor"><path d="M8 5v14l11-7z"/></svg>';
    dom.audioProgressBar.style.width = "0%";
    dom.audioTime.textContent = "00:00";
  });
  state.audio.addEventListener("error", () => {
    setStatus("⚠ 音频加载失败");
    dom.audioPlayer.classList.add("hidden");
  });
}

function toggleAudio() {
  if (!state.audio) return;

  if (state.isPlaying) {
    state.audio.pause();
    state.isPlaying = false;
    dom.playBtn.classList.remove("playing");
    dom.playBtn.innerHTML =
      '<svg width="20" height="20" viewBox="0 0 24 24" fill="currentColor"><path d="M8 5v14l11-7z"/></svg>';
  } else {
    state.audio.play().catch(() => {
      setStatus("⚠ 播放失败，请重试");
    });
    state.isPlaying = true;
    dom.playBtn.classList.add("playing");
    dom.playBtn.innerHTML =
      '<svg width="20" height="20" viewBox="0 0 24 24" fill="currentColor"><rect x="6" y="4" width="4" height="16"/><rect x="14" y="4" width="4" height="16"/></svg>';
  }
}

function stopAudio() {
  if (state.audio) {
    state.audio.pause();
    state.audio = null;
  }
  state.isPlaying = false;
  dom.playBtn.classList.remove("playing");
  dom.playBtn.innerHTML =
    '<svg width="20" height="20" viewBox="0 0 24 24" fill="currentColor"><path d="M8 5v14l11-7z"/></svg>';
  dom.audioProgressBar.style.width = "0%";
}

function updateProgress() {
  if (!state.audio || !state.audio.duration) return;
  const pct = (state.audio.currentTime / state.audio.duration) * 100;
  dom.audioProgressBar.style.width = `${pct}%`;

  const remaining = state.audio.duration - state.audio.currentTime;
  const mins = Math.floor(remaining / 60);
  const secs = Math.floor(remaining % 60);
  dom.audioTime.textContent = `-${mins}:${String(secs).padStart(2, "0")}`;
}

// ============================================================
//  详情弹窗
// ============================================================
async function openDetail(title, poet, id) {
  dom.detailModal.classList.remove("hidden");
  dom.detailTitle.textContent = title;
  dom.detailMeta.textContent = poet ? `${poet}` : "";
  dom.detailLoading.classList.remove("hidden");
  dom.detailBody.style.opacity = "0";
  // 记录浏览历史 & 当前诗词信息
  state.currentPoemId = id || 0;
  state.currentPoemTitle = title;
  state.currentPoet = poet;
  if (id) addHistory(title, poet, id);
  // 清理旧的外部链接
  const oldLink = document.getElementById("gushiwenDetailLink");
  if (oldLink) oldLink.remove();

  try {
    const resp = await fetch("/api/poem-detail", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ title, poet, id: parseInt(id) || 0, fallback: state.fallbackMode }),
    });
    const data = await resp.json();
    renderDetail(data);
  } catch (err) {
    dom.detailPoemText.textContent = "加载失败，请重试";
  } finally {
    dom.detailLoading.classList.add("hidden");
    dom.detailBody.style.opacity = "1";
  }
}

function renderDetail(data) {
  // 朗读按钮 — 添加到标题旁
  const existingPlayBtn = document.getElementById("detailPlayBtn");
  if (existingPlayBtn) existingPlayBtn.remove();
  if (data.poem_text) {
    const btn = document.createElement("button");
    btn.id = "detailPlayBtn";
    btn.className = "btn-detail-play";
    btn.textContent = "🔊 朗读";
    btn.title = "朗读全文";
    btn.addEventListener("click", () => playTTS(data.poem_text, data.poem_title || "朗读"));
    dom.detailHeader.appendChild(btn);
  }

  // 收藏按钮
  const existingFavBtn = document.getElementById("detailFavBtn");
  if (existingFavBtn) existingFavBtn.remove();
  const pid = state.currentPoemId;
  const ptitle = state.currentPoemTitle || data.poem_title;
  const ppoet = state.currentPoet || data.poet;
  if (ptitle) {
    const favBtn = document.createElement("button");
    favBtn.id = "detailFavBtn";
    favBtn.className = "btn-detail-play";
    favBtn.textContent = isFavorite(pid) ? "⭐ 已收藏" : "☆ 收藏";
    favBtn.addEventListener("click", () => {
      const added = toggleFavorite(ptitle, ppoet, pid);
      favBtn.textContent = added ? "⭐ 已收藏" : "☆ 收藏";
    });
    dom.detailHeader.appendChild(favBtn);
  }

  // 原文
  if (data.poem_text) {
    dom.detailPoemSection.style.display = "";
    dom.detailPoemText.textContent = data.poem_text;
  } else {
    dom.detailPoemSection.style.display = "none";
  }

  // 译文
  if (data.translation) {
    dom.detailTransSection.style.display = "";
    dom.detailTranslation.textContent = data.translation;
  } else {
    dom.detailTransSection.style.display = "none";
  }

  // 赏析
  if (data.appreciation) {
    dom.detailApprSection.style.display = "";
    dom.detailAppreciation.textContent = data.appreciation;
  } else {
    dom.detailApprSection.style.display = "none";
  }

  // 无译文/赏析时 → 附古诗文网链接
  const gushiwenUrl = `https://so.gushiwen.cn/search.aspx?value=${encodeURIComponent(data.poem_title || title)}`;
  const existingLink = document.getElementById("gushiwenDetailLink");
  if (existingLink) existingLink.remove();

  if (!data.translation || !data.appreciation) {
    const linkHtml = `<div class="detail-section" id="gushiwenDetailLink">
      <a href="${gushiwenUrl}" target="_blank" class="gushiwen-detail-link">
        📚 在古诗文网查看《${data.poem_title || title}》全文赏析 →
      </a>
    </div>`;
    dom.detailBody.insertAdjacentHTML("beforeend", linkHtml);
  }

  // 诗人生平
  dom.detailPoetBio.textContent = data.poet_bio || "暂无诗人信息";

  // 补充元数据
  if (data.dynasty && data.poet) {
    dom.detailMeta.textContent = `${data.poet} · ${data.dynasty}`;
  }
}

function closeDetail() {
  dom.detailModal.classList.add("hidden");
}

// ── TTS 播放器（浏览器原生语音合成，即时响应）──
let ttsUtterance = null;
const domTTS = {
  bar: $("#ttsBar"), playBtn: $("#ttsPlayBtn"),
  label: $("#ttsLabel"), progressWrap: $("#ttsProgressWrap"),
  progressBar: $("#ttsProgressBar"), time: $("#ttsTime"),
  closeBtn: $("#ttsCloseBtn"),
};
let ttsStartTime = 0, ttsDuration = 0, ttsTimer = null;

function initTTSPlayer() {
  domTTS.playBtn.addEventListener("click", () => {
    if (!ttsUtterance) return;
    if (speechSynthesis.paused) { speechSynthesis.resume(); }
    else if (speechSynthesis.speaking) { speechSynthesis.pause(); }
    else { speechSynthesis.speak(ttsUtterance); }
  });
  domTTS.closeBtn.addEventListener("click", stopTTS);
  domTTS.progressWrap.addEventListener("click", (e) => {
    if (!ttsUtterance || !ttsDuration) return;
    const pct = e.offsetX / domTTS.progressWrap.clientWidth;
    const seekTime = pct * ttsDuration;
    speechSynthesis.cancel();
    const text = ttsUtterance.text;
    ttsUtterance = new SpeechSynthesisUtterance(text);
    ttsUtterance.lang = "zh-CN";
    ttsUtterance.rate = 1.0;
    ttsUtterance.onstart = () => { ttsStartTime = Date.now() - seekTime * 1000; startTTSTimer(); };
    ttsUtterance.onend = stopTTS;
    ttsUtterance.onerror = stopTTS;
    speechSynthesis.speak(ttsUtterance);
  });
}

function playTTS(text, label = "朗读") {
  if (!text || text.length < 2) return;
  speechSynthesis.cancel();
  stopTTS();
  domTTS.label.textContent = label;
  domTTS.bar.classList.remove("hidden");
  domTTS.playBtn.classList.remove("paused");
  domTTS.progressBar.style.width = "0%";
  domTTS.time.textContent = "0:00";
  // 估算时长：中文 ~4字/秒
  const cleanText = text.replace(/<[^>]*>/g, "").replace(/\n/g, " ");
  ttsDuration = Math.max(2, cleanText.length / 4);
  ttsUtterance = new SpeechSynthesisUtterance(cleanText.substring(0, 500));
  ttsUtterance.lang = "zh-CN";
  ttsUtterance.rate = 1.0;
  ttsUtterance.onstart = () => { ttsStartTime = Date.now(); startTTSTimer(); };
  ttsUtterance.onend = stopTTS;
  ttsUtterance.onerror = stopTTS;
  ttsUtterance.onpause = () => domTTS.playBtn.classList.add("paused");
  ttsUtterance.onresume = () => domTTS.playBtn.classList.remove("paused");
  domTTS.time.textContent = `${Math.floor(ttsDuration/60)}:${String(Math.floor(ttsDuration%60)).padStart(2,"0")}`;
  speechSynthesis.speak(ttsUtterance);
}

function startTTSTimer() {
  clearInterval(ttsTimer);
  ttsTimer = setInterval(() => {
    if (!ttsUtterance || !ttsDuration) return;
    const elapsed = (Date.now() - ttsStartTime) / 1000;
    const pct = Math.min(100, (elapsed / ttsDuration) * 100);
    domTTS.progressBar.style.width = pct + "%";
    const rem = Math.max(0, ttsDuration - elapsed);
    domTTS.time.textContent = `-${Math.floor(rem/60)}:${String(Math.floor(rem%60)).padStart(2,"0")}`;
  }, 200);
}

function stopTTS() {
  speechSynthesis.cancel();
  ttsUtterance = null;
  clearInterval(ttsTimer);
  domTTS.bar.classList.add("hidden");
}

// ============================================================
//  历史 & 收藏 (localStorage)
// ============================================================
const STORAGE_KEY_HISTORY = "shijing_history";
const STORAGE_KEY_FAVORITES = "shijing_favorites";
const MAX_HISTORY = 50;

function getStored(key) { try { return JSON.parse(localStorage.getItem(key) || "[]"); } catch(e) { return []; } }
function setStored(key, data) { localStorage.setItem(key, JSON.stringify(data)); }

function addHistory(title, poet, id) {
  const list = getStored(STORAGE_KEY_HISTORY).filter(h => h.id !== id);
  list.unshift({ title, poet, id, time: Date.now() });
  setStored(STORAGE_KEY_HISTORY, list.slice(0, MAX_HISTORY));
}

function toggleFavorite(title, poet, id) {
  const list = getStored(STORAGE_KEY_FAVORITES);
  const idx = list.findIndex(f => f.id === id);
  if (idx >= 0) { list.splice(idx, 1); }
  else { list.push({ title, poet, id, time: Date.now() }); }
  setStored(STORAGE_KEY_FAVORITES, list);
  return idx < 0; // true = just added
}

function isFavorite(id) {
  return getStored(STORAGE_KEY_FAVORITES).some(f => f.id === id);
}

function showSidePanel(type) {
  const panel = $("#sidePanel");
  const title = $("#sidePanelTitle");
  const list = $("#sidePanelList");
  const isFav = type === "favorites";
  title.textContent = isFav ? "⭐ 收藏夹" : "📜 浏览历史";
  const data = isFav ? getStored(STORAGE_KEY_FAVORITES) : getStored(STORAGE_KEY_HISTORY);
  if (!data.length) {
    list.innerHTML = `<div class="side-panel-empty">${isFav ? "暂无收藏" : "暂无浏览记录"}</div>`;
  } else {
    list.innerHTML = data.map((item, i) => `
      <div class="result-card" data-title="${item.title}" data-poet="${item.poet}" data-id="${item.id}">
        <div class="result-card-top">
          <span class="result-rank">${i+1}</span>
          <span class="result-title">${item.title}</span>
        </div>
        <div class="result-meta"><span style="cursor:pointer;color:var(--cinnabar)">${item.poet}</span></div>
        <div class="result-preview" style="font-size:12px;color:var(--ink-faint)">${new Date(item.time).toLocaleString()}</div>
      </div>
    `).join("");
  }
  panel.classList.remove("hidden");
}

// ============================================================
//  搜索
// ============================================================
async function searchByPoet(poet) {
  dom.searchInput.value = poet;
  showLoading(true);
  dom.searchResult.classList.add("hidden");
  dom.loadingText.textContent = `检索${poet}作品……`;
  try {
    const resp = await fetch("/api/poems-by-poet", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ poet }),
    });
    const data = await resp.json();
    // 转换为搜索结果格式
    const results = (data.results || []).map((r, i) => ({
      ...r, rank: i + 1, relevance: "诗人作品", why: `${poet}作品`,
    }));
    state.hasMore = false;
    renderSearchResult({ query: poet, source: "sqlite", results, total: results.length });
  } catch (err) {
    setStatus(`✗ ${err.message}`);
  } finally {
    showLoading(false);
  }
}

async function handleRandom() {
  showLoading(true);
  dom.searchResult.classList.add("hidden");
  dom.loadingText.textContent = "随机推荐中……";
  try {
    const resp = await fetch("/api/random", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ count: 8 }),
    });
    const data = await resp.json();
    const results = (data.results || []).map((r, i) => ({
      ...r, rank: i + 1, relevance: "随机推荐", why: "随机推荐",
    }));
    state.hasMore = false;
    renderSearchResult({ query: "随机推荐", source: "sqlite", results, total: results.length });
  } catch (err) {
    setStatus(`✗ ${err.message}`);
  } finally {
    showLoading(false);
  }
}

async function handleSearch() {
  const query = dom.searchInput.value.trim();
  if (!query) return;
  state.searchQuery = query;
  state.searchOffset = 0;
  doSearch(query, 0);
}

async function doSearch(query, offset) {
  showLoading(true);
  if (offset === 0) dom.searchResult.classList.add("hidden");
  dom.result.classList.add("hidden");
  dom.loadingText.textContent = "检索中……";
  try {
    const resp = await fetch("/api/search", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ query, offset, limit: 20, fallback: state.fallbackMode }),
    });
    const data = await resp.json();
    state.hasMore = data.has_more || false;
    state.searchOffset = data.offset || 0;
    if (offset === 0) {
      renderSearchResult(data);
    } else {
      appendSearchResults(data);
    }
  } catch (err) {
    setStatus(`✗ ${err.message}`);
  } finally {
    showLoading(false);
  }
}

async function loadMore() {
  if (!state.searchQuery) return;
  await doSearch(state.searchQuery, state.searchOffset);
}

async function searchByTag(tag) {
  showLoading(true);
  dom.searchResult.classList.add("hidden");
  dom.loadingText.textContent = `检索「${tag}」主题……`;
  state.searchQuery = tag;
  state.searchOffset = 0;
  try {
    const resp = await fetch("/api/poems-by-tag", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ tag, limit: 20 }),
    });
    const data = await resp.json();
    const results = (data.results || []).map((r, i) => ({
      ...r, rank: i + 1, relevance: "主题", why: tag,
    }));
    state.hasMore = false;
    renderSearchResult({ query: tag, source: "sqlite", results, total: results.length });
  } catch (err) { setStatus(`✗ ${err.message}`); }
  finally { showLoading(false); }
}

function _renderCard(r) {
  const relClass = (r.relevance||"").includes("直接") ? "direct"
    : (r.relevance||"").includes("高度") ? "high" : "theme";
  return `
    <div class="result-card" data-title="${r.poem_title}" data-poet="${r.poet}" data-id="${r._id || ''}">
      <div class="result-card-top">
        <span class="result-rank">${r.rank}</span>
        <span class="result-title">${r.poem_title}</span>
        <span class="result-relevance ${relClass}">${r.relevance || ''}</span>
        <button class="btn-card-play" data-text="${encodeURIComponent(r.preview.replace(/<[^>]*>/g,''))}" title="朗读">🔊</button>
      </div>
      <div class="result-meta">
        <span class="poet-link" data-poet="${r.poet}">${r.poet}</span>
        <span class="result-meta-sep">·</span>
        <span>${r.dynasty}</span>
      </div>
      <div class="result-preview">${r.preview}</div>
      ${r.why ? `<div class="result-why">💡 ${r.why}</div>` : ""}
      <div class="result-themes">
        ${(r.themes || []).map(t => `<span class="theme-tag">${t}</span>`).join("")}
      </div>
    </div>
  `;
}

function renderSearchResult(data) {
  const results = data.results || [];
  if (!results.length) {
    dom.searchResult.classList.add("hidden");
    setStatus(`✗ 未找到「${data.query}」的相关诗词`);
    return;
  }
  dom.searchBadge.textContent = data.source === "llm" ? "AI 检索" : "本地知识库";
  dom.searchBadge.className = `search-badge ${data.source}`;
  const total = data.total || results.length;
  dom.searchCount.textContent = `「${data.query}」— ${total} 首   `;
  dom.searchList.innerHTML = results.map(_renderCard).join("");

  // 加载更多按钮
  const btnHtml = state.hasMore
    ? `<div class="load-more-wrap"><button class="btn-load-more" id="loadMoreBtn">加载更多</button></div>`
    : (total > results.length ? `<div class="load-more-wrap"><span class="all-loaded">已显示全部 ${total} 首</span></div>` : "");
  dom.searchList.insertAdjacentHTML("afterend", btnHtml);
  // 重新绑定加载更多事件
  const btn = $("#loadMoreBtn");
  if (btn) btn.addEventListener("click", loadMore);

  dom.searchResult.classList.remove("hidden");
  dom.searchResult.scrollIntoView({ behavior: "smooth", block: "start" });
  setStatus(`✓ ${total} 首诗词`);
}

function appendSearchResults(data) {
  const results = data.results || [];
  if (!results.length) return;
  const total = data.total || 0;
  dom.searchCount.textContent = `「${state.searchQuery}」— ${total} 首   `;
  dom.searchList.insertAdjacentHTML("beforeend", results.map(_renderCard).join(""));
  // 更新/移除加载更多
  const old = document.querySelector(".load-more-wrap");
  if (old) old.remove();
  const btnHtml = state.hasMore
    ? `<div class="load-more-wrap"><button class="btn-load-more" id="loadMoreBtn">加载更多</button></div>`
    : `<div class="load-more-wrap"><span class="all-loaded">已显示全部 ${total} 首</span></div>`;
  dom.searchList.insertAdjacentHTML("afterend", btnHtml);
  const btn = $("#loadMoreBtn");
  if (btn) btn.addEventListener("click", loadMore);
}

// ============================================================
//  页面切换
// ============================================================
function switchPage(page) {
  state.currentPage = page;
  $$(".nav-item").forEach(n => n.classList.toggle("active", n.dataset.page === page));
  document.body.classList.toggle("theme-create", page === "create");
  document.body.classList.toggle("theme-search", page === "search");

  const panels = { create: "#createPanel", search: "#searchPanel", community: "#communityPanel", profile: "#profilePanel" };
  Object.values(panels).forEach(id => { const el = document.querySelector(id); if (el) el.classList.add("hidden"); });
  const active = document.querySelector(panels[page]);
  if (active) active.classList.remove("hidden");

  dom.result.classList.add("hidden");
  dom.searchResult.classList.add("hidden");

  if (page === "community") {
    if (!state.userToken) { alert("请先登录再访问社区"); switchPage("profile"); return; }
    loadCommunity();
  }
  if (page === "profile") loadProfile();
  if (page === "search") dom.searchInput.focus();
  if (page === "create") dom.moodInput.focus();
}

// ============================================================
//  登录/注册
// ============================================================
let authMode = "login";
function toggleAuthMode() {
  authMode = authMode === "login" ? "register" : "login";
  $("#loginBtn").textContent = authMode === "register" ? "注册" : "登录";
  $("#showRegister").textContent = authMode === "register" ? "已有账号？登录" : "没有账号？注册";
  document.querySelector(".auth-card h2").textContent = authMode === "register" ? "📝 注册" : "👤 登录";
  $("#regFields").classList.toggle("hidden", authMode !== "register");
}

async function handleLogin() {
  const user = $("#loginUser").value.trim();
  const pass = $("#loginPass").value;
  if (!user || !pass) return;
  const url = authMode === "register" ? "/api/register" : "/api/login";
  const body = { username: user, password: pass };
  if (authMode === "register") {
    body.phone = $("#regPhone")?.value.trim() || "";
    body.display_name = $("#regName")?.value.trim() || user;
  }
  try {
    const resp = await fetch(url, {
      method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    });
    const data = await resp.json();
    if (data.ok) {
      state.userToken = data.user.token;
      state.userName = data.user.display_name || data.user.username;
      localStorage.setItem("shijing_token", state.userToken);
      localStorage.setItem("shijing_username", state.userName);
      loadProfile();
    } else {
      setStatus("✗ " + (data.error || "操作失败"));
    }
  } catch (e) { setStatus("✗ 网络错误"); }
}

function handleLogout() {
  state.userToken = ""; state.userName = "";
  localStorage.removeItem("shijing_token");
  localStorage.removeItem("shijing_username");
  loadProfile();
}

async function loadProfile() {
  const loginDiv = $("#profileLogin");
  const infoDiv = $("#profileInfo");
  if (!state.userToken) {
    loginDiv.classList.remove("hidden");
    infoDiv.classList.add("hidden");
    return;
  }
  try {
    const resp = await fetch("/api/profile", {
      method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ token: state.userToken }),
    });
    const data = await resp.json();
    if (data.user) {
      loginDiv.classList.add("hidden");
      infoDiv.classList.remove("hidden");
      $("#profileName").textContent = data.user.display_name || data.user.username;
      $("#profileBio").textContent = data.user.bio || "这个诗人很神秘，什么都没写";
      // 头像
      if (data.user.avatar) {
        $("#profileAvatar").src = data.user.avatar;
        $("#profileAvatar").style.display = "";
        $("#profileAvatarPlaceholder").style.display = "none";
      } else {
        $("#profileAvatar").style.display = "none";
        $("#profileAvatarPlaceholder").style.display = "";
      }
      $("#profileStats").innerHTML = `
        <div class="profile-stat"><strong>${data.stats.posts}</strong><span>帖子</span></div>
        <div class="profile-stat"><strong>${getStored("shijing_favorites").length}</strong><span>收藏</span></div>
        <div class="profile-stat"><strong>v2.0</strong><span>版本</span></div>`;
    } else {
      handleLogout();
    }
  } catch (e) { setStatus("✗ 加载失败"); }
}

// ============================================================
//  社区
// ============================================================
async function loadCommunity() {
  try {
    const resp = await fetch("/api/posts", {
      method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ action: "get", token: state.userToken, limit: 30 }),
    });
    const data = await resp.json();
    const posts = data.posts || [];
    if (!posts.length) {
      $("#communityFeed").innerHTML = `<div class="side-panel-empty">还没有帖子，点右下角＋发第一条</div>`;
      return;
    }
    $("#communityFeed").innerHTML = posts.map(p => `
      <div class="post-card">
        <div class="post-header">
          <div class="post-avatar">👤</div>
          <div>
            <div class="post-user">${p.user.username}</div>
            <div class="post-time">${new Date(p.created_at*1000).toLocaleDateString()}</div>
          </div>
        </div>
        ${p.content ? `<div class="post-content">${p.content}</div>` : ""}
        ${(p.images||[]).length ? `<div class="post-images">${p.images.map(img=>`<img src="${img}" onclick="window.open('${img}')">`).join("")}</div>` : ""}
        ${p.poem_ref ? `<div style="font-size:13px;color:var(--cinnabar);margin-bottom:6px">📜 ${p.poem_ref}</div>` : ""}
        <div class="post-footer">
          <button class="post-like ${p.liked?'liked':''}" onclick="handleLike(${p.id}, this)">❤️ ${p.like_count}</button>
        </div>
      </div>
    `).join("");
  } catch (e) { $("#communityFeed").innerHTML = `<div class="side-panel-empty">加载失败</div>`; }
}

async function handleLike(postId, btn) {
  if (!state.userToken) { alert("请先登录"); return; }
  try {
    const resp = await fetch("/api/posts", {
      method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ action: "like", post_id: postId, token: state.userToken }),
    });
    const data = await resp.json();
    if (data.ok) {
      btn.classList.toggle("liked", data.liked);
      btn.textContent = `❤️ ${data.like_count}`;
    }
  } catch (e) {}
}

function handleImageSelect(e) {
  const files = Array.from(e.target.files || []);
  const remaining = 9 - state.postImages.length;
  files.slice(0, remaining).forEach(f => {
    if (f.size > 5*1024*1024) return;
    const reader = new FileReader();
    reader.onload = () => {
      state.postImages.push({ data: reader.result, file: f });
      renderPostImages();
    };
    reader.readAsDataURL(f);
  });
  e.target.value = "";
}

function renderPostImages() {
  $("#postImages").innerHTML = state.postImages.map((img, i) =>
    `<div style="position:relative;display:inline-block;margin:4px">
      <img src="${img.data}" style="width:80px;height:80px;object-fit:cover;border-radius:6px">
      <span onclick="state.postImages.splice(${i},1);renderPostImages()" style="position:absolute;top:-6px;right:-6px;background:var(--cinnabar);color:white;width:18px;height:18px;border-radius:50%;display:flex;align-items:center;justify-content:center;font-size:12px;cursor:pointer">✕</span>
    </div>`
  ).join("");
}

async function handlePostSubmit() {
  if (!state.userToken) { alert("请先登录"); return; }
  const content = $("#postContent").value.trim();
  if (!content && !state.postImages.length) return;
  try {
    // 上传图片到服务器
    const urls = [];
    for (const img of state.postImages) {
      const form = new FormData();
      const blob = await fetch(img.data).then(r => r.blob());
      form.append("file", blob, "image.jpg");
      const resp = await fetch("/api/upload", { method: "POST", body: form });
      const d = await resp.json();
      if (d.url) urls.push(d.url);
    }
    const resp = await fetch("/api/posts", {
      method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ action: "create", content, images: urls, token: state.userToken }),
    });
    const data = await resp.json();
    if (data.ok) {
      $("#postModal").classList.add("hidden");
      $("#postContent").value = "";
      state.postImages = [];
      renderPostImages();
      loadCommunity();
    }
  } catch (e) { setStatus("✗ 发布失败"); }
}

async function handleAvatarUpload(e) {
  const file = e.target.files[0];
  if (!file || !state.userToken) return;
  if (file.size > 2 * 1024 * 1024) { alert("头像不超过 2MB"); return; }
  const form = new FormData();
  form.append("file", file);
  try {
    const resp = await fetch("/api/upload", { method: "POST", body: form });
    const data = await resp.json();
    if (data.url) {
      await fetch("/api/profile", {
        method: "POST", headers: {"Content-Type":"application/json"},
        body: JSON.stringify({action:"update", token:state.userToken, avatar:data.url}),
      });
      loadProfile();
    }
  } catch (e) {}
}

// ============================================================
//  工具
// ============================================================
function showLoading(show) {
  dom.loading.classList.toggle("hidden", !show);
  dom.generateBtn.disabled = show;
  if (!show) {
    clearInterval(state.loadingTimer);
    state.loadingTimer = null;
    // 重置步骤
    dom.loadSteps.forEach(s => {
      s.className = "load-step";
    });
    dom.loadingText.textContent = "研墨中……";
  }
}

function startLoadingSteps() {
  const steps = ["研墨中……", "炼字中……", "泼墨中……", "成画中……"];
  let idx = 0;
  clearInterval(state.loadingTimer);

  // 初始：激活第一步
  dom.loadSteps.forEach(s => s.className = "load-step");
  dom.loadSteps[0].classList.add("active");
  dom.loadingText.textContent = steps[0];

  state.loadingTimer = setInterval(() => {
    // 当前步完成
    dom.loadSteps[idx].classList.remove("active");
    dom.loadSteps[idx].classList.add("done");
    idx++;

    if (idx >= 4) {
      // 循环
      dom.loadSteps.forEach(s => s.className = "load-step");
      idx = 0;
    }

    dom.loadSteps[idx].classList.add("active");
    dom.loadingText.textContent = steps[idx];
  }, 1500);
}

function setStatus(msg) {
  dom.statusBar.textContent = msg;
}

// ============================================================
//  启动
// ============================================================
init();
