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
function options(id, labels) {
  byId(id).replaceChildren(...labels.map(text => new Option(text, text)));
}


options('product', Object.keys(data.neighbors));
function render() {
  const vector = ['days','orders','spend'].map((key, i) =>
    (Math.log1p(number(key)) - data.means[i]) / data.scales[i]);
  const distances = data.centers.map(center =>
    Math.hypot(...center.map((v, i) => v - vector[i])));
  const segment = distances.indexOf(Math.min(...distances));
  const labels = ['High-value', 'Regular', 'Occasional', 'At-risk'];
  row('Closest segment', labels[segment]);
  row('Distance to centre', distances[segment].toFixed(2));
  note('The segment uses recency, frequency and monetary value. Product matches below use shared customers independently of this profile.');
  note('Often purchased by buyers of ' + value('product'));
  for (const [name, score] of data.neighbors[value('product')]) row(name, score.toFixed(3));
}

function refresh() {
  results.replaceChildren();
  try {
    render();
  } catch (error) {
    results.replaceChildren();
    note('Unable to calculate results. Check the fields and reload the page.');
    console.error(error);
  }
}
byId('controls').addEventListener('submit', event => {
  event.preventDefault();
  refresh();
  if (window.innerWidth <= 760) results.parentElement.scrollIntoView({block: 'nearest'});
});
refresh();
