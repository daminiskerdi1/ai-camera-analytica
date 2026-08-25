import {json} from './_data.js';
export function POST(request) { return json({updated: true, demo: true, id: Number(new URL(request.url).searchParams.get('id') || 0)}); }

