class_name FarmZoneMarker
extends Node2D
## Marks one zone of the 80x48 farm (docs/FARM_REBUILD.md section 1-2) so Cody's
## FarmLayout / FarmZone resources and unlock code can hook into the same numbers.
## Data only: no unlock logic, no collision. FarmScatter reads `overgrowth` (scenery
## density floor while the zone is wild), keeps gates / tillable / pasture rects clear.
## All rects are in tiles (16 px).

@export var zone_id: StringName = &""
@export var display_name: String = ""
@export var zone_rect: Rect2i = Rect2i()
## "open" (start), "clear", "buy" or "tournament" (plan section 2).
@export var unlock_kind: String = "open"
## "", "overgrowth", "fence" or "gate".
@export var locked_look: String = ""
## Gate cells into this zone (on its boundary fence).
@export var gates: Array[Rect2i] = []
## Future tillable fields / orchard and pasture once the zone opens (kept free of scenery).
@export var tillable_rects: Array[Rect2i] = []
@export var pasture_rects: Array[Rect2i] = []
## 0..1 density floor for random trees / props in this zone (0 = normal).
@export var overgrowth: float = 0.0
@export var debug_draw: bool = false


func _ready() -> void:
	add_to_group(&"farm_zone")
	queue_redraw()


static func tiles_to_px(r: Rect2i) -> Rect2:
	return Rect2(Vector2(r.position) * 16.0, Vector2(r.size) * 16.0)


func get_rect_px() -> Rect2:
	return tiles_to_px(zone_rect)


func _draw() -> void:
	if not debug_draw:
		return
	draw_rect(get_rect_px(), Color(1, 1, 0, 0.8), false, 2.0)
	for g in gates:
		draw_rect(tiles_to_px(g), Color(1, 0.3, 0.2, 0.8), false, 2.0)
	for t in tillable_rects:
		draw_rect(tiles_to_px(t), Color(0.6, 0.4, 0.2, 0.8), false, 1.0)
	for t in pasture_rects:
		draw_rect(tiles_to_px(t), Color(0.3, 0.8, 0.3, 0.8), false, 1.0)
