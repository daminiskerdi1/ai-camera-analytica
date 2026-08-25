import {json} from './_data.js';
export async function POST(request) {
  const body = await request.json().catch(() => ({}));
  if (!body.name || !body.company || !body.email) return json({error: 'name, company and email are required'}, 400);
  return json({submitted: true, demo: true, message: 'Demo request validated. Connect a production database before launch.'}, 201);
}

