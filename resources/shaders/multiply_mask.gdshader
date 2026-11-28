shader_type canvas_item;
// ART's shadow masks (forest_shadows.png): multiply the ground by the mask's
// colour where it is opaque, and leave it untouched (x1) where transparent.
// Plain CanvasItemMaterial multiply ignores alpha, so transparent pixels went black.
render_mode blend_mul, unshaded;

void fragment() {
	vec4 c = texture(TEXTURE, UV);
	COLOR = vec4(mix(vec3(1.0), c.rgb, c.a), 1.0);
}
