class_name BakedBiomeMap
extends Node2D
## Paints a map baked by ART (tools/art/build_farm_map.py -> assets/maps/*.json):
## grassland v2 + forest tiles already autotiled (meadow over dirt, forest ring
## with the blend set, tall grass, pond, macro/slope patterns, prefabs), so this
## only places cells. Layers sit at z -3 (under everything); trees and props are
## y-sorted with the player (the parent must have y_sort_enabled); tree canopy
## shadows are multiply masks (forest_shadows.png) at z -2. Seasons swap the
## textures only (same layout), following the Clock unless `season` is set.

const TILE := 16

@export_file("*.json") var map_path: String = "res://assets/maps/farm_ground.json"
## Season to show (GameClock.Season); -1 = follow the Clock (summer without one).
@export var season: int = -1

var clock: GameClock
var layers: Dictionary = {}
var shadows: Node2D
var props: Node2D
## Placed sprites: [{kind, pos, sprite}] (trees first).
var placed: Array = []
var data: Dictionary = {}

var _sources: Dictionary = {}  # atlas name -> TileSetAtlasSource
var _woodland: Dictionary = {}
var _grass_sprites: Dictionary = {}
var _forest_sprites: Dictionary = {}
var _season_shown: int = -2
var _shadow_mat: ShaderMaterial


func _ready() -> void:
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
	var trect: Dictionary = _woodland.get("woodland_trees_{season}.png", {})
	for t in data.get("trees", []):
		var kind := String(t.kind)
		if not trect.has(kind):
			continue
		var trunk: Array = _woodland.get("trunk", {}).get(kind, [12, 5])
		var sp := _add_sprite("res://assets/sprites/woodland_trees_{season}.png", kind,
			Vector2(t.pos[0], t.pos[1]), trect[kind], Vector2(trunk[0], trunk[1]))
		var sh_rect: Array = _forest_sprites.get("forest_shadows.png", {}).get(
			String(_woodland.get("shadow_use", {}).get(kind, "")), [])
		if not sh_rect.is_empty():
			_add_shadow(sp.position, sh_rect)
	var prect: Dictionary = _grass_sprites.get("grassland_props_{season}.png", {})
	for p in data.get("props", []):
		var kind := String(p.kind)
		if prect.has(kind):
			_add_sprite("res://assets/sprites/grassland_props_{season}.png", kind,
				Vector2(p.pos[0], p.pos[1]), prect[kind], Vector2.ZERO)
	show_season(get_shown_season())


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


func _add_shadow(base: Vector2, rect: Array) -> void:
	var tex := load("res://assets/sprites/forest_shadows.png") as Texture2D
	if tex == null:
		return
	var cell := Rect2i(rect[0], rect[1], rect[2], rect[3])
	var used := tex.get_image().get_region(cell).get_used_rect()
	if used.size == Vector2i.ZERO:
		return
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
