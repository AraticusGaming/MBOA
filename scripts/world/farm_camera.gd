class_name FarmCamera
extends Camera2D
## Follows the player on the farm, clamped to the whole map (docs/FARM_REBUILD.md:
## limits (0,0)-(1280,768) so locked land peeks at the edges), pixel-snapped, no drag.
## Turns itself off while the farm is hidden (Assessment room) so other rooms keep
## the default view. Minimal stand-in; Cody owns the final camera.

@export var target_path: NodePath = ^"../Player"
@export var map_rect: Rect2i = Rect2i(0, 0, 1280, 768)


func _ready() -> void:
	limit_left = map_rect.position.x
	limit_top = map_rect.position.y
	limit_right = map_rect.end.x
	limit_bottom = map_rect.end.y
	position_smoothing_enabled = false
	drag_horizontal_enabled = false
	drag_vertical_enabled = false
	_follow()


func _process(_delta: float) -> void:
	_follow()


func _follow() -> void:
	var t := get_node_or_null(target_path) as Node2D
	if t and t.get_parent() == get_parent():
		global_position = t.global_position.round()


func _notification(what: int) -> void:
	if what == NOTIFICATION_VISIBILITY_CHANGED and is_inside_tree():
		enabled = is_visible_in_tree()
		if enabled:
			make_current.call_deferred()
