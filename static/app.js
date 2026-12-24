'use strict';

const state = { locations: [], relationships: [], insights: null, activeView: 'overview', editingLocationId: null };
const $ = (selector, root = document) => root.querySelector(selector);
const $$ = (selector, root = document) => Array.from(root.querySelectorAll(selector));
const svgNS = 'http://www.w3.org/2000/svg';

function element(tag, className, text) {
  const node = document.createElement(tag);
  if (className) node.className = className;
  if (text !== undefined && text !== null) node.textContent = String(text);
  return node;
}

async function api(path, options = {}) {
  const response = await fetch(path, {
    ...options,
    headers: { ...(options.body ? { 'Content-Type': 'application/json' } : {}), ...(options.headers || {}) },
  });
  const contentType = response.headers.get('Content-Type') || '';
  const payload = contentType.includes('application/json') ? await response.json() : await response.text();
  if (!response.ok) throw new Error(payload && payload.error ? payload.error : `Request failed (${response.status})`);
  return payload;
}

function toast(message, type = 'success') {
  const region = $('#toast-region');
  const item = element('div', `toast${type === 'error' ? ' error' : ''}`, message);
  region.append(item);
  window.setTimeout(() => item.remove(), 3600);
}

function locationName(id) {
  return state.locations.find(location => location.id === id)?.name || 'Unknown location';
}

function setView(view) {
  if (!['overview', 'locations', 'relationships', 'insights'].includes(view)) return;
  state.activeView = view;
  $$('.page-view').forEach(section => section.classList.toggle('active', section.id === `view-${view}`));
  $$('.nav-item').forEach(button => button.classList.toggle('active', button.dataset.view === view));
  $('#breadcrumb-current').textContent = view.charAt(0).toUpperCase() + view.slice(1);
  if (view === 'locations') renderLocations();
  if (view === 'relationships') renderRelationships();
  if (view === 'insights') renderInsights();
}

function svgElement(tag, attributes = {}) {
  const node = document.createElementNS(svgNS, tag);
  Object.entries(attributes).forEach(([key, value]) => node.setAttribute(key, String(value)));
  return node;
}

function renderMap() {
  const links = $('#map-links');
  const markers = $('#map-markers');
  links.replaceChildren();
  markers.replaceChildren();
  const byId = new Map(state.locations.map(item => [item.id, item]));
  const point = location => ({ x: ((location.longitude + 180) / 360) * 960, y: ((90 - location.latitude) / 180) * 430 });

  state.relationships.forEach(relation => {
    const source = byId.get(relation.source_id);
    const target = byId.get(relation.target_id);
    if (!source || !target) return;
    const from = point(source);
    const to = point(target);
    const line = svgElement('path', { d: `M ${from.x} ${from.y} L ${to.x} ${to.y}`, class: 'map-link', 'stroke-width': 0.7 + relation.strength * 0.35 });
    links.append(line);
  });

  state.locations.forEach(location => {
    const coords = point(location);
    const group = svgElement('g');
    const halo = svgElement('circle', { cx: coords.x, cy: coords.y, r: 11, class: 'map-marker-halo' });
    const marker = svgElement('circle', { cx: coords.x, cy: coords.y, r: 4.5, class: 'map-marker', role: 'img', 'aria-label': `${location.name}, ${location.country || location.kind}` });
    const title = svgElement('title');
    title.textContent = `${location.name} · ${location.latitude.toFixed(3)}, ${location.longitude.toFixed(3)}`;
    marker.append(title);
    group.append(halo, marker);
    if (state.locations.length <= 14) {
      const label = svgElement('text', { x: coords.x + 8, y: coords.y - 8, class: 'map-marker-label' });
      label.textContent = location.name;
      group.append(label);
    }
    markers.append(group);
  });
  const empty = state.locations.length === 0;
  $('#map-empty').hidden = !empty;
  $('#map-caption').textContent = `${state.locations.length} ${state.locations.length === 1 ? 'location' : 'locations'} plotted · ${state.relationships.length} ${state.relationships.length === 1 ? 'relationship' : 'relationships'}`;
}

function renderSummary() {
  const data = state.insights || {};
  $('#metric-locations').textContent = data.location_count ?? state.locations.length;
  $('#metric-relationships').textContent = data.relationship_count ?? state.relationships.length;
  $('#metric-components').textContent = data.connected_components ?? 0;
  $('#metric-degree').textContent = Number(data.average_degree || 0).toFixed(2);
  $('#metric-density').textContent = `${(Number(data.network_density || 0) * 100).toFixed(1)}% density`;
  $('#nav-location-count').textContent = state.locations.length;
  $('#nav-relation-count').textContent = state.relationships.length;
  $('#network-link-count').textContent = state.relationships.length;
  $('#network-group-count').textContent = data.connected_components ?? 0;
  $('#last-updated').textContent = `Updated ${new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}`;
}

function renderRelationshipBreakdown() {
  const target = $('#relationship-breakdown');
  target.replaceChildren();
  const kinds = state.insights?.relationship_kinds || {};
  const entries = Object.entries(kinds).sort((a, b) => b[1] - a[1]);
  if (!entries.length) {
    target.append(element('div', 'empty-inline', 'Relationship types will appear here.'));
    return;
  }
  const maximum = Math.max(...entries.map(([, count]) => count), 1);
  entries.slice(0, 5).forEach(([kind, count]) => {
    const row = element('div', 'bar-row');
    row.append(element('span', '', kind.replaceAll('-', ' ')));
    const track = element('div', 'bar-track');
    const fill = element('div', 'bar-fill');
    fill.style.width = `${(count / maximum) * 100}%`;
    track.append(fill);
    row.append(track, element('span', '', count));
    target.append(row);
  });
}

function renderTopConnected(targetSelector, compact = false) {
  const target = $(targetSelector);
  target.replaceChildren();
  const rows = state.insights?.top_connected || [];
  if (!rows.length || rows.every(row => row.degree === 0)) {
    target.append(element('div', 'empty-inline', 'No connections recorded yet.'));
    return;
  }
  rows.slice(0, compact ? 3 : 5).forEach((row, index) => {
    if (compact) {
      const item = element('div', 'connected-item');
      item.append(element('span', 'connected-avatar', row.name.slice(0, 1).toUpperCase()));
      const title = element('div');
      title.append(element('strong', '', row.name), element('small', '', 'Direct connections'));
      item.append(title, element('span', 'connected-score', `${row.degree} links`));
      target.append(item);
    } else {
      const item = element('div', 'insight-row');
      item.append(element('span', '', `${index + 1}. ${row.name}`), element('span', '', `${row.degree} links`));
      target.append(item);
    }
  });
}

function renderRecent() {
  const target = $('#recent-locations');
  target.replaceChildren();
  const recent = [...state.locations].slice(-4).reverse();
  if (!recent.length) {
    target.append(element('div', 'empty-inline', 'Locations you add will appear here.'));
    return;
  }
  recent.forEach(location => {
    const row = element('div', 'recent-row');
    row.append(element('span', 'recent-symbol', '◎'));
    const details = element('div');
    details.append(element('strong', '', location.name), element('small', '', `${location.country || 'Country not specified'} · ${location.kind}`));
    row.append(details, element('time', '', `${location.latitude.toFixed(2)}, ${location.longitude.toFixed(2)}`));
    target.append(row);
  });
}

function renderLocations() {
  const target = $('#locations-table');
  target.replaceChildren();
  const search = ($('#location-search').value || $('#global-search').value).trim().toLocaleLowerCase();
  const kind = $('#location-kind-filter').value;
  const filtered = state.locations.filter(location => {
    const searchText = [location.name, location.country, location.kind, ...(location.tags || [])].join(' ').toLocaleLowerCase();
    return (!search || searchText.includes(search)) && (!kind || location.kind === kind);
  });
  $('#location-result-count').textContent = `${filtered.length} ${filtered.length === 1 ? 'location' : 'locations'}`;
  if (!filtered.length) {
    const row = element('tr');
    const cell = element('td', 'table-empty', state.locations.length ? 'No locations match these filters.' : 'No locations yet. Add one to begin.');
    cell.colSpan = 6;
    row.append(cell);
    target.append(row);
    return;
  }
  filtered.forEach(location => {
    const row = element('tr');
    const nameCell = element('td');
    const name = element('div', 'entity-name');
    name.append(element('i', 'entity-dot'), element('strong', '', location.name));
    nameCell.append(name);
    const typeCell = element('td');
    typeCell.append(element('span', 'type-pill', location.kind));
    const tagsCell = element('td');
    const tags = element('div', 'tag-list');
    (location.tags || []).slice(0, 3).forEach(tag => tags.append(element('span', 'tag', tag)));
    tagsCell.append(tags);
    const coordinatesCell = element('td', '', `${location.latitude.toFixed(4)}, ${location.longitude.toFixed(4)}`);
    const areaCell = element('td', '', location.country || '—');
    const actionsCell = element('td');
    const actions = element('div', 'row-actions');
    const edit = element('button', 'icon-button', 'Edit');
    edit.type = 'button'; edit.dataset.action = 'edit-location'; edit.dataset.id = location.id; edit.setAttribute('aria-label', `Edit ${location.name}`);
    const remove = element('button', 'icon-button', 'Delete');
    remove.type = 'button'; remove.dataset.action = 'delete-location'; remove.dataset.id = location.id; remove.setAttribute('aria-label', `Delete ${location.name}`);
    actions.append(edit, remove); actionsCell.append(actions);
    row.append(nameCell, typeCell, areaCell, coordinatesCell, tagsCell, actionsCell);
    target.append(row);
  });
}

function renderRelationships() {
  const target = $('#relationship-cards');
  target.replaceChildren();
  const kind = $('#relationship-kind-filter').value;
  const rows = state.relationships.filter(relation => !kind || relation.kind === kind);
  $('#relationship-result-count').textContent = `${rows.length} ${rows.length === 1 ? 'relationship' : 'relationships'}`;
  if (!rows.length) {
    const empty = element('div', 'panel empty-panel');
    empty.append(element('span', 'empty-globe', '⌘'), element('strong', '', state.relationships.length ? 'No matching relationships' : 'No relationships recorded'), element('span', '', 'Add at least two locations to connect them.'));
    target.append(empty);
    return;
  }
  rows.forEach(relation => {
    const card = element('article', 'relationship-card');
    const top = element('div', 'relation-top');
    top.append(element('span', 'relation-kind', relation.kind.replaceAll('-', ' ')));
    const remove = element('button', 'relation-delete', '×');
    remove.type = 'button'; remove.dataset.action = 'delete-relationship'; remove.dataset.id = relation.id; remove.setAttribute('aria-label', 'Delete relationship');
    top.append(remove);
    const endpoints = element('div', 'relation-endpoints');
    const from = element('div', 'relation-endpoint');
    from.append(element('strong', '', locationName(relation.source_id)), element('small', '', 'Source location'));
    const to = element('div', 'relation-endpoint');
    to.append(element('strong', '', locationName(relation.target_id)), element('small', '', 'Target location'));
    endpoints.append(from, element('div', 'relation-arrow', relation.directed ? '→' : '↔'), to);
    const meta = element('div', 'relation-meta');
    meta.append(element('span', '', relation.directed ? 'Directed' : 'Undirected'));
    const strength = element('span', 'strength-bars');
    for (let i = 1; i <= 5; i += 1) {
      const bar = element('i', i <= relation.strength ? 'active' : '');
      strength.append(bar);
    }
    meta.append(strength, element('span', '', `Strength ${relation.strength}/5`));
    card.append(top, endpoints, meta);
    if (relation.notes) card.append(element('p', 'relation-note', relation.notes));
    target.append(card);
  });
}

function renderInsights() {
  const data = state.insights || {};
  const metrics = $('#insight-metrics');
  metrics.replaceChildren();
  [
    ['Locations', data.location_count || 0],
    ['Relationships', data.relationship_count || 0],
    ['Connected groups', data.connected_components || 0],
    ['Network density', `${((data.network_density || 0) * 100).toFixed(1)}%`],
  ].forEach(([label, value]) => {
    const card = element('div', 'insight-metric');
    card.append(element('span', '', label), element('strong', '', value));
    metrics.append(card);
  });
  renderTopConnected('#insight-top-connected', false);
  const isolated = $('#insight-isolated');
  isolated.replaceChildren();
  const isolatedNames = data.isolated_locations || [];
  if (!isolatedNames.length) isolated.append(element('div', 'empty-inline', 'No isolated locations in this workspace.'));
  isolatedNames.forEach(name => {
    const row = element('div', 'insight-row');
    row.append(element('span', '', name), element('span', '', '0 links'));
    isolated.append(row);
  });
  const nearest = $('#nearest-pairs');
  nearest.replaceChildren();
  const pairs = data.nearest_pairs || [];
  if (!pairs.length) nearest.append(element('div', 'empty-inline', 'Add two or more locations to calculate geographic proximity.'));
  pairs.forEach(pair => {
    const row = element('div', 'nearest-row');
    row.append(element('strong', '', `${pair.source} ↔ ${pair.target}`), element('span', '', `${Number(pair.distance_km).toLocaleString()} km`));
    nearest.append(row);
  });
  if (data.nearest_pairs_note) nearest.append(element('p', 'panel-note', data.nearest_pairs_note));
}

function render() {
  renderSummary();
  renderMap();
  renderRelationshipBreakdown();
  renderTopConnected('#top-connected', true);
  renderRecent();
  if (state.activeView === 'locations') renderLocations();
  if (state.activeView === 'relationships') renderRelationships();
  if (state.activeView === 'insights') renderInsights();
}

async function refresh() {
  const [workspace, analysis] = await Promise.all([api('/api/workspace'), api('/api/insights')]);
  state.locations = workspace.locations;
  state.relationships = workspace.relationships;
  state.insights = analysis;
  render();
}

function openLocationDialog(location = null) {
  const form = $('#location-form');
  form.reset();
  state.editingLocationId = location?.id || null;
  $('#location-dialog-title').textContent = location ? 'Edit location' : 'Add location';
  form.elements.name.value = location?.name || '';
  form.elements.kind.value = location?.kind || 'city';
  form.elements.country.value = location?.country || '';
  form.elements.latitude.value = location?.latitude ?? '';
  form.elements.longitude.value = location?.longitude ?? '';
  form.elements.tags.value = (location?.tags || []).join(', ');
  form.elements.notes.value = location?.notes || '';
  $('#location-dialog').showModal();
  form.elements.name.focus();
}

function openRelationshipDialog() {
  if (state.locations.length < 2) {
    toast('Add at least two locations before creating a relationship.', 'error');
    setView('locations');
    return;
  }
  const source = $('#relationship-source');
  const target = $('#relationship-target');
  source.replaceChildren(); target.replaceChildren();
  state.locations.forEach(location => {
    source.add(new Option(location.name, location.id));
    target.add(new Option(location.name, location.id));
  });
  if (state.locations.length > 1) target.selectedIndex = 1;
  $('#relationship-form').reset();
  if (state.locations.length > 1) target.selectedIndex = 1;
  $('#relationship-dialog').showModal();
}

function formPayload(form) {
  const data = new FormData(form);
  return Object.fromEntries(data.entries());
}

async function submitLocation(event) {
  event.preventDefault();
  const form = event.currentTarget;
  const payload = formPayload(form);
  payload.latitude = Number(payload.latitude);
  payload.longitude = Number(payload.longitude);
  payload.tags = (payload.tags || '').split(',').map(tag => tag.trim()).filter(Boolean);
  const editing = state.editingLocationId;
  try {
    await api(editing ? `/api/locations/${encodeURIComponent(editing)}` : '/api/locations', { method: editing ? 'PUT' : 'POST', body: JSON.stringify(payload) });
    $('#location-dialog').close();
    await refresh();
    toast(editing ? 'Location updated.' : 'Location added.');
  } catch (error) { toast(error.message, 'error'); }
}

async function submitRelationship(event) {
  event.preventDefault();
  const payload = formPayload(event.currentTarget);
  payload.strength = Number(payload.strength);
  payload.directed = event.currentTarget.elements.directed.checked;
  try {
    await api('/api/relationships', { method: 'POST', body: JSON.stringify(payload) });
    $('#relationship-dialog').close();
    await refresh();
    toast('Relationship added.');
  } catch (error) { toast(error.message, 'error'); }
}

async function removeRecord(type, id) {
  const isLocation = type === 'location';
  const label = isLocation ? state.locations.find(item => item.id === id)?.name : 'this relationship';
  const confirmation = isLocation
    ? `Delete ${label || 'this location'}? Relationships attached to it will also be deleted.`
    : 'Delete this relationship?';
  if (!window.confirm(confirmation)) return;
  try {
    await api(`/api/${isLocation ? 'locations' : 'relationships'}/${encodeURIComponent(id)}`, { method: 'DELETE' });
    await refresh();
    toast(isLocation ? 'Location and attached relationships deleted.' : 'Relationship deleted.');
  } catch (error) { toast(error.message, 'error'); }
}

async function exportWorkspace() {
  try {
    const payload = await api('/api/export');
    const blob = new Blob([JSON.stringify(payload, null, 2)], { type: 'application/json' });
    const url = URL.createObjectURL(blob);
    const anchor = element('a');
    anchor.href = url;
    anchor.download = `gris-workspace-${new Date().toISOString().slice(0, 10)}.json`;
    document.body.append(anchor); anchor.click(); anchor.remove(); URL.revokeObjectURL(url);
    toast('Workspace export downloaded.');
  } catch (error) { toast(error.message, 'error'); }
}

async function loadDemo() {
  if (state.locations.length && !window.confirm('Load the illustrative sample workspace? This replaces the current workspace. Export your data first to keep a copy.')) return;
  try {
    await api('/api/demo', { method: 'POST', body: '{}' });
    await refresh();
    toast('Illustrative sample workspace loaded.');
  } catch (error) { toast(error.message, 'error'); }
}

function wireEvents() {
  $$('.nav-item').forEach(button => button.addEventListener('click', () => setView(button.dataset.view)));
  $$('[data-navigate]').forEach(button => button.addEventListener('click', () => setView(button.dataset.navigate)));
  $$('.text-button[data-navigate]').forEach(button => button.addEventListener('click', () => setView(button.dataset.navigate)));
  $('#add-location-button').addEventListener('click', () => openLocationDialog());
  $('#locations-add-button').addEventListener('click', () => openLocationDialog());
  $('#quick-add-location').addEventListener('click', () => openLocationDialog());
  $('#quick-add-relationship').addEventListener('click', openRelationshipDialog);
  $('#relationships-add-button').addEventListener('click', openRelationshipDialog);
  $('#load-demo-button').addEventListener('click', loadDemo);
  $('#export-button').addEventListener('click', exportWorkspace);
  $('#insights-export-button').addEventListener('click', exportWorkspace);
  $('#location-form').addEventListener('submit', submitLocation);
  $('#relationship-form').addEventListener('submit', submitRelationship);
  $('#location-search').addEventListener('input', renderLocations);
  $('#global-search').addEventListener('input', () => { if (state.activeView !== 'locations') setView('locations'); $('#location-search').value = $('#global-search').value; renderLocations(); });
  $('#location-kind-filter').addEventListener('change', renderLocations);
  $('#relationship-kind-filter').addEventListener('change', renderRelationships);
  $('#import-button').addEventListener('click', () => $('#import-file').click());
  $('#import-file').addEventListener('change', async event => {
    const file = event.target.files?.[0];
    event.target.value = '';
    if (!file) return;
    if (file.size > 1_000_000) { toast('Import file must be 1 MB or smaller.', 'error'); return; }
    try {
      const payload = JSON.parse(await file.text());
      if (!window.confirm('Importing replaces the current workspace. Export your data first if you need a backup. Continue?')) return;
      await api('/api/import', { method: 'POST', body: JSON.stringify(payload) });
      await refresh();
      toast('Workspace imported successfully.');
    } catch (error) { toast(error.message || 'The selected file is not valid JSON.', 'error'); }
  });
  $$('[data-close]').forEach(button => button.addEventListener('click', () => $(`#${button.dataset.close}`).close()));
  document.body.addEventListener('click', event => {
    const button = event.target.closest('[data-action]');
    if (!button) return;
    if (button.dataset.action === 'edit-location') {
      const location = state.locations.find(item => item.id === button.dataset.id);
      if (location) openLocationDialog(location);
    }
    if (button.dataset.action === 'delete-location') removeRecord('location', button.dataset.id);
    if (button.dataset.action === 'delete-relationship') removeRecord('relationship', button.dataset.id);
  });
  document.addEventListener('keydown', event => {
    if (event.key === '/' && !['INPUT', 'TEXTAREA', 'SELECT'].includes(document.activeElement.tagName)) {
      event.preventDefault(); $('#global-search').focus();
    }
    if (event.key === 'Escape') $$('.modal[open]').forEach(dialog => dialog.close());
  });
}

async function init() {
  wireEvents();
  try { await refresh(); }
  catch (error) { toast(`Could not load the workspace: ${error.message}`, 'error'); }
}

document.addEventListener('DOMContentLoaded', init);
