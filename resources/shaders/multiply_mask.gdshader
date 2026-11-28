shader_type canvas_item;
// ART's shadow masks (forest_shadows.png): a cool near-black core and a cool
// dark-grey rim, alpha 0/255. These are mask labels, not multiply factors.
// Multiplying the ground by the raw RGB (22/255 or 90/255) crushes it to
// near-black and reads as a hard black bar at the trunk. Remap them to a
// 1–2 palette-step tint, matching tools/art/shadows.py apply_shadow and the
// approved forest previews (soft dark-green on grass, soft brown on dirt).
// Transparent pixels stay neutral (x1).
render_mode blend_mul, unshaded;

const vec3 CORE = vec3(22.0, 24.0, 32.0) / 255.0;
const vec3 RIM = vec3(90.0, 94.0, 108.0) / 255.0;
// ~two palette steps on the core, ~one on the rim (shadows.py ramps).
const float CORE_FACTOR = 0.64;
const float RIM_FACTOR = 0.80;

void fragment() {
	vec4 c = texture(TEXTURE, UV);
	float factor = mix(RIM_FACTOR, CORE_FACTOR, step(distance(c.rgb, CORE), distance(c.rgb, RIM)));
	COLOR = vec4(vec3(mix(1.0, factor, c.a)), 1.0);
}
