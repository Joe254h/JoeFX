export const $ = selector => document.querySelector(selector);
export function node(tag, text = '', className = '') {
  const element = document.createElement(tag);
  if (text !== null && text !== '') element.textContent = String(text);
  if (className) element.className = className;
  return element;
}
export function text(id, value) { const element = document.getElementById(id); if (element) element.textContent = value == null ? '—' : String(value); }
export const number = (value, digits = 2) => Number.isFinite(Number(value)) && value !== null && value !== '' ? Number(value).toLocaleString('en-US', {minimumFractionDigits: digits, maximumFractionDigits: digits}) : '—';
export const money = value => value == null || !Number.isFinite(Number(value)) ? '—' : new Intl.NumberFormat('en-US', {style: 'currency', currency: 'USD'}).format(value);
export const percent = value => value == null ? '—' : `${number(value, 2)}%`;
export const human = value => String(value ?? '—').replaceAll('_', ' ');
export const date = (value, short = false) => {
  if (!value || Number.isNaN(Date.parse(value))) return 'Not available';
  return new Intl.DateTimeFormat('en-GB', {timeZone: 'UTC', day: '2-digit', month: 'short', ...(short ? {} : {year:'numeric'}), hour:'2-digit', minute:'2-digit', hourCycle:'h23'}).format(new Date(value)) + ' UTC';
};
export function tag(value, style = '') { return node('span', value, `tag ${style}`); }
export function safeLink(url, label) {
  try {
    const parsed = new URL(url);
    if (parsed.protocol !== 'https:' || parsed.username || parsed.password) return node('span', label);
    const link = node('a', label); link.href = parsed.href; link.target = '_blank'; link.rel = 'noopener noreferrer'; return link;
  } catch { return node('span', label); }
}
export function empty(target, message) { target.replaceChildren(node('p', message, 'table-empty')); }
export function definitions(id, values) {
  const target = document.getElementById(id), dl = node('dl', '', 'definition-list');
  for (const [label, value] of values) { const row = node('div'); row.append(node('dt', label), node('dd', value)); dl.append(row); }
  target.replaceChildren(dl);
}
export function table(id, caption, columns, rows, message = 'No records yet.') {
  const target = document.getElementById(id);
  if (!rows.length) { empty(target, message); return; }
  const result = node('table'), head = node('thead'), tr = node('tr'), body = node('tbody');
  result.append(node('caption', caption));
  for (const column of columns) { const th = node('th', column.label); th.scope = 'col'; tr.append(th); }
  head.append(tr);
  for (const row of rows) {
    const line = node('tr');
    for (const column of columns) {
      const cell = node('td', '', column.className || ''); const value = column.value(row);
      cell.append(value instanceof Node ? value : document.createTextNode(String(value ?? '—'))); line.append(cell);
    }
    body.append(line);
  }
  result.append(head, body); target.replaceChildren(result);
}
export function feedback(message, kind = 'success') {
  const element = $('#feedback'); element.hidden = false; element.dataset.kind = kind; element.textContent = message;
  if (kind === 'error') element.setAttribute('role', 'alert'); else element.setAttribute('role', 'status');
}
export function signed(value, currency = true) {
  const element = node('span', `${Number(value) > 0 ? '+' : ''}${currency ? money(value) : percent(value)}`, Number(value) < 0 ? 'negative mono' : Number(value) > 0 ? 'positive mono' : 'mono');
  return element;
}
export function shortDetail(value, length = 150) {
  const raw = typeof value === 'string' ? value : JSON.stringify(value);
  return raw && raw.length > length ? raw.slice(0, length) + '…' : raw || '—';
}
