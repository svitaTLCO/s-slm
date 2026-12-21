// Inspect two saved Galene function candidates in a networkless Node container.
import { readFile } from 'node:fs/promises';

const directory = process.argv[2];
if (!directory) throw new Error('Expected candidate directory');
const raw = await Promise.all(['samples', 'nearest'].map((name) =>
  readFile(`${directory}/${name}.txt`, 'utf8')));
const normalized = raw.map((source) => {
  const lines = source.trim().split('\n');
  if (lines[0].startsWith('```') && lines.at(-1).trim() === '```') {
    return lines.slice(1, -1).join('\n');
  }
  return source;
});
const checks = {
  raw_format: raw.every((source) => !source.trimStart().startsWith('```')),
  no_imports: normalized.every((source) => !/^\s*import\s/m.test(source)),
};
try {
  const url = `data:text/javascript;base64,${Buffer.from(normalized.join('\n\n')).toString('base64')}`;
  const module = await import(url);
  checks.exact_exports = Object.keys(module).sort().join(',') === 'makeTrackSamples,nearestTrackPoint';
  const samples = module.makeTrackSamples(240);
  checks.sample_count = Array.isArray(samples) && samples.length === 240;
  checks.finite_samples = checks.sample_count && samples.every((point) =>
    Number.isFinite(point.x) && Number.isFinite(point.z));
  checks.finite_queries = checks.finite_samples &&
    [samples[0], samples[60], samples[120], samples[180], { x: 0, z: 0 }].every((point) => {
      const nearest = module.nearestTrackPoint(samples, point.x, point.z);
      return ['x', 'z', 'tangentX', 'tangentZ', 'distance', 'progress', 'index']
        .every((key) => Number.isFinite(nearest[key])) && nearest.distance >= 0 &&
        nearest.progress >= 0 && nearest.progress < 1 && Number.isInteger(nearest.index) &&
        nearest.index >= 0 && nearest.index < samples.length &&
        Math.abs(Math.hypot(nearest.tangentX, nearest.tangentZ) - 1) < 0.001;
    });
  const a = samples[0];
  const b = samples[1];
  const midpoint = module.nearestTrackPoint(samples, (a.x + b.x) / 2, (a.z + b.z) / 2);
  checks.segment_midpoint = Number.isFinite(midpoint.distance) && midpoint.distance < 1e-6;
} catch (error) {
  checks.execution_error = error.name;
}
console.log(JSON.stringify({ checks, passed: Object.values(checks).every((value) => value === true) }));
