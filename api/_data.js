export const locations = [
  {id: 1, organization_id: 1, name: 'Blloku Flagship', city: 'Tiranë', business_type: 'Restaurant', capacity: 140, cameras: 4, cameras_online: 3},
  {id: 2, organization_id: 1, name: 'Durrës Seaside', city: 'Durrës', business_type: 'Beach Bar', capacity: 220, cameras: 2, cameras_online: 2},
  {id: 3, organization_id: 1, name: 'Korçë Center', city: 'Korçë', business_type: 'Café', capacity: 85, cameras: 1, cameras_online: 1}
];

export const cameras = [
  {id: 1, location_id: 1, location_name: 'Blloku Flagship', name: 'Entrance Camera', role: 'entrance', status: 'online', edge_node: 'Edge-TIR-01'},
  {id: 2, location_id: 1, location_name: 'Blloku Flagship', name: 'Main Floor Camera', role: 'zone', status: 'online', edge_node: 'Edge-TIR-01'},
  {id: 3, location_id: 1, location_name: 'Blloku Flagship', name: 'Terrace Camera', role: 'zone', status: 'online', edge_node: 'Edge-TIR-01'},
  {id: 4, location_id: 1, location_name: 'Blloku Flagship', name: 'Checkout Camera', role: 'occupancy', status: 'offline', edge_node: 'Edge-TIR-01'},
  {id: 5, location_id: 2, location_name: 'Durrës Seaside', name: 'Beach Entrance', role: 'entrance', status: 'online', edge_node: 'Edge-DR-01'},
  {id: 6, location_id: 2, location_name: 'Durrës Seaside', name: 'Deck Area', role: 'zone', status: 'online', edge_node: 'Edge-DR-01'},
  {id: 7, location_id: 3, location_name: 'Korçë Center', name: 'Café Entrance', role: 'entrance', status: 'online', edge_node: 'Edge-KO-01'}
].map((camera) => ({...camera, last_seen: camera.status === 'online' ? new Date().toISOString() : new Date(Date.now() - 7200000).toISOString()}));

export const alerts = [
  {id: 1, location_id: 1, location_name: 'Blloku Flagship', severity: 'high', alert_type: 'camera_offline', message: 'Checkout Camera has been offline for 2 hours.', status: 'open', created_at: new Date().toISOString()},
  {id: 2, location_id: 2, location_name: 'Durrës Seaside', severity: 'medium', alert_type: 'traffic_increase', message: 'Traffic is 41% higher than the usual Tuesday baseline.', status: 'open', created_at: new Date().toISOString()},
  {id: 3, location_id: 3, location_name: 'Korçë Center', severity: 'medium', alert_type: 'edge_warning', message: 'Edge node connectivity is unstable.', status: 'open', created_at: new Date().toISOString()}
];

export function reportRows(locationId = 1) {
  const now = new Date();
  return ['Daily', 'Weekly', 'Monthly'].map((reportType, index) => ({
    id: index + 1,
    location_id: locationId,
    location_name: locations.find((item) => item.id === locationId)?.name || 'Location',
    report_type: reportType,
    period_start: new Date(now.getTime() - [1, 7, 30][index] * 86400000).toISOString(),
    period_end: now.toISOString(),
    status: 'ready',
    created_at: now.toISOString()
  }));
}

function curve(hour, base) {
  const evening = Math.exp(-Math.pow(hour - 20, 2) / 10);
  const lunch = 0.55 * Math.exp(-Math.pow(hour - 13, 2) / 7);
  return Math.max(1, Math.round(base * (0.35 + evening + lunch)));
}

export function dashboardData(locationId = 1, days = 1) {
  const base = {1: 21, 2: 28, 3: 12}[locationId] || 18;
  const hourly = Array.from({length: 16}, (_, index) => {
    const hour = index + 8;
    return {hour: String(hour).padStart(2, '0'), visitors: curve(hour, base) * Math.min(days, 7)};
  });
  const now = new Date();
  const daily = Array.from({length: 7}, (_, index) => {
    const date = new Date(now.getTime() - (6 - index) * 86400000);
    const weeklyFactor = [0.92, 0.98, 1.04, 1.08, 1.2, 1.3, 0.88][date.getDay()];
    return {day: date.toISOString().slice(0, 10), visitors: Math.round(base * 13.2 * weeklyFactor)};
  });
  const dayVisitors = hourly.reduce((sum, item) => sum + item.visitors, 0);
  const peak = hourly.reduce((best, item) => item.visitors > best.visitors ? item : best, hourly[0]);
  const cameraSet = cameras.filter((item) => item.location_id === locationId);
  return {
    period: {days, start: new Date(now.getTime() - days * 86400000).toISOString(), end: now.toISOString()},
    kpis: {
      visitors: days === 1 ? dayVisitors : daily.reduce((sum, item) => sum + item.visitors, 0),
      visitor_change: locationId === 2 ? 14.2 : 11.3,
      peak_hour: `${peak.hour}:00`,
      avg_dwell: locationId === 2 ? 68.4 : locationId === 3 ? 46.8 : 53,
      occupancy_peak: Math.round(base * 3.9)
    },
    hourly,
    daily,
    zones: [{zone: locationId === 2 ? 'Deck' : locationId === 3 ? 'Main Café' : 'Main Floor', dwell: locationId === 2 ? 68.4 : locationId === 3 ? 46.8 : 53}],
    camera_health: {online: cameraSet.filter((item) => item.status === 'online').length, total: cameraSet.length}
  };
}

export function json(data, status = 200) {
  return Response.json(data, {status, headers: {'Cache-Control': 'no-store'}});
}

