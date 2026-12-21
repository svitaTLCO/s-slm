import * as THREE from 'three';
import { createGame, stepGame } from './game.js';
import { makeFighter, makeCarrier, makeBullet, makePickup } from './models.js';
import './style.css';

const app = document.querySelector('#app');
app.innerHTML = `
  <div id="viewport" aria-label="3D Pacific air combat game"></div>
  <header class="hud" aria-label="Flight instruments">
    <div class="brand"><span class="brand-kicker">PACIFIC / 1943</span><strong>MIDWAY<br>SKIES<span>3D</span></strong></div>
    <div class="hud-primary">
      <div class="instrument"><span class="label">SCORE</span><strong id="score">000000</strong></div>
      <div class="instrument health-instrument"><span class="label">ENERGY</span><div class="health-rail"><i id="health-fill"></i></div><strong id="health">100%</strong></div>
      <div class="instrument"><span class="label">SPECIAL</span><strong id="specials">03</strong></div>
      <div class="instrument"><span class="label">TIME</span><strong id="time">00:00</strong></div>
    </div>
    <button id="pause-button" class="icon-button" type="button" aria-label="Pause game">Ⅱ</button>
  </header>
  <div class="side-mark side-mark-left">AIR GROUP 43 / SOUTH PACIFIC</div>
  <div class="side-mark side-mark-right">SORTIE 01 — CARRIER STRIKE</div>
  <div id="boss-hud" class="boss-hud hidden"><span>CARRIER GROUP</span><div class="boss-rail"><i id="boss-fill"></i></div></div>
  <div id="message" class="message" aria-live="polite"></div>
  <div id="overlay" class="overlay">
    <div class="overlay-scrim"></div>
    <div class="briefing">
      <p class="eyebrow">SINGLE PLAYER / ARCADE SORTIE</p>
      <h1>THE SEA<br><em>IS YOUR SKY.</em></h1>
      <p class="briefing-copy">A 3D arcade air-combat stage over the Pacific. Break through enemy squadrons and bring down the carrier.</p>
      <div class="control-grid">
        <div><kbd>W A S D</kbd><span>Fly</span></div>
        <div><kbd>SPACE</kbd><span>Fire</span></div>
        <div><kbd>X</kbd><span>Special</span></div>
        <div><kbd>C</kbd><span>Loop</span></div>
      </div>
      <button id="start-button" class="start-button" type="button">START SORTIE <span>→</span></button>
      <p class="tiny-note">Original procedural 3D tribute to classic vertical shooters. No original game assets used.</p>
    </div>
  </div>
  <div class="bottom-hint">ARROWS ALSO FLY <span>•</span> P PAUSE <span>•</span> R RESTART</div>
`;

const viewport = document.querySelector('#viewport');
const overlay = document.querySelector('#overlay');
const startButton = document.querySelector('#start-button');
const pauseButton = document.querySelector('#pause-button');
const message = document.querySelector('#message');
const scene = new THREE.Scene();
scene.background = new THREE.Color('#8dc8d3');
scene.fog = new THREE.FogExp2('#85bac5', 0.012);
const camera = new THREE.PerspectiveCamera(52, 1, 0.1, 180);
camera.position.set(0, 35, 30);
camera.lookAt(0, -1, 0);
const renderer = new THREE.WebGLRenderer({ antialias: true, powerPreference: 'high-performance' });
renderer.setPixelRatio(Math.min(window.devicePixelRatio, 1.8));
renderer.outputColorSpace = THREE.SRGBColorSpace;
renderer.toneMapping = THREE.ACESFilmicToneMapping;
renderer.toneMappingExposure = 1.42;
renderer.shadowMap.enabled = true;
viewport.append(renderer.domElement);
scene.add(new THREE.HemisphereLight('#e7f7fa', '#173544', 2.4));
const sun = new THREE.DirectionalLight('#fff1ca', 3.3);
sun.position.set(-24, 48, -30);
sun.castShadow = true;
sun.shadow.mapSize.set(1024, 1024);
sun.shadow.camera.left = -30;
sun.shadow.camera.right = 30;
sun.shadow.camera.top = 35;
sun.shadow.camera.bottom = -35;
scene.add(sun);

const ocean = new THREE.Mesh(
  new THREE.PlaneGeometry(200, 240, 24, 24),
  new THREE.MeshPhongMaterial({ color: '#125073', shininess: 72, specular: '#a5e2dd', flatShading: true }),
);
ocean.rotation.x = -Math.PI / 2;
ocean.position.y = -2.1;
ocean.receiveShadow = true;
scene.add(ocean);
const oceanGrid = new THREE.Group();
scene.add(oceanGrid);
const foamMaterial = new THREE.MeshBasicMaterial({ color: '#a8d9d9', transparent: true, opacity: 0.36, depthWrite: false });
for (let row = -5; row <= 5; row += 1) {
  for (let col = -3; col <= 3; col += 1) {
    const length = 1.2 + ((row * 13 + col * 7 + 89) % 5) * 0.28;
    const line = new THREE.Mesh(new THREE.PlaneGeometry(0.055, length), foamMaterial);
    line.rotation.x = -Math.PI / 2;
    line.position.set(col * 5.8 + (row % 2) * 2.1, -2.05, row * 8.2);
    oceanGrid.add(line);
  }
}
const islandGroup = new THREE.Group();
scene.add(islandGroup);
const islandMaterial = new THREE.MeshLambertMaterial({ color: '#4f6e54', flatShading: true });
const sandMaterial = new THREE.MeshLambertMaterial({ color: '#c7b783', flatShading: true });
for (let i = 0; i < 7; i += 1) {
  const island = new THREE.Group();
  const sand = new THREE.Mesh(new THREE.CylinderGeometry(3.6, 4.2, 0.5, 9), sandMaterial);
  const rise = new THREE.Mesh(new THREE.CylinderGeometry(1.8, 3.4, 1.9, 8), islandMaterial);
  rise.position.y = 1;
  island.add(sand, rise);
  island.position.set((i % 2 === 0 ? -1 : 1) * (19 + (i % 3) * 5), -1.9, -29 + i * 13);
  islandGroup.add(island);
}

const entityGroup = new THREE.Group();
const bulletGroup = new THREE.Group();
const pickupGroup = new THREE.Group();
const effectGroup = new THREE.Group();
scene.add(entityGroup, bulletGroup, pickupGroup, effectGroup);
const playerMesh = makeFighter();
playerMesh.position.y = 2.5;
playerMesh.traverse((part) => { if (part.isMesh) { part.castShadow = true; part.receiveShadow = true; } });
scene.add(playerMesh);
const shadow = new THREE.Mesh(new THREE.CircleGeometry(1.8, 24), new THREE.MeshBasicMaterial({ color: '#061b2b', transparent: true, opacity: 0.3, depthWrite: false }));
shadow.rotation.x = -Math.PI / 2;
shadow.position.y = -2.02;
scene.add(shadow);

let game = createGame();
let running = false;
let paused = false;
let audioContext = null;
let previous = performance.now();
let lastFireSound = 0;
let lastSpecials = game.specials;
let lastHp = game.player.hp;
const keys = new Set();
const enemyMeshes = new Map();
const bulletMeshes = [];
const pickupMeshes = [];
const bursts = [];

function tone(frequency, duration, type = 'sine', gain = 0.05) {
  if (!audioContext) return;
  const oscillator = audioContext.createOscillator();
  const volume = audioContext.createGain();
  oscillator.type = type;
  oscillator.frequency.setValueAtTime(frequency, audioContext.currentTime);
  oscillator.frequency.exponentialRampToValueAtTime(Math.max(40, frequency * 0.42), audioContext.currentTime + duration);
  volume.gain.setValueAtTime(gain, audioContext.currentTime);
  volume.gain.exponentialRampToValueAtTime(0.001, audioContext.currentTime + duration);
  oscillator.connect(volume).connect(audioContext.destination);
  oscillator.start();
  oscillator.stop(audioContext.currentTime + duration);
}

function burst(x, z, large = false) {
  const mesh = new THREE.Mesh(
    new THREE.SphereGeometry(large ? 1.2 : 0.55, 8, 6),
    new THREE.MeshBasicMaterial({ color: large ? '#ffbe61' : '#fff0ad', transparent: true, opacity: 0.9, depthWrite: false }),
  );
  mesh.position.set(x, 2, z);
  effectGroup.add(mesh);
  bursts.push({ mesh, age: 0, size: large ? 3.5 : 1.8 });
}

function setOverlay(title, subtitle, buttonText) {
  overlay.classList.remove('hidden');
  overlay.querySelector('h1').innerHTML = title;
  overlay.querySelector('.briefing-copy').textContent = subtitle;
  startButton.innerHTML = `${buttonText} <span>→</span>`;
}

function startGame() {
  if (!audioContext) audioContext = new (window.AudioContext || window.webkitAudioContext)();
  audioContext.resume();
  game = createGame();
  lastSpecials = game.specials;
  lastHp = game.player.hp;
  for (const mesh of enemyMeshes.values()) entityGroup.remove(mesh);
  enemyMeshes.clear();
  running = true;
  paused = false;
  previous = performance.now();
  overlay.classList.add('hidden');
  pauseButton.textContent = 'Ⅱ';
  message.textContent = '';
  tone(440, 0.16, 'triangle', 0.07);
}

startButton.addEventListener('click', startGame);
pauseButton.addEventListener('click', () => {
  if (!running) return;
  paused = !paused;
  pauseButton.textContent = paused ? '▶' : 'Ⅱ';
  message.textContent = paused ? 'PAUSED' : '';
  previous = performance.now();
});
window.addEventListener('keydown', (event) => {
  const key = event.key.toLowerCase();
  if ([' ', 'arrowup', 'arrowdown', 'arrowleft', 'arrowright'].includes(key)) event.preventDefault();
  if (key === 'p' && !event.repeat) pauseButton.click();
  if (key === 'r' && !event.repeat) startGame();
  keys.add(key);
});
window.addEventListener('keyup', (event) => keys.delete(event.key.toLowerCase()));
window.addEventListener('blur', () => keys.clear());

function resize() {
  const width = viewport.clientWidth;
  const height = viewport.clientHeight;
  camera.aspect = width / height;
  camera.position.z = height > width ? 43 : 30;
  camera.position.y = height > width ? 43 : 35;
  camera.lookAt(0, -1, 0);
  camera.updateProjectionMatrix();
  renderer.setSize(width, height);
}
window.addEventListener('resize', resize);
resize();

function syncEnemies() {
  const active = new Set();
  for (const enemy of game.enemies) {
    const id = String(enemy.id);
    active.add(id);
    let mesh = enemyMeshes.get(id);
    if (!mesh) {
      mesh = enemy.type === 'carrier' ? makeCarrier() : makeFighter({ enemy: true, heavy: enemy.type === 'heavy' });
      mesh.userData.kind = enemy.type;
      if (enemy.type !== 'carrier') mesh.rotation.y = Math.PI;
      mesh.traverse((part) => { if (part.isMesh) part.castShadow = true; });
      entityGroup.add(mesh);
      enemyMeshes.set(id, mesh);
    }
    mesh.position.set(enemy.x, enemy.type === 'carrier' ? -1.25 : 2.4, enemy.z);
    if (enemy.type !== 'carrier') mesh.rotation.z = Math.sin(game.time * 4 + enemy.x) * 0.12;
  }
  for (const [id, mesh] of enemyMeshes) {
    if (active.has(id)) continue;
    if (mesh.userData.kind === 'carrier') {
      for (let i = 0; i < 7; i += 1) burst(mesh.position.x + (i - 3) * 1.4, mesh.position.z + (i % 3) * 2, true);
      tone(105, 0.65, 'sawtooth', 0.12);
    } else {
      burst(mesh.position.x, mesh.position.z);
      tone(180, 0.11, 'sawtooth', 0.04);
    }
    entityGroup.remove(mesh);
    enemyMeshes.delete(id);
  }
}

function syncBullets() {
  while (bulletMeshes.length < game.bullets.length) {
    const mesh = makeBullet();
    bulletGroup.add(mesh);
    bulletMeshes.push(mesh);
  }
  for (let i = 0; i < bulletMeshes.length; i += 1) {
    const mesh = bulletMeshes[i];
    const bullet = game.bullets[i];
    mesh.visible = Boolean(bullet);
    if (!bullet) continue;
    mesh.position.set(bullet.x, bullet.owner === 'enemy' ? 1.2 : 2.65, bullet.z);
    mesh.rotation.y = bullet.owner === 'enemy' ? Math.PI : 0;
    mesh.scale.setScalar(bullet.owner === 'enemy' ? 1.15 : 1);
    mesh.traverse((part) => {
      if (!part.isMesh || !part.material?.color) return;
      part.material.color.set(bullet.owner === 'enemy' ? '#ff7056' : '#ffef9c');
    });
  }
}

function syncPickups() {
  while (pickupMeshes.length < game.pickups.length) {
    const mesh = makePickup();
    pickupGroup.add(mesh);
    pickupMeshes.push(mesh);
  }
  for (let i = 0; i < pickupMeshes.length; i += 1) {
    const mesh = pickupMeshes[i];
    const pickup = game.pickups[i];
    mesh.visible = Boolean(pickup);
    if (!pickup) continue;
    mesh.position.set(pickup.x, 1.6 + Math.sin(game.time * 5 + i) * 0.3, pickup.z);
    mesh.rotation.y += 0.04;
  }
}

function updateHud() {
  document.querySelector('#score').textContent = String(game.score).padStart(6, '0');
  document.querySelector('#health').textContent = `${Math.max(0, Math.ceil(game.player.hp))}%`;
  document.querySelector('#health-fill').style.width = `${Math.max(0, Math.min(100, game.player.hp))}%`;
  document.querySelector('#specials').textContent = String(game.specials).padStart(2, '0');
  document.querySelector('#time').textContent = `00:${String(Math.floor(game.time)).padStart(2, '0')}`;
  const boss = game.enemies.find((enemy) => enemy.type === 'carrier');
  document.querySelector('#boss-hud').classList.toggle('hidden', !boss || game.mode !== 'playing');
  if (boss) document.querySelector('#boss-fill').style.width = `${Math.max(0, Math.min(100, boss.hp / (boss.maxHp || 30) * 100))}%`;
}

function frame(now) {
  requestAnimationFrame(frame);
  const dt = Math.max(0, Math.min((now - previous) / 1000, 0.1));
  previous = now;
  if (running && !paused && game.mode === 'playing') {
    const input = {
      dx: Number(keys.has('d') || keys.has('arrowright')) - Number(keys.has('a') || keys.has('arrowleft')),
      dz: Number(keys.has('s') || keys.has('arrowdown')) - Number(keys.has('w') || keys.has('arrowup')),
      fire: keys.has(' '),
      special: keys.has('x'),
      loop: keys.has('c'),
    };
    stepGame(game, input, dt);
    if (input.fire && now - lastFireSound > 115) {
      tone(760, 0.055, 'square', 0.017);
      lastFireSound = now;
    }
    if (game.specials < lastSpecials) {
      tone(290, 0.55, 'sawtooth', 0.12);
      message.textContent = 'CYCLONE STRIKE';
      setTimeout(() => { if (message.textContent === 'CYCLONE STRIKE') message.textContent = ''; }, 900);
      for (let i = 0; i < 11; i += 1) burst((i % 4 - 1.5) * 6, (Math.floor(i / 4) - 1) * 10, true);
    }
    if (game.player.hp < lastHp) tone(90, 0.25, 'sawtooth', 0.09);
    lastSpecials = game.specials;
    lastHp = game.player.hp;
    playerMesh.position.set(game.player.x, 2.5 + Math.sin(game.time * 6) * 0.08, game.player.z);
    playerMesh.rotation.z += ((-input.dx * 0.27) - playerMesh.rotation.z) * 0.14;
    playerMesh.visible = game.player.invulnerable <= 0 || Math.floor(game.time * 16) % 2 === 0;
    shadow.position.set(game.player.x, -2.02, game.player.z + 0.7);
    oceanGrid.position.z = (game.time * 5) % 8.2;
    for (const island of islandGroup.children) {
      island.position.z += dt * 4;
      if (island.position.z > 45) island.position.z -= 90;
    }
    syncEnemies();
    syncBullets();
    syncPickups();
    updateHud();
    if (game.mode === 'victory') {
      running = false;
      setOverlay('MISSION<br><em>COMPLETE.</em>', `Carrier sunk. Final score: ${game.score.toLocaleString()}. Ready for another sortie?`, 'FLY AGAIN');
    } else if (game.mode === 'gameover') {
      running = false;
      setOverlay('SORTIE<br><em>LOST.</em>', `Your fighter went down. Final score: ${game.score.toLocaleString()}. Take another shot.`, 'RETRY SORTIE');
    }
  }
  for (let i = bursts.length - 1; i >= 0; i -= 1) {
    const burstItem = bursts[i];
    burstItem.age += dt;
    burstItem.mesh.scale.setScalar(1 + burstItem.age * burstItem.size);
    burstItem.mesh.material.opacity = Math.max(0, 0.9 - burstItem.age * 2.6);
    if (burstItem.age > 0.35) {
      effectGroup.remove(burstItem.mesh);
      burstItem.mesh.geometry.dispose();
      burstItem.mesh.material.dispose();
      bursts.splice(i, 1);
    }
  }
  renderer.render(scene, camera);
}
requestAnimationFrame(frame);

window.__midwayDebug = () => ({ mode: game.mode, x: game.player.x, z: game.player.z,
  hp: game.player.hp, score: game.score, specials: game.specials, bullets: game.bullets.length,
  enemies: game.enemies.length, bossSpawned: game.bossSpawned, paused, running });
