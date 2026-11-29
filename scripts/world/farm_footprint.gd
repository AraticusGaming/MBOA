class_name FarmFootprint
extends Node2D
## Placeholder for a farm building that has no art or gameplay yet (house, shipping bin;
## docs/FARM_REBUILD.md). Draws a plain block, blocks the walls, and exposes the same
## `area` / `gate` / `gate_size` fields as MonsterPen and Nursery, so FarmScatter keeps
## it clear and Cody's code can hook the door by `id` / get_door_position().
## Node position = bottom-centre anchor (as the plan's sprites), `area` is local.
## No gameplay here: sleeping (house door) and selling (bin) are Cody's.

@export var id: StringName = &""
@export var label: String = ""
## Footprint, local px (bottom-centre anchor: e.g. Rect2(-64, -96, 128, 96) for 8x6 tiles).
@export var area: Rect2 = Rect2(-16, -32, 32, 32)
## Door / interaction spot, local px (centre), and its size.
@export var gate: Vector2 = Vector2(0, 8)
@export var gate_size: Vector2 = Vector2(24, 16)
## Static walls: the footprint minus `wall_top` (roof overhang) and `wall_bottom` (porch / door row).
@export var solid_walls: bool = true
@export var wall_top: float = 16.0
@export var wall_bottom: float = 0.0
@export var color_wall: Color = Color(0.78, 0.66, 0.5)
@export var color_roof: Color = Color(0.55, 0.3, 0.24)
@export var color_door: Color = Color(0.36, 0.22, 0.14)


func _ready() -> void:
	add_to_group(&"farm_footprint")
	if solid_walls:
		var body := StaticBody2D.new()
		body.name = "Walls"
		var cs := CollisionShape2D.new()
		var box := RectangleShape2D.new()
		var r := get_wall_rect()
		box.size = r.size
		cs.shape = box
		cs.position = r.get_center()
		body.add_child(cs)
		add_child(body)
	queue_redraw()


## Wall collision rect, local px (empty when the walls are off).
func get_wall_rect() -> Rect2:
	if not solid_walls:
		return Rect2()
	return Rect2(area.position + Vector2(0, wall_top), area.size - Vector2(0, wall_top + wall_bottom))


func get_door_position() -> Vector2:
	return global_position + gate


func _draw() -> void:
	if has_node(^"Sprite"):
		return  # BuildingSprite art replaces the placeholder
	var roof_h := minf(area.size.y * 0.45, 40.0)
	draw_rect(area, color_wall)
	draw_rect(Rect2(area.position, Vector2(area.size.x, roof_h)), color_roof)
	draw_rect(area, color_door, false, 1.0)
	var door := Rect2(Vector2(gate.x - 7, area.end.y - 14), Vector2(14, 14))
	if area.size.y > 40:
		draw_rect(door, color_door)
	if label != "":
		var font := ThemeDB.fallback_font
		draw_string(font, area.position + Vector2(3, roof_h - 4), label, HORIZONTAL_ALIGNMENT_LEFT, area.size.x - 6, 8, Color(1, 0.95, 0.85))
