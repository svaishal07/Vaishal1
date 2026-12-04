import { useEffect, useState } from 'react';

export default function SettingsPage() {
  const [compact, setCompact] = useState(() => localStorage.getItem('pulseworks_compact') === 'true'); const [notice, setNotice] = useState('');
  useEffect(() => { document.body.dataset.compact = compact ? 'true' : 'false'; }, [compact]);
  const save = () => { localStorage.setItem('pulseworks_compact', String(compact)); setNotice('Preferences saved on this device.'); };
  return <div className="settings"><div className="page-heading"><div><p className="eyebrow">Account</p><h1>Settings</h1><p>Personalise how the workspace behaves on this browser.</p></div></div>{notice && <p className="notice">{notice}</p>}<section className="settings-card"><h2>Task display</h2><label className="switch-row"><span><b>Compact task cards</b><small>Show more task information in a smaller space.</small></span><input type="checkbox" checked={compact} onChange={(e) => setCompact(e.target.checked)}/></label><button onClick={save}>Save preferences</button></section><section className="settings-card"><h2>AI privacy</h2><p>AI requests send only task text and attachment filenames to your configured Gemini account. Uploaded image contents are not sent.</p></section></div>;
}
