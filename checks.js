(function (root) {
  const CHECKS = [
    { id: 'crs_declared', label: 'CRS declared for every spatial input and output', hint: 'Record the CRS name/code next to each layer.' },
    { id: 'crs_definition', label: 'Full CRS definition recorded when no EPSG code exists', hint: 'Include the full definition or a stable reference.' },
    { id: 'transform', label: 'Transformation call and direction recorded', hint: 'Name the exact function/parameters used.' },
    { id: 'nodata_sentinel', label: 'Nodata sentinel documented for every raster/vector input', hint: 'State the sentinel value and how it was detected.' },
    { id: 'masked_count', label: 'Masked cell/feature count reported before and after', hint: 'Report counts, not just a percentage.' },
    { id: 'temporal', label: 'Temporal alignment and time zone recorded', hint: 'State timestamps, time zone, and join rule.' },
    { id: 'units', label: 'Units and scale recorded for measurements', hint: 'Include units for distances, areas, and bands.' },
    { id: 'versions', label: 'Software versions and code commit recorded', hint: 'Record environment lock and exact code version.' }
  ];
  function makeRecord(state) {
    const lines = ['Geospatial Minimum Reporting Checks — reporting record', 'Generated: ' + new Date().toISOString(), ''];
    for (const c of CHECKS) lines.push((state[c.id] ? '[x] ' : '[ ] ') + c.label);
    const done = CHECKS.filter(c => state[c.id]).length;
    lines.push('', 'Completed: ' + done + ' / ' + CHECKS.length, 'Note: this is a self-reported checklist, not a certification.');
    return lines.join('\n');
  }
  if (typeof module !== 'undefined' && module.exports) module.exports = { CHECKS, makeRecord };
  if (typeof document !== 'undefined') {
    const state = {}; const box = document.getElementById('checks'); const record = document.getElementById('record'); const bar = document.getElementById('bar'); const label = document.getElementById('progress-label'); const status = document.getElementById('status');
    for (const c of CHECKS) { const row = document.createElement('div'); row.className = 'check'; const input = document.createElement('input'); input.type = 'checkbox'; input.id = c.id; input.addEventListener('change', render); const lab = document.createElement('label'); lab.htmlFor = c.id; lab.textContent = c.label; const hint = document.createElement('span'); hint.className = 'hint'; hint.textContent = c.hint; lab.appendChild(hint); row.appendChild(input); row.appendChild(lab); box.appendChild(row); }
    function render() { let done = 0; for (const c of CHECKS) { state[c.id] = document.getElementById(c.id).checked; if (state[c.id]) done++; } label.textContent = done + ' / ' + CHECKS.length + ' checks complete'; bar.style.width = (done / CHECKS.length * 100) + '%'; record.value = makeRecord(state); }
    document.getElementById('copy').addEventListener('click', async () => { try { await navigator.clipboard.writeText(record.value); status.textContent = 'Copied.'; } catch (e) { record.select(); document.execCommand('copy'); status.textContent = 'Copied.'; } });
    document.getElementById('reset').addEventListener('click', () => { for (const c of CHECKS) document.getElementById(c.id).checked = false; render(); status.textContent = 'Reset.'; });
    render();
  }
})(typeof globalThis !== 'undefined' ? globalThis : this);
