import { air, eye, head } from './glsl.js'

export const spark = {
  fields: [3, 3, 4, 1],
  vertex: `${head}${eye}${air}
layout(location = 0) in vec3 from;
layout(location = 1) in vec3 to;
layout(location = 2) in vec4 look;
layout(location = 3) in float thread;
uniform mat4 after;
uniform mat4 middle;
uniform vec3 moved;
uniform vec3 halfMoved;
uniform vec2 focus;
out vec2 spot;
flat out vec4 shape;
flat out vec3 tone;
void main() {
  bool still = thread > 0.0;
  vec4 a = still ? middle * vec4(from - halfMoved, 1.0) : view * vec4(from, 1.0);
  vec4 b = still ? middle * vec4(to - halfMoved, 1.0) : after * vec4(to - moved, 1.0);
  if (min(a.w, b.w) < lens.w || look.w <= 0.0) { gl_Position = vec4(2.0, 2.0, 2.0, 1.0); return; }
  vec2 room = lens.yz * 0.5;
  vec2 pa = a.xy / a.w * room, pb = b.xy / b.w * room;
  float w = 0.5 * (a.w + b.w);
  float radius = look.w * lens.x / w;
  float blur = focus.y * lens.x * abs(1.0 / focus.x - 1.0 / w);
  float wide = max(sqrt(radius * radius + blur * blur), thread > 0.0 ? 0.8 : 1.3);
  vec2 along = pb - pa;
  float far = length(along);
  along = far > 0.001 ? along / far : vec2(1.0, 0.0);
  vec2 c = corner();
  float edge = wide + 1.0;
  vec2 p = (pa + pb) * 0.5 + along * c.x * (far * 0.5 + edge) + vec2(-along.y, along.x) * c.y * edge;
  spot = vec2(c.x * (far * 0.5 + edge), c.y * edge);
  shape = vec4(far * 0.5, wide, thread, smoothstep(0.7, 2.5, blur / max(radius, 0.5)));
  float gain = thread > 0.0 ? min(1.0, radius / wide) * smoothstep(0.3, 0.85, w / focus.x) : pow(radius * radius / (wide * wide), 1.02) * wide * 1.6 / (wide * 1.6 + far);
  tone = look.rgb * gain * clear(w) * smoothstep(0.1, 0.42, w / focus.x);
  vec4 halfway = middle * vec4((from + to) * 0.5 - halfMoved, 1.0);
  gl_Position = vec4(p / room, halfway.z / halfway.w, 1.0);
}`,
  fragment: `${head}
in vec2 spot;
flat in vec4 shape;
flat in vec3 tone;
out vec4 ink;
float strand(float past) {
  float cover = clamp(shape.y - abs(spot.y) + 0.5, 0.0, 1.0) * clamp(1.0 - past, 0.0, 1.0);
  return cover * mix(1.0, shape.z, clamp(spot.x / max(shape.x, 0.01) * 0.5 + 0.5, 0.0, 1.0));
}
float ball(float past) {
  float d = length(vec2(past, spot.y)), x = min(d / shape.y, 1.0), soft = 1.0 - x * x;
  return mix(2.2 * soft * soft, clamp((shape.y - d) * 0.6 + 0.5, 0.0, 1.0), shape.w);
}
void main() {
  float past = max(abs(spot.x) - shape.x, 0.0);
  float cover = shape.z > 0.0 ? strand(past) : ball(past);
  if (cover <= 0.0) discard;
  ink = vec4(tone * cover, 0.0);
}`,
}

export const plate = {
  fields: [3, 3, 3, 4, 4, 4],
  vertex: `${head}${eye}
layout(location = 0) in vec3 at;
layout(location = 1) in vec3 right;
layout(location = 2) in vec3 up;
layout(location = 3) in vec4 shape;
layout(location = 4) in vec4 fill;
layout(location = 5) in vec4 line;
out vec2 spot;
flat out vec2 size;
flat out vec4 form;
flat out vec4 inside;
flat out vec4 edge;
void main() {
  size = vec2(length(right), length(up));
  float pixel = (view * vec4(at, 1.0)).w / lens.x;
  vec2 c = corner();
  vec2 grow = (size + max(pixel, 0.0) * 2.5) / max(size, vec2(1e-6));
  spot = c * size * grow;
  form = shape;
  inside = fill;
  edge = line;
  gl_Position = view * vec4(at + right * c.x * grow.x + up * c.y * grow.y, 1.0);
}`,
  fragment: `${head}
in vec2 spot;
flat in vec2 size;
flat in vec4 form;
flat in vec4 inside;
flat in vec4 edge;
out vec4 ink;
float along(vec2 q, float r) {
  vec2 c = size - r;
  if (q.x > c.x && q.y > c.y) return c.y + r * atan(q.y - c.y, max(q.x - c.x, 1e-6));
  return size.x - q.x < size.y - q.y ? q.y : c.y + r * 1.5707963 + c.x - q.x;
}
void main() {
  float r = min(form.x, min(size.x, size.y));
  vec2 q = abs(spot);
  vec2 over = q - size + r;
  float d = length(max(over, 0.0)) + min(max(over.x, over.y), 0.0) - r;
  float pixel = max(length(vec2(dFdx(d), dFdy(d))), 1e-6);
  float body = clamp(0.5 - d / pixel, 0.0, 1.0);
  float ring = form.y > 0.0 ? clamp(0.5 - (abs(d + form.y * 0.5) - form.y * 0.5) / pixel, 0.0, 1.0) * min(1.0, form.y / pixel) : 0.0;
  if (form.z > 0.0) {
    float s = along(q, r) / form.z;
    float width = max(fwidth(s), 1e-5);
    float gap = abs(fract(s + 0.5) - 0.5) - form.w * 0.5;
    ring *= clamp(0.5 - gap / width, 0.0, 1.0);
  }
  vec4 color = vec4(inside.rgb, 1.0) * inside.a * body;
  color = color * (1.0 - edge.a * ring) + vec4(edge.rgb, 1.0) * edge.a * ring;
  if (color.a <= 0.0) discard;
  ink = color;
}`,
}

export const glyph = {
  fields: [3, 3, 3, 4, 4],
  vertex: `${head}${eye}
layout(location = 0) in vec3 at;
layout(location = 1) in vec3 right;
layout(location = 2) in vec3 up;
layout(location = 3) in vec4 box;
layout(location = 4) in vec4 tone;
out vec2 uv;
flat out vec4 color;
void main() {
  vec2 c = corner() * 0.5 + 0.5;
  uv = mix(box.xw, box.zy, c);
  color = tone;
  gl_Position = view * vec4(at + right * c.x + up * c.y, 1.0);
}`,
  fragment: `${head}
uniform sampler2D atlas;
in vec2 uv;
flat in vec4 color;
out vec4 ink;
void main() {
  float a = texture(atlas, uv, -0.6).r * color.a;
  if (a <= 0.002) discard;
  ink = vec4(color.rgb, 1.0) * a;
}`,
}

export const ribbon = {
  fields: [3, 3, 3, 3, 4, 4, 4, 2],
  vertex: `${head}${eye}
layout(location = 0) in vec3 from;
layout(location = 1) in vec3 to;
layout(location = 2) in vec3 side;
layout(location = 3) in vec3 other;
layout(location = 4) in vec4 first;
layout(location = 5) in vec4 last;
layout(location = 6) in vec4 form;
layout(location = 7) in vec2 more;
out vec4 color;
out vec2 spot;
flat out vec4 shape;
flat out vec2 also;
void main() {
  vec2 c = corner();
  float k = c.y * 0.5 + 0.5;
  vec3 p = mix(from, to, k);
  float pixel = max((view * vec4(p, 1.0)).w, 0.0) / lens.x;
  float wide = form.x + pixel * 1.5;
  p += mix(side, other, k) * c.x * wide;
  spot = vec2(c.x * wide, mix(form.y, form.z, k));
  color = mix(first, last, k);
  shape = form;
  also = more;
  gl_Position = view * vec4(p, 1.0);
}`,
  fragment: `${head}
uniform sampler2D trace;
in vec4 color;
in vec2 spot;
flat in vec4 shape;
flat in vec2 also;
out vec4 ink;
void main() {
  float pixel = max(fwidth(spot.x), 1e-6);
  float cover = clamp((shape.x - abs(spot.x)) / pixel + 0.5, 0.0, 1.0) * min(1.0, shape.x * 2.0 / pixel);
  if (shape.w > 0.0) {
    float s = spot.y / shape.w;
    float gap = abs(fract(s + 0.5) - 0.5) - also.y * 0.5;
    cover *= clamp(0.5 - gap / max(fwidth(s), 1e-5), 0.0, 1.0);
  }
  float level = also.x < 0.0 ? 1.0 : texture(trace, vec2(spot.y, (also.x + 0.5) / float(textureSize(trace, 0).y))).r;
  float a = cover * color.a * min(1.0, level * 8.0);
  if (a <= 0.0) discard;
  ink = vec4(color.rgb * level, 1.0) * a;
}`,
}

export const tube = {
  fields: [3, 3, 3, 3, 4, 4],
  vertex: `${head}${eye}${air}
layout(location = 0) in vec3 from;
layout(location = 1) in vec3 to;
layout(location = 2) in vec3 ahead;
layout(location = 3) in vec3 next;
layout(location = 4) in vec4 tone;
layout(location = 5) in vec4 form;
out vec2 spot;
out vec3 color;
flat out vec3 shape;
void main() {
  vec2 c = corner();
  float k = c.y * 0.5 + 0.5;
  vec3 p = mix(from, to, k);
  vec3 side = normalize(cross(mix(ahead, next, k), p));
  float w = (view * vec4(p, 1.0)).w, wide = tone.w + max(w, 0.0) / lens.x * 1.5;
  spot = vec2(c.x * wide, mix(form.x, form.y, k));
  color = tone.rgb * clear(length(p));
  shape = vec3(tone.w, form.zw);
  gl_Position = view * vec4(p + side * c.x * wide, 1.0);
}`,
  fragment: `${head}
in vec2 spot;
in vec3 color;
flat in vec3 shape;
out vec4 ink;
void main() {
  float x = abs(spot.x) / shape.x, pixel = max(fwidth(spot.x) / shape.x, 1e-5);
  float cover = clamp((1.0 - x) / pixel + 0.5, 0.0, 1.0) * min(1.0, 2.0 / pixel);
  float rim = 0.05 + 0.95 * pow(clamp(x, 0.0, 1.0), 14.0) + 0.16 * x * x;
  if (shape.y > 0.0) {
    float s = spot.y / shape.y, gap = abs(fract(s + 0.5) - 0.5) - shape.z * 0.5;
    rim *= clamp(0.5 - gap / max(fwidth(s), 1e-5), 0.0, 1.0);
  }
  if (cover <= 0.0) discard;
  ink = vec4(color * rim * cover, 0.0);
}`,
}

export const pool = {
  fields: [3, 4, 3],
  vertex: `${head}${eye}
layout(location = 0) in vec3 at;
layout(location = 1) in vec4 look;
layout(location = 2) in vec3 grid;
uniform vec3 origin;
out vec2 spot;
out vec2 ground;
flat out vec3 tone;
flat out vec3 form;
void main() {
  vec2 c = corner() * look.w;
  spot = c;
  ground = at.xy + c + origin.xy;
  tone = look.rgb;
  form = grid;
  gl_Position = view * vec4(at.xy + c, at.z, 1.0);
}`,
  fragment: `${head}
in vec2 spot;
in vec2 ground;
flat in vec3 tone;
flat in vec3 form;
out vec4 ink;
void main() {
  float h = form.x;
  float d2 = dot(spot, spot) + h * h;
  float fall = h * h * h / (d2 * sqrt(d2));
  vec2 near = abs(fract(ground / form.y + 0.5) - 0.5) * form.y;
  float d = length(near), pixel = max(fwidth(d), 1e-6);
  float dots = clamp(0.5 - (d - form.y * 0.034) / pixel, 0.0, 1.0) * min(1.0, form.y * 0.11 / pixel) * form.z;
  ink = vec4(tone * fall * (mix(0.12, 0.06, form.z) + dots * 1.6), 0.0);
}`,
}
