// Post hoc property diagnostics. Does not modify the frozen primary checker.
import { readFile } from 'node:fs/promises';

const root = process.argv[2];
if (!root) throw new Error('Expected candidate directory');
const manifest = JSON.parse(await readFile(new URL('./manifest.json', import.meta.url), 'utf8'));
const unwrap = (raw) => {
  const lines = raw.trim().split('\n');
  return lines[0].startsWith('```') && lines.at(-1).trim() === '```'
    ? lines.slice(1, -1).join('\n') : raw;
};
const referenceNearest = (samples, x, z) => {
  let best = null;
  for (let i = 0; i < samples.length; i++) {
    const a = samples[i]; const b = samples[(i + 1) % samples.length];
    const dx = b.x - a.x; const dz = b.z - a.z;
    const length2 = dx * dx + dz * dz;
    const t = Math.max(0, Math.min(1, ((x - a.x) * dx + (z - a.z) * dz) / length2));
    const px = a.x + t * dx; const pz = a.z + t * dz;
    const distance = Math.hypot(x - px, z - pz);
    if (!best || distance < best.distance) best = { x: px, z: pz, distance };
  }
  return best;
};
let seed = 280926;
const random = () => { seed = (Math.imul(seed, 1664525) + 1013904223) >>> 0; return seed / 0x100000000; };
const rows = [];
for (let repetition = 0; repetition < manifest.repetitions; repetition++) {
  for (const arm of manifest.runOrder[repetition].filter((name) => !name.startsWith('refactor_'))) {
    const tasks = arm.startsWith('split_') ? ['samples', 'nearest'] : ['track_math'];
    const source = (await Promise.all(tasks.map(async (task) =>
      unwrap(await readFile(`${root}/rep${repetition}/${arm}/${task}.txt`, 'utf8'))))).join('\n\n');
    const row = { repetition, arm, alternateCounts: true, queryCases: 0, badQueries: 0,
      firstFailure: null };
    try {
      const module = await import(`data:text/javascript;base64,${Buffer.from(source).toString('base64')}`);
      for (const count of [3, 17, 32, 240]) {
        const samples = module.makeTrackSamples(count);
        if (!Array.isArray(samples) || samples.length !== count ||
            !samples.every((point) => Number.isFinite(point.x) && Number.isFinite(point.z))) {
          row.alternateCounts = false;
          row.firstFailure ||= `count ${count}`;
          continue;
        }
        const xs = samples.map((point) => point.x);
        const zs = samples.map((point) => point.z);
        const minX = Math.min(...xs) - 20; const maxX = Math.max(...xs) + 20;
        const minZ = Math.min(...zs) - 20; const maxZ = Math.max(...zs) + 20;
        const cases = [{ x: (samples[0].x + samples.at(-1).x) / 2,
          z: (samples[0].z + samples.at(-1).z) / 2 }];
        for (let i = 0; i < 30; i++) cases.push({ x: minX + random() * (maxX - minX),
          z: minZ + random() * (maxZ - minZ) });
        for (const point of cases) {
          row.queryCases++;
          const got = module.nearestTrackPoint(samples, point.x, point.z);
          const want = referenceNearest(samples, point.x, point.z);
          if (!got || !Number.isFinite(got.distance) ||
              Math.abs(got.distance - want.distance) > 1e-4 ||
              Math.hypot(got.x - want.x, got.z - want.z) > 1e-3 ||
              Math.abs(Math.hypot(got.tangentX, got.tangentZ) - 1) > 1e-3 ||
              !Number.isInteger(got.index) || got.progress < 0 || got.progress >= 1) {
            row.badQueries++;
            row.firstFailure ||= `count ${count} query ${row.queryCases}`;
          }
        }
      }
    } catch (error) {
      row.error = error.name;
    }
    rows.push(row);
  }
}
console.log(JSON.stringify(rows));
