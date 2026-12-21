import { readFile } from 'node:fs/promises';

const manifest = JSON.parse(await readFile(new URL('./manifest.json', import.meta.url), 'utf8'));

function sourcePart(raw) {
  const lines = raw.trim().split('\n');
  if (lines[0].startsWith('```') && lines.at(-1).trim() === '```' &&
      /^```[A-Za-z0-9_+.-]*$/.test(lines[0])) {
    return { source: lines.slice(1, -1).join('\n'), rawFormat: false, wholeFence: true };
  }
  return { source: raw.trim(), rawFormat: !raw.trimStart().startsWith('```'), wholeFence: false };
}

const importSource = async (source) => import(`data:text/javascript;base64,${Buffer.from(source).toString('base64')}`);
const finite = (point) => Number.isFinite(point?.x) && Number.isFinite(point?.z);
const cross = (a, b, c) => (b.x - a.x) * (c.z - a.z) - (b.z - a.z) * (c.x - a.x);

function selfIntersects(points) {
  const n = points.length;
  for (let i = 0; i < n; i++) {
    const a = points[i]; const b = points[(i + 1) % n];
    for (let j = i + 2; j < n; j++) {
      if (i === 0 && j === n - 1) continue;
      const c = points[j]; const d = points[(j + 1) % n];
      if (cross(a, b, c) * cross(a, b, d) < -1e-9 &&
          cross(c, d, a) * cross(c, d, b) < -1e-9) return true;
    }
  }
  return false;
}

export async function checkTrack(rawParts) {
  const parts = rawParts.map(sourcePart);
  const checks = { raw_format: parts.every((part) => part.rawFormat),
    no_imports: parts.every((part) => !/^\s*import\s/m.test(part.source)) };
  try {
    const module = await importSource(parts.map((part) => part.source).join('\n\n'));
    checks.exports = Object.keys(module).sort().join(',') === 'makeTrackSamples,nearestTrackPoint';
    const samples = module.makeTrackSamples(240);
    checks.count = Array.isArray(samples) && samples.length === 240;
    checks.finite = checks.count && samples.every(finite);
    if (!checks.finite) return checks;
    checks.distinct = samples.every((point, index) =>
      Math.hypot(point.x - samples[(index + 1) % samples.length].x,
        point.z - samples[(index + 1) % samples.length].z) > 0.001);
    checks.no_self_intersection = !selfIntersects(samples);
    checks.closed_spacing = Math.hypot(samples[0].x - samples.at(-1).x,
      samples[0].z - samples.at(-1).z) < 2.5 * Math.hypot(samples[0].x - samples[1].x,
      samples[0].z - samples[1].z);
    const probes = [samples[0], samples[60], samples[120], samples[180],
      { x: (samples[0].x + samples[1].x) / 2, z: (samples[0].z + samples[1].z) / 2 },
      { x: 0, z: 0 }];
    checks.queries = probes.every((point, index) => {
      const near = module.nearestTrackPoint(samples, point.x, point.z);
      return finite(near) && ['tangentX', 'tangentZ', 'distance', 'progress', 'index']
        .every((key) => Number.isFinite(near[key])) &&
        Math.abs(Math.hypot(near.tangentX, near.tangentZ) - 1) < 0.001 &&
        near.distance >= 0 && near.progress >= 0 && near.progress < 1 &&
        Number.isInteger(near.index) && near.index >= 0 && near.index < samples.length &&
        (index === 5 || near.distance < 0.001);
    });
  } catch (error) {
    checks.execution_error = error.name;
  }
  return checks;
}

function referencePriceOrder(lines, shipping = 0, taxRate = 0.2) {
  const round = (value) => Math.round(value * 100) / 100;
  const amounts = lines.map((line) => {
    const quantity = Math.max(0, Math.trunc(line.quantity));
    const unit = Number(line.price);
    let amount = round(unit * quantity);
    if (line.discount) amount = round(amount * (1 - line.discount));
    return amount;
  });
  const subtotal = round(amounts.reduce((sum, amount) => sum + amount, 0));
  const chargedShipping = subtotal >= 100 ? 0 : round(shipping);
  const tax = round((subtotal + chargedShipping) * taxRate);
  return { subtotal, shipping: chargedShipping, tax, total: round(subtotal + chargedShipping + tax) };
}

export async function checkRefactor(raw) {
  const part = sourcePart(raw);
  const checks = { raw_format: part.rawFormat, no_imports: !/^\s*import\s/m.test(part.source) };
  checks.named_helper = /function\s+(?!priceOrder\b)[A-Za-z_$][\w$]*\s*\(/.test(part.source) ||
    /(?:const|let)\s+(?!round\b)(?!priceOrder\b)[A-Za-z_$][\w$]*\s*=\s*(?:\([^)]*\)|[A-Za-z_$][\w$]*)\s*=>/.test(part.source);
  try {
    const module = await importSource(part.source);
    checks.exports = Object.keys(module).join(',') === 'priceOrder';
    const cases = [
      [[], 0, 0.2], [[], 3.345, 0.2],
      [[{ quantity: 2.8, price: '12.49', discount: 0.1 }], 4.3, 0.18],
      [[{ quantity: -2, price: 5 }, { quantity: 3, price: 33.333 }], 11, 0.2],
      [[{ quantity: 1, price: 99.99 }, { quantity: 1, price: 0.02 }], 7, 0.2],
      [[{ quantity: 1, price: 100 }], 7, 0],
      [[{ quantity: 5, price: 0.11, discount: 0.25 }, { quantity: 2, price: 1.01 }], 2.99, 0.07],
    ];
    checks.behavior = cases.every((args) =>
      JSON.stringify(module.priceOrder(...structuredClone(args))) ===
      JSON.stringify(referencePriceOrder(...structuredClone(args))));
  } catch (error) {
    checks.execution_error = error.name;
  }
  return checks;
}

if (process.argv[1] && import.meta.url.endsWith(process.argv[1])) {
  if (process.argv[2] === '--self-test') {
    const goodTrack = [
      'export function makeTrackSamples(count=240){return Array.from({length:count},(_,i)=>({x:80*Math.cos(2*Math.PI*i/count),z:50*Math.sin(2*Math.PI*i/count)}));}',
      'export function nearestTrackPoint(samples,x,z){let best=null;for(let i=0;i<samples.length;i++){const a=samples[i],b=samples[(i+1)%samples.length],dx=b.x-a.x,dz=b.z-a.z,l=dx*dx+dz*dz,t=Math.max(0,Math.min(1,((x-a.x)*dx+(z-a.z)*dz)/l)),px=a.x+t*dx,pz=a.z+t*dz,distance=Math.hypot(x-px,z-pz);if(!best||distance<best.distance)best={x:px,z:pz,tangentX:dx/Math.sqrt(l),tangentZ:dz/Math.sqrt(l),distance,progress:(i+t)/samples.length%1,index:i};}return best;}',
    ];
    const track = await checkTrack(goodTrack);
    const bad = await checkTrack(['export function makeTrackSamples(){return [];}', goodTrack[1]]);
    const refactor = await checkRefactor('function lineAmount(line,round){let amount=round(Number(line.price)*Math.max(0,Math.trunc(line.quantity)));if(line.discount)amount=round(amount*(1-line.discount));return amount;}\nexport function priceOrder(lines,shipping=0,taxRate=0.2){const round=value=>Math.round(value*100)/100;const subtotal=round(lines.map(line=>lineAmount(line,round)).reduce((sum,amount)=>sum+amount,0));const chargedShipping=subtotal>=100?0:round(shipping);const tax=round((subtotal+chargedShipping)*taxRate);return{subtotal,shipping:chargedShipping,tax,total:round(subtotal+chargedShipping+tax)};}');
    console.log(JSON.stringify({ selfTest: Object.values(track).every(Boolean) &&
      !Object.values(bad).every(Boolean) && Object.values(refactor).every(Boolean), track, bad, refactor }));
  } else {
    const directory = process.argv[2];
    if (!directory) throw new Error('Expected artifact directory');
    const results = [];
    for (let repetition = 0; repetition < manifest.repetitions; repetition++) {
      for (const arm of manifest.runOrder[repetition]) {
        const base = `${directory}/rep${repetition}/${arm}`;
        const tasks = arm.startsWith('split_') ? ['samples', 'nearest'] : [
          arm.startsWith('broad_') ? 'track_math' : 'extract_order_line'];
        const raw = await Promise.all(tasks.map((task) => readFile(`${base}/${task}.txt`, 'utf8')));
        const checks = arm.startsWith('refactor_') ? await checkRefactor(raw[0]) : await checkTrack(raw);
        results.push({ repetition, arm, checks, strictPass: Object.values(checks).every((value) => value === true),
          functionalPass: Object.entries(checks).filter(([key]) => key !== 'raw_format')
            .every(([, value]) => value === true) });
      }
    }
    console.log(JSON.stringify(results));
  }
}
