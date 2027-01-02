'use strict';
const byId = id => document.getElementById(id);
const value = id => byId(id).value;
const number = id => Number(value(id));
const results = byId('results');

function row(name, metric) {
  const item = document.createElement('div');
  item.className = 'row';
  const label = document.createElement('span');
  const score = document.createElement('b');
  label.textContent = name;
  score.textContent = metric;
  item.append(label, score);
  results.append(item);
}
function note(text) {
  const item = document.createElement('div');
  item.className = 'note';
  item.textContent = text;
  results.append(item);
}
const api = location.hostname === 'ishank2301.github.io' ? 'https://ishank-shopper-spectrum.vercel.app' : '';
const button = document.querySelector('#controls button');
const product = byId('product');

let releaseId;
async function load() {
  try {
    const res = await fetch(api + '/api/catalog');
    if (!res.ok) throw new Error();
    const catalog = await res.json();
    releaseId = catalog.release;
    product.replaceChildren(...catalog.products.map(p => new Option(p.name, p.id)));
    product.selectedIndex = 0;
    byId('summary').textContent = catalog.profiles.toLocaleString() + ' training profiles from ' +
      catalog.start + ' to ' + catalog.end + '.';
    button.disabled = false;
    results.textContent = 'Choose a product and enter your order history to begin.';
  } catch {
    results.textContent = 'The catalog is unavailable. Refresh this page to try again.';
  }
}

byId('controls').addEventListener('submit', async event => {
  event.preventDefault();
  button.disabled = true;
  results.textContent = 'Comparing…';
  const name = product.selectedOptions[0].textContent;
  const payload = Object.fromEntries(['days','orders','spend','product'].map(id => [id, number(id)]));
  try {
    payload.release = releaseId;
    const res = await fetch(api + '/api/analyse', {
      method: 'POST', headers: {'Content-Type':'application/json'}, body: JSON.stringify(payload)
    });
    if (res.status === 404 || res.status === 409) {
      await load();
      if (product.options.length) note('The catalog changed. Select your product again.');
      return;
    }
    if (!res.ok) throw new Error();
    const result = await res.json();
    if (result.release !== releaseId) throw new Error();
    results.replaceChildren();
    row('Closest segment', result.segment);
    row('Distance to centre', result.distance.toFixed(2));
    note('Segments use order recency, frequency and spend. Product matches use the cosine similarity of buyer groups.');
    if (!result.matches.length) { note('No related products met the minimum buyer threshold. Choose another item.'); return; }
    note('Also purchased by buyers of ' + name);
    for (const match of result.matches) row(match.name, match.score.toFixed(3));
  } catch {
    results.textContent = 'We could not compare these values. Check the entries and try again.';
  } finally {
    button.disabled = false;
  }
});
load();
