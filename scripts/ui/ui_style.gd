class_name UIStyle
extends RefCounted
## Shared look for the code-built menus (title, pause, day report, popups):
## ART's hud_panel.png nine-patch and the HUD's text colours.

const PANEL_TEX := "res://assets/ui/hud_panel.png"
const TEXT := Color(0.29, 0.18, 0.16)
const GOLD := Color(0.62, 0.42, 0.05)
const RED := Color(0.7, 0.15, 0.12)
const GREEN := Color(0.2, 0.45, 0.15)


static func panel(pad: float = 8.0) -> StyleBoxTexture:
	var sb := StyleBoxTexture.new()
	sb.texture = load(PANEL_TEX)
	for side in [SIDE_LEFT, SIDE_TOP, SIDE_RIGHT, SIDE_BOTTOM]:
		sb.set_texture_margin(side, 6.0)
		sb.set_content_margin(side, pad)
	return sb


static func theme(font_size: int = 10) -> Theme:
	var t := Theme.new()
	t.default_font_size = font_size
	t.set_color(&"font_color", &"Label", TEXT)
	t.set_stylebox(&"panel", &"PanelContainer", panel())
	for state in [&"normal", &"hover", &"pressed", &"focus", &"disabled"]:
		var sb := panel(4.0)
		if state == &"hover" or state == &"focus":
			sb.modulate_color = Color(1.1, 1.05, 0.9)
		elif state == &"pressed":
			sb.modulate_color = Color(0.85, 0.8, 0.7)
		elif state == &"disabled":
			sb.modulate_color = Color(0.75, 0.75, 0.75)
		t.set_stylebox(state, &"Button", sb)
	for c in [&"font_color", &"font_hover_color", &"font_pressed_color", &"font_focus_color"]:
		t.set_color(c, &"Button", TEXT)
	t.set_color(&"font_disabled_color", &"Button", Color(0.45, 0.4, 0.38))
	return t


static func label(text: String, size: int = 10, color: Color = TEXT) -> Label:
	var l := Label.new()
	l.text = text
	l.add_theme_font_size_override(&"font_size", size)
	l.add_theme_color_override(&"font_color", color)
	return l


static func button(text: String, cb: Callable, min_w: float = 0.0) -> Button:
	var b := Button.new()
	b.text = text
	b.custom_minimum_size = Vector2(min_w, 0)
	b.pressed.connect(cb)
	return b


## Full-screen dimmer + centred panel; returns the panel's VBox.
static func modal(parent: Control, dim: float = 0.55, min_size: Vector2 = Vector2(260, 0)) -> VBoxContainer:
	var shade := ColorRect.new()
	shade.color = Color(0, 0, 0, dim)
	shade.set_anchors_preset(Control.PRESET_FULL_RECT)
	shade.mouse_filter = Control.MOUSE_FILTER_STOP
	parent.add_child(shade)
	var center := CenterContainer.new()
	center.set_anchors_preset(Control.PRESET_FULL_RECT)
	parent.add_child(center)
	var pc := PanelContainer.new()
	pc.custom_minimum_size = min_size
	center.add_child(pc)
	var vb := VBoxContainer.new()
	vb.add_theme_constant_override(&"separation", 4)
	pc.add_child(vb)
	return vb
