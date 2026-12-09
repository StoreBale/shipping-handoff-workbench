// 僅彙整 Python 已確認的模擬平台狀態，不推算實體物流交接。
const p = $json.body ?? $json;
const states = ['READY_TO_SHIP','PROCESSED','SHIPPED','COMPLETED','UNPAID','CANCELLED'];
const fail = message => [{json: {status: 400, error: message}}];
if (p.simulated !== true || !Array.isArray(p.orders) || !p.report_date || !p.generated_at || !p.activity)
  return fail('simulation, dates, orders and activity are required');
if (Object.keys(p.activity).sort().join(',') !== 'arranged_packages,sync_runs' ||
    Object.values(p.activity).some(v => !Number.isInteger(v) || v < 0)) return fail('invalid activity');
const seen = new Set();
const groups = new Map();
for (const r of p.orders) {
  if (!r || ['platform','shop','order_id','package_id'].some(k => typeof r[k] !== 'string' || !r[k]) ||
      !r.order_id.startsWith('DEMO-') || !states.includes(r.workflow_state) || typeof r.label_available !== 'boolean')
    return fail('invalid simulated package');
  const key = JSON.stringify([r.platform,r.shop,r.order_id,r.package_id]);
  if (seen.has(key)) return fail('duplicate package');
  seen.add(key);
  if (!groups.has(r.shop)) groups.set(r.shop, {shop:r.shop, order_ids:new Set(), package_count:0,
    states:Object.fromEntries(states.map(s => [s,0])),label_count:0});
  const g=groups.get(r.shop);
  g.order_ids.add(JSON.stringify([r.platform,r.order_id]));
  g.package_count++;g.states[r.workflow_state]++;g.label_count += Number(r.label_available);
}
const output=[...groups.values()].map(({order_ids,...g})=>({...g,order_count:order_ids.size})).sort((a,b)=>a.shop.localeCompare(b.shop,'zh-TW'));
return [{json:{status:200,simulated:true,report_date:p.report_date,generated_at:new Date().toISOString(),
  order_count:output.reduce((n,g)=>n+g.order_count,0),package_count:p.orders.length,
  groups:output,activity:p.activity,orders:p.orders}}];
