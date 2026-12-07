import test from 'node:test';
import assert from 'node:assert/strict';

test('charts helper renders accessible SVG bar, donut, and line charts with title, desc, and labels', async () => {
  const {renderBarChart, renderDonutChart, renderLineChart} = await import('../../app/static/js/ui/charts.js');
  
  const items = [
    {key: 'Rule 1001', count: 10, displayPercentage: 50.0},
    {key: 'Rule 2002', count: 6, displayPercentage: 30.0},
  ];
  const barSvg = renderBarChart({items, otherCount: 4, otherPercentage: 20.0, total: 20, metric: 'alerts'});
  assert.match(barSvg, /<svg/);
  assert.match(barSvg, /role="img"/);
  assert.match(barSvg, /<title>/);
  assert.match(barSvg, /<desc>/);
  assert.match(barSvg, /data-chart-key="Rule 1001"/);
  assert.match(barSvg, /10 alert/);
  assert.match(barSvg, /50%/);

  const donutSvg = renderDonutChart({items, otherCount: 4, otherPercentage: 20.0, total: 20, metric: 'alerts'});
  assert.match(donutSvg, /<svg/);
  assert.match(donutSvg, /role="img"/);
  assert.match(donutSvg, /class="donut-slice"/);
  assert.match(donutSvg, /data-chart-key="Rule 1001"/);

  const timeSeries = [
    {bucket: '2026-01-01T10:00:00Z', total: 10, series: {'Rule 1001': 8, 'Lainnya': 2}},
    {bucket: '2026-01-01T11:00:00Z', total: 10, series: {'Rule 1001': 2, 'Lainnya': 8}},
  ];
  const lineSvg = renderLineChart({timeSeries, topKeys: ['Rule 1001'], metric: 'alerts'});
  assert.match(lineSvg, /<svg/);
  assert.match(lineSvg, /class="line-series"/);
  assert.match(lineSvg, /class="line-point"/);
});

test('charts helper renders stacked bar chart with secondary distribution and legend', async () => {
  const {renderBarChart} = await import('../../app/static/js/ui/charts.js');
  const items = [
    {key: 'Rule 1001', count: 10, displayPercentage: 100.0},
  ];
  const secondaryDistribution = {
    'Rule 1001': [
      {key: '400', count: 7},
      {key: '200', count: 3},
    ],
  };
  const svg = renderBarChart({
    items,
    total: 10,
    metric: 'alerts',
    secondaryDistribution,
    secondaryLabel: 'HTTP status',
  });
  assert.match(svg, /class="chart-secondary-legend"/);
  assert.match(svg, /HTTP status/);
  assert.match(svg, /400/);
  assert.match(svg, /200/);
});

test('P2 regression: donut 100% single-slice ring, raw label truncation before esc, consistent secColorMap', async () => {
  const {renderBarChart, renderDonutChart} = await import('../../app/static/js/ui/charts.js');

  const single = [{key: 'OnlyOne', count: 10, displayPercentage: 100}];
  const donutSvg = renderDonutChart({items: single, total: 10, metric: 'alerts'});
  assert.match(donutSvg, /M \d+ [\d.]+ A \d+ \d+ 0 1 1/);

  const longAmpKey = 'GET /search?a=1&b=2&c=3&d=4&e=5&f=6&g=7&h=8&i=9&j=10';
  const barSvg = renderBarChart({items: [{key: longAmpKey, count: 5, displayPercentage: 100}], total: 5});
  assert.doesNotMatch(barSvg, /&amp;amp;/);
  assert.match(barSvg, /…<\/text>/);

  const stackedSvg = renderBarChart({
    items: [
      {key: 'Rule A', count: 10, displayPercentage: 50},
      {key: 'Rule B', count: 10, displayPercentage: 50},
    ],
    total: 20,
    secondaryDistribution: {
      'Rule A': [{key: 'alpha', count: 8}, {key: 'beta', count: 2}],
      'Rule B': [{key: 'beta', count: 9}, {key: 'alpha', count: 1}],
    },
  });
  const legendBeta = stackedSvg.match(/data-secondary-legend-key="beta"[\s\S]*?background:([^;"]+)/)?.[1];
  const rectBetaMatches = [...stackedSvg.matchAll(/fill="([^"]+)"[^>]*data-primary-key="Rule B"[^>]*data-secondary-key="beta"/g)].map(m => m[1]);
  assert.ok(legendBeta && rectBetaMatches.length === 1);
  assert.equal(rectBetaMatches[0], legendBeta);
});
