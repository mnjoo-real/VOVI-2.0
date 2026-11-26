// Procedural translucent body parts (SDF -> surface nets), in each device's CAD coordinates (mm, z up).
import * as THREE from 'three';
const V = (x, y, z) => [x, y, z];
const len = (x, y, z) => Math.sqrt(x * x + y * y + z * z);
const ell = (p, c, r) => { const x = (p[0] - c[0]) / r[0], y = (p[1] - c[1]) / r[1], z = (p[2] - c[2]) / r[2]; const k0 = len(x, y, z); const k1 = len(x / r[0], y / r[1], z / r[2]); return k0 * (k0 - 1) / Math.max(k1, 1e-9); };
const sph = (p, c, r) => len(p[0] - c[0], p[1] - c[1], p[2] - c[2]) - r;
const cap = (p, a, b, r) => { const pa = [p[0] - a[0], p[1] - a[1], p[2] - a[2]], ba = [b[0] - a[0], b[1] - a[1], b[2] - a[2]]; const h = Math.max(0, Math.min(1, (pa[0] * ba[0] + pa[1] * ba[1] + pa[2] * ba[2]) / (ba[0] ** 2 + ba[1] ** 2 + ba[2] ** 2))); return len(pa[0] - ba[0] * h, pa[1] - ba[1] * h, pa[2] - ba[2] * h) - r; };
const smin = (a, b, k) => { const h = Math.max(k - Math.abs(a - b), 0) / k; return Math.min(a, b) - h * h * k * 0.25; };
const smax = (a, b, k) => -smin(-a, -b, k);

// head for the glasses: pupils at (0, +-30.5, 0), x forward, temples' ear bend at x -99, |y| 81, z 16
export function headSDF(p) {                                         // plain round head, no features, no neck
  let d = ell(p, V(-74, 0, 8), V(82, 77, 86));
  return d;
}
export const headBox = [[-165, -85, -85], [16, 85, 100]];

// left forearm + hand for the watch: x along the arm (+x hand), y across (-y toward the face), wrist top at z 0
const armR = x => { const t = Math.max(0, Math.min(1, -x / 200)); return [29 + 10 * t, 19.5 + 8 * t]; };
export function armSDF(p) {
  const x = p[0]; const [ry, rz] = armR(Math.min(x, 40));
  let d = ell([0, p[1], p[2]], V(0, 0, -rz - 0.4), V(1e3, ry, rz));          // forearm (elliptic cylinder)
  d = Math.max(d, x - 60); d = Math.max(d, -(x + 170));
  const palm = ell(p, V(95, -2, -17), V(55, 42, 14));
  d = smin(d, palm, 22);
  for (const [y, l] of [[30, 70], [11, 80], [-8, 76], [-25, 62]])        // fingers (slightly curled)
    d = smin(d, Math.min(cap(p, V(135, y, -16), V(135 + l * 0.75, y, -22), 8.2), cap(p, V(135 + l * 0.75, y, -22), V(135 + l, y, -34), 7.5)), 5);
  d = smin(d, cap(p, V(70, -38, -20), V(118, -60, -26), 9.5), 8);           // thumb (toward the face)
  return d;
}
export function strapSDF(p) { const s = armSDF(p); return Math.max(Math.abs(s - 1.4) - 1.1, Math.abs(p[0]) - 10, -p[2] - 60); }
export const armBox = [[-172, -80, -62], [200, 80, 6]];

// naive surface nets
export function polygonize(f, box, h) {
  const [lo, hi] = box; const n = [0, 1, 2].map(i => Math.ceil((hi[i] - lo[i]) / h) + 1);
  const [nx, ny, nz] = n; const S = new Float32Array(nx * ny * nz);
  const id = (i, j, k) => i + nx * (j + ny * k);
  for (let k = 0; k < nz; k++) for (let j = 0; j < ny; j++) for (let i = 0; i < nx; i++) S[id(i, j, k)] = f([lo[0] + i * h, lo[1] + j * h, lo[2] + k * h]);
  const vmap = new Int32Array((nx - 1) * (ny - 1) * (nz - 1)).fill(-1); const cid = (i, j, k) => i + (nx - 1) * (j + (ny - 1) * k);
  const pos = [];
  const C = [[0, 0, 0], [1, 0, 0], [0, 1, 0], [1, 1, 0], [0, 0, 1], [1, 0, 1], [0, 1, 1], [1, 1, 1]];
  const E = [[0, 1], [2, 3], [4, 5], [6, 7], [0, 2], [1, 3], [4, 6], [5, 7], [0, 4], [1, 5], [2, 6], [3, 7]];
  for (let k = 0; k < nz - 1; k++) for (let j = 0; j < ny - 1; j++) for (let i = 0; i < nx - 1; i++) {
    const v = C.map(c => S[id(i + c[0], j + c[1], k + c[2])]);
    let inside = 0; for (const a of v) if (a < 0) inside++;
    if (inside === 0 || inside === 8) continue;
    let sx = 0, sy = 0, sz = 0, cnt = 0;
    for (const [a, b] of E) { if ((v[a] < 0) === (v[b] < 0)) continue; const t = v[a] / (v[a] - v[b]); const A = C[a], B = C[b];
      sx += A[0] + (B[0] - A[0]) * t; sy += A[1] + (B[1] - A[1]) * t; sz += A[2] + (B[2] - A[2]) * t; cnt++; }
    vmap[cid(i, j, k)] = pos.length / 3; pos.push(lo[0] + (i + sx / cnt) * h, lo[1] + (j + sy / cnt) * h, lo[2] + (k + sz / cnt) * h);
  }
  const idx = [];
  const quad = (a, b, c, d, flip) => { if (a < 0 || b < 0 || c < 0 || d < 0) return; if (flip) idx.push(a, c, b, a, d, c); else idx.push(a, b, c, a, c, d); };
  for (let k = 1; k < nz - 1; k++) for (let j = 1; j < ny - 1; j++) for (let i = 1; i < nx - 1; i++) {
    const s0 = S[id(i, j, k)] < 0;
    if (i < nx - 1 && s0 !== (S[id(i + 1, j, k)] < 0)) quad(vmap[cid(i, j - 1, k - 1)], vmap[cid(i, j, k - 1)], vmap[cid(i, j, k)], vmap[cid(i, j - 1, k)], !s0);
    if (j < ny - 1 && s0 !== (S[id(i, j + 1, k)] < 0)) quad(vmap[cid(i - 1, j, k - 1)], vmap[cid(i - 1, j, k)], vmap[cid(i, j, k)], vmap[cid(i, j, k - 1)], !s0);
    if (k < nz - 1 && s0 !== (S[id(i, j, k + 1)] < 0)) quad(vmap[cid(i - 1, j - 1, k)], vmap[cid(i, j - 1, k)], vmap[cid(i, j, k)], vmap[cid(i - 1, j, k)], !s0);
  }
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); g.setIndex(idx);
  // normals from the SDF gradient (smooth)
  const nrm = new Float32Array(pos.length), e = h * 0.5;
  for (let i = 0; i < pos.length; i += 3) { const p = [pos[i], pos[i + 1], pos[i + 2]];
    const gx = f([p[0] + e, p[1], p[2]]) - f([p[0] - e, p[1], p[2]]), gy = f([p[0], p[1] + e, p[2]]) - f([p[0], p[1] - e, p[2]]), gz = f([p[0], p[1], p[2] + e]) - f([p[0], p[1], p[2] - e]);
    const l = len(gx, gy, gz) || 1; nrm[i] = gx / l; nrm[i + 1] = gy / l; nrm[i + 2] = gz / l; }
  g.setAttribute('normal', new THREE.BufferAttribute(nrm, 3));
  return g;
}

// x-ray skin: faint in the middle, brighter at the silhouette
export function skinMaterial(color = '#f6d6be', base = 0.09, rim = 0.6, rimColor = '#fff0e0') {
  return new THREE.ShaderMaterial({
    transparent: true, depthWrite: false, toneMapped: false,
    uniforms: { col: { value: new THREE.Color().setStyle(color, THREE.LinearSRGBColorSpace) }, rc: { value: new THREE.Color().setStyle(rimColor, THREE.LinearSRGBColorSpace) }, base: { value: base }, rim: { value: rim } },
    vertexShader: `varying vec3 vN; varying vec3 vV; void main(){ vec4 mv = modelViewMatrix*vec4(position,1.0); vN = normalize(normalMatrix*normal); vV = -mv.xyz; gl_Position = projectionMatrix*mv; }`,
    fragmentShader: `uniform vec3 col; uniform vec3 rc; uniform float base; uniform float rim; varying vec3 vN; varying vec3 vV;
      void main(){ vec3 n = normalize(vN), v = normalize(vV); float f = pow(1.0 - abs(dot(n, v)), 2.0);
        float lam = max(dot(n, normalize(vec3(-0.35, 0.65, 0.7))), 0.0);
        vec3 c = col * (0.55 + 0.45 * lam) + rc * f * 0.35;
        gl_FragColor = vec4(c, base + rim * f); }`,
  });
}
