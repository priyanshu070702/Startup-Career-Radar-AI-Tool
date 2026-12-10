import json
from datetime import datetime
from pathlib import Path
from typing import Any, Dict


def generate_dashboard_html(payload: Dict[str, Any], output_path: Path) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    generated_at = datetime.now().strftime("%d %b %Y, %I:%M %p")
    data_json = json.dumps(payload, ensure_ascii=False).replace("</", "<\\/")

    html_doc = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<title>Startup Career &amp; Referral Radar — Priyanshu Dhapodkar</title>
<style>
  :root {{
    --bg: #0b0f17;
    --panel: #131a26;
    --panel-2: #192233;
    --border: #263248;
    --text: #e6edf7;
    --muted: #93a4be;
    --accent: #4f8cff;
    --accent-2: #7c5cff;
    --green: #22c55e;
    --amber: #f59e0b;
    --red: #ef4444;
    --cyan: #06b6d4;
  }}
  * {{ box-sizing: border-box; }}
  body {{
    margin: 0;
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Inter, sans-serif;
    background: var(--bg);
    color: var(--text);
    line-height: 1.5;
  }}
  header {{
    background: linear-gradient(135deg, #111827 0%, #162036 100%);
    border-bottom: 1px solid var(--border);
    padding: 20px 28px;
    display: flex;
    flex-wrap: wrap;
    justify-content: space-between;
    align-items: center;
    gap: 16px;
  }}
  .brand h1 {{
    margin: 0;
    font-size: 21px;
    font-weight: 700;
    letter-spacing: -0.02em;
  }}
  .brand p {{
    margin: 4px 0 0;
    color: var(--muted);
    font-size: 13px;
  }}
  .header-actions {{
    display: flex;
    gap: 10px;
    align-items: center;
    flex-wrap: wrap;
  }}
  .btn {{
    background: var(--panel-2);
    color: var(--text);
    border: 1px solid var(--border);
    border-radius: 8px;
    padding: 8px 14px;
    font-size: 13px;
    font-weight: 600;
    cursor: pointer;
    text-decoration: none;
    display: inline-flex;
    align-items: center;
    gap: 6px;
    transition: all 0.15s ease;
  }}
  .btn:hover {{ border-color: var(--accent); background: #1e293d; }}
  .btn-primary {{ background: var(--accent); border-color: var(--accent); color: #fff; }}
  .btn-primary:hover {{ background: #3b7bff; }}
  .btn-sm {{ padding: 5px 10px; font-size: 12px; border-radius: 6px; }}
  .container {{ max-width: 1440px; margin: 0 auto; padding: 22px 28px 60px; }}
  .kpi-grid {{
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(175px, 1fr));
    gap: 14px;
    margin-bottom: 22px;
  }}
  .kpi {{
    background: var(--panel);
    border: 1px solid var(--border);
    border-radius: 12px;
    padding: 14px 16px;
  }}
  .kpi .label {{ font-size: 12px; color: var(--muted); text-transform: uppercase; letter-spacing: 0.04em; }}
  .kpi .val {{ font-size: 26px; font-weight: 700; margin-top: 4px; }}
  .kpi .sub {{ font-size: 12px; color: var(--muted); margin-top: 2px; }}
  .tabs {{
    display: flex;
    gap: 8px;
    border-bottom: 1px solid var(--border);
    margin-bottom: 18px;
    flex-wrap: wrap;
  }}
  .tab {{
    background: transparent;
    color: var(--muted);
    border: none;
    border-bottom: 2px solid transparent;
    padding: 10px 16px;
    font-size: 14px;
    font-weight: 600;
    cursor: pointer;
  }}
  .tab.active {{ color: var(--text); border-bottom-color: var(--accent); }}
  .filters {{
    display: flex;
    flex-wrap: wrap;
    gap: 10px;
    margin-bottom: 18px;
    align-items: center;
  }}
  input[type="text"], select {{
    background: var(--panel);
    color: var(--text);
    border: 1px solid var(--border);
    border-radius: 8px;
    padding: 8px 12px;
    font-size: 13px;
    outline: none;
  }}
  input[type="text"] {{ min-width: 250px; flex: 1; max-width: 380px; }}
  input[type="text"]:focus, select:focus {{ border-color: var(--accent); }}
  .card-grid {{
    display: grid;
    grid-template-columns: repeat(auto-fill, minmax(410px, 1fr));
    gap: 14px;
  }}
  .card {{
    background: var(--panel);
    border: 1px solid var(--border);
    border-radius: 12px;
    padding: 16px;
    display: flex;
    flex-direction: column;
    gap: 10px;
  }}
  .card:hover {{ border-color: #384a6b; }}
  .card-top {{ display: flex; justify-content: space-between; align-items: flex-start; gap: 10px; }}
  .company-line {{ font-size: 12px; color: var(--muted); font-weight: 600; text-transform: uppercase; letter-spacing: 0.03em; }}
  .job-title {{ font-size: 16px; font-weight: 700; margin: 2px 0; color: #fff; }}
  .badges {{ display: flex; flex-wrap: wrap; gap: 6px; align-items: center; }}
  .badge {{
    font-size: 11px;
    font-weight: 600;
    padding: 3px 8px;
    border-radius: 999px;
    background: var(--panel-2);
    border: 1px solid var(--border);
    color: var(--text);
  }}
  .badge-score {{ background: rgba(34, 197, 94, 0.14); border-color: rgba(34, 197, 94, 0.4); color: #4ade80; }}
  .badge-ai {{ background: rgba(124, 92, 255, 0.15); border-color: rgba(124, 92, 255, 0.4); color: #b79eff; }}
  .badge-be {{ background: rgba(79, 140, 255, 0.15); border-color: rgba(79, 140, 255, 0.4); color: #8ab4ff; }}
  .badge-fe {{ background: rgba(6, 182, 212, 0.15); border-color: rgba(6, 182, 212, 0.4); color: #67e8f9; }}
  .badge-doc {{ background: rgba(245, 158, 11, 0.13); border-color: rgba(245, 158, 11, 0.4); color: #fcd34d; }}
  .badge-verified {{ background: rgba(34, 197, 94, 0.14); border-color: rgba(34, 197, 94, 0.4); color: #4ade80; }}
  .badge-pattern {{ background: rgba(245, 158, 11, 0.12); border-color: rgba(245, 158, 11, 0.35); color: #fbbf24; }}
  .meta-row {{ font-size: 12.5px; color: var(--muted); }}
  .skills {{ display: flex; flex-wrap: wrap; gap: 5px; }}
  .skill-pill {{
    font-size: 11px;
    padding: 2px 7px;
    border-radius: 5px;
    background: #101723;
    border: 1px solid #243045;
    color: #c2d1e8;
  }}
  .card-actions {{
    margin-top: auto;
    padding-top: 8px;
    border-top: 1px solid var(--border);
    display: flex;
    flex-wrap: wrap;
    gap: 8px;
    align-items: center;
    justify-content: space-between;
  }}
  table {{
    width: 100%;
    border-collapse: collapse;
    background: var(--panel);
    border: 1px solid var(--border);
    border-radius: 12px;
    overflow: hidden;
    font-size: 13px;
  }}
  th, td {{
    padding: 10px 12px;
    border-bottom: 1px solid var(--border);
    text-align: left;
    vertical-align: top;
  }}
  th {{ background: var(--panel-2); color: var(--muted); font-size: 11.5px; text-transform: uppercase; letter-spacing: 0.04em; }}
  tr:hover td {{ background: rgba(255,255,255,0.02); }}
  .modal-backdrop {{
    position: fixed;
    inset: 0;
    background: rgba(5, 8, 15, 0.78);
    display: none;
    justify-content: center;
    align-items: center;
    padding: 20px;
    z-index: 1000;
  }}
  .modal-backdrop.open {{ display: flex; }}
  .modal {{
    background: var(--panel);
    border: 1px solid var(--border);
    border-radius: 14px;
    max-width: 900px;
    width: 100%;
    max-height: 90vh;
    overflow-y: auto;
    padding: 22px 24px;
  }}
  .modal-header {{
    display: flex;
    justify-content: space-between;
    align-items: flex-start;
    gap: 12px;
    border-bottom: 1px solid var(--border);
    padding-bottom: 12px;
    margin-bottom: 14px;
  }}
  .template-box {{
    background: #0d131e;
    border: 1px solid var(--border);
    border-radius: 10px;
    padding: 12px 14px;
    margin-bottom: 12px;
  }}
  .template-box header {{
    background: none;
    border: none;
    padding: 0 0 8px 0;
    display: flex;
    justify-content: space-between;
    align-items: center;
  }}
  .template-box pre {{
    margin: 0;
    white-space: pre-wrap;
    word-break: break-word;
    font-family: ui-sans-serif, -apple-system, sans-serif;
    font-size: 13px;
    color: #dbe6f7;
  }}
  .contact-chip {{
    background: var(--panel-2);
    border: 1px solid var(--border);
    border-radius: 8px;
    padding: 8px 10px;
    margin-bottom: 8px;
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 10px;
    flex-wrap: wrap;
  }}
  .contact-chip.selected {{ border-color: var(--accent); background: #1c2942; }}
  .toast {{
    position: fixed;
    bottom: 20px;
    right: 20px;
    background: #1d283a;
    border: 1px solid var(--accent);
    color: #fff;
    padding: 10px 16px;
    border-radius: 8px;
    font-size: 13px;
    display: none;
    z-index: 2000;
  }}
  .empty {{ padding: 36px; text-align: center; color: var(--muted); background: var(--panel); border-radius: 12px; border: 1px dashed var(--border); }}
</style>
</head>
<body>
<header>
  <div class="brand">
    <h1>🚀 Startup Career &amp; Referral Radar</h1>
    <p>Tailored for Priyanshu Dhapodkar (2.5+ YOE • SDE-2 @ Fiserv • AI / Backend / Frontend) • Updated {generated_at}</p>
  </div>
  <div class="header-actions">
    <button class="btn" onclick="exportDraftsJson()">⬇️ Export Drafts JSON</button>
    <button class="btn btn-primary" id="rescanBtn" onclick="triggerRescan()">🔄 Run Daily Scan</button>
  </div>
</header>

<div class="container">
  <div class="kpi-grid" id="kpis"></div>

  <div class="tabs">
    <button class="tab active" data-tab="jobs" onclick="switchTab('jobs')">🎯 Suitable Job Openings</button>
    <button class="tab" data-tab="startups" onclick="switchTab('startups')">🏢 All Startups &amp; Career Pages</button>
    <button class="tab" data-tab="outreach" onclick="switchTab('outreach')">✉️ People, HR &amp; Email Drafts</button>
  </div>

  <div class="filters">
    <input type="text" id="searchInput" placeholder="Search company, role, skill, founder, email..." oninput="renderActiveTab()" />
    <select id="cityFilter" onchange="renderActiveTab()"><option value="">All Cities</option></select>
    <select id="trackFilter" onchange="renderActiveTab()">
      <option value="">All Resume Tracks</option>
      <option value="ai_engineer">AI &amp; GenAI Engineer</option>
      <option value="backend_engineer">Backend (Java/Python)</option>
      <option value="frontend_engineer">Frontend (React/Next.js)</option>
    </select>
    <select id="statusFilter" onchange="renderActiveTab()">
      <option value="">All Statuses</option>
      <option value="NEW">NEW</option>
      <option value="SAVED">SAVED</option>
      <option value="APPLIED">APPLIED</option>
      <option value="REFERRED">REFERRED</option>
    </select>
  </div>

  <div id="tabContent"></div>
</div>

<div class="modal-backdrop" id="modalBackdrop" onclick="if(event.target===this) closeModal()">
  <div class="modal" id="modalBody"></div>
</div>
<div class="toast" id="toast"></div>

<script>
const DATA = {data_json};
let activeTab = 'jobs';

function showToast(msg) {{
  const t = document.getElementById('toast');
  t.textContent = msg;
  t.style.display = 'block';
  setTimeout(() => t.style.display = 'none', 2200);
}}

function copyText(txt, label) {{
  navigator.clipboard.writeText(txt || '').then(() => showToast('Copied ' + label));
}}

function esc(s) {{
  return String(s || '').replace(/[&<>"']/g, c => ({{'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}}[c]));
}}

function initFilters() {{
  const cities = [...new Set(DATA.startups.map(s => s.city).filter(Boolean))].sort();
  const sel = document.getElementById('cityFilter');
  cities.forEach(c => {{
    const o = document.createElement('option');
    o.value = c;
    o.textContent = c;
    sel.appendChild(o);
  }});
}}

function renderKPIs() {{
  const startupsTotal = DATA.startups.length;
  const careersFound = DATA.startups.filter(s => s.career_page_url).length;
  const jobsTotal = DATA.jobs.length;
  const companiesWithJobs = new Set(DATA.jobs.map(j => j.company)).size;
  const verifiedEmails = DATA.contacts.filter(c => c.email_status === 'verified_public').length;
  const linkedinProfiles = DATA.contacts.filter(c => c.linkedin_url).length;
  const draftsTotal = DATA.drafts.length;

  const cards = [
    ['Startups Tracked', startupsTotal, careersFound + ' career pages found'],
    ['Suitable Jobs', jobsTotal, 'Across ' + companiesWithJobs + ' startups'],
    ['LinkedIn People/HR', linkedinProfiles, DATA.contacts.length + ' total contacts'],
    ['Public Emails', verifiedEmails, '+ pattern suggestions'],
    ['Referral Drafts', draftsTotal, 'LinkedIn + Email (.eml) ready'],
  ];
  document.getElementById('kpis').innerHTML = cards.map(([l, v, s]) => `
    <div class="kpi">
      <div class="label">${{l}}</div>
      <div class="val">${{v}}</div>
      <div class="sub">${{s}}</div>
    </div>
  `).join('');
}}

function switchTab(tab) {{
  activeTab = tab;
  document.querySelectorAll('.tab').forEach(b => b.classList.toggle('active', b.dataset.tab === tab));
  renderActiveTab();
}}

function trackBadgeClass(id) {{
  if (id === 'ai_engineer') return 'badge-ai';
  if (id === 'backend_engineer') return 'badge-be';
  return 'badge-fe';
}}

function updateStatus(jobUrl, status) {{
  const job = DATA.jobs.find(j => j.url === jobUrl);
  if (job) job.status = status;
  fetch('/api/job-status', {{
    method: 'POST',
    headers: {{'Content-Type': 'application/json'}},
    body: JSON.stringify({{url: jobUrl, status}})
  }}).catch(() => {{}});
  showToast('Updated status to ' + status);
  renderActiveTab();
}}

function renderJobs() {{
  const q = document.getElementById('searchInput').value.toLowerCase();
  const city = document.getElementById('cityFilter').value;
  const track = document.getElementById('trackFilter').value;
  const st = document.getElementById('statusFilter').value;

  const startupMap = Object.fromEntries(DATA.startups.map(s => [s.company, s]));
  const filtered = DATA.jobs.filter(j => {{
    const s = startupMap[j.company] || {{}};
    if (city && s.city !== city) return false;
    if (track && j.matched_track_id !== track) return false;
    if (st && j.status !== st) return false;
    if (q) {{
      const hay = `${{j.company}} ${{j.title}} ${{j.location}} ${{(j.matching_skills||[]).join(' ')}} ${{s.domain||''}}`.toLowerCase();
      if (!hay.includes(q)) return false;
    }}
    return true;
  }});

  if (!filtered.length) {{
    return `<div class="empty">No matching jobs found for the current filters. Try clearing filters or checking the <b>All Startups &amp; Career Pages</b> tab.</div>`;
  }}

  return `<div class="card-grid">` + filtered.map(j => {{
    const s = startupMap[j.company] || {{}};
    const contacts = DATA.contacts.filter(c => c.company === j.company);
    const emailCount = contacts.filter(c => c.email).length;
    const liCount = contacts.filter(c => c.linkedin_url).length;
    return `
      <div class="card">
        <div class="card-top">
          <div>
            <div class="company-line">${{esc(j.company)}} • ${{esc(s.city || '')}} • ${{esc(s.domain || '')}}</div>
            <div class="job-title">${{esc(j.title)}}</div>
          </div>
          <span class="badge badge-score">${{j.match_score}}% Fit</span>
        </div>
        <div class="badges">
          <span class="badge ${{trackBadgeClass(j.matched_track_id)}}">${{esc(j.matched_track_name)}}</span>
          <span class="badge badge-doc">📄 ${{esc(j.doc_filename)}}</span>
          <span class="badge">${{esc(j.status || 'NEW')}}</span>
        </div>
        <div class="meta-row">
          📍 ${{esc(j.location || s.city || 'India')}} &nbsp;|&nbsp; ATS: ${{esc(j.ats_provider)}} &nbsp;|&nbsp; 👥 ${{liCount}} LinkedIn &nbsp;|&nbsp; ✉️ ${{emailCount}} Email(s)
        </div>
        <div class="meta-row">${{esc(j.fit_reason)}}</div>
        <div class="skills">
          ${{(j.matching_skills || []).slice(0, 7).map(sk => `<span class="skill-pill">${{esc(sk)}}</span>`).join('')}}
        </div>
        <div class="card-actions">
          <div style="display:flex; gap:6px; flex-wrap:wrap;">
            <a class="btn btn-sm btn-primary" href="${{esc(j.url)}}" target="_blank" rel="noopener">Apply ↗</a>
            <button class="btn btn-sm" onclick="openOutreachModal('${{esc(j.company)}}', '${{esc(j.title)}}')">👥 Referral &amp; Drafts</button>
          </div>
          <select onchange="updateStatus('${{esc(j.url)}}', this.value)" style="padding:4px 8px; font-size:12px;">
            ${{['NEW','SAVED','APPLIED','REFERRED'].map(opt => `<option value="${{opt}}" ${{j.status===opt?'selected':''}}>${{opt}}</option>`).join('')}}
          </select>
        </div>
      </div>
    `;
  }}).join('') + `</div>`;
}}

function renderStartups() {{
  const q = document.getElementById('searchInput').value.toLowerCase();
  const city = document.getElementById('cityFilter').value;

  const filtered = DATA.startups.filter(s => {{
    if (city && s.city !== city) return false;
    if (q) {{
      const hay = `${{s.company}} ${{s.city}} ${{s.domain}} ${{s.what_they_do}} ${{s.founders}}`.toLowerCase();
      if (!hay.includes(q)) return false;
    }}
    return true;
  }});

  const rows = filtered.map(s => {{
    const jobs = DATA.jobs.filter(j => j.company === s.company);
    const contacts = DATA.contacts.filter(c => c.company === s.company);
    const verified = (s.public_emails || []);
    return `
      <tr>
        <td>
          <b>${{esc(s.company)}}</b><br/>
          <span style="color:var(--muted);font-size:12px;">${{esc(s.city)}} (${{esc(s.locality)}})</span><br/>
          ${{s.website ? `<a href="https://${{esc(s.website.replace(/^https?:\\/\\//,''))}}" target="_blank" style="color:var(--accent);font-size:12px;">${{esc(s.website)}}</a>` : '<span style="color:var(--muted);font-size:12px;">No website in sheet</span>'}}
        </td>
        <td>
          <span class="badge">${{esc(s.domain)}}</span><br/>
          <span style="color:var(--muted);font-size:12px;">$${{esc(s.total_funding_m)}}M • ${{esc(s.latest_stage)}}</span><br/>
          <span style="color:var(--muted);font-size:11.5px;">${{esc(s.what_they_do)}}</span>
        </td>
        <td>
          ${{s.career_page_url ? `<a class="btn btn-sm" href="${{esc(s.career_page_url)}}" target="_blank">Careers (${{esc(s.ats_provider)}}) ↗</a>` : `<span style="color:var(--muted);font-size:12px;">${{esc(s.scan_status)}}</span>`}}
        </td>
        <td>
          <b>${{jobs.length}}</b> matched<br/>
          <span style="color:var(--muted);font-size:11.5px;">${{jobs.slice(0,2).map(j => esc(j.title)).join('<br/>')}}</span>
        </td>
        <td>
          ${{verified.length ? verified.map(e => `<span class="badge badge-verified">${{esc(e)}}</span>`).join(' ') : `<span style="color:var(--muted);font-size:12px;">${{contacts.length}} contacts (pattern/LI)</span>`}}
        </td>
        <td>
          <button class="btn btn-sm btn-primary" onclick="openOutreachModal('${{esc(s.company)}}', '')">Outreach &amp; Drafts</button>
        </td>
      </tr>
    `;
  }}).join('');

  return `
    <table>
      <thead>
        <tr>
          <th>Startup</th>
          <th>Domain &amp; Funding</th>
          <th>Career Page</th>
          <th>Suitable Jobs</th>
          <th>Emails / Contacts</th>
          <th>Actions</th>
        </tr>
      </thead>
      <tbody>${{rows}}</tbody>
    </table>
  `;
}}

function renderOutreach() {{
  const q = document.getElementById('searchInput').value.toLowerCase();
  const city = document.getElementById('cityFilter').value;
  const startupMap = Object.fromEntries(DATA.startups.map(s => [s.company, s]));

  const filtered = DATA.drafts.filter(d => {{
    const s = startupMap[d.company] || {{}};
    if (city && s.city !== city) return false;
    if (q) {{
      const hay = `${{d.company}} ${{d.contact_name}} ${{d.contact_role}} ${{d.email_to}} ${{d.role_title}}`.toLowerCase();
      if (!hay.includes(q)) return false;
    }}
    return true;
  }});

  const rows = filtered.map((d, idx) => `
    <tr>
      <td><b>${{esc(d.company)}}</b><br/><span style="color:var(--muted);font-size:12px;">${{esc(d.role_title)}}</span></td>
      <td>
        <b>${{esc(d.contact_name)}}</b><br/>
        <span style="color:var(--muted);font-size:12px;">${{esc(d.contact_role)}} (${{esc(d.contact_category)}})</span><br/>
        <div style="margin-top:4px; display:flex; gap:6px; flex-wrap:wrap;">
          ${{d.linkedin_url ? `<a class="btn btn-sm" href="${{esc(d.linkedin_url)}}" target="_blank">LinkedIn ↗</a>` : ''}}
          <a class="btn btn-sm" href="${{esc(d.linkedin_search_hr_url)}}" target="_blank">Find HR ↗</a>
        </div>
      </td>
      <td>
        ${{d.email_to ? `<code>${{esc(d.email_to)}}</code><br/><span class="badge ${{d.email_status==='verified_public'?'badge-verified':'badge-pattern'}}">${{d.email_status==='verified_public'?'Verified Public':'Suggested Pattern'}}</span>` : '<span style="color:var(--muted)">No email</span>'}}
      </td>
      <td><span class="badge badge-doc">📄 ${{esc(d.doc_filename)}}</span></td>
      <td>
        <div style="display:flex; gap:6px; flex-wrap:wrap;">
          <button class="btn btn-sm btn-primary" onclick="openOutreachModal('${{esc(d.company)}}', '${{esc(d.role_title)}}', '${{esc(d.contact_name)}}')">View Templates &amp; Draft</button>
          ${{d.email_to ? `<a class="btn btn-sm" href="mailto:${{encodeURIComponent(d.email_to)}}?subject=${{encodeURIComponent(d.email_subject)}}&body=${{encodeURIComponent(d.email_body)}}">Mailto ↗</a>` : ''}}
        </div>
      </td>
    </tr>
  `).join('');

  return `
    <table>
      <thead>
        <tr>
          <th>Startup &amp; Target Role</th>
          <th>Person / HR on LinkedIn</th>
          <th>Email ID</th>
          <th>Referral Doc Type</th>
          <th>Outreach &amp; Email Draft</th>
        </tr>
      </thead>
      <tbody>${{rows}}</tbody>
    </table>
  `;
}}

function renderActiveTab() {{
  const el = document.getElementById('tabContent');
  if (activeTab === 'jobs') el.innerHTML = renderJobs();
  else if (activeTab === 'startups') el.innerHTML = renderStartups();
  else el.innerHTML = renderOutreach();
}}

function openOutreachModal(company, roleTitle, preferredContact) {{
  const drafts = DATA.drafts.filter(d => d.company === company);
  if (!drafts.length) return;
  let selected = drafts.find(d => (!preferredContact || d.contact_name === preferredContact) && (!roleTitle || d.role_title === roleTitle)) || drafts[0];
  renderModal(company, drafts, selected);
  document.getElementById('modalBackdrop').classList.add('open');
}}

function renderModal(company, drafts, d) {{
  const startup = DATA.startups.find(s => s.company === company) || {{}};
  const contactButtons = drafts.map((item, i) => `
    <div class="contact-chip ${{item === d ? 'selected' : ''}}" onclick='selectModalDraft("${{esc(company)}}", ${{i}})' style="cursor:pointer;">
      <div>
        <b>${{esc(item.contact_name)}}</b> <span class="badge">${{esc(item.contact_category)}}</span>
        <div style="font-size:12px;color:var(--muted);">${{esc(item.contact_role)}} • ${{item.email_to ? esc(item.email_to) + ' (' + item.email_status + ')' : 'LinkedIn outreach'}}</div>
      </div>
      <div style="display:flex;gap:6px;">
        ${{item.linkedin_url ? `<a class="btn btn-sm" href="${{esc(item.linkedin_url)}}" target="_blank" onclick="event.stopPropagation()">Profile ↗</a>` : ''}}
      </div>
    </div>
  `).join('');

  const mailtoUrl = `mailto:${{encodeURIComponent(d.email_to || '')}}?subject=${{encodeURIComponent(d.email_subject)}}&body=${{encodeURIComponent(d.email_body)}}`;

  document.getElementById('modalBody').innerHTML = `
    <div class="modal-header">
      <div>
        <h2 style="margin:0;font-size:19px;">${{esc(company)}} — Outreach &amp; Referral Drafts</h2>
        <div style="color:var(--muted);font-size:13px;margin-top:4px;">
          Role: <b>${{esc(d.role_title)}}</b> • Doc to Attach: <span class="badge badge-doc">📄 ${{esc(d.doc_type)}}</span>
        </div>
        <div style="margin-top:8px;display:flex;gap:8px;flex-wrap:wrap;">
          ${{startup.career_page_url ? `<a class="btn btn-sm" href="${{esc(startup.career_page_url)}}" target="_blank">Career Page ↗</a>` : ''}}
          <a class="btn btn-sm" href="${{esc(d.linkedin_search_hr_url)}}" target="_blank">🔍 Find HR on LinkedIn ↗</a>
          <a class="btn btn-sm" href="${{esc(d.linkedin_search_eng_url)}}" target="_blank">🔍 Find Eng Managers on LinkedIn ↗</a>
        </div>
      </div>
      <button class="btn btn-sm" onclick="closeModal()">✕ Close</button>
    </div>

    <div style="margin-bottom:14px;">
      <div style="font-size:12px;color:var(--muted);margin-bottom:6px;text-transform:uppercase;">Select Contact (${{drafts.length}})</div>
      ${{contactButtons}}
    </div>

    <div class="template-box">
      <header>
        <b>1. LinkedIn Connection Request Note (${{(d.connection_note||'').length}}/200 chars)</b>
        <button class="btn btn-sm" onclick='copyText(${{JSON.stringify(d.connection_note)}}, "Connection Note")'>📋 Copy</button>
      </header>
      <pre>${{esc(d.connection_note)}}</pre>
    </div>

    <div class="template-box">
      <header>
        <b>2. LinkedIn Alternative Note (Post / Group)</b>
        <button class="btn btn-sm" onclick='copyText(${{JSON.stringify(d.alternative_note)}}, "Alternative Note")'>📋 Copy</button>
      </header>
      <pre>${{esc(d.alternative_note)}}</pre>
    </div>

    <div class="template-box">
      <header>
        <b>3. LinkedIn Follow-up Message (After Accept)</b>
        <button class="btn btn-sm" onclick='copyText(${{JSON.stringify(d.followup_message)}}, "Follow-up Message")'>📋 Copy</button>
      </header>
      <pre>${{esc(d.followup_message)}}</pre>
    </div>

    <div class="template-box">
      <header>
        <b>4. Email Referral Draft (Attach: ${{esc(d.doc_filename)}})</b>
        <div style="display:flex;gap:6px;flex-wrap:wrap;">
          <button class="btn btn-sm" onclick='copyText(${{JSON.stringify(d.email_subject)}}, "Subject")'>📋 Copy Subject</button>
          <button class="btn btn-sm" onclick='copyText(${{JSON.stringify(d.email_body)}}, "Email Body")'>📋 Copy Body</button>
          <a class="btn btn-sm btn-primary" href="${{mailtoUrl}}">✉️ Open Email Draft ↗</a>
        </div>
      </header>
      <div style="font-size:12.5px;color:var(--muted);margin-bottom:8px;">
        <b>To:</b> ${{esc(d.email_to || '(Add recipient email)')}} &nbsp;|&nbsp; <b>Subject:</b> ${{esc(d.email_subject)}}
      </div>
      <pre>${{esc(d.email_body)}}</pre>
      ${{d.eml_path ? `<div style="margin-top:8px;font-size:11.5px;color:var(--muted);">Saved .eml draft: <code>${{esc(d.eml_path)}}</code></div>` : ''}}
    </div>
  `;
}}

function selectModalDraft(company, idx) {{
  const drafts = DATA.drafts.filter(d => d.company === company);
  if (drafts[idx]) renderModal(company, drafts, drafts[idx]);
}}

function closeModal() {{
  document.getElementById('modalBackdrop').classList.remove('open');
}}

function exportDraftsJson() {{
  const blob = new Blob([JSON.stringify(DATA.drafts, null, 2)], {{type: 'application/json'}});
  const a = document.createElement('a');
  a.href = URL.createObjectURL(blob);
  a.download = 'startup_outreach_drafts.json';
  a.click();
}}

function triggerRescan() {{
  const btn = document.getElementById('rescanBtn');
  btn.disabled = true;
  btn.textContent = '⏳ Scanning...';
  fetch('/api/rescan', {{method: 'POST'}})
    .then(r => r.json())
    .then(res => {{
      showToast(res.message || 'Scan started! Reload in a moment.');
      setTimeout(() => location.reload(), 4000);
    }})
    .catch(() => {{
      showToast('Run `python3 run_daily.py` in terminal when viewing static file');
      btn.disabled = false;
      btn.textContent = '🔄 Run Daily Scan';
    }});
}}

initFilters();
renderKPIs();
renderActiveTab();
</script>
</body>
</html>
"""
    output_path.write_text(html_doc, encoding="utf-8")
