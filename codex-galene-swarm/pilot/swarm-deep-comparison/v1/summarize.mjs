import { createHash } from 'node:crypto';
import { readFile } from 'node:fs/promises';

const root = new URL('.', import.meta.url);
const artifactRoot = process.argv[2];
if (!artifactRoot) throw new Error('Expected artifact directory');
const readJson = async (path) => JSON.parse(await readFile(path, 'utf8'));
const manifest = await readJson(new URL('manifest.json', root));
const header = await readJson(`${artifactRoot}/header.json`);
const attempts = await readJson(`${artifactRoot}/attempts.json`);
const checks = await readJson(`${artifactRoot}/checks.json`);
const sha = (bytes) => createHash('sha256').update(bytes).digest('hex');
for (const [name, expected] of [
  ['manifest.json', header.manifest_sha256],
  ['check.mjs', header.checker_sha256],
  ['run.py', header.runner_sha256],
]) {
  if (sha(await readFile(new URL(name, root))) !== expected) throw new Error(`${name} changed after run`);
}
if (attempts.length !== 24 || checks.length !== 18) throw new Error('Missing attempt or integrated check');
const rows = [];
for (let repetition = 0; repetition < manifest.repetitions; repetition++) {
  for (const arm of manifest.runOrder[repetition]) {
    const taskAttempts = attempts.filter((item) => item.repetition === repetition && item.arm === arm);
    const expected = arm.startsWith('split_') ? 2 : 1;
    if (taskAttempts.length !== expected) throw new Error(`Missing tasks for ${repetition}/${arm}`);
    for (const task of taskAttempts) {
      const body = await readFile(`${artifactRoot}/rep${repetition}/${arm}/${task.task_id}.txt`);
      if (task.candidate_sha256 && sha(body) !== task.candidate_sha256) {
        throw new Error(`Candidate hash mismatch: ${repetition}/${arm}/${task.task_id}`);
      }
    }
    const executable = checks.find((item) => item.repetition === repetition && item.arm === arm);
    if (!executable) throw new Error(`Missing checker row: ${repetition}/${arm}`);
    rows.push({ repetition, arm, strictPass: executable.strictPass,
      functionalPass: executable.functionalPass,
      allJevPassed: taskAttempts.every((item) => item.jev?.status === 'passed'),
      jevPassedTasks: taskAttempts.filter((item) => item.jev?.status === 'passed').length,
      taskCount: expected,
      fenced: !executable.checks.raw_format,
      tokens: taskAttempts.reduce((sum, item) => sum + (item.provider?.completion_tokens || 0), 0),
      providerMs: taskAttempts.reduce((sum, item) => sum + (item.provider?.latency_ms || 0), 0),
      jevMs: taskAttempts.reduce((sum, item) => sum + (item.jev?.latency_ms || 0), 0),
      wallMs: taskAttempts.reduce((sum, item) => sum + item.task_wall_ms, 0),
      errors: taskAttempts.filter((item) => item.provider_error || item.jev_error).length,
      checks: executable.checks,
    });
  }
}
const byArm = Object.fromEntries([...new Set(rows.map((row) => row.arm))].sort().map((arm) => {
  const items = rows.filter((row) => row.arm === arm);
  const mean = (key) => Math.round(items.reduce((sum, row) => sum + row[key], 0) / items.length * 100) / 100;
  return [arm, {
    repetitions: items.length,
    strictPasses: items.filter((row) => row.strictPass).length,
    functionalPasses: items.filter((row) => row.functionalPass).length,
    allJevPasses: items.filter((row) => row.allJevPassed).length,
    jevTaskPasses: items.reduce((sum, row) => sum + row.jevPassedTasks, 0),
    jevTaskCount: items.reduce((sum, row) => sum + row.taskCount, 0),
    fenced: items.filter((row) => row.fenced).length,
    meanTokens: mean('tokens'), meanProviderMs: mean('providerMs'),
    meanJevMs: mean('jevMs'), meanWallMs: mean('wallMs'),
    errors: items.reduce((sum, row) => sum + row.errors, 0),
  }];
}));
console.log(JSON.stringify({ header, byArm, rows }, null, 2));
