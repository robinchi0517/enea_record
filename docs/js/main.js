document.addEventListener('DOMContentLoaded', () => {
  const toggle = document.getElementById('menu-toggle');
  const menu = document.getElementById('menu');
  const menuStatus = document.getElementById('menu-status');
  const detailsFrame = document.getElementById('details');
  const mapFrame = document.getElementById('map-frame');
  const musicToggle = document.getElementById('music-toggle');
  const songSelect = document.getElementById('song-select');
  const detailsStatus = document.getElementById('details-status');
  const detailsStatusText = document.getElementById('details-status-text');
  const detailsStatusAction = document.getElementById('details-status-action');

  // 與 app.py 的 detail_page() 同一條規則：詳情頁網址一律由 id 推導
  const detailPage = (id) => `details/${id}.html`;
  const MAIN_PAGE = 'details/main.html';
  const HASH_PATTERN = /^#\/([A-Za-z0-9_-]+)$/;

  const markersById = new Map();
  let currentId = null;
  let pendingId = null;
  let isOpen = false;
  let loadTimer = null;
  let statusLocked = false;

  let isMusicPlaying = false;
  let player = null;
  let songs = [];
  let currentSongIndex = -1;

  /* ---------- 載入中／失敗提示 ---------- */

  function showStatus(text, actionLabel, action) {
    if (!detailsStatus) return;
    detailsStatusText.textContent = text;
    if (actionLabel && action) {
      detailsStatusAction.textContent = actionLabel;
      detailsStatusAction.hidden = false;
      detailsStatusAction.onclick = action;
    } else {
      detailsStatusAction.hidden = true;
      detailsStatusAction.onclick = null;
    }
    detailsStatus.hidden = false;
  }

  function hideStatus() {
    if (!detailsStatus) return;
    detailsStatus.hidden = true;
  }

  function startLoading() {
    statusLocked = false;
    showStatus('載入中…', null, null);
    clearTimeout(loadTimer);
    // 網路卡住時不要讓「載入中…」永遠停在那裡
    loadTimer = setTimeout(() => {
      if (!detailsStatus || detailsStatus.hidden) return;
      showError('載入逾時，請檢查網路連線後重試。');
    }, 10000);
  }

  function showError(text) {
    clearTimeout(loadTimer);
    statusLocked = true;
    showStatus(text, '回到故事開頭', resetToHome);
  }

  /* ---------- 網址狀態（#/1644） ---------- */

  function idFromHash() {
    const match = HASH_PATTERN.exec(location.hash);
    return match ? match[1] : null;
  }

  function writeHash(id) {
    const hash = id ? `#/${id}` : '';
    if (location.hash === hash) return;
    history.pushState(id ? { id } : null, '', hash || location.pathname + location.search);
  }

  function clearHash() {
    if (!location.hash) return;
    history.replaceState(null, '', location.pathname + location.search);
  }

  function syncFromHash() {
    const id = idFromHash();
    if (!id) {
      if (currentId) resetToHome();
      return;
    }
    openMemory(id);
  }

  function openMemory(id, { fly = true } = {}) {
    const marker = markersById.get(id);
    if (!marker) {
      resetToHome();
      showError('找不到這則記憶。');
      return;
    }

    closeMenu();

    if (currentId === id) {
      // 已經在這一則了：從地圖點進來時不需要重載，也不用再飛一次
      if (fly) flyTo(marker);
      if (location.hash !== `#/${id}`) writeHash(id);
      return;
    }

    currentId = id;
    pendingId = id;
    updateMenuSelection(id);
    detailsFrame.src = detailPage(id);
    startLoading();
    if (fly) flyTo(marker);
  }

  function resetToHome() {
    clearTimeout(loadTimer);
    statusLocked = false;
    pendingId = null;
    const wasHome = currentId === null;
    currentId = null;
    updateMenuSelection(null);
    clearHash();
    if (wasHome) {
      hideStatus();
      return;
    }
    detailsFrame.src = MAIN_PAGE;
    startLoading();
  }

  function flyTo(marker) {
    if (!mapFrame || !mapFrame.contentWindow) return;
    mapFrame.contentWindow.postMessage(
      {
        type: 'flyTo',
        lat: marker.coords[0],
        lng: marker.coords[1],
        zoom: marker.zoom
      },
      location.origin
    );
  }

  /* ---------- 選單 ---------- */

  function closeMenu() {
    if (!isOpen) return;
    isOpen = false;
    menu.classList.remove('open');
    toggle.textContent = '☰';
    toggle.setAttribute('aria-expanded', 'false');
    toggle.setAttribute('aria-label', '開啟記憶選單');
  }

  function updateMenuSelection(id) {
    menu.querySelectorAll('.menu-item').forEach((item) => {
      const active = id !== null && item.dataset.id === id;
      if (active) {
        item.setAttribute('aria-current', 'true');
      } else {
        item.removeAttribute('aria-current');
      }
    });
  }

  function buildMenu(markers) {
    markers
      .filter((marker) => marker && marker.id)
      .forEach((marker) => {
        markersById.set(marker.id, marker);

        // 用 <a href="#/id">：可鍵盤操作、可右鍵複製連結、瀏覽器上一頁也有效
        const link = document.createElement('a');
        link.className = 'menu-item';
        link.href = `#/${marker.id}`;
        link.dataset.id = marker.id;
        link.textContent = marker.title;
        menu.appendChild(link);
      });
  }

  /* ---------- 詳情 iframe 載入結果 ---------- */

  function handleFrameLoad() {
    clearTimeout(loadTimer);
    if (statusLocked) return;

    let doc = null;
    try {
      doc = detailsFrame.contentDocument;
    } catch (error) {
      doc = null;
    }

    const meta = doc ? doc.querySelector('meta[name="enea-page"]') : null;
    if (!meta) {
      // 404 頁面或非本站頁面，都不會帶這個標記
      showError('載入失敗，找不到這則記憶。');
      return;
    }

    const id = meta.getAttribute('content');

    // 使用者快速連點不同節點時，前一個頁面的 load 可能晚到，忽略它
    if (pendingId && id !== pendingId) return;
    pendingId = null;

    hideStatus();

    if (id === 'main') {
      // 深連結剛開啟時，首頁 iframe 可能先載入完成；此時不要蓋掉 #/id
      if (idFromHash()) return;
      currentId = null;
      updateMenuSelection(null);
      return;
    }

    if (id !== currentId) {
      currentId = id;
      updateMenuSelection(id);
    }

    // 不論是選單、上一頁還是地圖點擊，最後都讓網址和畫面一致
    if (location.hash !== `#/${id}`) writeHash(id);
  }

  detailsFrame.addEventListener('load', handleFrameLoad);

  // 上一頁／下一頁、手動改網址、點選單連結都會走到這裡
  window.addEventListener('hashchange', syncFromHash);
  window.addEventListener('popstate', syncFromHash);

  // 地圖 iframe 點到節點時，會送 openMemory 過來（一次點擊就開文章）
  window.addEventListener('message', (event) => {
    if (event.origin !== location.origin) return;
    if (!mapFrame || event.source !== mapFrame.contentWindow) return;

    const data = event.data;
    if (!data || data.type !== 'openMemory' || !data.id) return;

    openMemory(data.id, { fly: false });
  });

  /* ---------- 音樂 ---------- */

  function updatePlayButton() {
    if (!musicToggle) return;
    musicToggle.textContent = isMusicPlaying ? '⏸︎' : '▶︎';
    musicToggle.setAttribute('aria-label', isMusicPlaying ? '暫停音樂' : '播放音樂');
  }

  function updateSongSelection() {
    if (!songSelect) return;
    if (currentSongIndex < 0) {
      songSelect.selectedIndex = -1;
      return;
    }
    songSelect.value = String(currentSongIndex);
  }

  function loadSongByIndex(index, autoplay = false) {
    if (!player || !songs.length || index < 0 || index >= songs.length) return;

    const song = songs[index];
    currentSongIndex = index;
    updateSongSelection();

    if (autoplay) {
      player.loadVideoById(song.id, 0, 'large');
      player.playVideo();
      isMusicPlaying = true;
      updatePlayButton();
    } else {
      player.cueVideoById(song.id, 0, 'large');
      isMusicPlaying = false;
      updatePlayButton();
    }
  }

  function loadInitialSong() {
    if (!player || !songs.length || currentSongIndex < 0) return;

    loadSongByIndex(currentSongIndex);
  }

  function playSelectedSong() {
    if (!songs.length || !songSelect) return;

    // 下拉選單的預設行為：選了就播
    const index = Number(songSelect.value);
    if (!Number.isInteger(index) || index < 0 || index >= songs.length) return;

    loadSongByIndex(index, true);
  }

  function toggleMusic() {
    if (!player || !songs.length) return;

    if (currentSongIndex < 0) {
      loadSongByIndex(0, true);
      return;
    }

    if (isMusicPlaying) {
      player.pauseVideo();
      isMusicPlaying = false;
      updatePlayButton();
      return;
    }

    player.playVideo();
    isMusicPlaying = true;
    updatePlayButton();
  }

  function onYouTubeReady() {
    if (!window.YT || !window.YT.Player) return;

    player = new YT.Player('player', {
      height: '0',
      width: '0',
      videoId: '',
      playerVars: {
        autoplay: 0,
        controls: 0,
        disablekb: 1,
        fs: 0,
        iv_load_policy: 3,
        modestbranding: 1,
        rel: 0,
        playsinline: 1
      },
      events: {
        onReady: () => {
          isMusicPlaying = false;
          loadInitialSong();
          updatePlayButton();
          updateSongSelection();
        },
        onStateChange: (event) => {
          if (event.data === YT.PlayerState.PLAYING) {
            isMusicPlaying = true;
            updatePlayButton();
          } else if (event.data === YT.PlayerState.PAUSED) {
            isMusicPlaying = false;
            updatePlayButton();
          } else if (event.data === YT.PlayerState.ENDED) {
            player.playVideo();
          }
        }
      }
    });
  }

  if (musicToggle) {
    musicToggle.addEventListener('click', toggleMusic);
  }

  if (songSelect) {
    songSelect.addEventListener('change', playSelectedSong);
  }

  if (toggle) {
    toggle.addEventListener('click', () => {
      isOpen = !isOpen;
      menu.classList.toggle('open', isOpen);
      toggle.textContent = isOpen ? '✖' : '☰';
      toggle.setAttribute('aria-expanded', String(isOpen));
      toggle.setAttribute('aria-label', isOpen ? '關閉記憶選單' : '開啟記憶選單');
    });
  }

  fetch('music.json')
    .then((res) => {
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      return res.json();
    })
    .then((data) => {
      songs = Array.isArray(data) ? data : [];
      if (!songs.length) throw new Error('清單是空的');

      if (songSelect) {
        songSelect.innerHTML = '';
        songs.forEach((song, index) => {
          const option = document.createElement('option');
          option.value = String(index);
          option.textContent = song.title;
          songSelect.appendChild(option);
        });
      }

      currentSongIndex = 0;
      updateSongSelection();
      loadInitialSong();
    })
    .catch((err) => {
      console.error('載入 music.json 出錯:', err);
      if (songSelect) {
        songSelect.innerHTML = '';
        const option = document.createElement('option');
        option.textContent = '清單載入失敗';
        songSelect.appendChild(option);
        songSelect.disabled = true;
      }
    });

  if (window.YT && window.YT.Player) {
    onYouTubeReady();
  } else {
    window.onYouTubeIframeAPIReady = onYouTubeReady;
  }

  fetch('markers.json')
    .then((res) => {
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      return res.json();
    })
    .then((markers) => {
      if (!Array.isArray(markers)) throw new Error('markers.json 格式錯誤');
      buildMenu(markers);
      syncFromHash();
    })
    .catch((err) => {
      console.error('載入 markers.json 出錯:', err);
      if (menuStatus) menuStatus.hidden = false;
    });
});
