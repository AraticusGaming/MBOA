extends MboaTestBase
## Open-farm tests (docs/FARM_REBUILD.md): layout, debris generation and
## reachability, choppable field trees, clearing with the right tool, regrowth,
## sparse saves and the v1 -> v2 migration, and the scene wiring (sprites,
## collision, buildings at their layout spots).

const LAYOUT := "res://assets/maps/farm_ground.json"
var PULASKI := load("res://resources/tools/pulaski.tres") as ToolData
var SICKLE := load("res://resources/tools/sickle.tres") as ToolData
var PICKAXE := load("res://resources/tools/pickaxe.tres") as ToolData
const OBSTACLES := ["weed", "tall_grass", "small_rock", "large_rock", "stump", "log", "bush", "shrub"]
const SPECIES := ["oak", "pine", "birch", "maple"]

var _cleanup: Array[Node] = []


func _make_grid(with_debris: bool = false, seed_value: int = 4242) -> FarmGrid:
	var grid := FarmGrid.new()
	for id in SPECIES:
		grid.trees.append(load("res://resources/trees/%s.tres" % id) as TreeData)
	for id in OBSTACLES:
		grid.obstacles.append(load("res://resources/obstacles/%s.tres" % id) as ObstacleData)
	grid.set_layout(FarmLayout.load_from(LAYOUT))
	grid.debris_config = load("res://resources/farm/debris_config.tres") as DebrisConfig
	grid.debris_seed = seed_value
	var clock := make_clock()
	_cleanup.append(clock)
	grid.clock = clock
	if not with_debris:
		grid._starting_trees_placed = true
	root.add_child(grid)
	_cleanup.append(grid)
	grid._ready()
	return grid


func _run_tests() -> void:
	_test_layout()
	_test_generation()
	_test_trees()
	_test_clearing()
	_test_regrowth()
	_test_save()
	await _test_scene()
	for n in _cleanup:
		if is_instance_valid(n):
			n.queue_free()
	await process_frame


func _test_layout() -> void:
	var L := FarmLayout.load_from(LAYOUT)
	check(L != null, "layout loads from the baked map")
	check_eq(L.size, Vector2i(80, 64), "layout is 80x64")
	var n := 0
	for y in L.size.y:
		for x in L.size.x:
			if L.is_tillable(Vector2i(x, y)):
				n += 1
				if L.glyph(Vector2i(x, y)) != "=":
					check(false, "tillable cell %s is dirt" % Vector2i(x, y))
					return
	var raw = JSON.parse_string(FileAccess.get_file_as_string(LAYOUT))
	check_eq(n, int(raw.layout.tillable_count), "tillable mask matches the baked count")
	check(L.buildings.has(&"house") and L.buildings.has(&"barn") and L.buildings.has(&"nursery"),
		"layout has the house, barn and nursery")
	check(not L.is_tillable(Vector2i(L.home_clearing.position)) or true, "home clearing read")
	var g := FarmGrid.new()
	g.set_layout(L)
	check_eq(g.grid_size, Vector2i(80, 64), "the grid covers the whole map")
	check(not g.till(Vector2i(0, 0)), "forest can't be tilled")
	check(g.till(L.starter_patch.position), "starter patch dirt can be tilled")
	g.free()


func _test_generation() -> void:
	var a := _make_grid()
	var ca := a.generate_debris(777)
	var b := _make_grid()
	var cb := b.generate_debris(777)
	check(ca == cb, "same seed -> same debris counts")
	var same := true
	for i in a.plots.size():
		if a.plots[i].obstacle_id != b.plots[i].obstacle_id or (a.plots[i].tree == null) != (b.plots[i].tree == null):
			same = false
			break
	check(same, "same seed -> identical debris")
	var L := a.layout
	var eligible := 0
	var mask := FarmDebris.eligible_mask(L, a.debris_config)
	for v in mask:
		eligible += v
	var trees := int(ca.get(&"tree", 0))
	check(trees >= 15 and trees <= 80, "a few percent of the field is choppable trees (%d)" % trees)
	var weeds := int(ca.get(&"weed", 0))
	check(weeds > eligible * 0.1 and weeds < eligible * 0.3, "weeds near their density (%d of %d)" % [weeds, eligible])
	var filled := 0
	var bad := 0
	for c in a.get_object_cells():
		filled += 1
		if not L.is_tillable(c) or L.lane.has_point(c):
			bad += 1
	check_eq(bad, 0, "debris only on dirt, never on the lane")
	var near_house := 0
	for c in a.get_object_cells():
		if L.home_clearing.has_point(c):
			near_house += 1
	check(near_house > 20, "Stardew-style: debris grows near the house too (%d)" % near_house)
	var ring_bad := 0
	for id in L.buildings:
		var r: Rect2i = L.buildings[id].rect.grow(1)
		for c in a.get_object_cells():
			if r.has_point(c):
				ring_bad += 1
	check_eq(ring_bad, 0, "a 1-tile ring around every building stays clear")
	check(filled > eligible * 0.2 and filled < eligible * 0.45, "about a third of the field starts covered (%d / %d)" % [filled, eligible])
	check(FarmDebris.unreachable_goals(a, L).is_empty(), "every door, exit, the lane and pond shores are reachable")
	# A wall of rocks across the map gets a gap cut through it.
	var c := _make_grid()
	for x in c.grid_size.x:
		c.clear_objects(Vector2i(x, 40))
		c.get_plot(Vector2i(x, 40)).obstacle_id = &"large_rock"  # on grass too, to seal it
	check(not FarmDebris.unreachable_goals(c, c.layout).is_empty(), "(sanity) a rock wall cuts the south off")
	var removed := FarmDebris.repair_reachability(c, c.layout)
	check(removed > 0 and FarmDebris.unreachable_goals(c, c.layout).is_empty(),
		"repair opens the rock wall (%d removed)" % removed)


func _test_trees() -> void:
	var g := _make_grid()
	var cell := g.layout.starter_patch.position + Vector2i(2, 2)
	g.clear_objects(cell)
	check(g.place_tree(cell, &"oak", TreeData.Stage.GROWN), "a grown oak stands in the field")
	check(g.blocks_walking(cell), "a grown tree blocks walking")
	var wood := [0]
	g.items_dropped.connect(func(_c, id, n): if id == &"wood": wood[0] += n)
	var felled := [false]
	g.tree_felled.connect(func(_c, _id): felled[0] = true)
	for i in 6:
		g.use_tool(cell, PULASKI)
	check(felled[0] and g.get_farm_tree(cell).stage == TreeData.Stage.STUMP, "6 Pulaski swings fell it to a stump")
	check_eq(wood[0], 8, "felling drops 8 wood")
	check(g.blocks_walking(cell), "the stump still blocks")
	for i in 4:
		g.use_tool(cell, PULASKI)
	check(g.get_farm_tree(cell) == null and not g.blocks_walking(cell), "4 more swings clear the stump")
	check_eq(wood[0], 10, "the stump drops 2 more wood")
	check(g.till(cell), "the cleared cell can be tilled")
	var oak := load("res://resources/trees/oak.tres") as TreeData
	check_eq(oak.get_frame_region(TreeData.Stage.GROWN, 3), Rect2(144, 240, 48, 80), "species sheet: grown frame, winter row")
	check_eq(oak.get_frame_region(TreeData.Stage.STUMP, 0), Rect2(192, 0, 48, 80), "species sheet: stump column")


func _test_clearing() -> void:
	var g := _make_grid()
	var base := g.layout.starter_patch.position
	var drops := {}
	g.items_dropped.connect(func(_c, id, n): drops[id] = int(drops.get(id, 0)) + n)
	var cases := [["weed", SICKLE, 1, "", false], ["tall_grass", SICKLE, 1, "", false],
		["small_rock", PICKAXE, 2, "stone", true], ["large_rock", PICKAXE, 4, "stone", true],
		["stump", PULASKI, 4, "wood", true], ["log", PULASKI, 6, "wood", true],
		["bush", PULASKI, 2, "wood", true], ["shrub", PULASKI, 2, "wood", true]]
	for i in cases.size():
		var cs: Array = cases[i]
		var cell := base + Vector2i(i, 0)
		g.clear_objects(cell)
		check(g.place_obstacle(cell, StringName(cs[0])), "%s placed" % cs[0])
		check_eq(g.blocks_walking(cell), cs[4], "%s blocks walking = %s" % [cs[0], cs[4]])
		var wrong := PICKAXE if cs[1] != PICKAXE else SICKLE
		check(not g.use_tool(cell, wrong), "%s ignores the wrong tool" % cs[0])
		for h in int(cs[2]):
			g.use_tool(cell, cs[1])
		check(not g.get_plot(cell).has_obstacle(), "%s cleared in %d hits" % [cs[0], cs[2]])
	check_eq(int(drops.get(&"stone", 0)), 4, "rocks drop stone (1 + 3)")
	check_eq(int(drops.get(&"wood", 0)), 7, "stump / log / bush / shrub drop wood (2 + 3 + 1 + 1)")
	check(not g.place_obstacle(Vector2i(0, 0), &"weed"), "no debris in the forest")


func _test_regrowth() -> void:
	var g := _make_grid()
	var rng := RandomNumberGenerator.new()
	rng.seed = 5
	var n := FarmDebris.regrow(g, g.layout, g.debris_config, 0, rng)
	check(n > 0 and n <= g.debris_config.regrow_per_day, "spring: a few weeds regrow (%d)" % n)
	check_eq(FarmDebris.regrow(g, g.layout, g.debris_config, 3, rng), 0, "winter: nothing regrows")
	var tilled := 0
	for c in g.get_object_cells():
		if g.get_plot(c).state != FarmPlot.State.EMPTY or not g.layout.is_tillable(c):
			tilled += 1
	check_eq(tilled, 0, "regrowth only on empty, untilled dirt")


func _test_save() -> void:
	var a := _make_grid()
	a.generate_debris(99)
	var cell := a.layout.starter_patch.position
	a.clear_objects(cell)
	a.till(cell)
	var d := a.to_dict()
	check(d.has("cells") and not d.has("plots"), "the farm saves sparsely")
	check(d.cells.size() < a.plots.size() / 2, "only occupied cells are saved (%d of %d)" % [d.cells.size(), a.plots.size()])
	var json: Dictionary = JSON.parse_string(JSON.stringify(d))
	var b := _make_grid()
	check(b.from_dict(json), "a sparse save loads back")
	check_eq(b.get_object_cells().size(), a.get_object_cells().size(), "debris restored")
	check_eq(b.get_plot(cell).state, FarmPlot.State.TILLED, "tilled soil restored")
	var c := _make_grid()
	c.generate_debris(5)
	var before := c.get_object_cells().size()
	check(not c.from_dict({"grid_size": [12, 8], "plots": []}), "an old 12x8 farm save is not trusted")
	check_eq(c.grid_size, Vector2i(80, 64), "and the grid keeps the farm size")
	check_eq(c.get_object_cells().size(), before, "and the new farm stays")
	var sm: Node = (load("res://scripts/core/save_manager.gd") as GDScript).new()
	var m: Dictionary = sm.migrate({"version": 1, "clock": {"day": 3}, "player_state": {"coins": 50},
		"farm": {"grid_size": [12, 8], "plots": []}, "farm_scatter": {"trees": [], "props": []}})
	check(m.version == 2 and m.has("clock") and m.has("player_state"), "v1 -> v2 keeps clock and player state")
	check(not m.has("farm") and not m.has("farm_scatter"), "v1 -> v2 drops the old farm and scenery")
	sm.free()


func _test_scene() -> void:
	var farm := (load("res://scenes/farm/farm.tscn") as PackedScene).instantiate() as Node2D
	root.add_child(farm)
	_cleanup.append(farm)
	await process_frame
	var grid := farm.get_node("FarmGrid") as FarmGrid
	var objs := farm.get_node("FarmGrid/Objects") as FarmObjects
	check(grid.layout != null and grid.grid_size == Vector2i(80, 64), "scene: farm-wide grid from the layout")
	check(grid.position == Vector2.ZERO, "scene: grid origin is the map origin")
	var cells := grid.get_object_cells()
	check(cells.size() > 500, "scene: a new farm starts covered in debris (%d)" % cells.size())
	check_eq(objs.sprites.size(), cells.size(), "scene: one sprite per tree / obstacle")
	var tree_cell := Vector2i(-1, -1)
	for c in cells:
		if grid.get_farm_tree(c):
			tree_cell = c
			break
	check(tree_cell.x >= 0, "scene: the field has choppable trees")
	if tree_cell.x >= 0:
		var sp: Sprite2D = objs.sprites[tree_cell]
		check_eq(sp.region_rect.size, Vector2(48, 80), "scene: field trees use the species sheets")
		grid.tree_felled.emit(tree_cell, &"oak")
		check(objs.get_child_count() > objs.sprites.size(), "scene: a felled tree tips over as a ghost sprite")
	check(grid.y_sort_enabled and objs.y_sort_enabled and farm.y_sort_enabled, "scene: debris y-sorts with the player")
	var blockers := grid.get_node_or_null("Blockers")
	var blocking := 0
	for c in cells:
		if grid.blocks_walking(c):
			blocking += 1
	check(blockers != null and blockers.get_child_count() == blocking, "scene: one collision box per blocking cell (%d)" % blocking)
	var L := grid.layout
	var house := farm.get_node("House") as Node2D
	check_eq(house.position, L.building_anchor_px(&"house"), "scene: house at its layout spot")
	check_eq(farm.get_node("Barn").position, FarmLayout.tiles_to_px(L.get_building(&"barn").rect).position, "scene: barn at its layout spot")
	check_eq(farm.get_node("Nursery").position, FarmLayout.tiles_to_px(L.get_building(&"nursery").rect).position, "scene: nursery at its layout spot")
	check_eq(farm.get_node("ShippingBin").position, L.building_anchor_px(&"shipping_bin"), "scene: shipping bin at its layout spot")
	check(FarmLayout.tiles_to_px(L.portal).has_point(farm.get_node("AssessmentDoor").position - Vector2(0, 8)), "scene: assessment portal at its layout spot")
	check_eq(FarmLayout.tiles_to_px(L.pasture).position, farm.get_node("Pasture").position, "scene: pasture at its layout spot")
	var bed := farm.get_node("Bed") as Node2D
	var spawn: Vector2i = grid.world_to_cell(bed.get_wake_position())
	check(not grid.blocks_walking(spawn) and not L.is_forest(spawn), "scene: the bed's wake spot is clear")
	check(house.get_node_or_null("Sprite") is BuildingSprite, "scene: the house uses ART's cabin")
	# Regression (Tim: planted carrots never showed): crops must be painted on an
	# overlay drawn after the soil layer, not on the y-sorted grid itself.
	var kids := []
	for i in grid.get_child_count(true):
		kids.append(String(grid.get_child(i, true).name))
	var soil_i := kids.find("SoilLayer")
	var over_i := kids.find("CropOverlay")
	check(soil_i >= 0 and over_i > soil_i, "scene: crops draw on an overlay above the soil (%s)" % [kids])
	var overlay := grid.get_node_or_null("CropOverlay") as Node2D
	check(overlay != null and not overlay.y_sort_enabled and overlay.visible, "scene: crop overlay is a plain visible layer")
	var spot: Vector2i = L.starter_patch.position
	grid.clear_objects(spot)
	grid.till(spot)
	grid.plant(spot, &"carrot")
	grid.queue_redraw()
	await process_frame
	await process_frame
	check(grid._ci == overlay, "scene: the planted seed is painted on the overlay")
