class_name FarmDebris
extends RefCounted
## Seeded debris for a new open farm (docs/FARM_REBUILD.md "Debris"): weeds,
## tufts, rocks, stumps, logs, bushes, shrubs and grown field trees, placed as
## FarmGrid obstacles / trees so they are saved, cleared with tools and drop
## items. Also the daily regrowth and the reachability check (every door,
## exit, the lane and the pond shores stay walkable from the house).
## Pure functions over a FarmGrid + FarmLayout; no nodes of its own.

const DIRS := [Vector2i.LEFT, Vector2i.RIGHT, Vector2i.UP, Vector2i.DOWN]


## 1 per cell where debris may spawn: tillable dirt (right up to the house,
## as in Stardew Valley) minus the lane and a clear ring around buildings,
## door paths, the pasture, exits and the portal.
static func eligible_mask(layout: FarmLayout, cfg: DebrisConfig) -> PackedByteArray:
	var m := PackedByteArray()
	m.resize(layout.size.x * layout.size.y)
	for y in layout.size.y:
		for x in layout.size.x:
			m[y * layout.size.x + x] = 1 if layout.is_tillable(Vector2i(x, y)) else 0
	var ring := cfg.building_ring
	var holes: Array[Rect2i] = [layout.lane, layout.pasture.grow(ring), layout.portal.grow(ring)]
	if cfg.clear_home_clearing:
		holes.append(layout.home_clearing)
	if cfg.clear_starter_patch:
		holes.append(layout.starter_patch)
	for id in layout.buildings:
		var b: Dictionary = layout.buildings[id]
		holes.append((b.rect as Rect2i).grow(ring))
		if (b.spur as Rect2i).has_area():
			holes.append((b.spur as Rect2i).grow(1))
	for id in layout.exits:
		holes.append((layout.exits[id].rect as Rect2i).grow(ring))
	for r in holes:
		if not r.has_area():
			continue
		for y in range(maxi(r.position.y, 0), mini(r.end.y, layout.size.y)):
			for x in range(maxi(r.position.x, 0), mini(r.end.x, layout.size.x)):
				m[y * layout.size.x + x] = 0
	return m


## Fills `grid` with debris for `seed_value`. Returns counts per id
## (trees under &"tree") plus &"removed" (blockers taken out for reachability).
static func generate(grid: FarmGrid, layout: FarmLayout, cfg: DebrisConfig, seed_value: int) -> Dictionary:
	var rng := RandomNumberGenerator.new()
	rng.seed = seed_value
	var mask := eligible_mask(layout, cfg)
	var dist := _forest_distance(layout)
	var home := layout.home_clearing
	var counts: Dictionary = {}
	var species: Array[StringName] = []
	for s in cfg.tree_species:
		if grid.get_tree_data(s) != null:
			species.append(s)
	var ids: Array = cfg.densities.keys()
	ids.sort()  # stable order -> same seed, same farm
	for y in layout.size.y:
		for x in layout.size.x:
			var c := Vector2i(x, y)
			if mask[y * layout.size.x + x] == 0:
				continue
			var w := _weight(c, dist[y * layout.size.x + x], home if cfg.clear_home_clearing else Rect2i(), cfg)
			var r := rng.randf()
			var tree_p := cfg.tree_density * w
			if r < tree_p and not species.is_empty():
				if _tree_space_ok(grid, c, cfg.tree_spacing):
					var sp: StringName = species[rng.randi() % species.size()]
					if grid.place_tree(c, sp, TreeData.Stage.GROWN):
						counts[&"tree"] = int(counts.get(&"tree", 0)) + 1
				continue
			var acc := tree_p
			for id in ids:
				acc += float(cfg.densities[id]) * w
				if r < acc:
					if grid.place_obstacle(c, id):
						counts[id] = int(counts.get(id, 0)) + 1
					break
	counts[&"removed"] = repair_reachability(grid, layout)
	return counts


## Daily regrowth: a few weeds / tufts (rarely a small rock) on empty, untilled,
## eligible dirt. Not in `cfg.no_regrow_seasons`. Returns how many appeared.
static func regrow(grid: FarmGrid, layout: FarmLayout, cfg: DebrisConfig, season: int,
		rng: RandomNumberGenerator) -> int:
	if cfg.regrow_per_day <= 0 or season in cfg.no_regrow_seasons:
		return 0
	var mask := eligible_mask(layout, cfg)
	var free: Array[Vector2i] = []
	var eligible := 0
	var filled := 0
	for y in layout.size.y:
		for x in layout.size.x:
			if mask[y * layout.size.x + x] == 0:
				continue
			eligible += 1
			var c := Vector2i(x, y)
			var plot := grid.get_plot(c)
			if plot.is_blocked():
				filled += 1
			elif plot.state == FarmPlot.State.EMPTY:
				free.append(c)
	if eligible == 0 or float(filled) / eligible >= cfg.regrow_cap or free.is_empty():
		return 0
	var n := 0
	for i in cfg.regrow_per_day:
		if free.is_empty():
			break
		var c: Vector2i = free.pop_at(rng.randi() % free.size())
		var id: StringName = &"small_rock" if rng.randf() < cfg.regrow_rock_chance \
			else (&"weed" if rng.randf() < 0.7 else &"tall_grass")
		if grid.get_obstacle_data(id) == null:
			continue
		# A regrown rock must not wall anything off.
		if grid.place_obstacle(c, id):
			if grid.get_obstacle_data(id).blocks and not _goals_reachable(grid, layout):
				grid.clear_obstacle(c)
				continue
			n += 1
	return n


# --- Reachability ---------------------------------------------------------

## True if the player can stand on `c` (ignoring debris when `ignore_debris`).
static func walkable(grid: FarmGrid, layout: FarmLayout, c: Vector2i, ignore_debris: bool = false) -> bool:
	if not layout.in_bounds(c) or layout.is_forest(c) or layout.is_water(c):
		return false
	for id in layout.buildings:
		if (layout.buildings[id].rect as Rect2i).has_point(c):
			return false
	if layout.pasture.has_point(c):
		return false
	if ignore_debris:
		return true
	return not grid.blocks_walking(c)


static func start_cell(layout: FarmLayout) -> Vector2i:
	var house: Dictionary = layout.get_building(&"house")
	if house.has("spur") and (house.spur as Rect2i).has_area():
		return (house.spur as Rect2i).position
	return layout.size / 2


static func flood(grid: FarmGrid, layout: FarmLayout, start: Vector2i) -> PackedByteArray:
	var seen := PackedByteArray()
	seen.resize(layout.size.x * layout.size.y)
	if not walkable(grid, layout, start):
		return seen
	var q: Array[Vector2i] = [start]
	seen[start.y * layout.size.x + start.x] = 1
	var i := 0
	while i < q.size():
		var c := q[i]
		i += 1
		for d in DIRS:
			var n: Vector2i = c + d
			if layout.in_bounds(n) and seen[n.y * layout.size.x + n.x] == 0 and walkable(grid, layout, n):
				seen[n.y * layout.size.x + n.x] = 1
				q.append(n)
	return seen


## Goals the player can't reach from the house (empty = all fine).
static func unreachable_goals(grid: FarmGrid, layout: FarmLayout) -> Array[Vector2i]:
	var seen := flood(grid, layout, start_cell(layout))
	var out: Array[Vector2i] = []
	for g in layout.get_reach_goals():
		if layout.in_bounds(g) and seen[g.y * layout.size.x + g.x] == 0:
			out.append(g)
	return out


static func _goals_reachable(grid: FarmGrid, layout: FarmLayout) -> bool:
	return unreachable_goals(grid, layout).is_empty()


## Clears blocking debris along a shortest debris-ignoring path to every
## unreachable goal. Returns how many blockers were removed.
static func repair_reachability(grid: FarmGrid, layout: FarmLayout) -> int:
	var removed := 0
	var start := start_cell(layout)
	for g in unreachable_goals(grid, layout):
		var path := _path_ignoring_debris(grid, layout, start, g)
		for c in path:
			if grid.blocks_walking(c):
				grid.clear_objects(c)
				removed += 1
	return removed


static func _path_ignoring_debris(grid: FarmGrid, layout: FarmLayout, a: Vector2i, b: Vector2i) -> Array[Vector2i]:
	var w := layout.size.x
	var prev := PackedInt32Array()
	prev.resize(w * layout.size.y)
	prev.fill(-1)
	prev[a.y * w + a.x] = a.y * w + a.x
	var q: Array[Vector2i] = [a]
	var i := 0
	while i < q.size():
		var c := q[i]
		i += 1
		if c == b:
			break
		for d in DIRS:
			var n: Vector2i = c + d
			if layout.in_bounds(n) and prev[n.y * w + n.x] == -1 and walkable(grid, layout, n, true):
				prev[n.y * w + n.x] = c.y * w + c.x
				q.append(n)
	var out: Array[Vector2i] = []
	if prev[b.y * w + b.x] == -1:
		return out
	var k := b.y * w + b.x
	while k != a.y * w + a.x:
		out.append(Vector2i(k % w, k / w))
		k = prev[k]
	return out


# --- Internals --------------------------------------------------------------

static func _forest_distance(layout: FarmLayout) -> PackedFloat32Array:
	var w := layout.size.x
	var d := PackedFloat32Array()
	d.resize(w * layout.size.y)
	d.fill(1e9)
	var q: Array[Vector2i] = []
	for y in layout.size.y:
		for x in w:
			if layout.is_forest(Vector2i(x, y)):
				d[y * w + x] = 0.0
				q.append(Vector2i(x, y))
	var i := 0
	while i < q.size():
		var c := q[i]
		i += 1
		for dd in DIRS:
			var n: Vector2i = c + dd
			if layout.in_bounds(n) and d[n.y * w + n.x] > d[c.y * w + c.x] + 1.0:
				d[n.y * w + n.x] = d[c.y * w + c.x] + 1.0
				q.append(n)
	return d


static func _weight(c: Vector2i, forest_dist: float, home: Rect2i, cfg: DebrisConfig) -> float:
	var t := clampf(forest_dist / maxf(cfg.edge_falloff, 1.0), 0.0, 1.0)
	var w := lerpf(cfg.edge_multiplier, cfg.field_multiplier, t)
	if home.has_area() and cfg.home_fade > 0.0:
		var dx := maxi(maxi(home.position.x - c.x, c.x - (home.end.x - 1)), 0)
		var dy := maxi(maxi(home.position.y - c.y, c.y - (home.end.y - 1)), 0)
		w *= clampf(float(maxi(dx, dy)) / cfg.home_fade, 0.15, 1.0)
	return w


static func _tree_space_ok(grid: FarmGrid, c: Vector2i, spacing: int) -> bool:
	for dy in range(-spacing, spacing + 1):
		for dx in range(-spacing, spacing + 1):
			if (dx != 0 or dy != 0) and grid.get_farm_tree(c + Vector2i(dx, dy)) != null:
				return false
	return true
