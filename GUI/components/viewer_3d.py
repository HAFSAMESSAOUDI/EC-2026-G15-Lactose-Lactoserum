"""
Visualiseur 3D interactif (Three.js / WebGL) du site industriel de valorisation
du lactosérum en α-lactose monohydraté cristallisé.
Inclut : sélection par clic (Raycasting), transitions caméra fluides,
anti-collision des étiquettes 3D et panneau télémétrique temps réel.
"""

import json
from typing import Dict

import streamlit.components.v1 as components


def render_3d_plant_viewer(
    simulation: Dict,
    parameters: Dict,
    mvr_enabled: bool = False,
    height: int = 560,
    initial_stage: str = "site",
) -> None:
    """
    Affiche la scène 3D interactive (WebGL / Three.js) pilotée par les résultats
    temps réel de la simulation Python.
    """
    res = simulation["results"]
    streams = simulation["streams"]
    metrics = {
        "feed_kg_h": round(res["feed_flow_kg_h"], 1),
        "feed_t_c": round(parameters.get("feed_temperature", 30.0), 1),
        "uf_ret_pct": round(parameters.get("uf_protein_retention", 0.98) * 100.0, 1),
        "uf_perm_kg_h": round(streams["permeate_uf"].total_flow, 1),
        "wpc_kg_h": round(streams["retentate_uf"].total_flow, 2),
        "ro_on": bool(parameters.get("ro_enabled", True)),
        "ro_dm_pct": round(res["ro_dry_matter_percent"], 1),
        "ro_water_kg_h": round(streams["ro_water"].total_flow, 1),
        "evap_dm_pct": round(res["concentrate_dry_matter_percent"], 1),
        "evap_t_c": round(parameters.get("evap_temperature", 71.0), 1),
        "evap_p_kpa": round(parameters.get("evap_pressure", 30.0), 1),
        "evap_kw": round(res["evaporation_energy_kW"], 1),
        "water_evap_kg_h": round(res["evaporated_water_kg_h"], 1),
        "conc_kg_h": round(streams["concentrate"].total_flow, 1),
        "cryst_t_final": round(res["final_temperature_C"], 1),
        "cryst_yield_pct": round(res["crystallization_yield_percent"], 1),
        "cryst_mono_kg_h": round(res["crystallized_monohydrate_kg_h"], 2),
        "cake_kg_h": round(streams["cake"].total_flow, 2),
        "ml_kg_h": round(streams["mother_liquor"].total_flow, 2),
        "dry_on": bool(parameters.get("include_drying", True)),
        "dry_lactose_kg_h": round(res["dry_product_kg_h"], 2),
        "purity_pct": round(res["crystal_purity_dry_percent"], 1),
        "mvr": bool(mvr_enabled),
    }
    metrics_json = json.dumps(metrics)

    html = f"""
<!DOCTYPE html>
<html lang="fr">
<head>
<meta charset="utf-8" />
<style>
  @import url('https://fonts.googleapis.com/css2?family=Inter:wght@500;600;700;800&family=JetBrains+Mono:wght@600;700&display=swap');
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  body {{
    background: transparent;
    color: #F1F5F9;
    font-family: "Inter", "Segoe UI", sans-serif;
    overflow: hidden;
    user-select: none;
  }}
  .viewer-shell {{
    background: linear-gradient(180deg, #0E1C2F 0%, #091321 100%);
    border: 1px solid rgba(148, 163, 184, 0.22);
    border-radius: 16px;
    padding: 10px 12px 12px 12px;
    height: {height}px;
    display: flex;
    flex-direction: column;
    gap: 8px;
    box-shadow: 0 12px 32px rgba(0, 0, 0, 0.42);
  }}
  .viewer-header {{
    display: flex;
    justify-content: space-between;
    align-items: center;
    flex-wrap: wrap;
    gap: 6px;
    padding: 0 4px;
  }}
  .viewer-title {{
    font-size: 13.5px;
    font-weight: 800;
    color: #F8FAFC;
    letter-spacing: 0.2px;
  }}
  .viewer-sub {{
    font-size: 11px;
    color: #94A3B8;
  }}
  .tab-bar, .ctrl-bar {{
    display: flex;
    flex-wrap: wrap;
    gap: 5px;
    align-items: center;
  }}
  .tab-bar {{
    background: rgba(8, 17, 30, 0.72);
    border: 1px solid rgba(148, 163, 184, 0.16);
    border-radius: 10px;
    padding: 4px 6px;
  }}
  .pill-btn {{
    background: #13253C;
    color: #CBD5E1;
    border: 1px solid rgba(148, 163, 184, 0.22);
    border-radius: 8px;
    padding: 4px 10px;
    font-size: 11px;
    font-weight: 700;
    cursor: pointer;
    transition: all 0.15s ease;
  }}
  .pill-btn:hover {{
    border-color: #E2B76A;
    color: #F8FAFC;
    background: #1B3352;
  }}
  .pill-btn.active {{
    background: rgba(226, 183, 106, 0.2);
    border-color: #E2B76A;
    color: #E2B76A;
  }}
  .tab-bar .pill-btn {{
    background: transparent;
    border-color: transparent;
  }}
  .tab-bar .pill-btn.active {{
    background: rgba(56, 189, 248, 0.16);
    border: 1px solid rgba(56, 189, 248, 0.65);
    color: #38BDF8;
  }}
  .canvas-wrap {{
    position: relative;
    flex: 1;
    min-height: 0;
    border-radius: 12px;
    overflow: hidden;
    border: 1px solid rgba(148, 163, 184, 0.2);
    background: radial-gradient(circle at 50% 20%, #162B45 0%, #0A1524 72%, #070F1B 100%);
  }}
  #three-canvas {{
    width: 100%;
    height: 100%;
    display: block;
    cursor: grab;
  }}
  #three-canvas:active {{ cursor: grabbing; }}
  .labels-layer {{
    position: absolute;
    inset: 0;
    pointer-events: none;
    overflow: hidden;
  }}
  .badge-3d {{
    position: absolute;
    transform: translate(-50%, -100%);
    background: rgba(10, 21, 36, 0.90);
    color: #F1F5F9;
    border: 1px solid rgba(226, 183, 106, 0.65);
    border-radius: 8px;
    padding: 3px 8px;
    font-size: 10.5px;
    font-weight: 700;
    white-space: nowrap;
    box-shadow: 0 4px 14px rgba(0, 0, 0, 0.55);
    backdrop-filter: blur(6px);
    transition: border-color 0.15s ease;
  }}
  .badge-3d span {{
    color: #38BDF8;
    font-family: "JetBrains Mono", monospace;
    font-size: 10px;
  }}
  .badge-3d.is-selected {{
    border-color: #38BDF8;
    background: rgba(17, 37, 62, 0.96);
  }}
  .hud-card {{
    position: absolute;
    left: 12px;
    bottom: 12px;
    max-width: 340px;
    background: rgba(9, 19, 34, 0.90);
    border: 1px solid rgba(56, 189, 248, 0.45);
    border-radius: 10px;
    padding: 8px 11px;
    backdrop-filter: blur(8px);
    box-shadow: 0 8px 22px rgba(0, 0, 0, 0.5);
    pointer-events: none;
  }}
  .hud-title {{
    font-size: 11.5px;
    font-weight: 800;
    color: #E2B76A;
    margin-bottom: 3px;
  }}
  .hud-body {{
    font-size: 11px;
    color: #CBD5E1;
    line-height: 1.4;
    font-family: "JetBrains Mono", monospace;
  }}
  .live-chip {{
    position: absolute;
    right: 12px;
    bottom: 12px;
    background: rgba(17, 56, 50, 0.92);
    color: #D1FAE5;
    border: 1px solid #34D399;
    border-radius: 8px;
    padding: 5px 11px;
    font-size: 11px;
    font-weight: 700;
    font-family: "JetBrains Mono", monospace;
    pointer-events: none;
  }}
</style>
</head>
<body>
<div class="viewer-shell">
  <div class="viewer-header">
    <div class="viewer-title">Jumeau 3D Interactif · Unité de Valorisation du Lactosérum</div>
    <div class="viewer-sub">Cliquer sur un équipement pour inspecter · Glisser : orbite 360° · Molette : zoom</div>
  </div>

  <div class="tab-bar" id="stage-tabs">
    <button class="pill-btn" data-stage="site">Site Complet</button>
    <button class="pill-btn" data-stage="line">Chaîne 3D</button>
    <button class="pill-btn" data-stage="uf">1. Réception &amp; UF</button>
    <button class="pill-btn" data-stage="ro">2. Osmose Inverse</button>
    <button class="pill-btn" data-stage="evap">3. Évaporation</button>
    <button class="pill-btn" data-stage="cryst">4. Cristallisation</button>
    <button class="pill-btn" data-stage="sep">5. Séparation</button>
    <button class="pill-btn" data-stage="dry">6. Séchage &amp; Silo</button>
  </div>

  <div class="ctrl-bar">
    <button class="pill-btn active" id="btn-iso">Vue Iso</button>
    <button class="pill-btn" id="btn-front">Face</button>
    <button class="pill-btn" id="btn-top">Dessus</button>
    <button class="pill-btn active" id="btn-cut">Coupe 3D</button>
    <button class="pill-btn active" id="btn-ops">Opérateurs</button>
    <button class="pill-btn" id="btn-rot">Rotation auto</button>
    <button class="pill-btn active" id="btn-lbl">Étiquettes</button>
    <button class="pill-btn" id="btn-rst">Réinitialiser</button>
  </div>

  <div class="canvas-wrap" id="canvas-wrap">
    <canvas id="three-canvas"></canvas>
    <div class="labels-layer" id="labels-layer"></div>
    <div class="hud-card" id="hud-card">
      <div class="hud-title" id="hud-title">Vue d'ensemble · Site LactoSim</div>
      <div class="hud-body" id="hud-body">Alim. {metrics['feed_kg_h']} kg/h → Lactose sec {metrics['dry_lactose_kg_h']} kg/h ({metrics['purity_pct']}% pureté)</div>
    </div>
    <div class="live-chip">Prod. {metrics['dry_lactose_kg_h']} kg/h · Rend. {metrics['cryst_yield_pct']}%</div>
  </div>
</div>

<script src="https://cdnjs.cloudflare.com/ajax/libs/three.js/r128/three.min.js"></script>
<script>
(function() {{
  const M = {metrics_json};
  const wrap = document.getElementById('canvas-wrap');
  const canvas = document.getElementById('three-canvas');
  const labelsLayer = document.getElementById('labels-layer');
  const hudTitle = document.getElementById('hud-title');
  const hudBody = document.getElementById('hud-body');

  if (typeof THREE === 'undefined') {{
    hudTitle.textContent = 'Rendu WebGL hors-ligne';
    hudBody.textContent = 'Three.js requiert un accès réseau ; utilisez le schéma PFD vectoriel 2D ci-dessus.';
    return;
  }}

  const scene = new THREE.Scene();
  scene.fog = new THREE.FogExp2(0x0a1524, 0.014);

  const camera = new THREE.PerspectiveCamera(40, wrap.clientWidth / wrap.clientHeight, 0.1, 250);
  const renderer = new THREE.WebGLRenderer({{ canvas, antialias: true, alpha: true }});
  renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
  renderer.setSize(wrap.clientWidth, wrap.clientHeight);
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = THREE.PCFSoftShadowMap;

  // Studio Lighting
  const hemi = new THREE.HemisphereLight(0xdbeafe, 0x1e293b, 0.85);
  scene.add(hemi);
  const keyLight = new THREE.DirectionalLight(0xfff1d6, 1.15);
  keyLight.position.set(16, 26, 18);
  keyLight.castShadow = true;
  keyLight.shadow.mapSize.width = 1024;
  keyLight.shadow.mapSize.height = 1024;
  scene.add(keyLight);
  const rimLight = new THREE.DirectionalLight(0x38bdf8, 0.55);
  rimLight.position.set(-18, 12, -16);
  scene.add(rimLight);

  let currentStage = '{initial_stage}';
  let cutaway = true;
  let showOperators = true;
  let autoRotate = false;
  let showLabels = true;

  // Smooth interpolated camera orbit
  let theta = 0.68, phi = 1.05, radius = 29;
  let target = new THREE.Vector3(1.2, 1.6, 0.3);
  let dstTheta = theta, dstPhi = phi, dstRadius = radius;
  let dstTarget = target.clone();

  const stageInfo = {{
    site:  {{ t: 0.68, p: 1.06, r: 30, x: 1.2,  y: 1.6, z: 0.3, title: "Site Industriel Complet", body: `Alim. ${{M.feed_kg_h}} kg/h → Lactose sec ${{M.dry_lactose_kg_h}} kg/h | Rend. ${{M.cryst_yield_pct}}%` }},
    line:  {{ t: 0.48, p: 1.10, r: 23, x: 1.5,  y: 1.7, z: 0.5, title: "Chaîne de Valorisation 3D", body: `UF (${{M.uf_ret_pct}}%) → OI (${{M.ro_on ? M.ro_dm_pct + '% MS' : 'Bypass'}}) → Évap (${{M.evap_dm_pct}}% MS) → Crist. (${{M.cryst_t_final}}°C)` }},
    uf:    {{ t: 0.58, p: 1.08, r: 9.5, x: -7.8, y: 1.6, z: 0.5, title: "1. Réception & Ultrafiltration", body: `Entrée : ${{M.feed_kg_h}} kg/h (${{M.feed_t_c}}°C) | Rétention prot. : ${{M.uf_ret_pct}}% | WPC : ${{M.wpc_kg_h}} kg/h` }},
    ro:    {{ t: 0.58, p: 1.08, r: 8.8, x: -3.6, y: 1.4, z: 0.5, title: "2. Osmose Inverse Haute Pression", body: M.ro_on ? `Active · Sortie ${{M.ro_dm_pct}}% MS | Eau pure extraite : ${{M.ro_water_kg_h}} kg/h` : "Mode Bypass actif (pas de pré-concentration membranaire)" }},
    evap:  {{ t: 0.55, p: 1.06, r: 10.5, x: 0.8, y: 2.3, z: 0.5, title: "3. Évaporation Sous Vide" + (M.mvr ? " + MVR" : ""), body: `T = ${{M.evap_t_c}}°C · P = ${{M.evap_p_kpa}} kPa | Eau évap. ${{M.water_evap_kg_h}} kg/h | ${{M.evap_kw}} kW` }},
    cryst: {{ t: 0.55, p: 1.08, r: 10.5, x: 5.7, y: 1.8, z: 0.5, title: "4. Cristallisation Étagée", body: `T_finale = ${{M.cryst_t_final}}°C | Cristaux α-monohydratés : ${{M.cryst_mono_kg_h}} kg/h | Rend. ${{M.cryst_yield_pct}}%` }},
    sep:   {{ t: 0.55, p: 1.10, r: 8.2, x: 9.4,  y: 1.3, z: 0.5, title: "5. Séparation Solide / Liquide", body: `Gâteau humide : ${{M.cake_kg_h}} kg/h | Liqueur mère rejetée : ${{M.ml_kg_h}} kg/h` }},
    dry:   {{ t: 0.58, p: 1.08, r: 9.2, x: 12.2, y: 1.8, z: 0.5, title: "6. Séchage Doux & Silo Lactose", body: `Produit sec : ${{M.dry_lactose_kg_h}} kg/h | Pureté cristaux : ${{M.purity_pct}}% (${{M.dry_on ? 'Sécheur actif' : 'Inactif'}})` }}
  }};

  function setStage(stage, preserveAngle) {{
    currentStage = stage;
    siteExtras.visible = (stage === 'site');
    const pr = stageInfo[stage] || stageInfo.site;
    if (!preserveAngle) {{
      dstTheta = pr.t; dstPhi = pr.p; dstRadius = pr.r;
    }}
    dstTarget.set(pr.x, pr.y, pr.z);
    hudTitle.textContent = pr.title;
    hudBody.textContent = pr.body;
    document.querySelectorAll('#stage-tabs .pill-btn').forEach((b) => {{
      b.classList.toggle('active', b.dataset.stage === stage);
    }});
    badgeEls.forEach((b) => {{
      b.el.classList.toggle('is-selected', b.anc.stageKey === stage);
    }});
  }}

  const siteExtras = new THREE.Group();
  const lineGroup = new THREE.Group();
  const operatorsGroup = new THREE.Group();
  scene.add(siteExtras, lineGroup, operatorsGroup);

  const glassMeshes = [];
  const agitators = [];
  const flowParticles = [];
  const crystalParticles = [];
  const labelAnchors = [];
  const pickables = [];

  function tagPickable(obj, stageKey) {{
    obj.traverse((child) => {{
      if (child.isMesh) {{
        child.userData.stageKey = stageKey;
        child.castShadow = true;
        child.receiveShadow = true;
        pickables.push(child);
      }}
    }});
  }}

  // Materials
  const matFloor = new THREE.MeshStandardMaterial({{ color: 0x162232, roughness: 0.88, metalness: 0.1 }});
  const matPlinth = new THREE.MeshStandardMaterial({{ color: 0x243449, roughness: 0.75, metalness: 0.2 }});
  const matSteel = new THREE.MeshStandardMaterial({{ color: 0xcbd5e1, metalness: 0.65, roughness: 0.28 }});
  const matDarkSteel = new THREE.MeshStandardMaterial({{ color: 0x334155, metalness: 0.6, roughness: 0.35 }});
  const matCopper = new THREE.MeshStandardMaterial({{ color: 0xd97706, metalness: 0.65, roughness: 0.28 }});
  const matGold = new THREE.MeshStandardMaterial({{ color: 0xe2b76a, metalness: 0.55, roughness: 0.3 }});
  const matCyan = new THREE.MeshStandardMaterial({{ color: 0x38bdf8, metalness: 0.35, roughness: 0.25 }});
  const matBuilding = new THREE.MeshStandardMaterial({{ color: 0x1e293b, roughness: 0.8 }});
  const matRoof = new THREE.MeshStandardMaterial({{ color: 0x0f172a, roughness: 0.7 }});
  const matWhey = new THREE.MeshStandardMaterial({{ color: 0xfde68a, transparent: true, opacity: 0.65, roughness: 0.2 }});
  const matConc = new THREE.MeshStandardMaterial({{ color: 0xf59e0b, transparent: true, opacity: 0.72, roughness: 0.2 }});
  const matWater = new THREE.MeshStandardMaterial({{ color: 0x38bdf8, transparent: true, opacity: 0.66, roughness: 0.18 }});

  function makeVesselMat(hexColor) {{
    const m = new THREE.MeshStandardMaterial({{
      color: hexColor,
      metalness: 0.32,
      roughness: 0.22,
      transparent: true,
      opacity: cutaway ? 0.34 : 0.92,
      side: THREE.DoubleSide
    }});
    glassMeshes.push(m);
    return m;
  }}

  // Industrial Concrete Pad + Grid
  const floor = new THREE.Mesh(new THREE.BoxGeometry(34, 0.2, 16), matFloor);
  floor.position.set(2.0, -0.1, 0.3);
  floor.receiveShadow = true;
  scene.add(floor);

  const gridHelper = new THREE.GridHelper(34, 34, 0x294666, 0x182b42);
  gridHelper.position.set(2.0, 0.01, 0.3);
  scene.add(gridHelper);

  const plinth = new THREE.Mesh(new THREE.BoxGeometry(25.5, 0.12, 5.2), matPlinth);
  plinth.position.set(2.2, 0.06, 0.5);
  plinth.receiveShadow = true;
  scene.add(plinth);

  // Site Extras
  function addBuilding(x, z, w, h, d, labelText) {{
    const b = new THREE.Mesh(new THREE.BoxGeometry(w, h, d), matBuilding);
    b.position.set(x, h / 2 + 0.05, z);
    b.castShadow = true; b.receiveShadow = true;
    siteExtras.add(b);
    const roof = new THREE.Mesh(new THREE.BoxGeometry(w + 0.25, 0.18, d + 0.25), matRoof);
    roof.position.set(x, h + 0.14, z);
    siteExtras.add(roof);
    if (labelText) {{
      labelAnchors.push({{ pos: new THREE.Vector3(x, h + 0.75, z), html: labelText, stage: 'site', stageKey: 'site' }});
    }}
  }}
  addBuilding(-8.8, -4.0, 4.6, 2.2, 2.8, 'Labo QC &amp; Contrôle');
  addBuilding(11.6, -4.0, 4.8, 2.4, 3.0, 'Magasin &amp; Ensachage');

  // Tanker Truck
  const truck = new THREE.Group();
  const cab = new THREE.Mesh(new THREE.BoxGeometry(1.1, 1.0, 1.0), matCopper);
  cab.position.set(-10.8, 0.62, 3.6);
  const trTank = new THREE.Mesh(new THREE.CylinderGeometry(0.54, 0.54, 2.7, 16), matSteel);
  trTank.rotation.z = Math.PI / 2;
  trTank.position.set(-8.8, 0.78, 3.6);
  truck.add(cab, trTank);
  siteExtras.add(truck);

  // Helper Tank
  function addTank(stageKey, x, z, r, h, vesselColor, liquidMat, fillRatio, hasAgitator, coneBottom) {{
    const g = new THREE.Group();
    const yBase = coneBottom ? 0.95 : 0.2;
    const body = new THREE.Mesh(new THREE.CylinderGeometry(r, r, h, 24, 1, true), makeVesselMat(vesselColor));
    body.position.set(x, h / 2 + yBase, z);
    g.add(body);

    const topCap = new THREE.Mesh(new THREE.CylinderGeometry(r * 1.02, r * 1.02, 0.09, 24), matDarkSteel);
    topCap.position.set(x, h + yBase, z);
    g.add(topCap);

    // Flange rings
    [yBase + 0.15, yBase + h - 0.15].forEach((ry) => {{
      const ring = new THREE.Mesh(new THREE.TorusGeometry(r * 1.01, 0.035, 8, 28), matSteel);
      ring.rotation.x = Math.PI / 2;
      ring.position.set(x, ry, z);
      g.add(ring);
    }});

    if (coneBottom) {{
      const cone = new THREE.Mesh(new THREE.ConeGeometry(r, 0.95, 24), makeVesselMat(vesselColor));
      cone.rotation.x = Math.PI;
      cone.position.set(x, 0.48, z);
      g.add(cone);
    }}
    if (liquidMat && fillRatio > 0) {{
      const lh = h * fillRatio;
      const liq = new THREE.Mesh(new THREE.CylinderGeometry(r * 0.91, r * 0.91, lh, 20), liquidMat);
      liq.position.set(x, lh / 2 + yBase + 0.02, z);
      g.add(liq);
    }}
    if (hasAgitator) {{
      const motor = new THREE.Mesh(new THREE.CylinderGeometry(0.16, 0.18, 0.35, 12), matDarkSteel);
      motor.position.set(x, h + yBase + 0.22, z);
      g.add(motor);
      const ag = new THREE.Group();
      ag.position.set(x, yBase + h * 0.45, z);
      const shaft = new THREE.Mesh(new THREE.CylinderGeometry(0.045, 0.045, h * 0.9, 8), matGold);
      ag.add(shaft);
      for (let i = -1; i <= 1; i++) {{
        const blade = new THREE.Mesh(new THREE.BoxGeometry(r * 1.35, 0.07, 0.2), matGold);
        blade.position.y = i * (h * 0.24);
        blade.rotation.y = i * 0.6;
        ag.add(blade);
      }}
      g.add(ag);
      agitators.push(ag);
    }}
    tagPickable(g, stageKey);
    lineGroup.add(g);
    return g;
  }}

  // 1. Réception & UF
  addTank('uf', -9.2, 0.5, 0.72, 2.7, 0x94a3b8, matWhey, 0.78, true, false);
  const ufGroup = new THREE.Group();
  for (let i = 0; i < 3; i++) {{
    const mod = new THREE.Mesh(new THREE.CylinderGeometry(0.16, 0.16, 1.9, 14), matSteel);
    mod.rotation.z = Math.PI / 2;
    mod.position.set(-6.6, 0.75 + i * 0.44, 0.5);
    ufGroup.add(mod);
  }}
  tagPickable(ufGroup, 'uf');
  lineGroup.add(ufGroup);
  labelAnchors.push({{
    pos: new THREE.Vector3(-7.9, 3.6, 0.5),
    html: `1. Réception &amp; UF · <span>${{M.feed_kg_h}} kg/h (${{M.uf_ret_pct}}%)</span>`,
    stage: 'all', stageKey: 'uf'
  }});

  // 2. Osmose Inverse
  const roGroup = new THREE.Group();
  const roPump = new THREE.Mesh(new THREE.CylinderGeometry(0.24, 0.24, 0.48, 14), M.ro_on ? matCyan : matDarkSteel);
  roPump.rotation.z = Math.PI / 2;
  roPump.position.set(-4.8, 0.55, 0.5);
  roGroup.add(roPump);
  for (let i = 0; i < 4; i++) {{
    const ro = new THREE.Mesh(new THREE.CylinderGeometry(0.17, 0.17, 2.0, 14), M.ro_on ? matWater : matDarkSteel);
    ro.rotation.z = Math.PI / 2;
    ro.position.set(-3.4, 0.65 + i * 0.40, 0.5);
    roGroup.add(ro);
  }}
  const roFrame = new THREE.Mesh(new THREE.BoxGeometry(2.15, 1.95, 0.85), makeVesselMat(0x38bdf8));
  roFrame.position.set(-3.4, 1.15, 0.5);
  roGroup.add(roFrame);
  tagPickable(roGroup, 'ro');
  lineGroup.add(roGroup);
  labelAnchors.push({{
    pos: new THREE.Vector3(-3.4, 2.75, 0.5),
    html: `2. Osmose Inverse · <span>${{M.ro_on ? M.ro_dm_pct + '% MS' : 'Bypass'}}</span>`,
    stage: 'all', stageKey: 'ro'
  }});

  // 3. Évaporation sous vide + MVR
  addTank('evap', 0.3, 0.5, 0.9, 3.9, 0x38bdf8, matConc, 0.58, false, true);
  addTank('evap', 2.1, 1.4, 0.52, 2.5, 0x60a5fa, matWater, 0.45, false, false);
  if (M.mvr) {{
    const mvrGroup = new THREE.Group();
    const comp = new THREE.Mesh(new THREE.CylinderGeometry(0.42, 0.42, 0.95, 18), matCopper);
    comp.rotation.z = Math.PI / 2;
    comp.position.set(1.2, 4.45, 0.95);
    mvrGroup.add(comp);
    tagPickable(mvrGroup, 'evap');
    lineGroup.add(mvrGroup);
  }}
  labelAnchors.push({{
    pos: new THREE.Vector3(0.8, 5.45, 0.5),
    html: `3. Évaporation${{M.mvr ? ' + MVR' : ''}} · <span>${{M.evap_dm_pct}}% MS · ${{M.evap_kw}} kW</span>`,
    stage: 'all', stageKey: 'evap'
  }});

  // 4. Cristallisation étagée (2 cuves agitées + cristaux)
  addTank('cryst', 4.6, 0.5, 0.88, 2.8, 0x2dd4bf, matConc, 0.80, true, true);
  addTank('cryst', 6.8, 0.5, 0.88, 2.6, 0x2dd4bf, matConc, 0.82, true, true);
  [4.6, 6.8].forEach((cx) => {{
    for (let i = 0; i < 14; i++) {{
      const cry = new THREE.Mesh(new THREE.OctahedronGeometry(0.068), matGold);
      cry.position.set(cx + (Math.random() - 0.5) * 1.0, 1.2 + Math.random() * 1.6, 0.5 + (Math.random() - 0.5) * 1.0);
      lineGroup.add(cry);
      crystalParticles.push({{ mesh: cry, baseY: cry.position.y, phase: Math.random() * 6.28 }});
    }}
  }});
  labelAnchors.push({{
    pos: new THREE.Vector3(5.7, 4.35, 0.5),
    html: `4. Cristallisation · <span>${{M.cryst_t_final}}°C · ${{M.cryst_yield_pct}}%</span>`,
    stage: 'all', stageKey: 'cryst'
  }});

  // 5. Séparation S/L (Centrifugeuse)
  const sepGroup = new THREE.Group();
  const centBody = new THREE.Mesh(new THREE.CylinderGeometry(0.58, 0.50, 1.5, 18), matCopper);
  centBody.rotation.z = Math.PI / 2;
  centBody.position.set(9.4, 1.0, 0.5);
  const centBase = new THREE.Mesh(new THREE.BoxGeometry(1.6, 0.4, 0.9), matDarkSteel);
  centBase.position.set(9.4, 0.3, 0.5);
  sepGroup.add(centBody, centBase);
  tagPickable(sepGroup, 'sep');
  lineGroup.add(sepGroup);
  labelAnchors.push({{
    pos: new THREE.Vector3(9.4, 2.3, 0.5),
    html: `5. Séparation · <span>Gâteau ${{M.cake_kg_h}} kg/h</span>`,
    stage: 'all', stageKey: 'sep'
  }});

  // 6. Sécheur à lit fluidisé & Silo Lactose
  const dryGroup = new THREE.Group();
  const bed = new THREE.Mesh(new THREE.BoxGeometry(1.6, 1.7, 1.1), makeVesselMat(0xf59e0b));
  bed.position.set(11.6, 1.05, 0.5);
  const cyc = new THREE.Mesh(new THREE.ConeGeometry(0.38, 1.1, 16), matSteel);
  cyc.rotation.x = Math.PI;
  cyc.position.set(11.6, 2.55, 0.5);
  dryGroup.add(bed, cyc);
  tagPickable(dryGroup, 'dry');
  lineGroup.add(dryGroup);
  addTank('dry', 13.4, 0.5, 0.68, 2.8, 0x34d399, matGold, 0.70, false, true);
  labelAnchors.push({{
    pos: new THREE.Vector3(12.5, 4.1, 0.5),
    html: `6. Séchage &amp; Silo · <span>${{M.dry_lactose_kg_h}} kg/h</span>`,
    stage: 'all', stageKey: 'dry'
  }});

  // Tuyauteries + Particules de flux
  const pipeSpecs = [
    {{ from: [-8.5, 1.4, 0.5], to: [-7.5, 1.4, 0.5], color: 0xfde68a }},
    {{ from: [-5.6, 1.4, 0.5], to: [-4.5, 1.4, 0.5], color: 0x38bdf8 }},
    {{ from: [-2.3, 1.4, 0.5], to: [-0.6, 1.8, 0.5], color: 0x38bdf8 }},
    {{ from: [1.2,  1.6, 0.5], to: [3.7,  1.6, 0.5], color: 0xf59e0b }},
    {{ from: [5.5,  1.5, 0.5], to: [5.9,  1.5, 0.5], color: 0xe2b76a }},
    {{ from: [7.7,  1.4, 0.5], to: [8.6,  1.1, 0.5], color: 0xe2b76a }},
    {{ from: [10.2, 1.1, 0.5], to: [10.8, 1.2, 0.5], color: 0x2dd4bf }},
    {{ from: [12.4, 1.4, 0.5], to: [12.7, 1.8, 0.5], color: 0x34d399 }},
  ];
  if (M.mvr) {{
    pipeSpecs.push({{ from: [2.1, 4.0, 1.4], to: [1.5, 4.45, 0.95], color: 0xfb923c }});
    pipeSpecs.push({{ from: [0.8, 4.45, 0.95], to: [0.3, 4.7, 0.5], color: 0xfb923c }});
  }}

  pipeSpecs.forEach((p) => {{
    const v1 = new THREE.Vector3(...p.from);
    const v2 = new THREE.Vector3(...p.to);
    const dist = v1.distanceTo(v2);
    const cyl = new THREE.Mesh(
      new THREE.CylinderGeometry(0.075, 0.075, dist, 10),
      new THREE.MeshStandardMaterial({{ color: 0x64748b, metalness: 0.6, roughness: 0.3 }})
    );
    cyl.position.copy(v1).add(v2).multiplyScalar(0.5);
    cyl.quaternion.setFromUnitVectors(new THREE.Vector3(0, 1, 0), v2.clone().sub(v1).normalize());
    lineGroup.add(cyl);

    for (let k = 0; k < 3; k++) {{
      const sp = new THREE.Mesh(new THREE.SphereGeometry(0.10, 8, 8), new THREE.MeshBasicMaterial({{ color: p.color }}));
      lineGroup.add(sp);
      flowParticles.push({{ mesh: sp, v1, v2, t: k / 3 }});
    }}
  }});

  // Opérateurs 3D
  [[-7.8, 2.2], [-3.4, 2.2], [0.5, 2.3], [5.7, 2.2], [9.4, 2.1], [12.1, 2.2]].forEach(([ox, oz]) => {{
    const op = new THREE.Group();
    const legs = new THREE.Mesh(new THREE.CylinderGeometry(0.10, 0.10, 0.6, 8), matDarkSteel);
    legs.position.y = 0.35;
    const torso = new THREE.Mesh(new THREE.CylinderGeometry(0.14, 0.12, 0.6, 8), matCyan);
    torso.position.y = 0.9;
    const head = new THREE.Mesh(new THREE.SphereGeometry(0.13, 10, 10), new THREE.MeshStandardMaterial({{ color: 0xf1f5f9 }}));
    head.position.y = 1.36;
    const helmet = new THREE.Mesh(new THREE.SphereGeometry(0.145, 10, 6, 0, Math.PI * 2, 0, Math.PI / 2), matGold);
    helmet.position.y = 1.40;
    op.add(legs, torso, head, helmet);
    op.position.set(ox, 0.08, oz);
    operatorsGroup.add(op);
  }});

  // Raycaster pour cliquer un équipement 3D
  const raycaster = new THREE.Raycaster();
  const pointer = new THREE.Vector2();
  let downX = 0, downY = 0;
  let dragging = false, lastX = 0, lastY = 0;

  canvas.addEventListener('mousedown', (e) => {{
    dragging = true;
    downX = lastX = e.clientX;
    downY = lastY = e.clientY;
  }});
  window.addEventListener('mouseup', (e) => {{
    if (dragging && Math.hypot(e.clientX - downX, e.clientY - downY) < 5) {{
      const rect = canvas.getBoundingClientRect();
      pointer.x = ((e.clientX - rect.left) / rect.width) * 2 - 1;
      pointer.y = -((e.clientY - rect.top) / rect.height) * 2 + 1;
      raycaster.setFromCamera(pointer, camera);
      const hits = raycaster.intersectObjects(pickables, false);
      if (hits.length > 0 && hits[0].object.userData.stageKey) {{
        setStage(hits[0].object.userData.stageKey);
      }}
    }}
    dragging = false;
  }});
  window.addEventListener('mousemove', (e) => {{
    const rect = canvas.getBoundingClientRect();
    pointer.x = ((e.clientX - rect.left) / rect.width) * 2 - 1;
    pointer.y = -((e.clientY - rect.top) / rect.height) * 2 + 1;
    if (!dragging) {{
      raycaster.setFromCamera(pointer, camera);
      const hits = raycaster.intersectObjects(pickables, false);
      canvas.style.cursor = hits.length > 0 ? 'pointer' : 'grab';
      return;
    }}
    const dx = e.clientX - lastX;
    const dy = e.clientY - lastY;
    lastX = e.clientX; lastY = e.clientY;
    dstTheta -= dx * 0.007;
    dstPhi = Math.max(0.22, Math.min(1.48, dstPhi - dy * 0.007));
  }});
  canvas.addEventListener('wheel', (e) => {{
    e.preventDefault();
    dstRadius = Math.max(4.5, Math.min(48, dstRadius + e.deltaY * 0.015));
  }}, {{ passive: false }});

  document.querySelectorAll('#stage-tabs .pill-btn').forEach((btn) => {{
    btn.addEventListener('click', () => setStage(btn.dataset.stage));
  }});
  document.getElementById('btn-iso').addEventListener('click', () => {{ dstTheta = 0.68; dstPhi = 1.05; }});
  document.getElementById('btn-front').addEventListener('click', () => {{ dstTheta = 0.0; dstPhi = 1.32; }});
  document.getElementById('btn-top').addEventListener('click', () => {{ dstTheta = 0.01; dstPhi = 0.24; }});
  document.getElementById('btn-cut').addEventListener('click', (e) => {{
    cutaway = !cutaway;
    e.target.classList.toggle('active', cutaway);
    glassMeshes.forEach((m) => {{ m.opacity = cutaway ? 0.34 : 0.92; }});
  }});
  document.getElementById('btn-ops').addEventListener('click', (e) => {{
    showOperators = !showOperators;
    operatorsGroup.visible = showOperators;
    e.target.classList.toggle('active', showOperators);
  }});
  document.getElementById('btn-rot').addEventListener('click', (e) => {{
    autoRotate = !autoRotate;
    e.target.classList.toggle('active', autoRotate);
  }});
  document.getElementById('btn-lbl').addEventListener('click', (e) => {{
    showLabels = !showLabels;
    e.target.classList.toggle('active', showLabels);
    labelsLayer.style.display = showLabels ? 'block' : 'none';
  }});
  document.getElementById('btn-rst').addEventListener('click', () => setStage(currentStage));

  const badgeEls = labelAnchors.map((anc) => {{
    const el = document.createElement('div');
    el.className = 'badge-3d';
    el.innerHTML = anc.html;
    labelsLayer.appendChild(el);
    return {{ el, anc }};
  }});

  window.addEventListener('resize', () => {{
    const w = wrap.clientWidth, h = wrap.clientHeight;
    camera.aspect = w / h;
    camera.updateProjectionMatrix();
    renderer.setSize(w, h);
  }});

  setStage(currentStage);

  let clock = 0;
  function animate() {{
    requestAnimationFrame(animate);
    clock += 0.016;
    if (autoRotate && !dragging) dstTheta += 0.004;

    // Smooth camera interpolation
    const ease = 0.14;
    theta += (dstTheta - theta) * ease;
    phi += (dstPhi - phi) * ease;
    radius += (dstRadius - radius) * ease;
    target.lerp(dstTarget, ease);

    camera.position.set(
      target.x + radius * Math.sin(phi) * Math.sin(theta),
      target.y + radius * Math.cos(phi),
      target.z + radius * Math.sin(phi) * Math.cos(theta)
    );
    camera.lookAt(target);

    agitators.forEach((ag) => {{ ag.rotation.y += 0.04; }});
    flowParticles.forEach((fp) => {{
      fp.t = (fp.t + 0.012) % 1;
      fp.mesh.position.lerpVectors(fp.v1, fp.v2, fp.t);
    }});
    crystalParticles.forEach((cp) => {{
      cp.mesh.position.y = cp.baseY + Math.sin(clock * 2 + cp.phase) * 0.07;
      cp.mesh.rotation.y += 0.02;
    }});

    renderer.render(scene, camera);

    if (showLabels) {{
      const w = wrap.clientWidth, h = wrap.clientHeight;
      const placed = [];
      badgeEls.forEach(({{ el, anc }}) => {{
        if (anc.stage === 'site' && currentStage !== 'site') {{
          el.style.display = 'none';
          return;
        }}
        const p = anc.pos.clone().project(camera);
        if (p.z > 1 || p.x < -1.05 || p.x > 1.05) {{
          el.style.display = 'none';
          return;
        }}
        el.style.display = 'block';
        let lx = (p.x * 0.5 + 0.5) * w;
        let ly = (-p.y * 0.5 + 0.5) * h;
        const bw = el.offsetWidth || 130;
        const bh = el.offsetHeight || 24;
        lx = Math.max(bw * 0.5 + 8, Math.min(w - bw * 0.5 - 8, lx));
        ly = Math.max(bh + 8, Math.min(h - 46, ly));

        // Évitement de superposition verticale entre badges
        for (let iter = 0; iter < 5; iter++) {{
          let clash = false;
          for (const prev of placed) {{
            if (Math.abs(lx - prev.x) < (bw + prev.w) * 0.48 && Math.abs(ly - prev.y) < (bh + 6)) {{
              ly = Math.max(bh + 8, prev.y - bh - 7);
              clash = true;
            }}
          }}
          if (!clash) break;
        }}
        placed.push({{ x: lx, y: ly, w: bw }});
        el.style.left = lx + 'px';
        el.style.top = ly + 'px';
      }});
    }}
  }}
  animate();
}})();
</script>
</body>
</html>
"""
    components.html(html, height=height + 8, scrolling=False)
