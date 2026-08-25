export function GET(request) {
  const locationId = Number(new URL(request.url).searchParams.get('location_id') || 1);
  const now = new Date();
  const rows = ['occurred_at,event_type,value,zone'];
  for (let index = 0; index < 48; index += 1) {
    const time = new Date(now.getTime() - index * 1800000).toISOString();
    rows.push(`${time},${index % 3 === 0 ? 'exit' : 'entry'},1,Entrance`);
  }
  return new Response(`\uFEFF${rows.join('\n')}`, {headers: {'Content-Type': 'text/csv; charset=utf-8', 'Content-Disposition': `attachment; filename="traffic-location-${locationId}.csv"`}});
}

