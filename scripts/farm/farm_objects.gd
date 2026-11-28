class_name FarmObjects
extends Node2D
## Sprite view of the FarmGrid's trees and obstacles (debris), one Sprite2D per
## occupied cell, y-sorted with the player so tall trees overlap correctly.
## Put it as a child of the FarmGrid (both y-sort enabled). The grid stays the
## source of truth; this node only listens to its signals.
##
## No drawn animations exist for chopping yet, so feedback is code-only:
##  * a hit shakes the sprite sideways and flashes it bright;
##  * a felled tree tips over away from the player and fades, leaving the stump;
##  * a cleared obstacle (or a cut sapling / cleared stump) pops and fades.
## Sound hooks: connect to the FarmGrid's tree_hit / tree_felled /
## obstacle_hit / obstacle_cleared signals.

## Seconds for a felled tree to tip over, then to fade.
@export var fall_time: float = 0.55
@export var fade_time: float = 0.35
## Shake distance (px) and duration (s) for a hit.
@export var shake_px: float = 1.5
@export var shake_time: float = 0.18

var grid: FarmGrid
var clock: GameClock
var season: int = 0
## cell -> Sprite2D
var sprites: Dictionary = {}
var _debris_rects: Dictionary = {}
var _debris_anchor: Vector2 = Vector2(8, 24)
var _sheet_cache: Dictionary = {}


func _ready() -> void:
	y_sort_enabled = true
	if grid == null:
		grid = get_parent() as FarmGrid
	if clock == null:
		clock = get_node_or_null("/root/Clock") as GameClock
	if clock:
		season = int(clock.season)
		if not clock.season_changed.is_connected(_on_season_changed):
			clock.season_changed.connect(_on_season_changed)
	_load_debris_meta()
	if grid == null:
		return
	grid.objects_view = self
	grid.plot_changed.connect(_sync)
	grid.grid_reset.connect(rebuild)
	grid.tree_hit.connect(func(c: Vector2i, _s: int, _h: int) -> void: _hit(c))
	grid.obstacle_hit.connect(func(c: Vector2i, _id: StringName, _h: int) -> void: _hit(c))
	grid.tree_felled.connect(_on_tree_felled)
	grid.tree_removed.connect(func(c: Vector2i, _id: StringName, _s: int) -> void: _pop(c))
	grid.obstacle_cleared.connect(func(c: Vector2i, _id: StringName) -> void: _pop(c))
	grid.queue_redraw()
	rebuild()


func rebuild() -> void:
	for c in sprites.keys():
		sprites[c].queue_free()
	sprites.clear()
	if grid == null:
		return
	for c in grid.get_object_cells():
		_sync(c)


func set_season(s: int) -> void:
	season = s
	for c in sprites.keys():
		_sync(c)


# --- Per-cell sprite --------------------------------------------------------

func _sync(cell: Vector2i) -> void:
	var plot := grid.get_plot(cell)
	var tex: Texture2D = null
	var region := Rect2()
	var anchor := Vector2.ZERO
	if plot and plot.has_tree():
		var data := grid.get_tree_data(plot.tree.tree_id)
		if data and data.sprite_sheet:
			tex = data.sprite_sheet
			region = data.get_frame_region(plot.tree.stage, season)
			anchor = Vector2(region.size.x * 0.5, region.size.y)
	elif plot and plot.has_obstacle():
		var od := grid.get_obstacle_data(plot.obstacle_id)
		var frame := od.get_frame_name(cell) if od else ""
		if frame != "" and _debris_rects.has(frame):
			tex = _debris_sheet(season)
			region = _debris_rects[frame]
			anchor = _debris_anchor
	if tex == null or not region.has_area():
		# Nothing to show (or no art): the grid's placeholder drawing covers it.
		if sprites.has(cell):
			sprites[cell].queue_free()
			sprites.erase(cell)
		return
	var sp: Sprite2D = sprites.get(cell)
	if sp == null:
		sp = Sprite2D.new()
		sp.centered = false
		sp.region_enabled = true
		# Origin = bottom-centre of the cell, so y-sort uses the trunk / base.
		sp.position = Vector2(cell.x * grid.cell_size + grid.cell_size * 0.5, (cell.y + 1) * grid.cell_size)
		add_child(sp)
		sprites[cell] = sp
	sp.texture = tex
	sp.region_rect = region
	sp.offset = -anchor


func _debris_sheet(s: int) -> Texture2D:
	var key := "debris_%d" % s
	if not _sheet_cache.has(key):
		var names := ["spring", "summer", "fall", "winter"]
		_sheet_cache[key] = load(ObstacleData.DEBRIS_SHEET % names[clampi(s, 0, 3)])
	return _sheet_cache[key]


func _load_debris_meta() -> void:
	if not FileAccess.file_exists(ObstacleData.DEBRIS_JSON):
		return
	var d = JSON.parse_string(FileAccess.get_file_as_string(ObstacleData.DEBRIS_JSON))
	if not d is Dictionary:
		return
	var rects: Dictionary = d.get("farm_debris_{season}.png", {})
	for k in rects:
		var r: Array = rects[k]
		_debris_rects[String(k)] = Rect2(r[0], r[1], r[2], r[3])
	var a: Array = d.get("anchor", [8, 24])
	_debris_anchor = Vector2(a[0], a[1])


# --- Feedback (code-only, no drawn animations) ------------------------------

func _hit(cell: Vector2i) -> void:
	var sp: Sprite2D = sprites.get(cell)
	if sp == null or not is_inside_tree():
		return
	var base := -_anchor_of(sp)
	var t := create_tween()
	var step := shake_time / 4.0
	t.tween_property(sp, "offset:x", base.x + shake_px, step)
	t.tween_property(sp, "offset:x", base.x - shake_px, step)
	t.tween_property(sp, "offset:x", base.x + shake_px * 0.5, step)
	t.tween_property(sp, "offset:x", base.x, step)
	sp.modulate = Color(1.6, 1.6, 1.5)
	create_tween().tween_property(sp, "modulate", Color.WHITE, shake_time)


func _anchor_of(sp: Sprite2D) -> Vector2:
	return Vector2(sp.region_rect.size.x * 0.5, sp.region_rect.size.y)


## The grown sprite is still on the cell when tree_felled fires (the stump
## replaces it right after): copy it, tip the copy over and fade it out.
func _on_tree_felled(cell: Vector2i, _tree_id: StringName) -> void:
	var sp: Sprite2D = sprites.get(cell)
	if sp == null or not is_inside_tree():
		return
	var fall := _ghost(sp)
	var dir := 1.0
	var player := get_tree().get_first_node_in_group(&"player") as Node2D
	if player and player.global_position.x > fall.global_position.x:
		dir = -1.0
	# Just above the ground so the trunk sorts over the stump while falling.
	fall.position.y += 1
	var t := create_tween()
	t.tween_property(fall, "rotation", dir * 1.45, fall_time).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_IN)
	t.tween_property(fall, "modulate:a", 0.0, fade_time)
	t.tween_callback(fall.queue_free)


func _pop(cell: Vector2i) -> void:
	var sp: Sprite2D = sprites.get(cell)
	if sp == null or not is_inside_tree():
		return
	var g := _ghost(sp)
	var t := create_tween().set_parallel(true)
	t.tween_property(g, "scale", Vector2(1.15, 1.15), 0.2)
	t.tween_property(g, "modulate:a", 0.0, 0.2)
	t.chain().tween_callback(g.queue_free)


func _ghost(sp: Sprite2D) -> Sprite2D:
	var g := Sprite2D.new()
	g.centered = false
	g.region_enabled = true
	g.texture = sp.texture
	g.region_rect = sp.region_rect
	g.offset = -_anchor_of(sp)
	g.position = sp.position
	add_child(g)
	return g


func _on_season_changed(new_season: int, _year: int) -> void:
	set_season(new_season)
