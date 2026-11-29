class_name AreaPortal
extends Area2D
## A walk-in exit on the farm's edge (the layout's "exits"): walking into it
## takes the player to another area (a WorldArea scene, e.g. the village on
## the east road). Coming back puts the player just inside the farm.

@export_file("*.tscn") var area_scene: String = "res://scenes/world/village.tscn"
@export var size: Vector2 = Vector2(24, 40)
## Where the player stands when they come back (local offset from this node).
@export var return_offset: Vector2 = Vector2(-32, 0)

var _area: WorldArea


func _ready() -> void:
	add_to_group(&"area_portal")
	var cs := CollisionShape2D.new()
	var box := RectangleShape2D.new()
	box.size = size
	cs.shape = box
	add_child(cs)
	body_entered.connect(_on_body_entered)


func _on_body_entered(b: Node) -> void:
	if b.is_in_group(&"player") and _area == null:
		go.call_deferred(b)


## Opens the area and moves `p` into it. Returns the area.
func go(p: Node2D) -> WorldArea:
	if _area or not ResourceLoader.exists(area_scene):
		return null
	var farm := get_parent() as Node2D
	_area = (load(area_scene) as PackedScene).instantiate() as WorldArea
	_area.return_position = global_position + return_offset
	farm.get_parent().add_child(_area)
	_area.exited.connect(func() -> void: _area = null)
	_area.enter(p, farm)
	return _area
