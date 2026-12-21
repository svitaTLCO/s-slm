// Run one generated candidate in a fresh, networkless Docker container.
import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import { pathToFileURL } from 'node:url';

const variant = process.argv[2];
if (!['baseline', 'snippet'].includes(variant)) {
  throw new Error('Expected baseline or snippet');
}

const raw = await readFile(`/candidate/${variant}.txt`, 'utf8');
const source = await readFile(`/candidate/${variant}.mjs`, 'utf8');
const checks = {};
checks.raw_source = !raw.trimStart().startsWith('```') && raw.trim() === source.trim();
checks.no_imports = !/^\s*import\s/m.test(source);

try {
  const exports = await import(pathToFileURL(`/candidate/${variant}.mjs`).href);
  checks.exact_exports = Object.keys(exports).sort().join(',') === 'makeTrackSamples,nearestTrackPoint';
  assert.equal(typeof exports.makeTrackSamples, 'function');
  assert.equal(typeof exports.nearestTrackPoint, 'function');
  const samples = exports.makeTrackSamples(240);
  checks.count = Array.isArray(samples) && samples.length === 240;
  checks.finite_samples = checks.count && samples.every(p => Number.isFinite(p.x) && Number.isFinite(p.z));
  const probes = [samples[0], samples[60], samples[120], samples[180], { x: 0, z: 0 }];
  checks.finite_queries = probes.every(p => {
    const n = exports.nearestTrackPoint(samples, p.x, p.z);
    return ['x', 'z', 'tangentX', 'tangentZ', 'distance', 'progress', 'index']
      .every(k => Number.isFinite(n[k]))
      && n.distance >= 0 && n.progress >= 0 && n.progress < 1
      && Number.isInteger(n.index) && n.index >= 0 && n.index < samples.length;
  });
  const a = samples[0];
  const b = samples[1];
  const midpoint = { x: (a.x + b.x) / 2, z: (a.z + b.z) / 2 };
  const nearest = exports.nearestTrackPoint(samples, midpoint.x, midpoint.z);
  checks.segment_midpoint = Number.isFinite(nearest.distance) && nearest.distance < 1e-6;
} catch (error) {
  checks.execution_error = error.name;
}

console.log(JSON.stringify({ variant, checks, passed: Object.values(checks).every(x => x === true) }));
