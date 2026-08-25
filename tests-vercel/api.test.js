import test from 'node:test';
import assert from 'node:assert/strict';
import {GET as getDashboard} from '../api/dashboard.js';
import {GET as getLocations} from '../api/locations.js';

test('dashboard function returns usable KPI data', async () => {
  const response = getDashboard(new Request('https://example.test/api/dashboard?location_id=1&days=7'));
  const body = await response.json();
  assert.equal(response.status, 200);
  assert.ok(body.kpis.visitors > 0);
  assert.ok(body.hourly.length > 0);
});

test('locations function exposes all demo locations', async () => {
  const response = getLocations();
  const body = await response.json();
  assert.equal(body.length, 3);
  assert.equal(body[0].name, 'Blloku Flagship');
});

