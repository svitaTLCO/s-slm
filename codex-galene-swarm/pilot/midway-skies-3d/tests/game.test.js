import assert from 'node:assert/strict';
import test from 'node:test';
import { createGame, stepGame } from '../src/game.js';

const idle = { dx: 0, dz: 0, fire: false, special: false, loop: false };

test('player movement is bounded and firing has a cooldown', () => {
  const state = createGame(7);
  assert.equal(state.player.hp, 100);
  for (let i = 0; i < 80; i += 1) stepGame(state, { ...idle, dx: 1, dz: 1, fire: true }, 0.1);
  assert.ok(state.player.x <= 11 && state.player.x >= -11);
  assert.ok(state.player.z <= 14 && state.player.z >= -14);
  assert.ok(state.bullets.some((bullet) => bullet.owner === 'player'));
  assert.ok(state.bullets.length < 80);
});

test('projectile collision defeats an enemy and awards score', () => {
  const state = createGame(7);
  state.enemies.push({ id: 'target', type: 'fighter', x: 0, z: 0, hp: 1, radius: 1 });
  state.bullets.push({ owner: 'player', x: 0, z: 0, vz: 0, damage: 1 });
  stepGame(state, idle, 0.016);
  assert.ok(!state.enemies.some((enemy) => enemy.id === 'target'));
  assert.ok(state.score > 0);
});

test('special clears enemy fire; loop grants temporary protection', () => {
  const state = createGame(7);
  const charges = state.specials;
  state.bullets.push({ owner: 'enemy', x: 0, z: 0, vz: 0, damage: 4 });
  stepGame(state, { ...idle, special: true }, 0.016);
  assert.equal(state.specials, charges - 1);
  assert.ok(state.bullets.every((bullet) => bullet.owner !== 'enemy'));
  stepGame(state, { ...idle, loop: true }, 0.016);
  assert.ok(state.player.invulnerable > 0);
});

test('carrier boss arrives and its defeat completes the stage', () => {
  const state = createGame(7);
  state.time = 30;
  stepGame(state, idle, 0.016);
  const boss = state.enemies.find((enemy) => enemy.type === 'carrier');
  assert.ok(boss);
  boss.hp = 1;
  state.bullets.push({ owner: 'player', x: boss.x, z: boss.z, vz: 0, damage: 1 });
  stepGame(state, idle, 0.016);
  assert.equal(state.mode, 'victory');
});

test('same seed and input sequence gives the same game state', () => {
  const run = () => {
    const state = createGame(27);
    for (let i = 0; i < 120; i += 1) stepGame(state, { ...idle, fire: i % 3 === 0 }, 0.1);
    return state;
  };
  assert.deepEqual(run(), run());
});

test('holding fire repeats shots, and a weapon pickup widens the volley', () => {
  const state = createGame(7);
  for (let i = 0; i < 7; i += 1) stepGame(state, { ...idle, fire: true }, 0.1);
  assert.ok(state.bullets.filter((bullet) => bullet.owner === 'player').length >= 3);
  state.pickups.push({ id: 'weapon-test', type: 'weapon', x: state.player.x, z: state.player.z });
  stepGame(state, idle, 0.016);
  assert.equal(state.player.weaponLevel, 2);
  state.bullets = [];
  stepGame(state, { ...idle, fire: true }, 0.1);
  stepGame(state, { ...idle, fire: true }, 0.1);
  assert.ok(state.bullets.filter((bullet) => bullet.owner === 'player').length >= 2);
});

test('carrier stays in the combat area and returns fire', () => {
  const state = createGame(7);
  state.time = 30;
  stepGame(state, idle, 0.016);
  for (let i = 0; i < 40; i += 1) stepGame(state, idle, 0.1);
  const boss = state.enemies.find((enemy) => enemy.type === 'carrier');
  assert.ok(boss);
  assert.ok(boss.z >= -14 && boss.z <= 0);
  assert.ok(boss.maxHp > 0);
  assert.ok(state.bullets.some((bullet) => bullet.owner === 'enemy'));
});

test('an unprotected direct hit can end a sortie', () => {
  const state = createGame(7);
  state.bullets.push({ owner: 'enemy', x: state.player.x, z: state.player.z, vz: 0, damage: 100 });
  stepGame(state, idle, 0.016);
  assert.equal(state.mode, 'gameover');
  assert.equal(state.player.hp, 0);
});
