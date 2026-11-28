class_name Nursery
extends Area2D
## The farm's Nursery (GDD "Bonding and breeding": the player breeds two of
## their monsters at the Nursery on the farm). A placeholder building (no art
## yet) that shows one egg per breeding in progress; standing at the door and
## pressing interact opens the NurseryUI (group "nursery_ui").

signal opened

## Building footprint in local pixels (walls block the player).
@export var area: Rect2 = Rect2(0, 0, 64, 56)
## Door / interaction spot (local px) and its size.
@export var gate: Vector2 = Vector2(32, 66)
@export var gate_size: Vector2 = Vector2(24, 20)
## Placeholder colors (no Nursery art yet).
@export var color_wall: Color = Color(0.86, 0.78, 0.62)
@export var color_roof: Color = Color(0.45, 0.55, 0.42)
@export var color_door: Color = Color(0.42, 0.28, 0.18)
@export var color_sign: Color = Color(0.72, 0.52, 0.3)
@export var color_egg: Color = Color(0.96, 0.92, 0.8)

## PlayerState autoload; injectable for tests.
var player_state: Node


func _ready() -> void:
	add_to_group(&"nursery")
	if player_state == null:
		player_state = get_node_or_null("/root/PlayerState")
	var shape := CollisionShape2D.new()
	var rect := RectangleShape2D.new()
	rect.size = gate_size
	shape.shape = rect
	shape.position = gate
	add_child(shape)
	var wall := StaticBody2D.new()
	var ws := CollisionShape2D.new()
	var wr := RectangleShape2D.new()
	wr.size = Vector2(area.size.x, area.size.y - 14)
	ws.shape = wr
	ws.position = area.position + Vector2(area.size.x * 0.5, 14 + wr.size.y * 0.5)
	wall.add_child(ws)
	add_child(wall)
	body_entered.connect(_on_body_entered)
	body_exited.connect(_on_body_exited)
	if player_state:
		player_state.nursery_changed.connect(queue_redraw)
	queue_redraw()


func _exit_tree() -> void:
	if player_state and player_state.nursery_changed.is_connected(queue_redraw):
		player_state.nursery_changed.disconnect(queue_redraw)


## Called by Player.interact().
func use(by: Node = null) -> bool:
	opened.emit()
	var ui := get_tree().get_first_node_in_group(&"nursery_ui") if is_inside_tree() else null
	if ui and ui.has_method(&"open"):
		ui.open()
		return true
	return ui == null and by != null


func _draw() -> void:
	var art := has_node(^"Sprite")  # BuildingSprite art replaces the placeholder body
	if not art:
		var body := Rect2(area.position + Vector2(0, 14), area.size - Vector2(0, 14))
		draw_rect(body, color_wall)
		draw_rect(body, color_wall.darkened(0.45), false, 1.0)
		draw_colored_polygon(PackedVector2Array([area.position + Vector2(-4, 16),
			area.position + Vector2(area.size.x * 0.5, 0), area.position + Vector2(area.size.x + 4, 16)]), color_roof)
		draw_rect(Rect2(Vector2(gate.x - 7, area.end.y - 13), Vector2(14, 13)), color_door)
	if player_state == null:
		return
	var n: int = player_state.incubations.size()
	var slots: int = player_state.get_nursery_slots()
	if not art:
		# One egg per breeding in progress, in the window.
		var win := Rect2(area.position + Vector2(8, 17), Vector2(area.size.x - 16, 11))
		draw_rect(win, Color(0.35, 0.42, 0.5))
		for i in mini(n, 6):
			var c := win.position + Vector2(6 + i * 9, 6)
			var inc = player_state.incubations[i]
			var col := color_egg if inc.is_egg() else Color(0.95, 0.6, 0.65)
			draw_circle(c, 3.0, col)
			if inc.is_ready():
				draw_circle(c + Vector2(0, -1), 1.0, Color(0.9, 0.7, 0.2))
	var font := ThemeDB.fallback_font
	var text := "Nursery %d/%d" % [n, slots]
	var w := font.get_string_size(text, HORIZONTAL_ALIGNMENT_LEFT, -1, 8).x + 6
	var pos := Vector2(area.get_center().x - w * 0.5, area.position.y - 11 if art else area.end.y - 25)
	draw_rect(Rect2(pos, Vector2(w, 10)), color_sign)
	draw_rect(Rect2(pos, Vector2(w, 10)), color_sign.darkened(0.5), false, 1.0)
	draw_string(font, pos + Vector2(3, 8), text, HORIZONTAL_ALIGNMENT_LEFT, -1, 8, Color(0.25, 0.15, 0.1))


func _on_body_entered(body: Node) -> void:
	if body.has_method(&"register_interactable"):
		body.register_interactable(self, true)


func _on_body_exited(body: Node) -> void:
	if body.has_method(&"register_interactable"):
		body.register_interactable(self, false)
