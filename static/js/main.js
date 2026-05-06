const ACTIVE_TAB_CLASSES = ['is-active'];
const INACTIVE_TAB_CLASSES = [];

function activateTab(tabId) {
  document.querySelectorAll('.tab-panel').forEach((p) => p.classList.remove('active'));
  document.querySelectorAll('.tab-btn').forEach((btn) => {
    btn.classList.remove(...ACTIVE_TAB_CLASSES);
    btn.classList.add(...INACTIVE_TAB_CLASSES);
  });

  const panel = document.getElementById(`panel-${tabId}`);
  if (panel) panel.classList.add('active');

  const btn = document.querySelector(`[data-tab="${tabId}"]`);
  if (btn) {
    btn.classList.add(...ACTIVE_TAB_CLASSES);
    btn.classList.remove(...INACTIVE_TAB_CLASSES);
  }

  const url = new URL(window.location);
  url.searchParams.set('tab', tabId);
  if (tabId === 'input') {
    url.searchParams.delete('carrier_id');
    const carrierSelect = document.getElementById('carrier-select');
    if (carrierSelect) carrierSelect.value = '';
  } else if (window.currentCarrierId) {
    url.searchParams.set('carrier_id', window.currentCarrierId);
  }
  history.replaceState(null, '', url);
}

function toggleFullContent() {
  const rest = document.getElementById('fetch-content-rest');
  const btn = document.getElementById('toggle-full-content');
  if (!rest || !btn) return;
  const hidden = rest.classList.toggle('hidden');
  btn.textContent = hidden ? 'Show full content' : 'Hide full content';
}

function requestNotificationPermission(btn) {
  if (!window.Notification) {
    btn.textContent = 'Notifications not supported';
    btn.disabled = true;
    return;
  }
  if (Notification.permission === 'granted') {
    btn.textContent = '✓ Notifications enabled';
    btn.disabled = true;
    return;
  }
  Notification.requestPermission().then((permission) => {
    btn.textContent = permission === 'granted' ? '✓ Notifications enabled' : 'Notifications blocked';
    btn.disabled = permission === 'granted';
  });
}

let generationProgressTimer = null;

function setProcessStatus(container, textEl, barEl, message, progress, state) {
  if (!container) return;
  container.classList.remove('hidden', 'error', 'success');
  if (state) container.classList.add(state);
  if (textEl) textEl.textContent = message;
  if (barEl) barEl.style.width = `${progress}%`;
}

function startGenerationProgress() {
  const msg = document.getElementById('generating-msg');
  const text = document.getElementById('generation-status-text');
  const bar = document.getElementById('generation-progress-bar');
  const stages = [
    { delay: 0, progress: 18, message: 'Starting the website review…' },
    { delay: 9000, progress: 34, message: 'Fetching and reading the carrier website…' },
    { delay: 26000, progress: 52, message: 'Analyzing recruiting content and audience fit…' },
    { delay: 52000, progress: 68, message: 'Writing the appraisal and client proposal…' },
    { delay: 85000, progress: 82, message: 'Preparing deck outline and package snapshot…' },
    { delay: 125000, progress: 92, message: 'Finalizing outputs. This can take a little longer for larger sites…' },
  ];
  if (generationProgressTimer) clearInterval(generationProgressTimer);
  const startedAt = Date.now();
  const applyStage = () => {
    const elapsed = Date.now() - startedAt;
    const stage = stages.reduce((current, candidate) => (
      elapsed >= candidate.delay ? candidate : current
    ), stages[0]);
    setProcessStatus(msg, text, bar, stage.message, stage.progress);
  };
  applyStage();
  generationProgressTimer = setInterval(applyStage, 1000);
}

function printSnapshot() {
  if (!window.snapshotHtml) return;
  const win = window.open('', '_blank');
  if (!win) {
    alert('Please allow pop-ups for this site, then try again.');
    return;
  }
  win.document.open();
  win.document.write(window.snapshotHtml);
  win.document.close();
  win.focus();
  win.addEventListener('load', () => win.print(), { once: true });
}

function downloadSnapshot() {
  if (!window.snapshotHtml) return;
  const companyName = window.snapshotCompanyName || 'carrier';
  const slug = companyName.toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/(^-|-$)/g, '');
  const filename = `${slug}-package-snapshot.html`;
  const blob = new Blob([window.snapshotHtml], { type: 'text/html' });
  const url = URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url;
  a.download = filename;
  document.body.appendChild(a);
  a.click();
  document.body.removeChild(a);
  URL.revokeObjectURL(url);
}

function triggerCompletionNotification(name) {
  try {
    const audioContext = new (window.AudioContext || window.webkitAudioContext)();
    const note = (freq, time, duration) => {
      const osc = audioContext.createOscillator();
      const gain = audioContext.createGain();
      osc.frequency.value = freq;
      osc.type = 'sine';
      gain.gain.setValueAtTime(0.2, audioContext.currentTime + time);
      gain.gain.exponentialRampToValueAtTime(0.001, audioContext.currentTime + time + duration);
      osc.connect(gain);
      gain.connect(audioContext.destination);
      osc.start(audioContext.currentTime + time);
      osc.stop(audioContext.currentTime + time + duration);
    };
    note(523.25, 0, 0.3);
    note(659.25, 0.15, 0.4);
  } catch (e) {
    console.log('Audio chime failed:', e);
  }

  if (document.visibilityState === 'hidden') {
    const originalTitle = document.title;
    let flashing = true;
    let toggle = false;
    const flashInterval = setInterval(() => {
      if (document.visibilityState === 'visible' || !flashing) {
        clearInterval(flashInterval);
        document.title = originalTitle;
        return;
      }
      toggle = !toggle;
      document.title = toggle ? '✅ GPTO Ready!' : originalTitle;
    }, 1000);

    document.addEventListener('visibilitychange', () => {
      if (document.visibilityState === 'visible') {
        flashing = false;
        document.title = originalTitle;
      }
    }, { once: true });
  }

  if (window.Notification && Notification.permission === 'granted') {
    try {
      new Notification('GPTO Generation Complete', {
        body: name ? `Your appraisal for ${name} is ready to view.` : 'Your appraisal is ready to view.',
        icon: '/static/favicon.png'
      });
    } catch (e) {
      console.log('Notification failed:', e);
    }
  }
}

document.addEventListener('DOMContentLoaded', () => {
  window.currentCarrierId = document.body.dataset.carrierId || '';
  window.snapshotHtml = document.body.dataset.snapshotHtml || '';
  window.snapshotCompanyName = document.body.dataset.snapshotCompanyName || '';

  document.querySelectorAll('.tab-btn').forEach((btn) => {
    btn.addEventListener('click', () => activateTab(btn.dataset.tab));
  });

  activateTab(window.initialTab || 'input');

  const carrierSelect = document.getElementById('carrier-select');
  if (carrierSelect) {
    carrierSelect.addEventListener('change', function changeCarrier() {
      const url = new URL(window.location);
      url.searchParams.delete('tab');
      if (this.value) {
        url.searchParams.set('carrier_id', this.value);
      } else {
        url.searchParams.delete('carrier_id');
      }
      window.location = url;
    });
  }

  if (typeof marked !== 'undefined') {
    marked.use({ breaks: false, gfm: true });
    document.querySelectorAll('.prose-content').forEach((el) => {
      const raw = el.textContent;
      if (raw.trim()) el.innerHTML = marked.parse(raw);
    });
  }

  const appraisalForm = document.getElementById('appraisal-form');
  const speakeasyForm = document.getElementById('speakeasy-form');
  if (speakeasyForm) {
    speakeasyForm.addEventListener('submit', async (event) => {
      if (!window.fetch) return;
      event.preventDefault();

      const submitBtn = speakeasyForm.querySelector('button[type="submit"]');
      const passwordInput = document.getElementById('speakeasy-password');
      const websiteInput = document.getElementById('website-url') || document.querySelector('[name="website_url"]');
      const companyInput = document.getElementById('company-name') || document.querySelector('[name="company_name"]');
      const status = document.getElementById('speakeasy-status');
      const statusText = document.getElementById('speakeasy-status-text');
      const progressBar = document.getElementById('speakeasy-progress-bar');
      const password = passwordInput ? passwordInput.value.trim() : '';

      if (!password) {
        setProcessStatus(status, statusText, progressBar, 'Please enter a Speakeasy password.', 100, 'error');
        return;
      }

      if (submitBtn) {
        submitBtn.disabled = true;
        submitBtn.textContent = 'Looking up…';
      }
      setProcessStatus(status, statusText, progressBar, 'Looking up the password mapping…', 24);

      try {
        const response = await fetch('/speakeasy-lookup', {
          method: 'POST',
          body: new FormData(speakeasyForm),
          headers: { 'X-Requested-With': 'fetch' },
        });
        const data = await response.json().catch(() => ({}));
        if (!response.ok || !data.ok) {
          throw new Error(data.message || 'Password lookup failed. Please try again.');
        }

        setProcessStatus(status, statusText, progressBar, 'Mapping found. Populating carrier details…', 58, 'success');
        if (websiteInput) websiteInput.value = data.website_url || '';
        if (companyInput) companyInput.value = data.carrier_name || '';

        setTimeout(() => {
          setProcessStatus(status, statusText, progressBar, 'Starting the website run now…', 90, 'success');
          const generateBtn = document.getElementById('generate-btn');
          if (appraisalForm && typeof appraisalForm.requestSubmit === 'function') {
            appraisalForm.requestSubmit(generateBtn || undefined);
          } else if (appraisalForm) {
            appraisalForm.submit();
          }
        }, 550);
      } catch (error) {
        setProcessStatus(status, statusText, progressBar, error.message, 100, 'error');
        if (submitBtn) {
          submitBtn.disabled = false;
          submitBtn.textContent = 'Submit';
        }
      }
    });
  }

  if (appraisalForm) {
    appraisalForm.addEventListener('submit', () => {
      const btn = document.getElementById('generate-btn');
      const msg = document.getElementById('generating-msg');
      if (btn) {
        btn.disabled = true;
        btn.textContent = 'Generating appraisal…';
        btn.classList.add('generating');
      }
      if (msg) msg.classList.remove('hidden');
      startGenerationProgress();
      sessionStorage.setItem('generation_in_progress', Date.now());
    });
  }

  const resetBtn = document.getElementById('reset-btn');
  if (resetBtn) {
    resetBtn.addEventListener('click', () => {
      const form = document.getElementById('appraisal-form');
      if (form) form.reset();
    });
  }

  const fetchDebug = document.getElementById('fetch-debug');
  if (fetchDebug) {
    const chevron = fetchDebug.querySelector('.fetch-chevron');
    fetchDebug.addEventListener('toggle', () => {
      if (chevron) chevron.style.transform = fetchDebug.open ? 'rotate(90deg)' : '';
    });
  }

  document.querySelectorAll('.copy-btn').forEach((btn) => {
    btn.addEventListener('click', function copyContent() {
      const el = document.getElementById(this.dataset.target);
      if (!el) return;
      navigator.clipboard.writeText(el.textContent.trim()).then(() => {
        const original = this.textContent;
        this.textContent = 'Copied';
        setTimeout(() => { this.textContent = original; }, 1800);
      }).catch(() => {
        this.textContent = 'Copy failed';
        setTimeout(() => { this.textContent = 'Copy to clipboard'; }, 1800);
      });
    });
  });

  const flagTime = sessionStorage.getItem('generation_in_progress');
  const carrierName = document.body.dataset.carrierName || '';
  if (flagTime && (Date.now() - parseInt(flagTime, 10)) < 600000) {
    sessionStorage.removeItem('generation_in_progress');
    triggerCompletionNotification(carrierName);
  }

  const frame = document.getElementById('snapshot-frame');
  if (frame && window.snapshotHtml) frame.srcdoc = window.snapshotHtml;

  const siteManagerForm = document.getElementById('site-manager-form');
  const siteModalBackdrop = document.getElementById('site-modal-backdrop');
  const siteModalTitle = document.getElementById('site-modal-title');
  const siteModalClose = document.getElementById('site-modal-close');
  const siteAddBtn = document.getElementById('site-add-btn');

  const openSiteModal = (title) => {
    if (siteModalTitle) siteModalTitle.textContent = title || 'Add New Site';
    if (siteModalBackdrop) siteModalBackdrop.style.display = 'flex';
    const firstInput = siteModalBackdrop && siteModalBackdrop.querySelector('input:not([type=hidden])');
    if (firstInput) setTimeout(() => firstInput.focus(), 60);
  };

  const closeSiteModal = () => {
    if (siteModalBackdrop) siteModalBackdrop.style.display = 'none';
  };

  const resetSiteManagerForm = () => {
    if (!siteManagerForm) return;
    siteManagerForm.reset();
    const siteId = document.getElementById('site-id');
    const siteIsActive = document.getElementById('site-is-active');
    if (siteId) siteId.value = '';
    if (siteIsActive) siteIsActive.checked = true;
  };

  if (siteAddBtn) {
    siteAddBtn.addEventListener('click', () => {
      resetSiteManagerForm();
      openSiteModal('Add New Site');
    });
  }

  if (siteModalClose) siteModalClose.addEventListener('click', closeSiteModal);

  if (siteModalBackdrop) {
    siteModalBackdrop.addEventListener('click', (e) => {
      if (e.target === siteModalBackdrop) closeSiteModal();
    });
  }

  document.addEventListener('keydown', (e) => {
    if (e.key === 'Escape' && siteModalBackdrop && siteModalBackdrop.style.display !== 'none') {
      closeSiteModal();
    }
  });

  const siteManagerReset = document.getElementById('site-manager-reset');
  if (siteManagerReset) siteManagerReset.addEventListener('click', resetSiteManagerForm);

  document.querySelectorAll('.site-edit-btn').forEach((btn) => {
    btn.addEventListener('click', function editSite() {
      resetSiteManagerForm();
      const mappings = {
        'site-id': this.dataset.siteId,
        'site-password': this.dataset.password,
        'site-carrier-name': this.dataset.carrierName,
        'site-website-url': this.dataset.websiteUrl,
      };
      Object.entries(mappings).forEach(([id, value]) => {
        const field = document.getElementById(id);
        if (field) field.value = value || '';
      });
      const siteIsActive = document.getElementById('site-is-active');
      if (siteIsActive) siteIsActive.checked = this.dataset.isActive === 'true';
      openSiteModal('Edit Site');
    });
  });

  initSiteManagerTable();
});

function initSiteManagerTable() {
  const table = document.getElementById('site-manager-table');
  if (!table) return;

  const tbody = document.getElementById('site-manager-tbody');
  const filterInput = document.getElementById('site-filter');
  const pageSizeSelect = document.getElementById('site-page-size');
  const prevBtn = document.getElementById('site-prev-btn');
  const nextBtn = document.getElementById('site-next-btn');
  const pageInfo = document.getElementById('site-page-info');
  const noResults = document.getElementById('site-no-results');

  const allRows = Array.from(tbody.querySelectorAll('tr:not(#site-no-results)'));
  let filteredRows = [...allRows];
  let sortCol = null;
  let sortDir = 'asc';
  let currentPage = 1;
  let pageSize = 10;

  function getVal(row, col) {
    return (row.dataset[col] || '').toLowerCase();
  }

  function applyFilter() {
    const q = filterInput ? filterInput.value.trim().toLowerCase() : '';
    filteredRows = allRows.filter((row) => {
      if (!q) return true;
      return ['name', 'status', 'password', 'url', 'updated'].some((col) =>
        getVal(row, col).includes(q)
      );
    });
    currentPage = 1;
    applySort();
  }

  function applySort() {
    if (sortCol) {
      filteredRows.sort((a, b) => {
        const av = getVal(a, sortCol);
        const bv = getVal(b, sortCol);
        const cmp = av.localeCompare(bv, undefined, { numeric: true, sensitivity: 'base' });
        return sortDir === 'asc' ? cmp : -cmp;
      });
    }
    render();
  }

  function render() {
    const total = filteredRows.length;
    const totalPages = Math.max(1, Math.ceil(total / pageSize));
    if (currentPage > totalPages) currentPage = totalPages;
    const start = (currentPage - 1) * pageSize;
    const end = start + pageSize;

    allRows.forEach((row) => { row.style.display = 'none'; });
    filteredRows.slice(start, end).forEach((row) => { row.style.display = ''; });

    if (noResults) noResults.style.display = total === 0 ? '' : 'none';

    const from = total === 0 ? 0 : start + 1;
    const to = Math.min(end, total);
    if (pageInfo) pageInfo.textContent = `${from}–${to} of ${total}`;
    if (prevBtn) prevBtn.disabled = currentPage <= 1;
    if (nextBtn) nextBtn.disabled = currentPage >= totalPages;
  }

  table.querySelectorAll('th[data-col]').forEach((th) => {
    th.addEventListener('click', () => {
      const col = th.dataset.col;
      if (sortCol === col) {
        sortDir = sortDir === 'asc' ? 'desc' : 'asc';
      } else {
        sortCol = col;
        sortDir = 'asc';
      }
      table.querySelectorAll('th[data-col]').forEach((h) => {
        h.querySelector('.sort-icon').textContent = '↕';
        h.classList.remove('sort-active');
      });
      th.querySelector('.sort-icon').textContent = sortDir === 'asc' ? '↑' : '↓';
      th.classList.add('sort-active');
      applySort();
    });
  });

  if (filterInput) filterInput.addEventListener('input', applyFilter);

  if (pageSizeSelect) {
    pageSizeSelect.addEventListener('change', () => {
      pageSize = parseInt(pageSizeSelect.value, 10);
      currentPage = 1;
      render();
    });
  }

  if (prevBtn) prevBtn.addEventListener('click', () => { currentPage--; render(); });
  if (nextBtn) nextBtn.addEventListener('click', () => { currentPage++; render(); });

  render();
}

window.activateTab = activateTab;
window.toggleFullContent = toggleFullContent;
window.requestNotificationPermission = requestNotificationPermission;
window.printSnapshot = printSnapshot;
window.downloadSnapshot = downloadSnapshot;
