import {json, reportRows} from './_data.js';
export function GET(request) { return json(reportRows(Number(new URL(request.url).searchParams.get('location_id') || 1))); }

