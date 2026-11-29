class_name FloatText
extends Label
## A short line of text that rises and fades above something in the world
## ("+5 Carrot", "Took back 3 Potato"). Spawn with FloatText.spawn().

static func spawn(parent: Node, global_pos: Vector2, text: String, color: Color = Color(1, 0.92, 0.6)) -> FloatText:
	var f := FloatText.new()
	f.text = text
	f.add_theme_font_size_override(&"font_size", 8)
	f.add_theme_color_override(&"font_color", color)
	f.add_theme_color_override(&"font_outline_color", Color(0.2, 0.1, 0.05))
	f.add_theme_constant_override(&"outline_size", 3)
	f.z_index = 50
	parent.add_child(f)
	f.reset_size()
	f.global_position = global_pos - Vector2(f.size.x * 0.5, f.size.y)
	var t := f.create_tween().set_parallel(true)
	t.tween_property(f, "position:y", f.position.y - 14, 1.1).set_ease(Tween.EASE_OUT)
	t.tween_property(f, "modulate:a", 0.0, 0.5).set_delay(0.6)
	t.chain().tween_callback(f.queue_free)
	return f
