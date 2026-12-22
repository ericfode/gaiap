import { air, boxes, eye, head } from './glsl.js'

const light = `
uniform vec4 lamp;
uniform vec4 lampTone;
uniform vec3 sky;
uniform vec3 deep;
uniform int walls;
uniform vec3 wallAt[24];
uniform vec3 wallHalf[24];

float seen(float gap, float blur) {
  float x = clamp(gap / max(blur, 1e-6), -1.0, 1.0);
  return 0.5 + x * (0.75 - 0.25 * x * x);
}

float open(vec3 from, vec3 way) {
  vec3 inv = 1.0 / way, size = way * way, next = size.yzx, last = size.zxy, both = next + last, span = sqrt(next * last / both);
  float shut = 0.0;
  for (int i = 0; i < walls; i++) {
    vec3 a = (wallAt[i] - from) * inv, b = abs(inv) * wallHalf[i];
    vec3 near = a - b, far = a + b;
    float first = max(max(near.x, near.y), near.z);
    if (first <= 0.0 || first >= 1.0) continue;
    vec3 one = near.yzx - far.zxy, two = near.zxy - far.yzx, gaps = max(one, two) * span;
    vec3 edges = mix(near.zxy * last + far.yzx * next, near.yzx * next + far.zxy * last, step(two, one)) / both;
    float gap = max(max(gaps.x, gaps.y), gaps.z);
    float edge = gaps.x == gap ? edges.x : gaps.y == gap ? edges.y : edges.z;
    shut += 1.0 - seen(gap, lamp.w * max(edge, 0.0));
  }
  return max(1.0 - shut, 0.0);
}

float power(vec3 way) { return lampTone.w * lampTone.w / dot(way, way); }

vec3 lit(vec3 at, vec3 normal, vec3 tone, float shine) {
  vec3 way = lamp.xyz - at, ray = normalize(way);
  float face = max(dot(normal, ray), 0.0);
  float free = face > 0.0 ? open(at + normal * length(at) * 1e-4, way) * power(way) : 0.0;
  vec3 around = mix(deep, sky, normal.z * 0.5 + 0.5);
  vec3 halfway = normalize(ray - normalize(at));
  float gloss = pow(max(dot(normal, halfway), 0.0), 48.0) * shine;
  return tone * (around + lampTone.rgb * face * free) + lampTone.rgb * gloss * free;
}
`

export const solid = {
  fields: [3, 3, 4, 4, 3],
  solid: true,
  box: true,
  vertex: `${head}${eye}${boxes}
layout(location = 0) in vec3 at;
layout(location = 1) in vec3 reach;
layout(location = 2) in vec4 form;
layout(location = 3) in vec4 tone;
layout(location = 4) in vec3 glow;
out vec3 place;
flat out vec3 middle;
flat out vec3 size;
flat out vec4 shape;
flat out vec4 color;
flat out vec3 own;
void main() {
  vec3 c = cube();
  float s = sin(form.x), o = cos(form.x);
  vec3 p = c * reach;
  p.xy = vec2(p.x * o - p.y * s, p.x * s + p.y * o);
  place = at + p;
  middle = at;
  size = reach;
  shape = form;
  color = tone;
  own = glow;
  gl_Position = view * vec4(place, 1.0);
}`,
  fragment: `${head}
uniform mat4 view;
${light}
in vec3 place;
flat in vec3 middle;
flat in vec3 size;
flat in vec4 shape;
flat in vec4 color;
flat in vec3 own;
out vec4 ink;
vec3 local(vec3 p) {
  float s = sin(shape.x), o = cos(shape.x);
  return vec3(p.x * o + p.y * s, p.y * o - p.x * s, p.z);
}
vec3 world(vec3 p) {
  float s = sin(shape.x), o = cos(shape.x);
  return vec3(p.x * o - p.y * s, p.x * s + p.y * o, p.z);
}
float form(vec3 p) {
  vec3 q = shape.w > 0.5 ? p.xzy : p, h = shape.w > 0.5 ? size.xzy : size;
  h -= shape.z;
  float r = min(shape.y, min(h.x, h.y));
  vec2 e = abs(q.xy) - h.xy + r;
  vec2 w = vec2(length(max(e, 0.0)) + min(max(e.x, e.y), 0.0) - r, abs(q.z) - h.z);
  return min(max(w.x, w.y), 0.0) + length(max(w, 0.0)) - shape.z;
}
void main() {
  vec3 from = local(-middle), ray = local(normalize(place));
  vec3 inv = 1.0 / ray;
  vec3 a = -from * inv - abs(inv) * size, b = -from * inv + abs(inv) * size;
  float t = max(max(max(a.x, a.y), a.z), 0.0), end = min(min(b.x, b.y), b.z);
  float close = max(length(from) * 0.00015, 1e-5);
  float d = 1.0;
  for (int i = 0; i < 40; i++) {
    d = form(from + ray * t);
    if (d < close || t > end) break;
    t += d;
  }
  if (!(d < close * 4.0)) discard;
  vec3 p = from + ray * t;
  vec2 e = vec2(1.0, -1.0) * max(close, shape.z * 0.05);
  vec3 n = normalize(e.xyy * form(p + e.xyy) + e.yyx * form(p + e.yyx) + e.yxy * form(p + e.yxy) + e.xxx * form(p + e.xxx));
  vec3 at = middle + world(p);
  vec4 clip = view * vec4(at, 1.0);
  gl_FragDepth = clip.z / clip.w * 0.5 + 0.5;
  ink = vec4(lit(at, world(n), color.rgb, color.a) + own, 1.0);
}`,
}

const sheet = `${head}${eye}
layout(location = 0) in vec3 at;
layout(location = 1) in vec3 right;
layout(location = 2) in vec3 up;
layout(location = 3) in vec4 tone;
out vec3 place;
out vec2 spot;
flat out vec3 normal;
flat out vec4 color;
void main() {
  vec2 c = corner();
  place = at + right * c.x + up * c.y;
  spot = c * vec2(length(right), length(up));
  normal = normalize(cross(right, up));
  color = tone;
  gl_Position = view * vec4(place, 1.0);
}`

export const paper = {
  fields: [3, 3, 3, 4],
  solid: true,
  vertex: sheet,
  fragment: `${head}
flat in vec4 color;
out vec4 ink;
void main() { ink = vec4(color.rgb, 1.0) * color.a; }`,
}

export const shine = {
  fields: [3, 3, 3, 4],
  multiply: true,
  vertex: sheet,
  fragment: `${head}
${light}
uniform int fingers;
uniform vec4 fingerFrom[9];
uniform vec4 fingerTo[9];
uniform float leaves;
uniform vec3 leafAt;
uniform vec3 leafRight;
uniform vec3 leafUp;
in vec3 place;
flat in vec3 normal;
flat in vec4 color;
out vec4 ink;
float gap(vec3 a, vec3 way, vec3 b, vec3 bone, out float near) {
  vec3 r = a - b;
  float aa = dot(way, way), bb = dot(bone, bone), ab = dot(way, bone), ar = dot(way, r), br = dot(bone, r);
  float k = clamp((ab * br - bb * ar) / max(aa * bb - ab * ab, 1e-6), 0.0, 1.0);
  float j = clamp((ab * k + br) / bb, 0.0, 1.0);
  near = clamp((ab * j - ar) / aa, 0.0, 1.0);
  return length(r + way * near - bone * j);
}
float hand(vec3 at) {
  float free = 1.0;
  vec3 way = lamp.xyz - at;
  for (int i = 0; i < fingers; i++) {
    float near;
    float d = gap(at, way, fingerFrom[i].xyz, fingerTo[i].xyz - fingerFrom[i].xyz, near);
    float blur = max(lamp.w * 1.6 * near, 1.0);
    free = min(free, smoothstep(-blur, blur, d - fingerFrom[i].w));
  }
  return free;
}
float leaf(vec3 at, vec3 way) {
  vec2 reach = vec2(length(leafRight), length(leafUp));
  mat2x3 along = mat2x3(leafRight / reach.x, leafUp / reach.y);
  vec3 ray = normalize(way), facing = cross(along[0], along[1]);
  float k = dot(leafAt - at, facing) / dot(way, facing);
  if (leaves == 0.0 || k < 1e-4 || k > 1.0) return 1.0;
  vec2 lean = ray * along;
  vec2 gap = (abs((at + way * k - leafAt) * along) - reach) * abs(dot(ray, facing)) / sqrt(1.0 - lean.yx * lean.yx);
  return mix(0.1, 1.0, seen(max(gap.x, gap.y), lamp.w * k));
}
void main() {
  vec3 face = dot(normal, place) > 0.0 ? -normal : normal;
  vec3 way = lamp.xyz - place;
  float side = dot(face, way) / length(way);
  float level = max(side, -0.24 * side) * power(way);
  if (side > 0.0) level *= open(place + face * length(place) * 1e-4, way) * hand(place) * leaf(place, way);
  ink = vec4(mix(vec3(1.0), sky + lampTone.rgb * level, color.a), 1.0);
}`,
}

export const stack = {
  fields: [3, 3, 4, 3, 3],
  solid: true,
  box: true,
  vertex: `${head}${eye}${boxes}
layout(location = 0) in vec3 at;
layout(location = 1) in vec3 reach;
layout(location = 2) in vec4 tone;
layout(location = 3) in vec3 cells;
layout(location = 4) in vec3 first;
out vec3 place;
flat out vec3 normal;
flat out vec4 color;
flat out float under;
void main() {
  vec3 c = cube(), p = at + c * reach;
  normal = faces[gl_VertexID / 6];
  place = first + (c * 0.5 + 0.5) * cells;
  color = tone;
  under = reach.z < 0.0 ? 1.0 : 0.0;
  bool hidden = under > 0.0 && (normal.z != 0.0 || dot(normal, p) > 0.0);
  gl_Position = hidden ? vec4(2.0, 2.0, 2.0, 1.0) : view * vec4(p, 1.0);
}`,
  fragment: `${head}
in vec3 place;
flat in vec3 normal;
flat in vec4 color;
flat in float under;
out vec4 ink;
float chance(vec3 p) { return fract(sin(dot(p, vec3(12.9898, 78.233, 37.719))) * 43758.5453); }
void main() {
  vec3 side = abs(normal);
  vec2 p = side.z > 0.5 ? place.xy : side.y > 0.5 ? place.xz : place.yz;
  vec2 q = abs(fract(p) - 0.5) - 0.3;
  float d = length(max(q, 0.0)) + min(max(q.x, q.y), 0.0) - 0.13;
  vec2 w = fwidth(p);
  float pixel = max(max(w.x, w.y), 1e-5);
  float cover = clamp(0.5 - d / pixel, 0.0, 1.0);
  cover = mix(cover, 0.72, smoothstep(0.25, 0.7, pixel));
  float shade = side.z > 0.5 ? 1.15 : side.y > 0.5 ? 0.82 : 0.4;
  float own = 0.72 + 0.5 * chance(floor(place - normal * 0.01));
  vec3 tone = color.rgb * shade * own * mix(0.07, 1.0, cover);
  ink = vec4(tone * color.a * mix(1.0, 0.34 * exp(-place.z / 9.0), under), 1.0 - under);
}`,
}

export const house = {
  fields: [3, 3, 4, 4, 4],
  solid: true,
  box: true,
  vertex: `${head}${eye}${boxes}
layout(location = 0) in vec3 at;
layout(location = 1) in vec3 reach;
layout(location = 2) in vec4 tone;
layout(location = 3) in vec4 panes;
layout(location = 4) in vec4 life;
out vec3 place;
out vec3 spot;
flat out vec3 normal;
flat out vec3 size;
flat out vec4 wall;
flat out vec4 grid;
flat out vec4 glow;
void main() {
  vec3 c = cube();
  normal = faces[gl_VertexID / 6];
  spot = c;
  size = reach;
  wall = tone;
  grid = panes;
  glow = life;
  place = at + c * reach;
  gl_Position = view * vec4(place, 1.0);
}`,
  fragment: `${head}${air}
in vec3 place;
in vec3 spot;
flat in vec3 normal;
flat in vec3 size;
flat in vec4 wall;
flat in vec4 grid;
flat in vec4 glow;
out vec4 ink;
float chance(vec2 cell, float seed) {
  uvec2 q = uvec2(cell + 0.5) * uvec2(1597334677u, 3812015801u) + uint(seed) * 2798796415u;
  uint n = (q.x ^ q.y) * 1597334677u;
  n ^= n >> 15;
  n *= 2246822519u;
  n ^= n >> 13;
  return float(n) * (1.0 / 4294967295.0);
}
void main() {
  vec3 side = abs(normal);
  vec2 p = side.z > 0.5 ? spot.xy : side.y > 0.5 ? spot.xz : spot.yz;
  vec2 wide = side.z > 0.5 ? size.xy : side.y > 0.5 ? size.xz : size.yz;
  vec2 q = (1.0 - abs(p)) * wide, w = max(fwidth(p) * wide, 1e-5);
  float far = length(place);
  float line = max(clamp(0.5 - (q.x - glow.z) / w.x, 0.0, 1.0) * min(1.0, glow.z / w.x), clamp(0.5 - (q.y - glow.z) / w.y, 0.0, 1.0) * min(1.0, glow.z / w.y));
  float height = (spot.z + 1.0) * size.z;
  vec3 tone = wall.rgb * (side.z > 0.5 ? 0.55 : side.y > 0.5 ? 1.0 : 0.6) * (1.0 + 2.2 * exp(-height / 30.0));
  tone += wall.rgb * line * wall.a;
  if (side.z < 0.5 && glow.x > 0.0) {
    vec2 n = vec2(side.y > 0.5 ? grid.x : grid.y, grid.z);
    vec2 cell = (p * 0.5 + 0.5) * n, id = floor(cell), v = max(fwidth(cell), 1e-5);
    vec2 m = clamp(0.5 - (abs(fract(cell) - 0.5) - vec2(0.27, 0.3)) / v, 0.0, 1.0);
    float seed = grid.w + side.x * 57.0;
    float on = smoothstep(0.0, 0.06, glow.x - chance(id, seed));
    float cover = mix(m.x * m.y, 0.32, smoothstep(0.3, 0.9, max(v.x, v.y)));
    tone += vec3(1.0, 0.76, 0.5) * on * cover * glow.y * (0.35 + 0.9 * chance(id + 31.0, seed));
  }
  ink = vec4(mix(air.rgb, tone, clear(far)), 1.0);
}`,
}
