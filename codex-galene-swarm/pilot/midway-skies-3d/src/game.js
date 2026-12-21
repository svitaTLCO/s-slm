export function createGame(seed = 1943) {
    return {
        mode: 'playing',
        time: 0,
        score: 0,
        player: { x: 0, z: 12, hp: 100, maxHp: 100, invulnerable: 0, weaponLevel: 1 },
        enemies: [],
        bullets: [],
        pickups: [],
        specials: 3,
        bossSpawned: false,
        events: [],
        _seed: seed >>> 0,
        _nextId: 1,
        _fireCooldown: 0,
        _spawnTimer: 0,
        _pickupTimer: 7,
        _loopCooldown: 0,
        _prevSpecial: false,
        _prevLoop: false
    };
}

function mulberry32(a) {
    return function() {
        a |= 0; a = a + 0x6D2B79F5 | 0;
        let t = Math.imul(a ^ a >>> 15, 1 | a);
        t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t;
        return ((t ^ t >>> 14) >>> 0) / 4294967296;
    }
}

export function stepGame(state, input, dt) {
    if (state.mode !== 'playing') return state;
    if (!Number.isFinite(dt) || dt < 0) throw new RangeError('dt must be finite and nonnegative');
    const clampedDt = Math.min(Math.max(dt, 0), 0.1);
    state.time += clampedDt;
    state.events = [];
    
    const rand = mulberry32(state._seed);
    state._seed = (state._seed + 1) >>> 0;
    
    const p = state.player;
    
    // Player movement
    const dx = Number(input.dx) || 0;
    const dz = Number(input.dz) || 0;
    const magnitude = Math.max(1, Math.hypot(dx, dz));
    p.x += dx / magnitude * 10 * clampedDt;
    p.z += dz / magnitude * 10 * clampedDt;
    
    // Clamp player position
    p.x = Math.max(-11, Math.min(11, p.x));
    p.z = Math.max(-14, Math.min(14, p.z));
    
    // Invulnerability timer
    if (p.invulnerable > 0) {
        p.invulnerable -= clampedDt;
        if (p.invulnerable < 0) p.invulnerable = 0;
    }
    
    // Fire cooldown
    if (state._fireCooldown > 0) {
        state._fireCooldown -= clampedDt;
        if (state._fireCooldown < 0) state._fireCooldown = 0;
    }
    
    // Loop cooldown
    if (state._loopCooldown > 0) {
        state._loopCooldown -= clampedDt;
        if (state._loopCooldown < 0) state._loopCooldown = 0;
    }
    
    // Holding fire repeats at a bounded cadence. Upgrades add a wider volley.
    if (input.fire && state._fireCooldown <= 0) {
        const level = Math.min(3, p.weaponLevel);
        const offsets = level === 1 ? [0] : level === 2 ? [-0.38, 0.38] : [-0.55, 0, 0.55];
        for (const offset of offsets) state.bullets.push({
            owner: 'player', x: p.x + offset, z: p.z - 1.7,
            vz: -26, damage: 10,
        });
        state._fireCooldown = 0.16;
    }
    
    // Special ability (edge detection)
    const specialPressed = !!input.special && !state._prevSpecial;
    if (specialPressed && state.specials > 0) {
        state.specials--;
        for (const enemy of state.enemies) {
            if (enemy.type === 'carrier') enemy.hp -= 18;
            else state.score += 50;
        }
        state.enemies = state.enemies.filter((enemy) => enemy.type === 'carrier');
        if (state.enemies.some((enemy) => enemy.type === 'carrier' && enemy.hp <= 0)) {
            state.enemies = state.enemies.filter((enemy) => enemy.type !== 'carrier');
            state.score += 1000;
            state.mode = 'victory';
        }
        state.bullets = state.bullets.filter((bullet) => bullet.owner !== 'enemy');
        p.invulnerable = Math.max(p.invulnerable, 0.6);
        state.events.push('special');
    }
    state._prevSpecial = !!input.special;
    
    // Loop invulnerability (edge detection with cooldown)
    const loopPressed = !!input.loop && !state._prevLoop;
    if (loopPressed && state._loopCooldown <= 0) {
        p.invulnerable = 2.0;
        state._loopCooldown = 5.0;
        state.events.push('loop');
    }
    state._prevLoop = !!input.loop;
    
    // Enemy spawning
    state._spawnTimer -= clampedDt;
    if (state._spawnTimer <= 0 && !state.bossSpawned) {
        state._spawnTimer = 1.0;
        const type = rand() < 0.5 ? 'fighter' : 'bomber';
        const ex = (rand() * 22) - 11;
        const ez = -14;
        state.enemies.push({
            id: state._nextId++,
            type: type,
            x: ex,
            z: ez,
            hp: type === 'fighter' ? 20 : 40,
            radius: 1
        });
    }
    
    // Pickup spawning
    state._pickupTimer -= clampedDt;
    if (state._pickupTimer <= 0) {
        state._pickupTimer = 8.0;
        const pkType = rand() < 0.5 ? 'health' : 'weapon';
        const px = (rand() * 22) - 11;
        state.pickups.push({
            id: state._nextId++,
            type: pkType,
            x: px,
            z: -14
        });
    }
    
    // Boss spawn at time >= 30
    if (state.time >= 30 && !state.bossSpawned) {
        state.bossSpawned = true;
        state.enemies.push({
            id: state._nextId++,
            type: 'carrier',
            x: 0,
            z: -11,
            hp: 120,
            maxHp: 120,
            radius: 3.4,
            fireCooldown: 0.8,
        });
        state.events.push('boss_spawn');
    }
    
    // Update enemies
    for (let i = 0; i < state.enemies.length; i++) {
        const e = state.enemies[i];
        if (e.type === 'carrier') {
            e.z = Math.min(-6.5, e.z + clampedDt * 1.6);
            e.x = Math.sin((state.time - 30) * 0.75) * 3.2;
            e.fireCooldown -= clampedDt;
            if (e.fireCooldown <= 0) {
                for (const offset of [-1.3, 0, 1.3]) state.bullets.push({
                    owner: 'enemy', x: e.x + offset, z: e.z + 4,
                    vz: 11, damage: 9,
                });
                e.fireCooldown = 1.1;
            }
        } else {
            e.z += 5 * clampedDt;
        }

        // Fighter fire
        if (e.type !== 'carrier' && rand() < 0.014) {
            state.bullets.push({
                owner: 'enemy',
                x: e.x,
                z: e.z,
                vz: 15,
                damage: 10
            });
        }
        
        // Remove off-screen enemies
        if (e.type !== 'carrier' && e.z > 15) {
            state.enemies.splice(i, 1);
            i--;
        }
    }

    // A special clears fire created during this same simulation step, too.
    if (specialPressed && state.events.includes('special')) {
        state.bullets = state.bullets.filter((bullet) => bullet.owner !== 'enemy');
    }
    
    // Update bullets
    for (let i = 0; i < state.bullets.length; i++) {
        const b = state.bullets[i];
        b.z += b.vz * clampedDt;
        
        // Remove off-screen bullets
        if (b.z < -17 || b.z > 16) {
            state.bullets.splice(i, 1);
            i--;
            continue;
        }
        
        // Collision detection
        if (b.owner === 'player') {
            let hit = false;
            for (let j = 0; j < state.enemies.length; j++) {
                const e = state.enemies[j];
                const dx = b.x - e.x;
                const dz = b.z - e.z;
                if (dx * dx + dz * dz <= e.radius * e.radius) {
                    e.hp -= b.damage;
                    hit = true;
                    if (e.hp <= 0) {
                        state.score += e.type === 'carrier' ? 1000 : 100;
                        state.enemies.splice(j, 1);
                        if (e.type === 'carrier') {
                            state.mode = 'victory';
                        }
                    }
                    break;
                }
            }
            if (hit) {
                state.bullets.splice(i, 1);
                i--;
            }
        } else if (b.owner === 'enemy') {
            const dx = b.x - p.x;
            const dz = b.z - p.z;
            if (dx * dx + dz * dz < 1) {
                if (p.invulnerable <= 0) {
                    p.hp -= b.damage;
                    if (p.hp <= 0) {
                        p.hp = 0;
                        state.mode = 'gameover';
                    }
                }
                state.bullets.splice(i, 1);
                i--;
            }
        }
    }
    
    // Pickups
    for (let i = 0; i < state.pickups.length; i++) {
        const pk = state.pickups[i];
        pk.z += 5 * clampedDt;
        const dx = pk.x - p.x;
        const dz = pk.z - p.z;
        if (dx * dx + dz * dz < 1) {
            if (pk.type === 'health') {
                p.hp = Math.min(p.maxHp, p.hp + 20);
            } else if (pk.type === 'weapon') {
                p.weaponLevel = Math.min(3, p.weaponLevel + 1);
            }
            state.pickups.splice(i, 1);
            i--;
        } else if (pk.z > 14) {
            state.pickups.splice(i, 1);
            i--;
        }
    }
    
    return state;
}
