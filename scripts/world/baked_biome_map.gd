class_name BakedBiomeMap
extends Node2D
## Paints a map baked by ART (tools/art/build_farm_map.py -> assets/maps/*.json):
## grassland v2 + forest tiles already autotiled (meadow over dirt, forest ring
## with the blend set, tall grass, pond, macro/slope patterns, prefabs), so this
## only places cells. Layers sit at z -3 (under everything); trees and props are
## y-sorted with the player (the parent must have y_sort_enabled); tree canopy
## shadows are multiply masks (forest_shadows.png) at z -2. Seasons swap the
## textures only (same layout), following the Clock unless `season` is set.
##
## Scenery (trees, bushes, stones, flowers) is random per farm: FarmScatter
## generates it from `scatter_seed` when the farm is created (0 = pick a fresh
## seed), and to_dict() / from_dict() put the seed and the result in the save so
## the layout persists. Anything listed in the map json under "trees" / "props"
## is still placed as fixed scenery.

const TILE := 16

@export_file("*.json") var map_path: String = "res://assets/maps/farm_ground.json"
## Season to show (GameClock.Season); -1 = follow the Clock (summer without one).
@export var season: int = -1
## Generate random trees and props (FarmScatter). false = only the json's fixed ones.
@export var scatter_enabled: bool = true
## 0 = pick a new random seed when the farm is created (new game / no save).
@export var scatter_seed: int = 0
## Extra rects (px) that stay free of scenery: Cody's new buildings, signs, paths.
@export var extra_keep_clear: Array[Rect2] = []

var clock: GameClock
var layers: Dictionary = {}
var shadows: Node2D
var props: Node2D
## Placed sprites: [{kind, pos, sprite}] (trees first).
var placed: Array = []
var data: Dictionary = {}
## The current scenery: FarmScatter.generate() output ({seed, trees, props, removed}).
var scatter: Dictionary = {}

var _scatter_start: int = -1  # index into `placed` where the scatter sprites begin
var _scatter_shadows: Array = []
var _sources: Dictionary = {}  # atlas name -> TileSetAtlasSource
var _woodland: Dictionary = {}
var _grass_sprites: Dictionary = {}
var _forest_sprites: Dictionary = {}
var _season_shown: int = -2
var _shadow_mat: ShaderMaterial


func _ready() -> void:
	add_to_group(&"farm_scatter")
	if clock == null:
		clock = get_node_or_null("/root/Clock") as GameClock
	if clock and not clock.season_changed.is_connected(_on_season_changed):
		clock.season_changed.connect(_on_season_changed)
	build()


func _exit_tree() -> void:
	if clock and clock.season_changed.is_connected(_on_season_changed):
		clock.season_changed.disconnect(_on_season_changed)


func get_shown_season() -> int:
	if season >= 0:
		return season
	return clock.season if clock else GameClock.Season.SUMMER


func build() -> void:
	for c in get_children():
		remove_child(c)
		c.queue_free()
	layers.clear()
	placed.clear()
	_scatter_start = -1
	_scatter_shadows.clear()
	_sources.clear()
	_season_shown = -2
	data = BiomeMap.load_json(map_path)
	if data.is_empty():
		return
	_woodland = BiomeMap.load_json("res://assets/sprites/woodland_sprites.json")
	_grass_sprites = BiomeMap.load_json("res://assets/sprites/grassland_sprites.json")
	_forest_sprites = BiomeMap.load_json("res://assets/sprites/forest_sprites.json")
	var ts := TileSet.new()
	ts.tile_size = Vector2i(TILE, TILE)
	var atlases: Dictionary = data.get("atlases", {})
	var ids := {}
	for name in atlases:
		var src := TileSetAtlasSource.new()
		src.texture_region_size = Vector2i(TILE, TILE)
		src.texture = _season_texture(String(atlases[name]), GameClock.Season.SUMMER)
		var cols: int = src.texture.get_width() / TILE
		var rows: int = src.texture.get_height() / TILE
		for y in rows:
			for x in cols:
				src.create_tile(Vector2i(x, y))
		ids[name] = ts.add_source(src)
		_sources[name] = src
	for lay in data.get("layers", []):
		var l := TileMapLayer.new()
		l.name = String(lay.name).capitalize()
		l.z_index = -3
		l.tile_set = ts
		add_child(l)
		layers[String(lay.name)] = l
		var sid: int = ids.get(String(lay.atlas), 0)
		for c in lay.cells:
			l.set_cell(Vector2i(int(c[0]), int(c[1])), sid, Vector2i(int(c[2]), int(c[3])))
	shadows = Node2D.new()
	shadows.name = "Shadows"
	shadows.z_index = -2
	add_child(shadows)
	props = Node2D.new()
	props.name = "Props"
	props.y_sort_enabled = true
	add_child(props)
	y_sort_enabled = true
	_add_water()
	_fixed_scenery()
	if scatter_enabled:
		if scatter.is_empty():
			regenerate(scatter_seed)
		else:
			_place_scatter()
	show_season(get_shown_season())


# --- scenery -------------------------------------------------------------------------

## Trees / props written into the map json by hand (none on the farm any more).
func _fixed_scenery() -> void:
	for t in data.get("trees", []):
		_add_tree(String(t.kind), Vector2(t.pos[0], t.pos[1]))
	var prect: Dictionary = _grass_sprites.get("grassland_props_{season}.png", {})
	for q in data.get("props", []):
		var kind := String(q.kind)
		if prect.has(kind):
			_add_sprite("res://assets/sprites/grassland_props_{season}.png", kind,
				Vector2(q.pos[0], q.pos[1]), prect[kind], Vector2.ZERO)


func _add_tree(kind: String, pos: Vector2) -> Sprite2D:
	var trect: Dictionary = _woodland.get("woodland_trees_{season}.png", {})
	if not trect.has(kind):
		return null
	var trunk: Array = _woodland.get("trunk", {}).get(kind, [12, 5])
	var sp := _add_sprite("res://assets/sprites/woodland_trees_{season}.png", kind, pos,
		trect[kind], Vector2(trunk[0], trunk[1]))
	var sh_rect: Array = _forest_sprites.get("forest_shadows.png", {}).get(
		String(_woodland.get("shadow_use", {}).get(kind, "")), [])
	if not sh_rect.is_empty():
		var sh := _add_shadow(sp.position, sh_rect)
		if sh and _scatter_start >= 0:
			_scatter_shadows.append(sh)
	return sp


## Collision size of solid props (stumps, boulders...); everything else is walk-through.
const PROP_SOLID := {"boulder": Vector2(18, 6), "rock_large": Vector2(16, 6),
	"stump": Vector2(14, 5), "log": Vector2(22, 6)}


func _add_scatter_prop(sheet: String, kind: String, pos: Vector2) -> void:
	var pattern := "res://assets/sprites/grassland_props_{season}.png"
	var rects: Dictionary = _grass_sprites.get("grassland_props_{season}.png", {})
	if sheet == "f":
		pattern = "res://assets/sprites/forest_props_{season}.png"
		rects = _forest_sprites.get("forest_props_{season}.png", {})
	if rects.has(kind):
		_add_sprite(pattern, kind, pos, rects[kind], PROP_SOLID.get(kind, Vector2.ZERO))


func _clear_scatter() -> void:
	if _scatter_start >= 0:
		while placed.size() > _scatter_start:
			var e: Dictionary = placed.pop_back()
			var sp: Sprite2D = e.sprite
			if is_instance_valid(sp):
				sp.get_parent().remove_child(sp)
				sp.queue_free()
		for sh in _scatter_shadows:
			if is_instance_valid(sh):
				sh.get_parent().remove_child(sh)
				sh.queue_free()
	_scatter_shadows.clear()
	_scatter_start = -1


func _place_scatter() -> void:
	if props == null:
		return
	_clear_scatter()
	_scatter_start = placed.size()
	for t in scatter.get("trees", []):
		_add_tree(String(t[0]), Vector2(float(t[1]), float(t[2])))
	for q in scatter.get("props", []):
		_add_scatter_prop(String(q[0]), String(q[1]), Vector2(float(q[2]), float(q[3])))
	if _season_shown != -2:
		var s := _season_shown
		_season_shown = -2
		show_season(s)


## Generates a fresh farm layout and paints it. seed_value 0 = random seed.
## Call when a NEW farm / save is created (it replaces whatever scenery is there).
func regenerate(seed_value: int = 0) -> Dictionary:
	if seed_value == 0:
		var r := RandomNumberGenerator.new()
		r.randomize()
		seed_value = r.randi_range(1, 2147483646)
	scatter_seed = seed_value
	scatter = FarmScatter.generate(scatter_spec(), seed_value)
	_place_scatter()
	return scatter


## Save payload: seed + the placed layout (the layout is saved, not only the seed,
## so later generator tweaks never move an existing farm).
func to_dict() -> Dictionary:
	var sz: Array = data.get("size", [0, 0])
	return {"version": 1, "seed": int(scatter.get("seed", scatter_seed)),
		"size": [int(sz[0]), int(sz[1])],
		"layout_version": int(data.get("layout", {}).get("version", 0)),
		"trees": scatter.get("trees", []).duplicate(true),
		"props": scatter.get("props", []).duplicate(true)}


## Restores a saved layout. Returns false (and keeps the current layout) when the
## payload is malformed or was saved for a different map size.
func from_dict(d: Dictionary) -> bool:
	if not (d.get("trees") is Array and d.get("props") is Array):
		return false
	var sz: Array = data.get("size", [])
	if not sz.is_empty() and d.get("size") is Array:
		var ds: Array = d.get("size")
		if ds.size() != 2 or int(ds[0]) != int(sz[0]) or int(ds[1]) != int(sz[1]):
			return false
	# A changed layout drops the saved scenery instead of putting trees inside a new building.
	if int(d.get("layout_version", 0)) != int(data.get("layout", {}).get("version", 0)):
		return false
	var trees: Array = []
	for t in d.get("trees"):
		if t is Array and t.size() == 3:
			trees.append([String(t[0]), int(t[1]), int(t[2])])
	var pr: Array = []
	for q in d.get("props"):
		if q is Array and q.size() == 4:
			pr.append([String(q[0]), String(q[1]), int(q[2]), int(q[3])])
	scatter = {"seed": int(d.get("seed", 0)), "trees": trees, "props": pr, "removed": 0}
	scatter_seed = int(scatter["seed"])
	_place_scatter()
	return true


## Everything the generator must keep clear / reachable, read from the sibling nodes of the
## farm scene (pens, nursery, bed, doors, counter, plot, fences, paths, player) so a bigger
## farm or a new building needs no change here; `extra_keep_clear` adds more.
func scatter_spec() -> Dictionary:
	var sz: Array = data.get("size", [40, 23])
	var spec := {"size": Vector2(float(sz[0]) * TILE, float(sz[1]) * TILE)}
	var forest := {}
	var pond := {}
	var tall := {}
	var roads := {}
	for lay in data.get("layers", []):
		var sets := {"forest": forest, "pond": pond, "tall": tall}
		if not sets.has(String(lay.name)):
			continue
		var target: Dictionary = sets[String(lay.name)]
		for c in lay.cells:
			target[Vector2i(int(c[0]), int(c[1]))] = true
	var field := {}
	var lay_block: Dictionary = data.get("layout", {})
	if not lay_block.is_empty():
		# Open farm: roads come from the layout ("=" in the rows is the dirt field), and the
		# tillable dirt field is FarmGrid debris land, so no scenery goes there.
		for r in lay_block.get("roads", []):
			for y in range(int(r[1]), int(r[1]) + int(r[3])):
				for x in range(int(r[0]), int(r[0]) + int(r[2])):
					roads[Vector2i(x, y)] = true
		var mask: Array = lay_block.get("tillable", [])
		for y in mask.size():
			var mrow := String(mask[y])
			for x in mrow.length():
				if mrow[x] == "1":
					field[Vector2i(x, y)] = true
	else:
		var rows: Array = data.get("rows", [])
		for y in rows.size():
			var row := String(rows[y])
			for x in row.length():
				if row[x] == "=":
					roads[Vector2i(x, y)] = true
	var keep: Array = []
	var protect: Array = []
	var solid: Array = []
	var goals: Array = []
	var boost: Array = []
	for w in data.get("water", []):
		solid.append(Rect2(w[0], w[1], w[2], w[3]))
	# Hand-placed trees in the json (the plan's farm trees): keep their spot, block the trunk.
	for t in data.get("trees", []):
		var foot := Vector2(t.pos[0], t.pos[1])
		keep.append(Rect2(foot - Vector2(12, 10), Vector2(24, 12)))
		solid.append(Rect2(foot - Vector2(7, 6), Vector2(14, 6)))
	var par := get_parent()
	if par:
		for n in par.get_children():
			if n == self or not n is Node2D:
				continue
			if not (n as Node2D).visible:
				continue  # hidden (the Woodland pen is off this farm for now)
			if n is AreaPortal:
				continue  # a walk-in road exit, no footprint (the layout's exit already keeps it clear)
			if n is FarmGrid and not field.is_empty():
				continue  # the field set already covers the farm-wide grid
			_collect_node(n as Node2D, spec, keep, protect, solid, goals, roads)
	for r in extra_keep_clear:
		keep.append(r)
		protect.append(r)
	spec.merge({"forest": forest, "pond": pond, "tall": tall, "roads": roads, "field": field, "keep": keep,
		"protect": protect, "solid": solid, "goals": goals, "boost": boost})
	return spec


func _collect_node(n: Node2D, spec: Dictionary, keep: Array, protect: Array, solid: Array,
		goals: Array, roads: Dictionary) -> void:
	if "world_bounds" in n:  # the player: spawn + walkable area
		spec["spawn"] = n.position
		spec["bounds"] = n.get("world_bounds")
		keep.append(Rect2(n.position - Vector2(20, 20), Vector2(40, 40)))
		protect.append(Rect2(n.position - Vector2(12, 12), Vector2(24, 24)))
		return
	if n is FarmGrid:
		var plot := Rect2(n.position, (n as FarmGrid).get_pixel_size())
		keep.append(plot)
		protect.append(plot.grow(2))
		return
	if "fence_rects" in n:  # Decor: fences, gaps, path rects
		for r in n.get("fence_rects"):
			var pr := Rect2(Vector2(r.position) * TILE, Vector2(r.size) * TILE)
			keep.append(pr)
			protect.append(pr)
		for g in n.get("fence_gaps"):
			goals.append(Vector2(g) * TILE + Vector2(8, 8))
		for r in n.get("path_rects"):
			for y in range(r.position.y, r.end.y):
				for x in range(r.position.x, r.end.x):
					roads[Vector2i(x, y)] = true
		for c in n.get("path_cells"):
			roads[Vector2i(c)] = true
		return
	if "area" in n and "gate" in n:  # MonsterPen / Nursery buildings
		var a: Rect2 = n.get("area")
		var area := Rect2(n.position + a.position, a.size)
		var gs: Vector2 = n.get("gate_size")
		var gate_c: Vector2 = n.position + Vector2(n.get("gate"))
		keep.append(area)
		protect.append(area)
		keep.append(Rect2(gate_c - gs * 0.5, gs).grow(8))
		goals.append(gate_c)
		if n.has_method(&"get_wall_rect"):
			var wr: Rect2 = n.call(&"get_wall_rect")
			if wr.has_area():
				solid.append(Rect2(n.position + wr.position, wr.size))
		elif n is Nursery or (n is MonsterPen and (n as MonsterPen).kind == MonsterPen.Kind.BARN):
			var wall_top := 14.0 if n is Nursery else 16.0
			solid.append(Rect2(area.position + Vector2(0, wall_top), Vector2(a.size.x, a.size.y - wall_top)))
		return
	for c in n.get_children():  # Bed / shop counter / doors: their interaction shapes
		if c is CollisionShape2D and (c as CollisionShape2D).shape is RectangleShape2D:
			var box := ((c as CollisionShape2D).shape as RectangleShape2D).size
			var center: Vector2 = n.position + (c as CollisionShape2D).position
			var r := Rect2(center - box * 0.5, box).grow(14)
			keep.append(r)
			protect.append(r)
			goals.append(center)


func _season_texture(pattern: String, s: int) -> Texture2D:
	var path := pattern.replace("{season}", BiomeMap.season_key(s))
	if not ResourceLoader.exists(path):
		path = pattern.replace("{season}", "summer")
	return load(path) as Texture2D


## Pond water blocks the player (rects in map px, inset from the shore).
func _add_water() -> void:
	for r in data.get("water", []):
		var body := StaticBody2D.new()
		body.name = "Water"
		var cs := CollisionShape2D.new()
		var box := RectangleShape2D.new()
		box.size = Vector2(r[2], r[3])
		cs.shape = box
		cs.position = Vector2(r[0], r[1]) + box.size * 0.5
		body.add_child(cs)
		add_child(body)


func _add_sprite(pattern: String, kind: String, pos: Vector2, rect: Array, solid: Vector2) -> Sprite2D:
	var sp := Sprite2D.new()
	sp.name = "%s_%d" % [kind, placed.size()]
	sp.centered = false
	sp.region_enabled = true
	sp.region_rect = Rect2(rect[0], rect[1], rect[2], rect[3])
	sp.position = pos.round()
	sp.offset = Vector2(-int(rect[2]) / 2, -int(rect[3]))
	sp.set_meta(&"sheet", pattern)
	props.add_child(sp)
	if solid != Vector2.ZERO:
		var body := StaticBody2D.new()
		var cs := CollisionShape2D.new()
		var box := RectangleShape2D.new()
		box.size = solid
		cs.shape = box
		cs.position = Vector2(0, -solid.y * 0.5)
		body.add_child(cs)
		sp.add_child(body)
	placed.append({"kind": kind, "pos": sp.position, "sprite": sp})
	return sp


func _add_shadow(base: Vector2, rect: Array) -> Sprite2D:
	var tex := load("res://assets/sprites/forest_shadows.png") as Texture2D
	if tex == null:
		return null
	var cell := Rect2i(rect[0], rect[1], rect[2], rect[3])
	var used := tex.get_image().get_region(cell).get_used_rect()
	if used.size == Vector2i.ZERO:
		return null
	if _shadow_mat == null:
		_shadow_mat = ShaderMaterial.new()
		_shadow_mat.shader = load("res://resources/shaders/multiply_mask.gdshader")
	var sh := Sprite2D.new()
	sh.texture = tex
	sh.centered = false
	sh.region_enabled = true
	sh.region_rect = Rect2(cell.position + used.position, used.size)
	sh.position = Vector2(base.x - used.size.x / 2, base.y + 1 - used.size.y).round()
	sh.material = _shadow_mat
	shadows.add_child(sh)
	return sh


## Swaps every texture to season `s` (the layout never moves).
func show_season(s: int) -> void:
	if s == _season_shown:
		return
	_season_shown = s
	var atlases: Dictionary = data.get("atlases", {})
	for name in _sources:
		(_sources[name] as TileSetAtlasSource).texture = _season_texture(String(atlases[name]), s)
	for p in placed:
		var sp: Sprite2D = p.sprite
		sp.texture = _season_texture(String(sp.get_meta(&"sheet")), s)


func _on_season_changed(s: int, _year: int) -> void:
	if season < 0:
		show_season(s)
