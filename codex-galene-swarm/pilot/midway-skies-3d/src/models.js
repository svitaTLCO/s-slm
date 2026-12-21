import * as THREE from 'three';

export function makeFighter({ enemy = false, heavy = false } = {}) {
  const group = new THREE.Group();
  const scale = heavy ? 1.4 : 1.0;
  
  const bodyColor = enemy ? 0x8b0000 : 0x2e8b57;
  const accentColor = enemy ? 0xffd700 : 0xffffff;
  const metalColor = 0x333333;
  
  const bodyMat = new THREE.MeshStandardMaterial({ color: bodyColor, flatShading: true });
  const accentMat = new THREE.MeshStandardMaterial({ color: accentColor, flatShading: true });
  const metalMat = new THREE.MeshStandardMaterial({ color: metalColor, flatShading: true });
  const glassMat = new THREE.MeshStandardMaterial({ color: 0x87ceeb, transparent: true, opacity: 0.6, flatShading: true });

  // Fuselage (Nose points -Z)
  const fuselageGeo = new THREE.CylinderGeometry(0.3, 0.4, 2.5, 8);
  fuselageGeo.rotateX(Math.PI / 2);
  const fuselage = new THREE.Mesh(fuselageGeo, bodyMat);
  fuselage.position.z = 0.5;
  group.add(fuselage);

  // Nose cone
  const noseGeo = new THREE.ConeGeometry(0.3, 0.8, 8);
  noseGeo.rotateX(-Math.PI / 2);
  const nose = new THREE.Mesh(noseGeo, accentMat);
  nose.position.z = -1.75;
  group.add(nose);

  // Canopy
  const canopyGeo = new THREE.SphereGeometry(0.35, 8, 6, 0, Math.PI * 2, 0, Math.PI / 2);
  const canopy = new THREE.Mesh(canopyGeo, glassMat);
  canopy.position.set(0, 0.3, 0.2);
  group.add(canopy);

  // Wings
  const wingGeo = new THREE.BoxGeometry(heavy ? 4.0 : 3.0, 0.1, 0.8);
  const wings = new THREE.Mesh(wingGeo, bodyMat);
  wings.position.set(0, 0, 0.2);
  group.add(wings);

  // Wing tips (accent)
  const tipGeo = new THREE.BoxGeometry(0.4, 0.12, 0.8);
  const leftTip = new THREE.Mesh(tipGeo, accentMat);
  leftTip.position.set(-(heavy ? 1.8 : 1.3), 0, 0.2);
  group.add(leftTip);
  
  const rightTip = new THREE.Mesh(tipGeo, accentMat);
  rightTip.position.set(heavy ? 1.8 : 1.3, 0, 0.2);
  group.add(rightTip);

  // Tail
  const tailWingGeo = new THREE.BoxGeometry(1.2, 0.1, 0.5);
  const tailWing = new THREE.Mesh(tailWingGeo, bodyMat);
  tailWing.position.set(0, 0, 1.8);
  group.add(tailWing);

  const finGeo = new THREE.BoxGeometry(0.1, 0.6, 0.5);
  const fin = new THREE.Mesh(finGeo, accentMat);
  fin.position.set(0, 0.3, 1.8);
  group.add(fin);

  // Propeller
  const propHubGeo = new THREE.CylinderGeometry(0.1, 0.1, 0.2, 8);
  propHubGeo.rotateX(Math.PI / 2);
  const propHub = new THREE.Mesh(propHubGeo, metalMat);
  propHub.position.z = -2.15;
  group.add(propHub);

  const bladeGeo = new THREE.BoxGeometry(0.1, 1.2, 0.05);
  const blade1 = new THREE.Mesh(bladeGeo, metalMat);
  blade1.position.z = -2.15;
  group.add(blade1);

  const blade2 = new THREE.Mesh(bladeGeo, metalMat);
  blade2.rotation.z = Math.PI / 2;
  blade2.position.z = -2.15;
  group.add(blade2);

  group.scale.setScalar(scale);
  return group;
}

export function makeCarrier() {
  const group = new THREE.Group();
  
  const hullMat = new THREE.MeshStandardMaterial({ color: 0x555555, flatShading: true });
  const deckMat = new THREE.MeshStandardMaterial({ color: 0x8b4513, flatShading: true });
  const islandMat = new THREE.MeshStandardMaterial({ color: 0x696969, flatShading: true });
  const radarMat = new THREE.MeshStandardMaterial({ color: 0x2f4f4f, flatShading: true });

  // Hull (Length along Z)
  const hullGeo = new THREE.BoxGeometry(4, 2, 16);
  const hull = new THREE.Mesh(hullGeo, hullMat);
  hull.position.y = -1;
  group.add(hull);

  // Bow taper
  const bowGeo = new THREE.CylinderGeometry(2, 2, 4, 4);
  bowGeo.rotateX(Math.PI / 2);
  bowGeo.rotateY(Math.PI / 4);
  const bow = new THREE.Mesh(bowGeo, hullMat);
  bow.position.set(0, -1, -10);
  group.add(bow);

  // Deck
  const deckGeo = new THREE.BoxGeometry(4.2, 0.2, 16.5);
  const deck = new THREE.Mesh(deckGeo, deckMat);
  deck.position.y = 0.1;
  group.add(deck);

  // Island Structure
  const islandBaseGeo = new THREE.BoxGeometry(1.5, 1.5, 4);
  const islandBase = new THREE.Mesh(islandBaseGeo, islandMat);
  islandBase.position.set(1.5, 1, 2);
  group.add(islandBase);

  const towerGeo = new THREE.BoxGeometry(1, 1, 2);
  const tower = new THREE.Mesh(towerGeo, islandMat);
  tower.position.set(1.5, 2.25, 2);
  group.add(tower);

  // Radar Dish
  const radarGeo = new THREE.CylinderGeometry(0.5, 0.5, 0.1, 8);
  radarGeo.rotateX(Math.PI / 2);
  const radar = new THREE.Mesh(radarGeo, radarMat);
  radar.position.set(1.5, 2.8, 2);
  group.add(radar);

  // Simple details: Gun turrets
  const turretGeo = new THREE.CylinderGeometry(0.4, 0.4, 0.5, 8);
  const turret1 = new THREE.Mesh(turretGeo, hullMat);
  turret1.position.set(0, 0.4, -6);
  group.add(turret1);
  
  const gunBarrelGeo = new THREE.CylinderGeometry(0.1, 0.1, 1.5, 8);
  gunBarrelGeo.rotateX(Math.PI / 2);
  const gunBarrel = new THREE.Mesh(gunBarrelGeo, hullMat);
  gunBarrel.position.set(0, 0.4, -6.75);
  group.add(gunBarrel);

  const turret2 = new THREE.Mesh(turretGeo, hullMat);
  turret2.position.set(0, 0.4, 6);
  group.add(turret2);
  
  const gunBarrel2 = new THREE.Mesh(gunBarrelGeo, hullMat);
  gunBarrel2.position.set(0, 0.4, 6.75);
  group.add(gunBarrel2);

  return group;
}

export function makeBullet({ enemy = false } = {}) {
  const group = new THREE.Group();
  const color = enemy ? 0xff4500 : 0xffff00;
  const mat = new THREE.MeshBasicMaterial({ color: color });
  
  const geo = new THREE.SphereGeometry(0.15, 8, 8);
  const mesh = new THREE.Mesh(geo, mat);
  group.add(mesh);
  
  // Add a small trail for visibility
  const trailGeo = new THREE.ConeGeometry(0.1, 0.5, 8);
  trailGeo.rotateX(Math.PI / 2);
  const trail = new THREE.Mesh(trailGeo, mat);
  trail.position.z = 0.35;
  group.add(trail);
  
  return group;
}

export function makePickup() {
  const group = new THREE.Group();
  const mat = new THREE.MeshStandardMaterial({ 
    color: 0x00ff00, 
    emissive: 0x00aa00, 
    flatShading: true 
  });
  
  const geo = new THREE.OctahedronGeometry(0.3, 0);
  const mesh = new THREE.Mesh(geo, mat);
  group.add(mesh);
  
  // Inner core
  const coreGeo = new THREE.IcosahedronGeometry(0.15, 0);
  const coreMat = new THREE.MeshBasicMaterial({ color: 0xffffff });
  const core = new THREE.Mesh(coreGeo, coreMat);
  group.add(core);
  
  return group;
}