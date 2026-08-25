import {cameras, json} from './_data.js';
export function GET(request) {
  const locationId = Number(new URL(request.url).searchParams.get('location_id') || 0);
  return json(locationId ? cameras.filter((item) => item.location_id === locationId) : cameras);
}

