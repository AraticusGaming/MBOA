class_name WorldArea
extends Node2D
## An area the player walks into from the farm (first one: the test village,
## scenes/world/village.tscn). Ground, trees and scattered props come from a
## BiomeLayout painted by BiomeMap; placed objects (houses, well, barrels...)
## come from a JSON list over a prop sheet (village_props.png). Objects block
## the player at their base and y-sort with them.
##
## Works like the Assessment room: enter() moves the Player in and hides the
## farm, leave() puts them back. Time keeps running here (unlike the
## Assessment); if the day ends while the player is here (sleep / pass out),
## they are taken home first so the bed can wake them on the farm.
## Walking into the exit strip (the road back) leaves.

signal exited

@export var area_name: String = "Village"
@export var biome_layout: BiomeLayout
@export var biome_art: String = "forest"
## {"size", "spawn": [x, y], "exit": [x, y, w, h], "objects": [{"kind", "pos": [x, y]}]}
@export_file("*.json") var objects_path: String = ""
@export var objects_sheet: String = "res://assets/sprites/village_props.png"
@export_file("*.json") var objects_meta: String = "res://assets/sprites/village_props.json"

var biome: BiomeMap
var camera: Camera2D
var player: Node2D
var clock: GameClock
var spawn_position: Vector2 = Vector2(40, 280)
var exit_rect: Rect2 = Rect2(0, 240, 14, 64)
## Farm position to put the player back at (set by the AreaPortal so they
## don't land on the portal again). Zero = where they entered from.
var return_position: Vector2 = Vector2.ZERO
## [{"kind", "sprite"}] placed objects.
var objects: Array = []

var _farm: Node2D
var _old_parent: Node
var _old_position: Vector2
var _old_bounds: Rect2
var _old_grid: FarmGrid
var _leaving := false


func _ready() -> void:
	add_to_group(&"world_area")
	y_sort_enabled = true
	if clock == null:
		clock = get_node_or_null("/root/Clock") as GameClock
	if biome_layout:
		biome = BiomeMap.new()
		biome.name = "Biome"
		biome.art = biome_art
		biome.layout = biome_layout
		biome.clock = clock
		add_child(biome)
		move_child(biome, 0)
	_load_objects()
	_build_exit()
	camera = Camera2D.new()
	camera.name = "AreaCamera"
	var sz := get_area_size()
	camera.limit_left = 0
	camera.limit_top = 0
	camera.limit_right = int(sz.x)
	camera.limit_bottom = int(sz.y)
	add_child(camera)
	if clock and not clock.sleep_started.is_connected(_on_sleep_started):
		clock.sleep_started.connect(_on_sleep_started)


func get_area_size() -> Vector2:
	if biome_layout:
		return Vector2(biome_layout.get_size() * BiomeMap.TILE)
	return Vector2(640, 360)


## Moves `p` (the Player) in from `farm` and hides the farm.
func enter(p: Node2D, farm: Node2D = null) -> void:
	player = p
	_farm = farm
	if _farm:
		_farm.visible = false
		_farm.process_mode = Node.PROCESS_MODE_DISABLED
	if player:
		_old_parent = player.get_parent()
		_old_position = player.global_position
		if player.has_method(&"set_farm_grid"):
			_old_grid = player.farm_grid
			player.set_farm_grid(null)
			player.clear_interactables()
			_old_bounds = player.world_bounds
			var sz := get_area_size()
			player.world_bounds = Rect2(Vector2(2, 40), sz - Vector2(18, 56))
		if _old_parent:
			player.reparent(self)
		else:
			add_child(player)
		player.global_position = spawn_position
	camera.global_position = spawn_position
	camera.make_current()


## Back to the farm.
func leave() -> void:
	if _leaving:
		return
	_leaving = true
	if player:
		if player.has_method(&"set_farm_grid"):
			player.clear_interactables()
			player.world_bounds = _old_bounds
		if _old_parent:
			player.reparent(_old_parent)
			player.global_position = return_position if return_position != Vector2.ZERO else _old_position
		if player.has_method(&"set_farm_grid"):
			player.set_farm_grid(_old_grid)
	if _farm:
		_farm.visible = true
		_farm.process_mode = Node.PROCESS_MODE_INHERIT
		var fc := _farm.get_node_or_null(^"Camera") as Camera2D
		if fc:
			fc.enabled = true
			fc.make_current()
	exited.emit()
	queue_free()


func _physics_process(_delta: float) -> void:
	if player and player.get_parent() == self:
		camera.global_position = player.global_position.round()


func _on_sleep_started(_pass_out: bool) -> void:
	leave()  # the bed wakes the player on the farm


# --- Objects -------------------------------------------------------------------

func _load_objects() -> void:
	if objects_path == "" or not FileAccess.file_exists(objects_path):
		return
	var data = JSON.parse_string(FileAccess.get_file_as_string(objects_path))
	var meta = JSON.parse_string(FileAccess.get_file_as_string(objects_meta)) \
		if FileAccess.file_exists(objects_meta) else {}
	if not data is Dictionary or not meta is Dictionary:
		return
	if data.has("spawn"):
		spawn_position = Vector2(data.spawn[0], data.spawn[1])
	if data.has("exit"):
		exit_rect = Rect2(data.exit[0], data.exit[1], data.exit[2], data.exit[3])
	var rects: Dictionary = meta.get(objects_sheet.get_file(), {})
	var solids: Dictionary = meta.get("solid", {})
	var tex := load(objects_sheet) as Texture2D
	var parent: Node2D = biome.props if biome and biome.props else self
	for o in data.get("objects", []):
		var kind := String(o.kind)
		if not rects.has(kind):
			continue
		var r: Array = rects[kind]
		var sp := Sprite2D.new()
		sp.name = "%s_%d" % [kind, objects.size()]
		sp.texture = tex
		sp.centered = false
		sp.region_enabled = true
		sp.region_rect = Rect2(r[0], r[1], r[2], r[3])
		sp.offset = Vector2(-int(r[2]) / 2, -int(r[3]))
		sp.position = Vector2(o.pos[0], o.pos[1])
		var solid: Array = solids.get(kind, [])
		if solid.size() == 2:
			var body := StaticBody2D.new()
			var cs := CollisionShape2D.new()
			var box := RectangleShape2D.new()
			box.size = Vector2(solid[0], solid[1])
			cs.shape = box
			cs.position = Vector2(0, -float(solid[1]) * 0.5)
			body.add_child(cs)
			sp.add_child(body)
		parent.add_child(sp)
		objects.append({"kind": kind, "sprite": sp})


func _build_exit() -> void:
	var exit := Area2D.new()
	exit.name = "ExitHome"
	exit.position = exit_rect.get_center()
	var cs := CollisionShape2D.new()
	var box := RectangleShape2D.new()
	box.size = exit_rect.size
	cs.shape = box
	exit.add_child(cs)
	add_child(exit)
	exit.body_entered.connect(func(b: Node) -> void:
		if b == player:
			leave.call_deferred())
