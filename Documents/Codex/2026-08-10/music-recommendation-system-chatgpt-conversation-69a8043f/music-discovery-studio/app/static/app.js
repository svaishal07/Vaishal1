const $ = (selector, scope = document) => scope.querySelector(selector);
const $$ = (selector, scope = document) => [...scope.querySelectorAll(selector)];
const initialPage = document.body.dataset.initialPage || 'discover';
const state = { status: null, refinements: new Set(), songs: new Map(), toastTimer: null };
const reduceMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;

function csrfToken() {
  return document.cookie.split('; ').find((entry) => entry.startsWith('md_csrf='))?.split('=').slice(1).join('') || '';
}

function escapeHtml(value = '') {
  return String(value).replace(/[&<>'"]/g, (character) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', "'": '&#39;', '"': '&quot;' }[character]));
}

function toast(message) {
  const element = $('#toast');
  clearTimeout(state.toastTimer);
  element.textContent = message;
  element.classList.add('is-visible');
  state.toastTimer = setTimeout(() => element.classList.remove('is-visible'), 2800);
}

async function api(path, options = {}) {
  const method = (options.method || 'GET').toUpperCase();
  const headers = { 'Content-Type': 'application/json', ...(options.headers || {}) };
  if (!['GET', 'HEAD', 'OPTIONS'].includes(method) && csrfToken()) headers['X-CSRF-Token'] = csrfToken();
  const response = await fetch(path, {
    ...options,
    headers,
  });
  const data = await response.json().catch(() => ({}));
  if (!response.ok) throw new Error(data.detail || 'We could not complete that just now.');
  return data;
}

function showView(name) {
  const target = name === 'onboarding' ? 'onboarding' : ['dashboard', 'discover', 'library', 'account'].includes(name) ? name : 'discover';
  $$('.view').forEach((view) => { view.hidden = view.dataset.view !== target; });
  $$('[data-page-link]').forEach((link) => {
    const active = link.dataset.pageLink === target;
    link.classList.toggle('is-active', active);
    if (active) link.setAttribute('aria-current', 'page'); else link.removeAttribute('aria-current');
  });
  $('#primary-nav').classList.remove('is-open');
  $('#menu-toggle').setAttribute('aria-expanded', 'false');
  $('#menu-toggle-label').textContent = 'Open navigation';
  if (target === 'dashboard') loadDashboard();
  if (target === 'library') loadLibrary();
  if (target === 'account') loadAccount();
  if (target === 'onboarding') loadOnboarding();
}

function updateIdentity(status) {
  state.status = status;
  const isMember = status.authenticated;
  $('#guest-notice').hidden = isMember;
  $('#sign-in-link').hidden = isMember;
  $('#logout-button').hidden = !isMember;
  if (isMember) $('#avatar-initial').textContent = status.user.display_name.slice(0, 1).toUpperCase();
}

function artClass(song) {
  return `art-${String(song.id).replace(/[^a-z0-9]/gi, '')}`;
}

function errorState(title, message, retryLabel = 'Try again') {
  return `<div class="empty-state empty-state-error"><span aria-hidden="true">!</span><h3>${escapeHtml(title)}</h3><p>${escapeHtml(message)}</p><button class="button button-quiet" type="button" data-retry>${escapeHtml(retryLabel)}</button></div>`;
}

function attachRetry(scope, callback) {
  $('[data-retry]', scope)?.addEventListener('click', callback);
}

function songCard(song, index = 0, section = '') {
  state.songs.set(song.id, song);
  const path = song.path_step ? `<span class="path-step"><i>${String(song.path_step).padStart(2, '0')}</i>${escapeHtml(song.path_label)}</span>` : `<span class="track-index">${String(index + 1).padStart(2, '0')}</span>`;
  const reason = song.reason || song.explanation?.summary || 'A fresh point of view for your listening moment.';
  const energy = Math.round(Number(song.energy || 0) * 100);
  return `<article class="song-card" data-song-id="${escapeHtml(song.id)}"><div class="album-art ${artClass(song)}"><span>${path}</span><div class="art-orbit"></div><button class="save-button" type="button" data-save="${escapeHtml(song.id)}" aria-label="Save ${escapeHtml(song.title)}">♡</button></div><div class="song-card-copy"><div><p class="song-kicker">${escapeHtml(song.genre)} · ${escapeHtml(song.language)}</p><h3>${escapeHtml(song.title)}</h3><p class="artist-name">${escapeHtml(song.artist)}</p><div class="song-details"><span>${escapeHtml(song.mood || 'open mood')}</span><span class="energy-meter" aria-label="${energy}% energy"><i style="--energy: ${energy}%"></i>${energy}% energy</span></div></div><p class="why-line"><span>Why this</span>${escapeHtml(reason)}</p><div class="card-actions"><button type="button" class="reaction like" data-feedback="like" data-song="${escapeHtml(song.id)}" aria-label="Like ${escapeHtml(song.title)}">♥</button><button type="button" class="reaction" data-feedback="skip" data-song="${escapeHtml(song.id)}" aria-label="Skip ${escapeHtml(song.title)}">−</button><button type="button" class="why-button" data-why="${escapeHtml(song.id)}">Why this? <span aria-hidden="true">↗</span></button><button type="button" class="exclude-button" data-exclude="${escapeHtml(song.artist)}" aria-label="Exclude music by ${escapeHtml(song.artist)}">×</button></div></div></article>`;
}

function attachSongInteractions(scope = document) {
  $$('[data-feedback]', scope).forEach((button) => button.addEventListener('click', async () => {
    try {
      await api('/api/feedback', { method: 'POST', body: JSON.stringify({ song_id: button.dataset.song, action: button.dataset.feedback }) });
      const card = button.closest('.song-card');
      card.classList.add(button.dataset.feedback === 'like' ? 'is-liked' : 'is-dismissed');
      button.classList.add('is-active');
      toast(button.dataset.feedback === 'like' ? 'Signal saved — we’ll lean into that.' : 'Got it — we’ll make space for something else.');
    } catch (error) { toast(error.message); }
  }));
  $$('[data-save]', scope).forEach((button) => button.addEventListener('click', async () => {
    try {
      const data = await api(`/api/library/${encodeURIComponent(button.dataset.save)}`, { method: 'POST' });
      button.classList.toggle('is-saved', data.saved);
      button.textContent = data.saved ? '♥' : '♡';
      toast(data.saved ? 'Added to your library.' : 'Removed from your library.');
    } catch (error) { toast(error.message); }
  }));
  $$('[data-why]', scope).forEach((button) => button.addEventListener('click', () => openExplanation(state.songs.get(button.dataset.why))));
  $$('[data-exclude]', scope).forEach((button) => button.addEventListener('click', async () => {
    try {
      await api('/api/excluded-artists', { method: 'POST', body: JSON.stringify({ artist: button.dataset.exclude }) });
      button.closest('.song-card').classList.add('is-dismissed');
      toast(`We’ll leave ${button.dataset.exclude} out of future paths.`);
    } catch (error) { toast(error.message); }
  }));
  if (!reduceMotion && window.matchMedia('(pointer: fine)').matches) {
    $$('.song-card', scope).forEach((card) => card.addEventListener('pointermove', (event) => {
      const rect = card.getBoundingClientRect();
      card.style.setProperty('--tilt-x', `${((event.clientY - rect.top) / rect.height - .5) * -4}deg`);
      card.style.setProperty('--tilt-y', `${((event.clientX - rect.left) / rect.width - .5) * 5}deg`);
    }));
    $$('.song-card', scope).forEach((card) => card.addEventListener('pointerleave', () => { card.style.setProperty('--tilt-x', '0deg'); card.style.setProperty('--tilt-y', '0deg'); }));
  }
}

function openExplanation(song) {
  if (!song) return;
  const dialog = $('#why-dialog');
  $('#why-title').textContent = `Why “${song.title}”?`;
  $('#why-summary').textContent = song.explanation?.summary || song.reason;
  const labels = { intent_relevance: 'Intent match', mood_context_fit: 'Mood & context', genre_similarity: 'Genre similarity', energy_alignment: 'Energy fit', artist_preference: 'Artist preference', feedback_affinity: 'Your feedback', popularity_familiarity: 'Familiarity', novelty: 'Novelty', diversity: 'Taste diversity', set_diversity: 'Path diversity', recent_exposure: 'Recent exposure' };
  const components = song.explanation?.score_components || {};
  $('#score-components').innerHTML = Object.entries(components).map(([key, value]) => `<div><span>${labels[key] || key}</span><b>${Math.round(Number(value) * 100)}</b></div>`).join('') || '<p>No detailed score data is available for this track.</p>';
  if (typeof dialog.showModal === 'function') dialog.showModal(); else dialog.setAttribute('open', '');
}

async function runDiscovery(event) {
  event.preventDefault();
  const intent = $('#intent').value.trim();
  if (intent.length < 2) { $('#intent').focus(); toast('Tell us a little about the moment first.'); return; }
  const submit = $('#discover-submit');
  submit.disabled = true;
  submit.innerHTML = 'Finding your signal…';
  try {
    const data = await api('/api/discover', { method: 'POST', body: JSON.stringify({ intent, mood: $('#mood').value || null, activity: $('#activity').value || null, language: $('#language').value || null, discovery: Number($('#discovery').value), refinements: [...state.refinements], build_path: $('#build-path').checked }) });
    const results = $('#results');
    $('#results-summary').textContent = data.summary;
    $('#catalog-notice').textContent = data.catalog_notice;
    $('#song-results').innerHTML = data.songs.length ? data.songs.map((song, index) => songCard(song, index)).join('') : `<div class="empty-state"><span>◌</span><h3>Nothing matched that exact shape.</h3><p>Try removing a refinement, changing language, or describing the feeling differently.</p></div>`;
    attachSongInteractions($('#song-results'));
    results.hidden = false;
    results.scrollIntoView({ behavior: reduceMotion ? 'auto' : 'smooth', block: 'start' });
  } catch (error) {
    const results = $('#results');
    $('#song-results').innerHTML = errorState('That path did not come through.', error.message, 'Retry this moment');
    attachRetry($('#song-results'), () => $('#discovery-form').requestSubmit());
    results.hidden = false;
    toast(error.message);
  }
  finally { submit.disabled = false; submit.innerHTML = 'Build my path <span aria-hidden="true">↗</span>'; }
}

async function loadDashboard() {
  if (!state.status?.authenticated) {
    $('#dashboard-name').textContent = 'the moment.';
  }
  const target = $('#dashboard-sections');
  target.innerHTML = '<div class="loading-line">Reading the room…</div>';
  try {
    const data = await api('/api/dashboard');
    $('#dashboard-name').textContent = state.status?.authenticated ? `${state.status.user.display_name}.` : 'the moment.';
    const profile = data.profile;
    $('#taste-snapshot').innerHTML = `<div class="taste-orb"><span>${profile.liked_count || 0}</span><small>signals</small></div><div><p class="eyebrow">TASTE PROFILE</p><h2>${escapeHtml(profile.discovery_behavior.replace('-', ' '))} explorer</h2><p>${escapeHtml(profile.message)}</p></div><div class="taste-tags">${[...profile.genres.slice(0, 3).map(([item]) => item), ...profile.preferences.languages.slice(0, 2)].map((item) => `<span>${escapeHtml(item)}</span>`).join('') || '<span>Still taking shape</span>'}</div>`;
    const sections = [['For you', 'A signal-led starting point.', data.for_you], ['Continue exploring', 'A return to the paths you opened.', data.continue_exploring], ['Mood shift', 'A small change of scenery.', data.mood_shift], ['Hidden gems', 'Lower-profile picks from the demo catalog.', data.hidden_gems]];
    target.innerHTML = sections.map(([title, copy, songs]) => `<section class="discovery-section"><div class="section-head"><div><h2>${title}</h2><p>${copy}</p></div>${title === 'For you' ? '<a href="/discover" class="text-link">Tune a moment <span aria-hidden="true">→</span></a>' : ''}</div><div class="song-strip">${songs.map((song, index) => songCard(song, index, title)).join('')}</div></section>`).join('');
    attachSongInteractions(target);
    renderHistoryControls(data.history, target);
  } catch (error) { target.innerHTML = errorState('Your dashboard needs a moment.', error.message, 'Retry dashboard'); attachRetry(target, loadDashboard); }
}

function renderHistoryControls(history, target) {
  const moments = history?.moments || [];
  if (!moments.length) return;
  const momentButtons = moments.map((moment) => `<button type="button" class="removable-chip" data-replay-intent="${escapeHtml(moment.intent)}">${escapeHtml(moment.intent)} <span>${moment.track_count} tracks</span></button>`).join('');
  target.insertAdjacentHTML('beforeend', `<section class="discovery-section history-section"><div class="section-head"><div><h2>Recent moments</h2><p>Reuse a listening prompt, or clear the history used to keep recommendations fresh.</p></div><button class="text-button" type="button" data-clear-history>Clear history</button></div><div class="taste-tags history-moments">${momentButtons}</div></section>`);
  $('[data-clear-history]', target)?.addEventListener('click', async () => {
    try {
      const data = await api('/api/history', { method: 'DELETE' });
      toast(`Cleared ${data.cleared} history entries.`);
      loadDashboard();
    } catch (error) { toast(error.message); }
  });
  $$('[data-replay-intent]', target).forEach((button) => button.addEventListener('click', () => {
    $('#intent').value = button.dataset.replayIntent;
    showView('discover');
    $('#intent').focus();
    toast('Moment restored. Fine-tune it or build another path.');
  }));
}

async function loadLibrary() {
  const target = $('#library-list'); target.innerHTML = '<div class="loading-line">Opening your saved signal…</div>';
  try {
    const data = await api('/api/library');
    target.innerHTML = data.songs.length ? data.songs.map((song, index) => songCard(song, index)).join('') : '<div class="empty-state"><span>♡</span><h3>Your library is quietly empty.</h3><p>Save a discovery when you want to return to it later.</p><a class="button button-primary" href="/discover">Find a track <span aria-hidden="true">↗</span></a></div>';
    attachSongInteractions(target);
  } catch (error) { target.innerHTML = errorState('Couldn’t open your library.', error.message, 'Retry library'); attachRetry(target, loadLibrary); }
}

async function loadAccount() {
  const target = $('#account-content');
  if (!state.status?.authenticated) { target.innerHTML = '<div class="empty-state"><span>R</span><h3>Make your taste portable.</h3><p>Create a profile to keep your dashboard, favorites, and preferences across devices.</p><a class="button button-primary" href="/sign-up">Create a profile <span aria-hidden="true">↗</span></a></div>'; return; }
  target.innerHTML = '<div class="loading-line">Opening your profile…</div>';
  try {
    const data = await api('/api/account'); const profile = data.profile;
    target.innerHTML = `<section class="profile-card"><span class="profile-avatar">${escapeHtml(data.user.display_name.slice(0, 1).toUpperCase())}</span><p class="eyebrow">MEMBER PROFILE</p><h2>${escapeHtml(data.user.display_name)}</h2><p>${escapeHtml(data.user.email)}</p><div class="taste-tags">${profile.genres.slice(0, 4).map(([item]) => `<span>${escapeHtml(item)}</span>`).join('') || '<span>No signals yet</span>'}</div><a href="/onboarding" class="text-link">Edit discovery preferences <span aria-hidden="true">→</span></a></section><section class="password-card"><p class="eyebrow">SECURITY</p><h2>Change password</h2><form id="password-form"><label>Current password<input name="current_password" type="password" autocomplete="current-password" required></label><label>New password<input name="new_password" type="password" autocomplete="new-password" minlength="10" required><small>10+ characters with uppercase, lowercase, and a number.</small></label><p id="password-message" class="form-message" role="alert" aria-live="polite"></p><button class="button button-quiet" type="submit">Update password</button></form></section><section class="profile-card profile-facts"><p class="eyebrow">DISCOVERY BEHAVIOR</p><h2>${escapeHtml(profile.discovery_behavior.replace('-', ' '))}</h2><p>${profile.liked_count} liked track${profile.liked_count === 1 ? '' : 's'} currently inform your profile.</p><p class="small-copy">Excluded artists: ${profile.excluded_artists.length ? profile.excluded_artists.map(escapeHtml).join(', ') : 'None'}</p></section>`;
    $('#password-form')?.addEventListener('submit', changePassword);
    renderExclusionControls(profile, target);
  } catch (error) { target.innerHTML = errorState('Couldn’t open your profile.', error.message, 'Retry profile'); attachRetry(target, loadAccount); }
}

function renderExclusionControls(profile, target) {
  const facts = $('.profile-facts', target);
  if (!facts || !profile.excluded_artists.length) return;
  const controls = document.createElement('div');
  controls.className = 'taste-tags exclusions';
  const label = document.createElement('p');
  label.className = 'small-copy';
  label.textContent = 'Excluded artists — select one to restore it';
  controls.append(label);
  profile.excluded_artists.forEach((artist) => {
    const button = document.createElement('button');
    button.type = 'button';
    button.className = 'removable-chip';
    button.textContent = `${artist} ×`;
    button.addEventListener('click', async () => {
      try {
        await api(`/api/excluded-artists/${encodeURIComponent(artist)}`, { method: 'DELETE' });
        toast('Artist restored to future discovery.');
        loadAccount();
      } catch (error) { toast(error.message); }
    });
    controls.append(button);
  });
  facts.append(controls);
}

async function changePassword(event) {
  event.preventDefault(); const form = event.currentTarget; const message = $('#password-message'); message.textContent = '';
  try { const data = await api('/api/account/password', { method: 'POST', body: JSON.stringify(Object.fromEntries(new FormData(form))) }); form.reset(); message.textContent = data.message; message.classList.add('is-visible'); }
  catch (error) { message.textContent = error.message; message.classList.add('is-visible'); }
}

async function loadOnboarding() {
  try {
    const preferences = await api('/api/preferences');
    $$('input[name="genre"]').forEach((input) => { input.checked = preferences.genres.includes(input.value); });
    $$('input[name="language"]').forEach((input) => { input.checked = preferences.languages.includes(input.value); });
    $$('input[name="goal"]').forEach((input) => { input.checked = preferences.listening_goals.includes(input.value); });
    $('#favorite-artists').value = preferences.favorite_artists.join(', '); $('#onboarding-discovery').value = preferences.discovery_level; $('#onboarding-value').textContent = `${preferences.discovery_level}% discovery`;
  } catch (error) { $('#onboarding-message').textContent = error.message; }
}

async function saveOnboarding(event) {
  event.preventDefault(); const message = $('#onboarding-message'); message.textContent = '';
  const values = (name) => $$(`input[name="${name}"]:checked`).map((input) => input.value);
  try { await api('/api/preferences', { method: 'PUT', body: JSON.stringify({ genres: values('genre'), languages: values('language'), favorite_artists: $('#favorite-artists').value.split(',').map((item) => item.trim()).filter(Boolean), listening_goals: values('goal'), discovery_level: Number($('#onboarding-discovery').value), explicit_content: null }) }); toast('Your discovery signals are saved.'); window.location.assign('/discover'); }
  catch (error) { message.textContent = error.message; message.classList.add('is-visible'); }
}

function setupControls() {
  $('#discovery-form').addEventListener('submit', runDiscovery);
  $('#discovery').addEventListener('input', (event) => { $('#discovery-value').textContent = `${event.target.value}% discovery`; });
  $('#onboarding-discovery').addEventListener('input', (event) => { $('#onboarding-value').textContent = `${event.target.value}% discovery`; });
  $$('.refine-row button').forEach((button) => button.addEventListener('click', () => { const value = button.dataset.refinement; state.refinements.has(value) ? state.refinements.delete(value) : state.refinements.add(value); button.classList.toggle('is-selected', state.refinements.has(value)); }));
  $('#new-path').addEventListener('click', () => { $('#results').hidden = true; state.refinements.clear(); $$('.refine-row button').forEach((button) => button.classList.remove('is-selected')); $('#intent').focus(); });
  $('#onboarding-form').addEventListener('submit', saveOnboarding);
  $('#skip-onboarding').addEventListener('click', () => window.location.assign('/discover'));
  $('#logout-button').addEventListener('click', async () => { try { await api('/api/auth/logout', { method: 'POST' }); window.location.assign('/'); } catch (error) { toast(error.message); } });
  $('#menu-toggle').addEventListener('click', () => { const nav = $('#primary-nav'); nav.classList.toggle('is-open'); const isOpen = nav.classList.contains('is-open'); $('#menu-toggle').setAttribute('aria-expanded', isOpen); $('#menu-toggle-label').textContent = isOpen ? 'Close navigation' : 'Open navigation'; });
  document.addEventListener('keydown', (event) => { if (event.key === 'Escape' && $('#primary-nav').classList.contains('is-open')) showView(initialPage); });
  $('.dialog-close').addEventListener('click', () => $('#why-dialog').close());
}

async function boot() {
  setupControls();
  try { updateIdentity(await api('/api/auth/status')); } catch (error) { toast('Connection problem — retrying may help.'); }
  showView(initialPage);
}

boot();
