const authMode = document.body.dataset.mode;
const form = document.querySelector(authMode === 'signup' ? '#signup-form' : '#login-form');
const message = document.querySelector(authMode === 'signup' ? '#signup-message' : '#login-message');

function showMessage(text) {
  message.textContent = text || '';
  message.classList.toggle('is-visible', Boolean(text));
}

function csrfToken() {
  return document.cookie.split('; ').find((entry) => entry.startsWith('md_csrf='))?.split('=').slice(1).join('') || '';
}

async function request(path, body) {
  const token = csrfToken();
  const headers = { 'Content-Type': 'application/json' };
  if (token) headers['X-CSRF-Token'] = token;
  const response = await fetch(path, { method: 'POST', headers, body: JSON.stringify(body) });
  const data = await response.json().catch(() => ({}));
  if (!response.ok) throw new Error(data.detail || 'Something went wrong. Please try again.');
  return data;
}

form?.addEventListener('submit', async (event) => {
  event.preventDefault();
  showMessage('');
  const fields = new FormData(form);
  const payload = Object.fromEntries(fields.entries());
  if (authMode === 'signup') {
    payload.migrate_guest = fields.get('migrate_guest') === 'on';
    if (payload.password !== payload.password_confirmation) {
      showMessage('Passwords do not match yet.');
      return;
    }
  }
  const submit = form.querySelector('button[type="submit"]');
  submit.disabled = true;
  submit.innerHTML = 'One moment…';
  try {
    await request(authMode === 'signup' ? '/api/auth/register' : '/api/auth/login', payload);
    window.location.assign('/dashboard');
  } catch (error) {
    showMessage(error.message);
  } finally {
    submit.disabled = false;
    submit.innerHTML = authMode === 'signup' ? 'Create my profile <span aria-hidden="true">↗</span>' : 'Sign in <span aria-hidden="true">↗</span>';
  }
});
