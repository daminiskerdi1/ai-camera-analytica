import {dashboardData, json} from './_data.js';
export function GET(request) {
  const params = new URL(request.url).searchParams;
  const locationId = Math.max(1, Number(params.get('location_id') || 1));
  const days = Math.min(30, Math.max(1, Number(params.get('days') || 1)));
  return json(dashboardData(locationId, days));
}

