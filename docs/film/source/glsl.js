export const head = `#version 300 es
precision highp float;
precision highp int;
`

export const eye = `
uniform mat4 view;
uniform vec4 lens;
vec2 corner() { return vec2(gl_VertexID & 1, gl_VertexID >> 1) * 2.0 - 1.0; }
`

export const air = `
uniform vec4 air;
float clear(float far) { return exp(-far * air.w); }
`

export const boxes = `
const int order[36] = int[36](0,2,1, 1,2,3, 4,5,6, 5,7,6, 0,1,4, 1,5,4, 2,6,3, 3,6,7, 0,4,2, 2,4,6, 1,3,5, 3,7,5);
const vec3 faces[6] = vec3[6](vec3(0,0,-1), vec3(0,0,1), vec3(0,-1,0), vec3(0,1,0), vec3(-1,0,0), vec3(1,0,0));
vec3 cube() {
  int k = order[gl_VertexID];
  return vec3(k & 1, k >> 1 & 1, k >> 2) * 2.0 - 1.0;
}
`
