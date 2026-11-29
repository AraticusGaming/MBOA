extends MboaTestBase
## Seeded farm scenery (FarmScatter + BakedBiomeMap): deterministic per seed, nothing in an
## exclusion zone, spawn -> buildings / plot stay reachable, density toward the border,
## all four species, layout survives a save round-trip, works on a bigger farm too.

const SaveManagerScript := preload("res://scripts/core/save_manager.gd")
const SEEDS := [1, 2, 7, 42, 1234, 31337, 2026, 424242]
const TRUNK := {"tree_oak": Vector2(14, 6), "tree_maple": Vector2(12, 6),
	"tree_birch": Vector2(8, 5), "tree_pine": Vector2(10, 5)}

var _farms: Array = []


func _run_tests() -> void:
	var farm := await _make_farm(0, 12345)
	var t := farm.get_node("Terrain") as BakedBiomeMap
	var spec := t.scatter_spec()
	_test_spec(spec)
	_test_determinism(spec)
	_test_exclusions(spec)
	_test_reachability(spec)
	_test_distribution(spec)
	_test_bigger_farm()
	await _test_scene(farm, t)
	await _test_save(farm, t)
	for f in _farms:
		if is_instance_valid(f):
			f.free()


func _make_farm(_n: int, seed_value: int) -> Node:
	var farm := (load("res://scenes/farm/farm.tscn") as PackedScene).instantiate()
	(farm.get_node("Terrain") as BakedBiomeMap).scatter_seed = seed_value
	root.add_child(farm)
	_farms.append(farm)
	await process_frame
	return farm


func _tbox(t: Array) -> Rect2:
	var tb: Vector2 = TRUNK[t[0]]
	return Rect2(float(t[1]) - tb.x * 0.5, float(t[2]) - tb.y, tb.x, tb.y)


func _test_spec(spec: Dictionary) -> void:
	check_eq(spec.size, Vector2(1280, 1024), "spec: map size from the baked json (80x64 open farm)")
	check(spec.forest.size() > 100 and spec.pond.size() > 0 and spec.roads.size() > 100,
		"spec: forest, pond and roads/dirt read from the map (no baked tall grass on the open farm)")
	check(spec.keep.size() >= 8 and spec.goals.size() >= 8 and spec.has("spawn"),
		"spec: buildings, fences, plot, doors and spawn picked up from the farm scene")
	check(spec.solid.size() >= 5, "spec: house / bin / barn / nursery walls, pond water and fixed trees are static blockers")
	check(spec.boost.is_empty(), "spec: no locked zones on the open farm")
	check(spec.field.size() > 2500, "spec: the tillable dirt field is excluded from scenery (FarmGrid debris land)")


func _test_determinism(spec: Dictionary) -> void:
	var a := FarmScatter.generate(spec, 777)
	var b := FarmScatter.generate(spec, 777)
	check(a == b, "same seed -> identical layout (trees, props)")
	check(a.trees.size() > 0 and a.props.size() > 0, "layout has trees and props")
	var c := FarmScatter.generate(spec, 778)
	check(a.trees != c.trees, "different seed -> different layout")
	var same := 0
	for t in a.trees:
		if c.trees.has(t):
			same += 1
	check(same < a.trees.size() / 4, "different seeds share few identical trees (%d of %d)" % [same, a.trees.size()])


func _test_exclusions(spec: Dictionary) -> void:
	var bad_keep := 0
	var bad_cell := 0
	var bad_crown := 0
	var bad_prop := 0
	var overlap := 0
	var min_d := 999.0
	var flowers_in_forest := 0
	var total_trees := 0
	for s in SEEDS:
		var r := FarmScatter.generate(spec, s)
		total_trees += r.trees.size()
		for i in r.trees.size():
			var t: Array = r.trees[i]
			var box := _tbox(t)
			for k in spec.keep:
				if box.intersects(k):
					bad_keep += 1
			for cell in spec.pond:
				if box.intersects(Rect2(Vector2(cell) * 16, Vector2(16, 16))):
					bad_cell += 1
			for cell in spec.roads:
				if box.intersects(Rect2(Vector2(cell) * 16, Vector2(16, 16))):
					bad_cell += 1
			var crown := Rect2(float(t[1]) - 22, float(t[2]) - 80, 44, 56)
			for pr in spec.protect:
				if crown.intersects(pr):
					bad_crown += 1
			for j in range(i + 1, r.trees.size()):
				var d := Vector2(t[1], t[2]).distance_to(Vector2(r.trees[j][1], r.trees[j][2]))
				min_d = minf(min_d, d)
				if _tbox(r.trees[j]).intersects(box):
					overlap += 1
		for q in r.props:
			var pr := Rect2(float(q[2]) - 6, float(q[3]) - 8, 12, 8)
			for k in spec.keep:
				if pr.intersects(k):
					bad_prop += 1
			for cell in spec.pond:
				if pr.intersects(Rect2(Vector2(cell) * 16, Vector2(16, 16))):
					bad_prop += 1
			var in_forest: bool = spec.forest.has(Vector2i(int(q[2]) / 16, int(q[3]) / 16))
			if q[0] == "g" and in_forest:
				flowers_in_forest += 1
			if q[0] == "f" and not in_forest and not _wild(spec, Vector2(q[2], q[3])):
				flowers_in_forest += 1
	check_eq(bad_keep, 0, "no trunk inside a keep-clear zone (buildings, doors, plot, fences, gates, spawn, pens) over %d seeds" % SEEDS.size())
	check_eq(bad_cell, 0, "no trunk on a road, path, plot or pond/shore cell")
	check_eq(bad_crown, 0, "no tree crown covers a building, door, counter, bed or the plot")
	check_eq(bad_prop, 0, "no prop inside a keep-clear zone or the pond")
	check_eq(flowers_in_forest, 0, "meadow props stay on meadow, forest props on forest grass or overgrown zones")
	check_eq(overlap, 0, "no two trunks overlap")
	check(min_d >= 14.0, "Poisson-disk spacing: closest trunks %.1f px apart" % min_d)
	var per_screen: float = float(total_trees) / SEEDS.size() / (spec.size.x * spec.size.y / (640.0 * 368.0))
	check(per_screen >= 50.0 and per_screen <= 150.0,
		"tree count is in range (avg %d, %.0f per screen)" % [total_trees / SEEDS.size(), per_screen])


## Independent flood fill (4 px steps, trunks inflated by the player's feet box).
func _reach(spec: Dictionary, trees: Array, props: Array) -> Dictionary:
	var step := 4
	var sw := int(spec.size.x) / step
	var sh := int(spec.size.y) / step
	var blocked := PackedByteArray()
	blocked.resize(sw * sh)
	var bounds: Rect2 = spec.bounds
	for y in sh:
		for x in sw:
			if not bounds.encloses(Rect2(x * step, y * step, step, step)):
				blocked[y * sw + x] = 1
	var boxes: Array = spec.solid.duplicate()
	for t in trees:
		boxes.append(_tbox(t).grow_individual(5, 3, 5, 3))
	for q in props:
		if q[1] == "boulder" or q[1] == "rock_large" or q[1] == "stump" or q[1] == "log":
			var sz: Vector2 = {"boulder": Vector2(18, 6), "rock_large": Vector2(16, 6),
				"stump": Vector2(14, 5), "log": Vector2(22, 6)}[q[1]]
			boxes.append(Rect2(float(q[2]) - sz.x * 0.5, float(q[3]) - sz.y, sz.x, sz.y).grow_individual(5, 3, 5, 3))
	for b in boxes:
		for y in range(maxi(0, int(b.position.y / step)), mini(sh, int((b.end.y - 0.01) / step) + 1)):
			for x in range(maxi(0, int(b.position.x / step)), mini(sw, int((b.end.x - 0.01) / step) + 1)):
				blocked[y * sw + x] = 1
	var start := Vector2i(int(spec.spawn.x / step), int(spec.spawn.y / step))
	var seen := {}
	if blocked[start.y * sw + start.x] != 0:
		return seen
	var q: Array = [start]
	seen[start] = true
	var head := 0
	while head < q.size():
		var c: Vector2i = q[head]
		head += 1
		for d in [Vector2i(1, 0), Vector2i(-1, 0), Vector2i(0, 1), Vector2i(0, -1)]:
			var n: Vector2i = c + d
			if n.x < 0 or n.y < 0 or n.x >= sw or n.y >= sh or seen.has(n) or blocked[n.y * sw + n.x] != 0:
				continue
			seen[n] = true
			q.append(n)
	return seen


func _goal_reached(seen: Dictionary, g: Vector2) -> bool:
	var c := Vector2i(int(g.x / 4), int(g.y / 4))
	for dy in range(-8, 9):
		for dx in range(-8, 9):
			if seen.has(c + Vector2i(dx, dy)):
				return true
	return false


func _test_reachability(spec: Dictionary) -> void:
	var base := _reach(spec, [], [])
	var base_ok := 0
	for g in spec.goals:
		if _goal_reached(base, g):
			base_ok += 1
	check_eq(base_ok, spec.goals.size(), "with no scenery every building / door / gate / plot gap is reachable from spawn")
	var lost := 0
	var removed := 0
	for s in SEEDS:
		var r := FarmScatter.generate(spec, s)
		removed += int(r.removed)
		var seen := _reach(spec, r.trees, r.props)
		for g in spec.goals:
			if not _goal_reached(seen, g):
				lost += 1
	check_eq(lost, 0, "trees never wall off spawn from the buildings and plot (%d seeds, %d repairs)" % [SEEDS.size(), removed])
	# Stress: a tree wall across the map must be repaired.
	var walled := spec.duplicate()
	var wall_trees: Array = []
	for x in range(8, int(spec.size.x) - 8, 6):
		wall_trees.append(["tree_pine", x, 600])
	var wall_seen := _reach(spec, wall_trees, [])
	var cut := 0
	for g in spec.goals:
		if not _goal_reached(wall_seen, g):
			cut += 1
	check(cut > 0, "(sanity) the test flood fill sees a tree wall cut goals off (%d)" % cut)
	var rr := FarmScatter.new()
	rr.spec = walled
	rr.p = FarmScatter.PARAMS.duplicate()
	rr.size = spec.size
	rr.trunk = FarmScatter.DEFAULT_TRUNK.duplicate()
	rr.prop_solid = FarmScatter.DEFAULT_PROP_SOLID.duplicate()
	for t in wall_trees:
		rr.trees.append([t[0], Vector2(t[1], t[2])])
	var n_removed := rr._repair_reachability()
	var after: Array = []
	for t in rr.trees:
		after.append([t[0], int(t[1].x), int(t[1].y)])
	var seen2 := _reach(spec, after, [])
	var ok := true
	for g in spec.goals:
		ok = ok and _goal_reached(seen2, g)
	check(ok and n_removed > 0, "repair loop opens a gap in a full-width tree wall (%d trees removed)" % n_removed)


func _wild(spec: Dictionary, pos: Vector2) -> bool:
	for b in spec.get("boost", []):
		if float(b[1]) >= FarmScatter.WILD and (b[0] as Rect2).has_point(pos):
			return true
	return false


func _test_distribution(spec: Dictionary) -> void:
	# Locked zones look overgrown: more trees per open px than the start yard.
	var yard := Rect2(0, 384, 640, 384)
	var zone_trees := 0
	var yard_trees := 0
	var species := {}
	var all4 := 0
	var dominated := 0
	for s in SEEDS:
		var r := FarmScatter.generate(spec, s)
		var seen := {}
		var squares := {}
		for t in r.trees:
			species[t[0]] = int(species.get(t[0], 0)) + 1
			seen[t[0]] = true
			var pos := Vector2(t[1], t[2])
			if yard.grow(-48).has_point(pos):
				yard_trees += 1
			elif not yard.has_point(pos) and Rect2(48, 48, 1184, 336).has_point(pos):
				zone_trees += 1
			var sq := Vector2i(int(pos.x) / 160, int(pos.y) / 160)
			if not squares.has(sq):
				squares[sq] = {}
			squares[sq][t[0]] = int(squares[sq].get(t[0], 0)) + 1
		if seen.size() == 4:
			all4 += 1
		for sq in squares:
			var tot := 0
			var best := 0
			for k in squares[sq]:
				tot += squares[sq][k]
				best = maxi(best, squares[sq][k])
			if tot >= 6 and best * 2 >= tot:
				dominated += 1
	var zone_d := float(zone_trees) / (1184.0 * 336.0)
	var yard_d := float(yard_trees) / (544.0 * 288.0)
	check(zone_d > 2.0 * yard_d, "locked zones are overgrown (%.1fx the start yard's tree density)" % (zone_d / maxf(yard_d, 0.0000001)))
	check(yard_trees > 0, "a few scattered trees still stand in the start yard")
	check_eq(all4, SEEDS.size(), "every seed shows oak, maple, birch and pine")
	var lo := 1 << 20
	var hi := 0
	for k in species:
		lo = mini(lo, species[k])
		hi = maxi(hi, species[k])
	check(lo * 4 > hi, "species are mixed, none dominates the whole farm %s" % str(species))
	check(dominated >= SEEDS.size() * 2, "species are mixed by cluster: %d single-species-led areas over %d seeds" % [dominated, SEEDS.size()])
	# Denser toward the forest border (synthetic one-screen farm, no zones).
	var forest := {}
	for y in 23:
		for x in 40:
			if x < 2 or y < 2 or x > 37 or y > 20:
				forest[Vector2i(x, y)] = true
	var small := {"size": Vector2(640, 368), "forest": forest}
	var edge := 0
	var mid := 0
	for s in SEEDS:
		for t in FarmScatter.generate(small, s).trees:
			var d: float = minf(minf(t[1], 640.0 - t[1]), minf(t[2], 368.0 - t[2]))
			if d < 48.0:
				edge += 1
			elif d > 96.0:
				mid += 1
	var edge_density := float(edge) / (640.0 * 368.0 - 544.0 * 272.0)
	var mid_density := float(mid) / (448.0 * 176.0)
	check(edge_density > 4.0 * mid_density, "denser toward the border (%.1fx the open-meadow density)" % (edge_density / maxf(mid_density, 0.000001)))
	check(mid > 0, "scattered singles stand in the open meadow")


func _test_bigger_farm() -> void:
	# Ledan's 80x48 layout: no code change, just a bigger spec.
	var forest := {}
	for y in 48:
		for x in 80:
			if x < 3 or y < 3 or x > 76 or y > 44:
				forest[Vector2i(x, y)] = true
	var spec := {"size": Vector2(1280, 768), "forest": forest, "spawn": Vector2(640, 380),
		"bounds": Rect2(8, 32, 1264, 720), "keep": [Rect2(560, 320, 160, 120), Rect2(100, 100, 120, 80)],
		"protect": [Rect2(560, 320, 160, 120), Rect2(100, 100, 120, 80)],
		"goals": [Vector2(640, 450), Vector2(160, 190), Vector2(1100, 600)],
		"pond": {Vector2i(60, 30): true, Vector2i(61, 30): true, Vector2i(60, 31): true}}
	var a := FarmScatter.generate(spec, 9)
	check(a == FarmScatter.generate(spec, 9), "bigger farm: deterministic")
	check(a.trees.size() > 120, "bigger farm: scales with the area (%d trees)" % a.trees.size())
	var bad := 0
	for t in a.trees:
		for k in spec.keep:
			if _tbox(t).intersects(k):
				bad += 1
		if t[1] < 0 or t[1] > 1280 or t[2] > 774:
			bad += 1
	check_eq(bad, 0, "bigger farm: exclusions and map bounds hold")


func _test_scene(farm: Node, t: BakedBiomeMap) -> void:
	var direct := FarmScatter.generate(t.scatter_spec(), 12345)
	check_eq(t.scatter.get("seed"), 12345, "scene: Terrain used the exported seed")
	check(t.scatter.trees == direct.trees and t.scatter.props == direct.props, "scene: painted layout equals FarmScatter for that seed")
	var fixed: int = t.data.trees.size()
	check_eq(fixed, 0, "scene: the open farm bakes no fixed trees (field trees are debris objects)")
	var trees := t.placed.filter(func(p): return String(p.kind).begins_with("tree_"))
	check_eq(trees.size(), direct.trees.size() + fixed, "scene: every generated tree is placed")
	check_eq(t.placed.size(), direct.trees.size() + direct.props.size() + fixed, "scene: every generated prop is placed")
	check(trees.all(func(p): return p.sprite.get_child_count() > 0), "scene: every tree keeps its trunk collider")
	check_eq(t.shadows.get_child_count(), trees.size(), "scene: every tree keeps its multiply shadow")
	check(t.props.y_sort_enabled and farm.y_sort_enabled, "scene: Y-sort still on")
	check(t.data.props.is_empty(), "scene: no hand-placed props in the json")
	var cam := farm.get_node_or_null("Camera") as Camera2D
	check(cam != null and cam.limit_left == 0 and cam.limit_top == 0 and cam.limit_right == 1280 and cam.limit_bottom == 1024,
		"scene: camera limits are the whole 80x64 map")
	var pl := farm.get_node("Player") as Player
	check(Rect2(0, 0, 1280, 1024).encloses(pl.world_bounds) and pl.world_bounds.size.x > 1200 and pl.world_bounds.size.y > 950,
		"scene: player bounds cover the 80x64 farm")
	farm.visible = false
	check(cam != null and not cam.enabled, "scene: camera switches off while the farm is hidden (Assessment room)")
	farm.visible = true
	check(cam != null and cam.enabled, "scene: and back on when the farm shows again")
	var before_nodes := t.props.get_child_count()
	t.regenerate(999)
	check(t.scatter.seed == 999 and t.scatter.trees != direct.trees, "scene: regenerate(seed) builds a new layout")
	await process_frame
	check_eq(t.props.get_child_count(), t.scatter.trees.size() + t.scatter.props.size() + fixed, "scene: regenerate replaces the old sprites (no leftovers)")
	check_eq(t.shadows.get_child_count(), t.scatter.trees.size() + fixed, "scene: regenerate replaces the old shadows")
	check(before_nodes > 0, "scene: scenery existed before")
	t.regenerate(0)
	check(t.scatter.seed > 0 and t.scatter.seed != 999, "scene: seed 0 picks a random seed")
	# Extra keep-clear rects (new buildings) are honoured.
	t.extra_keep_clear = [Rect2(300, 180, 120, 100)]
	t.regenerate(4242)
	var hit := 0
	for tr in t.scatter.trees:
		if _tbox(tr).intersects(t.extra_keep_clear[0]):
			hit += 1
	check_eq(hit, 0, "scene: extra_keep_clear is respected")
	t.extra_keep_clear = []
	t.regenerate(12345)


func _test_save(farm: Node, t: BakedBiomeMap) -> void:
	var sm := SaveManagerScript.new()
	sm.autosave_on_new_day = false
	root.add_child(sm)
	var d := t.to_dict()
	check(d.seed == 12345 and d.trees.size() > 0, "save: to_dict has the seed and the layout")
	var data: Dictionary = sm.build_save_data(null, null, null, t)
	check(data.has("farm_scatter") and data.version == SaveManagerScript.SAVE_VERSION and d.layout_version == 2, "save: SaveManager stores it under farm_scatter with the layout version")
	check(not sm.build_save_data(null, null, null).has("farm_scatter"), "save: 3-argument callers are unaffected")
	var parsed = JSON.parse_string(JSON.stringify(data))
	var farm2 := await _make_farm(1, 555)
	var t2 := farm2.get_node("Terrain") as BakedBiomeMap
	check(t2.scatter.seed == 555 and t2.scatter.trees != t.scatter.trees, "save: a second new farm differs")
	check(sm.apply_save_data(parsed, null, null, null, t2), "save: apply_save_data accepts it")
	check_eq(t2.scatter_seed, 12345, "save: seed restored")
	var ids := func(tt: BakedBiomeMap) -> Array:
		return tt.placed.map(func(p): return "%s@%d,%d" % [p.kind, int(p.pos.x), int(p.pos.y)])
	check(ids.call(t) == ids.call(t2), "save: the exact layout comes back after a JSON round-trip")
	check_eq(t2.placed.size(), t.placed.size(), "save: same number of sprites")
	var trees2 := t2.placed.filter(func(p): return String(p.kind).begins_with("tree_"))
	check(trees2.all(func(p): return p.sprite.get_child_count() > 0) and t2.shadows.get_child_count() == trees2.size(),
		"save: restored trees keep colliders and shadows")
	# An old save (no key) leaves the new farm's layout alone; bad data is ignored.
	var keep_ids: Array = ids.call(t2)
	check(sm.apply_save_data({"version": 1}, null, null, null, t2) and ids.call(t2) == keep_ids,
		"save: an older save without farm_scatter keeps the generated layout")
	check(not t2.from_dict({"trees": 5}) and ids.call(t2) == keep_ids, "save: malformed scatter data is rejected")
	check(not t2.from_dict({"size": [40, 23], "trees": [], "props": []}) and ids.call(t2) == keep_ids,
		"save: a layout saved for another map size is rejected")
	# File round-trip through the real save path.
	check(sm.write_file(data, "user://test_scatter_save.json"), "save: file written")
	var back: Dictionary = sm.read_file("user://test_scatter_save.json")
	check(back.get("farm_scatter", {}).get("seed") == 12345, "save: seed survives the file")
	DirAccess.remove_absolute(ProjectSettings.globalize_path("user://test_scatter_save.json"))
	sm.free()
