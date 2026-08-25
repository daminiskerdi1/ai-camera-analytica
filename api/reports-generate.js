import {json} from './_data.js';
export async function POST(request) {
  const body = await request.json().catch(() => ({}));
  return json({created: true, demo: true, report_id: Date.now(), location_id: Number(body.location_id || 1)}, 201);
}

