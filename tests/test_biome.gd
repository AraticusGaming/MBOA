extends MboaTestBase
## BiomeMap paints biome rooms from ART's season sheets (docs/art/FOREST_BIOME.md):
## blob masks, thin-strip cleanup, every mask has a tile, macro corners,
## packed-earth period, props on grass away from keep-clear areas, solid
## props and trunks, tree shadows, season texture swaps, and the Woodland
## Assessment room using it.

var _cleanup: Array = []


func _run_tests() -> void:
	_test_masks()
	_test_cleanup()
	_test_tiles_complete()
	await _test_paint()
	await _test_room()
	await _test_farm_terrain()
	for n in _cleanup:
		if is_instance_valid(n):
			n.free()


func _layout(rows: Array) -> BiomeLayout:
	var l := BiomeLayout.new()
	l.rows = PackedStringArray(rows)
	return l


func _test_masks() -> void:
	var cells := {Vector2i(1, 1): true}
	var has := func(c: Vector2i) -> bool: return cells.get(c, false)
	check_eq(BiomeMap.mask_of(Vector2i(1, 1), has), 0, "lone cell: mask 0")
	cells[Vector2i(1, 0)] = true
	cells[Vector2i(2, 0)] = true
	check_eq(BiomeMap.mask_of(Vector2i(1, 1), has), BiomeMap.N, "NE corner needs both sides (only N here)")
	cells[Vector2i(2, 1)] = true
	check_eq(BiomeMap.mask_of(Vector2i(1, 1), has), BiomeMap.N | BiomeMap.NE | BiomeMap.E, "N + E + NE")
	var all := func(_c: Vector2i) -> bool: return true
	check_eq(BiomeMap.mask_of(Vector2i.ZERO, all), 255, "surrounded: 255")
	var l := _layout(["g.", ".s"])
	check(l.is_grass(Vector2i(0, 0)) and not l.is_grass(Vector2i(1, 0)), "g is grass, . is ground")
	check(l.is_shade(Vector2i(1, 1)) and l.is_grass(Vector2i(1, 1)), "s is shaded grass")
	check(l.is_grass(Vector2i(-1, 5)), "outside the map counts as grass (runs off-screen)")


func _test_cleanup() -> void:
	var m := BiomeMap.new()
	_cleanup.append(m)
	m.layout = _layout(["gggggg", "gg.ggg", "gggggg", "......", "..g...", "......", "......"])
	var g := m.grass_cells()
	check(g[Vector2i(2, 1)], "a 1-cell ground hole squeezed between grass fills in")
	check(not g[Vector2i(2, 4)], "a 1-cell grass blob squeezed between ground goes")
	check(g[Vector2i(0, 0)] and not g[Vector2i(3, 4)], "wide areas untouched")


func _test_tiles_complete() -> void:
	var t := BiomeMap.load_json("res://assets/tilesets/forest_biome.json")
	check(not t.is_empty(), "forest_biome.json loads")
	# Every blob mask that can occur has a tile in every variant.
	var masks := {}
	for i in 256:
		var cells := {}
		var bits := [BiomeMap.N, BiomeMap.NE, BiomeMap.E, BiomeMap.SE, BiomeMap.S, BiomeMap.SW, BiomeMap.W, BiomeMap.NW]
		var offs := [Vector2i(0, -1), Vector2i(1, -1), Vector2i(1, 0), Vector2i(1, 1), Vector2i(0, 1), Vector2i(-1, 1), Vector2i(-1, 0), Vector2i(-1, -1)]
		for b in 8:
			cells[offs[b]] = (i & bits[b]) != 0
		masks[BiomeMap.mask_of(Vector2i.ZERO, func(c): return cells.get(c, false))] = true
	check_eq(masks.size(), 47, "47 reachable blob masks")
	var missing := 0
	for v in ["A", "B", "C", "D"]:
		for mk in masks:
			if mk != 255 and not t.grass_blob[v].has(str(mk)):
				missing += 1
	check_eq(missing, 0, "every mask has a grass tile in A-D")
	for s in 4:
		check(ResourceLoader.exists("res://assets/tilesets/forest_biome_%s.png" % BiomeMap.season_key(s)), "%s tiles exist" % BiomeMap.season_key(s))
		check(ResourceLoader.exists("res://assets/sprites/forest_trees_%s.png" % BiomeMap.season_key(s)), "%s trees exist" % BiomeMap.season_key(s))


func _test_paint() -> void:
	var m := BiomeMap.new()
	m.layout = load("res://resources/biomes/woodland_forest.tres")
	m.season = GameClock.Season.SUMMER
	root.add_child(m)
	_cleanup.append(m)
	await process_frame
	var size := m.layout.get_size()
	check_eq(size, Vector2i(40, 23), "Woodland layout is 40 x 23 tiles (640x368)")
	check_eq(m.ground.get_used_cells().size(), size.x * size.y, "ground covers every cell")
	var period: Array = BiomeMap.load_json("res://assets/tilesets/forest_biome.json").dirt.tiles
	check_eq(m.ground.get_cell_atlas_coords(Vector2i(5, 6)), Vector2i(period[6 % 4][5 % 4][0], period[6 % 4][5 % 4][1]),
		"ground uses the 4x4 packed-earth period by position")
	var g := m.grass_cells()
	var grass_n := 0
	for c in g:
		if g[c]:
			grass_n += 1
	check_eq(m.grass.get_used_cells().size(), grass_n, "every grass cell painted, no grass on ground")
	check(m.shade.get_used_cells().size() > 0, "shade painted under the tree line")
	var trees := m.placed.filter(func(p): return String(p.kind).begins_with("tree"))
	check_eq(trees.size(), m.layout.trees.size(), "all hand-placed trees")
	check(m.shadows.get_child_count() >= trees.size(), "every tree casts a shadow")
	check(m.shadows.get_child(0).material is ShaderMaterial, "shadows use the multiply-mask shader")
	var props := m.placed.filter(func(p): return not String(p.kind).begins_with("tree"))
	check(props.size() >= 20, "props scattered (%d)" % props.size())
	var bad := 0
	for p in props:
		var cell := Vector2i(int(p.pos.x) / 16, int(p.pos.y) / 16)
		if not g.get(cell, true):
			bad += 1
		for r in m.layout.keep_clear:
			if r.has_point(p.pos):
				bad += 1
	check_eq(bad, 0, "props only on grass, never in keep-clear areas")
	var solid := m.placed.filter(func(p): return p.sprite.get_child_count() > 0)
	check(solid.size() >= trees.size(), "trees and rocks/stumps/logs block the player")
	var sp: Sprite2D = trees[0].sprite
	var before := sp.texture
	m.show_season(GameClock.Season.WINTER)
	check(sp.texture != before and sp.texture.resource_path.ends_with("woodland_trees_winter.png"), "season swap changes tree sheets (oak/maple/birch/pine set)")
	check(m.ground.tile_set.get_source(0).texture.resource_path.ends_with("forest_biome_winter.png"), "...and the tiles")
	m.free()
	# Same seed, same map.
	var a := BiomeMap.new()
	a.layout = load("res://resources/biomes/woodland_forest.tres")
	root.add_child(a)
	var b := BiomeMap.new()
	b.layout = a.layout
	root.add_child(b)
	await process_frame
	var same := true
	for c in a.grass.get_used_cells():
		if a.grass.get_cell_atlas_coords(c) != b.grass.get_cell_atlas_coords(c):
			same = false
	check(same and a.placed.size() == b.placed.size(), "painting is deterministic")
	a.free()
	b.free()


func _test_room() -> void:
	var clock := make_clock()
	var room := AssessmentRoom.new()
	room.clock = clock
	room.session_seed = 3
	root.add_child(room)
	_cleanup.append(room)
	_cleanup.append(clock)
	await process_frame
	check(room.biome != null and room.biome.art == "forest", "the Woodland room uses the forest biome")
	check(room.y_sort_enabled, "room y-sorts the player with trees")
	check_eq(room.biome.get_shown_season(), clock.season, "room follows the clock's season")
	check(room.session.creatures.size() > 0, "creatures still spawn")
	room.free()
	clock.free()


## The farm ground is ART's baked grassland map (assets/maps/farm_ground.json)
## with the oak / maple / birch / pine set, painted by BakedBiomeMap.
func _test_farm_terrain() -> void:
	var farm := (load("res://scenes/farm/farm.tscn") as PackedScene).instantiate()
	root.add_child(farm)
	await process_frame
	var t := farm.get_node_or_null("Terrain") as BakedBiomeMap
	check(t != null, "farm has the grassland Terrain")
	if t == null:
		farm.free()
		return
	check(farm.y_sort_enabled and t.y_sort_enabled, "farm y-sorts the player with trees")
	var size: Array = t.data.size
	check(int(size[0]) == 80 and int(size[1]) == 64, "farm map is 80x64 tiles (docs/FARM_REBUILD.md, open farm)")
	check_eq(t.layers["ground"].get_used_cells().size(), int(size[0]) * int(size[1]), "dirt period under every cell")
	check(t.layers["meadow"].get_used_cells().size() > 300, "meadow painted")
	check(t.layers["blend"].get_used_cells().size() > 0 and t.layers["forest"].get_used_cells().size() > 0,
		"forest border with the meadow blend ring")
	check(t.layers["pond"].get_used_cells().size() > 100, "two ponds painted")
	check(t.layers.has("road") and t.layers["road"].get_used_cells().size() > 150, "packed-earth roads painted")
	var trees := t.placed.filter(func(p): return String(p.kind).begins_with("tree_"))
	var kinds := {}
	for p in trees:
		kinds[p.kind] = true
	check(kinds.has("tree_oak") and kinds.has("tree_maple") and kinds.has("tree_birch") and kinds.has("tree_pine"),
		"oak, maple, birch and pine all placed")
	check(trees.all(func(p): return p.sprite.get_child_count() > 0), "every tree has a trunk collider")
	check(t.shadows.get_child_count() == trees.size(), "every tree casts a multiply shadow")
	# Open farm: the field is dirt. Every tillable cell in the baked layout is bare dirt (no
	# meadow, road or pond on it), most of the map's interior is tillable, and a few
	# decorative grass patches remain.
	var till: Array = t.data.layout.tillable
	var bad := 0
	var n := 0
	for y in till.size():
		for x in String(till[y]).length():
			if String(till[y])[x] == "1":
				n += 1
				var c := Vector2i(x, y)
				for lay in ["meadow", "blend", "road", "pond", "forest"]:
					if t.layers[lay].get_cell_source_id(c) != -1:
						bad += 1
	check_eq(bad, 0, "every tillable cell is bare dirt")
	check(n > 2500, "big open dirt field (%d tillable cells)" % n)
	check_eq(int(t.data.layout.tillable_count), n, "layout tillable_count matches the mask")
	check(not t.data.layout.has("zones"), "no zones in the open farm layout")
	var sp: Sprite2D = trees[0].sprite
	t.show_season(GameClock.Season.WINTER)
	check(sp.texture.resource_path.ends_with("woodland_trees_winter.png"), "season swap: trees")
	check(t.layers["meadow"].tile_set.get_source(0).texture.resource_path.ends_with("grassland_biome_winter.png") or
		t.layers["meadow"].tile_set.get_source(1).texture.resource_path.ends_with("grassland_biome_winter.png"), "season swap: tiles")
	farm.free()
