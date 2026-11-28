class_name BiomeMap
extends Node2D
## Paints a biome room from ART's season sheets (docs/art/FOREST_BIOME.md).
## Works for any biome built the same way: `art` names the sheet family
## (e.g. "forest" -> assets/tilesets/forest_biome_{season}.png,
## forest_biome.json, assets/sprites/forest_trees_{season}.png,
## forest_props_{season}.png, forest_shadows.png, forest_sprites.json).
##
## Layers (bottom to top): Ground (packed earth, a 4x4 period so the 16px grid
## never shows), Grass (47-tile blob autotile, A-D edge variants picked at
## random, macro corners stamped on big convex corners), Shade (blob overlay
## on 's' cells), tree shadows (multiply mask), then trees and props, which
## are y-sorted with the player when the parent has y_sort_enabled.
## Seasons swap textures only; every sheet keeps the same layout.

const TILE := 16
const N := 1
const NE := 2
const E := 4
const SE := 8
const S := 16
const SW := 32
const W := 64
const NW := 128
## Blob variant weights (ART: A 1.0, B-D 0.6 each); full grass a ~3x.
const VARIANT_WEIGHTS := {"A": 1.0, "B": 0.6, "C": 0.6, "D": 0.6}
const FULL_WEIGHTS := {"grass_a": 3.0, "grass_b": 1.0, "grass_c": 1.0, "grass_d": 1.0}
## Props that block the player (trees always do). Collision box at the base.
const SOLID := {"rock_large": Vector2(18, 6), "rock_small": Vector2(10, 4), "stump": Vector2(14, 5),
	"log": Vector2(22, 6)}
const TRUNK := {"tree_round": Vector2(14, 6), "tree_pine": Vector2(10, 5)}

@export var art: String = "forest"
@export var layout: BiomeLayout
## Season to show (GameClock.Season); -1 = follow the Clock (summer without one).
@export var season: int = -1
## Seed for edge variants (same seed, same map).
@export var paint_seed: int = 11

var clock: GameClock
var ground: TileMapLayer
var grass: TileMapLayer
var shade: TileMapLayer
var shadows: Node2D
var props: Node2D
## Placed props: [{kind, pos, sprite}] (trees first).
var placed: Array = []

var _tiles: Dictionary = {}
var _sprites: Dictionary = {}
var _sources: Array[TileSetAtlasSource] = []
var _season_shown: int = -2


func _ready() -> void:
	if clock == null:
		clock = get_node_or_null("/root/Clock") as GameClock
	if clock and not clock.season_changed.is_connected(_on_season_changed):
		clock.season_changed.connect(_on_season_changed)
	build()


func _exit_tree() -> void:
	if clock and clock.season_changed.is_connected(_on_season_changed):
		clock.season_changed.disconnect(_on_season_changed)


static func load_json(path: String) -> Dictionary:
	var f := FileAccess.open(path, FileAccess.READ)
	if f == null:
		push_warning("BiomeMap: missing %s" % path)
		return {}
	var d = JSON.parse_string(f.get_as_text())
	return d if d is Dictionary else {}


static func season_key(s: int) -> String:
	return String(GameClock.Season.keys()[clampi(s, 0, 3)]).to_lower()


func get_shown_season() -> int:
	if season >= 0:
		return season
	return clock.season if clock else GameClock.Season.SUMMER


# --- masks -------------------------------------------------------------------------

## 8-neighbour blob mask for `cell` (N=1 NE=2 E=4 SE=8 S=16 SW=32 W=64 NW=128);
## a corner bit only counts when both of its sides are set.
static func mask_of(cell: Vector2i, has: Callable) -> int:
	var m := 0
	var n: bool = has.call(cell + Vector2i(0, -1))
	var e: bool = has.call(cell + Vector2i(1, 0))
	var s: bool = has.call(cell + Vector2i(0, 1))
	var w: bool = has.call(cell + Vector2i(-1, 0))
	if n: m |= N
	if e: m |= E
	if s: m |= S
	if w: m |= W
	if n and e and has.call(cell + Vector2i(1, -1)): m |= NE
	if s and e and has.call(cell + Vector2i(1, 1)): m |= SE
	if s and w and has.call(cell + Vector2i(-1, 1)): m |= SW
	if n and w and has.call(cell + Vector2i(-1, -1)): m |= NW
	return m


## Grass map after removing 1-cell-wide features (ART note: thin strips look
## odd): a grass cell squeezed between ground on opposite sides becomes ground,
## a ground cell squeezed between grass becomes grass. Returns {Vector2i: bool}.
func grass_cells() -> Dictionary:
	var size := layout.get_size()
	var g := {}
	for y in size.y:
		for x in size.x:
			g[Vector2i(x, y)] = layout.is_grass(Vector2i(x, y))
	var has := func(c: Vector2i) -> bool: return g.get(c, true)
	for _pass in 4:
		var changed := false
		for c in g.keys():
			var v: bool = g[c]
			var ns: bool = has.call(c + Vector2i(0, -1)) == has.call(c + Vector2i(0, 1)) and has.call(c + Vector2i(0, 1)) != v
			var ew: bool = has.call(c + Vector2i(-1, 0)) == has.call(c + Vector2i(1, 0)) and has.call(c + Vector2i(1, 0)) != v
			if ns or ew:
				g[c] = not v
				changed = true
		if not changed:
			break
	return g


# --- build -----------------------------------------------------------------------------

func build() -> void:
	for c in get_children():
		remove_child(c)
		c.queue_free()
	placed.clear()
	_sources.clear()
	if layout == null:
		return
	_tiles = load_json("res://assets/tilesets/%s_biome.json" % art)
	_sprites = load_json("res://assets/sprites/%s_sprites.json" % art)
	if _tiles.is_empty():
		return
	ground = _layer("Ground", -3)
	grass = _layer("Grass", -3)
	shade = _layer("Shade", -3)
	shadows = Node2D.new()
	shadows.name = "Shadows"
	shadows.z_index = -2
	add_child(shadows)
	props = Node2D.new()
	props.name = "Props"
	props.y_sort_enabled = true
	add_child(props)
	y_sort_enabled = true
	_paint()
	_place_trees()
	_scatter_props()
	show_season(get_shown_season())


func _layer(n: String, z: int) -> TileMapLayer:
	var l := TileMapLayer.new()
	l.name = n
	l.z_index = z
	var ts := TileSet.new()
	ts.tile_size = Vector2i(TILE, TILE)
	var src := TileSetAtlasSource.new()
	src.texture_region_size = Vector2i(TILE, TILE)
	src.texture = _season_texture("tilesets/%s_biome" % art, GameClock.Season.SUMMER)
	var cols := int(_tiles.get("columns", 12))
	var rows: int = src.texture.get_height() / TILE if src.texture else 24
	for y in rows:
		for x in cols:
			src.create_tile(Vector2i(x, y))
	ts.add_source(src, 0)
	_sources.append(src)
	l.tile_set = ts
	add_child(l)
	return l


func _season_texture(base: String, s: int) -> Texture2D:
	var path := "res://assets/%s_%s.png" % [base, season_key(s)]
	if not ResourceLoader.exists(path):
		path = "res://assets/%s_summer.png" % base
	return load(path) as Texture2D


func _paint() -> void:
	var rng := RandomNumberGenerator.new()
	rng.seed = paint_seed
	var size := layout.get_size()
	var period: Array = _tiles.dirt.tiles
	var g := grass_cells()
	var has_grass := func(c: Vector2i) -> bool: return g.get(c, true)
	var has_shade := func(c: Vector2i) -> bool: return layout.is_shade(c) if g.has(c) else false
	var masks := {}
	for y in size.y:
		for x in size.x:
			var c := Vector2i(x, y)
			var p: Array = period[y % period.size()][x % period[0].size()]
			ground.set_cell(c, 0, Vector2i(p[0], p[1]))
			if not g[c]:
				continue
			var m := mask_of(c, has_grass)
			masks[c] = m
			grass.set_cell(c, 0, _grass_tile(m, rng))
			if layout.is_shade(c):
				var sm := mask_of(c, has_shade)
				var st = _tiles.shade_blob.get(str(sm))
				if sm == 255:
					st = _tiles.full.shade_a if rng.randf() < 0.6 else _tiles.full.shade_b
				if st != null:
					shade.set_cell(c, 0, Vector2i(st[0], st[1]))
	_stamp_macros(masks)


func _grass_tile(m: int, rng: RandomNumberGenerator) -> Vector2i:
	if m == 255:
		var k: String = _pick(FULL_WEIGHTS, rng)
		var f: Array = _tiles.full[k]
		return Vector2i(f[0], f[1])
	var v: String = _pick(VARIANT_WEIGHTS, rng)
	var t = _tiles.grass_blob[v].get(str(m), _tiles.grass_blob.A.get(str(m)))
	if t == null:
		push_warning("BiomeMap: no grass tile for mask %d" % m)
		t = _tiles.full.grass_a
	return Vector2i(t[0], t[1])


static func _pick(weights: Dictionary, rng: RandomNumberGenerator) -> String:
	var total := 0.0
	for k in weights:
		total += float(weights[k])
	var r := rng.randf() * total
	for k in weights:
		r -= float(weights[k])
		if r <= 0.0:
			return k
	return weights.keys()[0]


## ART macro corners: a 2x2 block whose listed cells have exactly the listed
## masks and whose remaining cell is full grass gets the big rounded corner.
func _stamp_macros(masks: Dictionary) -> void:
	var macro: Dictionary = _tiles.get("macro", {})
	for corner in macro:
		var cells: Dictionary = macro[corner]
		for anchor in masks:
			var ok := true
			for dx in 2:
				for dy in 2:
					var want: int = 255
					var key := "%d,%d" % [dx, dy]
					if cells.has(key):
						want = int(cells[key].mask)
					if int(masks.get(anchor + Vector2i(dx, dy), -1)) != want:
						ok = false
			if ok:
				for key in cells:
					var parts: PackedStringArray = key.split(",")
					var t: Array = cells[key].tile
					grass.set_cell(anchor + Vector2i(int(parts[0]), int(parts[1])), 0, Vector2i(t[0], t[1]))


# --- trees and props -----------------------------------------------------------------

func _sheet_rects(sheet: String) -> Dictionary:
	return _sprites.get("%s_{season}.png" % sheet, _sprites.get("%s.png" % sheet, {}))


func _place_trees() -> void:
	if layout.tree_art != "":
		_place_set_trees(layout.tree_art)
		return
	var rects := _sheet_rects("%s_trees" % art)
	for t in layout.trees:
		var kind := String(t.get("kind", "tree_round"))
		if rects.has(kind):
			_add_sprite("%s_trees" % art, kind, t.pos, rects[kind], TRUNK.get(kind, Vector2(12, 5)))


## Trees from another sheet family (e.g. "woodland": oak / maple / birch / pine,
## assets/sprites/woodland_trees_{season}.png + woodland_sprites.json, which
## names each kind's canopy shadow in this biome's shadow sheet and its trunk box).
func _place_set_trees(set_name: String) -> void:
	var meta := load_json("res://assets/sprites/%s_sprites.json" % set_name)
	var rects: Dictionary = meta.get("%s_trees_{season}.png" % set_name, {})
	for t in layout.trees:
		var kind := String(t.get("kind", ""))
		if not rects.has(kind):
			continue
		var trunk: Array = meta.get("trunk", {}).get(kind, [12, 5])
		_add_sprite("%s_trees" % set_name, kind, t.pos, rects[kind], Vector2(trunk[0], trunk[1]),
			String(meta.get("shadow_use", {}).get(kind, "")))


## Scatters layout.scatter props on grass cells, seeded, away from trees,
## keep_clear areas and each other.
func _scatter_props() -> void:
	var rects := _sheet_rects("%s_props" % art)
	var rng := RandomNumberGenerator.new()
	rng.seed = layout.scatter_seed
	var g := grass_cells()
	var size := layout.get_size()
	for kind in layout.scatter:
		if not rects.has(kind):
			continue
		var want := int(layout.scatter[kind])
		var tries := 0
		var done := 0
		while done < want and tries < want * 60:
			tries += 1
			var cell := Vector2i(rng.randi_range(1, size.x - 2), rng.randi_range(1, size.y - 2))
			if not g[cell] or masks_full(cell, g) == false:
				continue
			var pos := Vector2(cell.x * TILE + rng.randi_range(4, 12), cell.y * TILE + rng.randi_range(10, 15))
			if not _free(pos):
				continue
			_add_sprite("%s_props" % art, kind, pos, rects[kind], SOLID.get(kind, Vector2.ZERO))
			done += 1


## True when the cell and its 4 sides are grass (props stay off edges).
static func masks_full(cell: Vector2i, g: Dictionary) -> bool:
	for d in [Vector2i.ZERO, Vector2i.UP, Vector2i.DOWN, Vector2i.LEFT, Vector2i.RIGHT]:
		if not g.get(cell + d, true):
			return false
	return true


func _free(pos: Vector2) -> bool:
	for r in layout.keep_clear:
		if r.has_point(pos):
			return false
	for p in placed:
		var min_d: float = 34.0 if String(p.kind).begins_with("tree") else layout.prop_spacing
		if p.pos.distance_to(pos) < min_d:
			return false
	return true


func _add_sprite(sheet: String, kind: String, pos: Vector2, rect: Array, solid: Vector2, shadow: String = "") -> void:
	var sp := Sprite2D.new()
	sp.name = "%s_%d" % [kind, placed.size()]
	sp.centered = false
	sp.region_enabled = true
	sp.region_rect = Rect2(rect[0], rect[1], rect[2], rect[3])
	sp.position = pos.round()
	sp.offset = Vector2(-int(rect[2]) / 2, -int(rect[3]))
	sp.set_meta(&"sheet", sheet)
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
	if shadow == "":
		shadow = "shadow_%s" % kind
	var sh_rect: Array = _sheet_rects("%s_shadows" % art).get(shadow, [])
	var skip: Array = _sprites.get("shadow_draw", {}).get("skip_draw", [])
	if not sh_rect.is_empty() and not skip.has(shadow):
		_add_shadow(sp.position, sh_rect)


var _shadow_mat: ShaderMaterial


## Multiply that keeps transparent pixels neutral (resources/shaders/multiply_mask.gdshader).
func _shadow_material() -> ShaderMaterial:
	if _shadow_mat == null:
		_shadow_mat = ShaderMaterial.new()
		_shadow_mat.shader = load("res://resources/shaders/multiply_mask.gdshader")
	return _shadow_mat


## Multiply-blend canopy shadow, cropped to the mask's opaque box and placed
## per ART: top-left = (cx - w/2, by + 1 - h).
func _add_shadow(base: Vector2, rect: Array) -> void:
	var tex := load("res://assets/sprites/%s_shadows.png" % art) as Texture2D
	if tex == null:
		return
	var cell := Rect2i(rect[0], rect[1], rect[2], rect[3])
	var used := tex.get_image().get_region(cell).get_used_rect()
	if used.size == Vector2i.ZERO:
		return
	var sh := Sprite2D.new()
	sh.texture = tex
	sh.centered = false
	sh.region_enabled = true
	sh.region_rect = Rect2(cell.position + used.position, used.size)
	sh.position = Vector2(base.x - used.size.x / 2, base.y + 1 - used.size.y).round()
	sh.material = _shadow_material()
	shadows.add_child(sh)


# --- seasons -----------------------------------------------------------------------------

## Swaps every texture to season `s` (the layout never moves).
func show_season(s: int) -> void:
	if s == _season_shown:
		return
	_season_shown = s
	var tiles := _season_texture("tilesets/%s_biome" % art, s)
	for src in _sources:
		src.texture = tiles
	for p in placed:
		var sp: Sprite2D = p.sprite
		sp.texture = _season_texture("sprites/%s" % String(sp.get_meta(&"sheet")), s)


func _on_season_changed(s: int, _year: int) -> void:
	if season < 0:
		show_season(s)
