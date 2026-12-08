// n8n Code node: Run Once for All Items。此檔與 workflow 中的 jsCode 相同。
const body = $input.first().json.body;
function error(message) {
  return [{json: {status: 400, error: message}}];
}
if (!body || body.simulated !== true || !Array.isArray(body.orders) ||
    typeof body.generated_at !== 'string' || Number.isNaN(Date.parse(body.generated_at))) {
  return error('需要 simulated=true、generated_at 與 orders 陣列');
}
const required = ['platform', 'shop', 'order_id', 'package_id', 'logistics', 'category', 'reason', 'next_step', 'internal_status'];
const groups = new Map();
const seen = new Set();
for (const row of body.orders) {
  if (!row || required.some(k => typeof row[k] !== 'string' || !row[k].trim()) ||
      !row.order_id.startsWith('DEMO-') || !['待確認', '處理中'].includes(row.internal_status) ||
      typeof row.deadline !== 'string' || (row.deadline && Number.isNaN(Date.parse(row.deadline))) || typeof row.note !== 'string') {
    return error('訂單必要欄位、模擬編號、時間或交班狀態不正確');
  }
  const id = JSON.stringify([row.platform, row.shop, row.order_id, row.package_id]);
  if (seen.has(id)) return error('重複包裹識別碼');
  seen.add(id);
  const key = JSON.stringify([row.shop, row.category]);
  if (!groups.has(key)) groups.set(key, {shop: row.shop, category: row.category, count: 0, orders: []});
  // 白名單輸出，避免其他來源欄位流出。
  const safe = Object.fromEntries([...required, 'deadline', 'effective_deadline', 'note'].map(k => [k, row[k] || '']));
  groups.get(key).orders.push(safe);
  groups.get(key).count++;
}
const generated = new Date(Date.now() + 8 * 3600000).toISOString().replace('Z', '+08:00');
return [{json: {status: 200, count: body.orders.length, groups: [...groups.values()], generated_at: generated}}];
