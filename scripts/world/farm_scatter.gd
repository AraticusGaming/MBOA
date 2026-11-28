class_name FarmScatter
extends RefCounted
## Seeded random scenery for a new farm: oak / maple / birch / pine trees plus
## bushes, stones, boulders, flowers and stumps. Pure data in, pure data out
## (no nodes), so tests and tools can run it for any seed; BakedBiomeMap builds
## the spec from the farm scene and paints the result.
##
## What is random: trees and props only. Dirt, roads, meadow, ponds, buildings,
## fences and the crop plot stay as authored; the spec lists them as exclusions.
##
## Look (reference for density and feel only, no third-party art used):
##  * a few dense groves + scattered singles; each grove has a dominant species
##    (pine-heavy here, oak there) and birch is favoured near the pond;
##  * denser toward the farm border (distance to the forest ring / map edge),
##    sparse in the open meadow;
##  * Poisson-disk-style spacing: a tree is rejected if its trunk is nearer than
##    r(density) to another (r runs from `r_dense` at the border to `r_sparse`);
##  * flower clumps are one family each; forest props (bushes, ferns, stumps,
##    logs, mushrooms) only on forest grass, meadow props only on meadow.
##
## Spec (all keys optional; sizes in px, cells are 16 px):
##   size: Vector2           map size
##   forest, roads, pond, tall: Dictionary  sets of Vector2i cells (forest = forest grass incl. blend ring)
##   field: Dictionary       Vector2i cells of the open dirt field (FarmGrid debris land): no scenery
##   keep: Array[Rect2]      hard exclusions (buildings, fences, gates, plot, spawn): no trunk or prop
##   protect: Array[Rect2]   canopy exclusions: a tree whose crown would cover these is rejected
##   solid: Array[Rect2]     static blockers for the reachability check (walls, water)
##   goals: Array[Vector2]   points that must stay reachable from `spawn`
##   spawn: Vector2, bounds: Rect2 (walkable area)
##   trunk: Dictionary kind -> Vector2 (collision box), prop_solid: Dictionary kind -> Vector2
##   boost: Array of [Rect2, float]  density floor inside a rect (wild land looks overgrown;
##          a floor >= WILD also lets forest props - bushes, logs, stumps - grow on meadow there)
##
## Counts (groves, attempts, props) scale with the map area relative to 640x368, so the
## 80x48 farm gets ~4x the scenery of the old one-screen farm at the same density.
##
## Result: {"seed", "trees": [[kind, x, y]], "props": [[sheet, kind, x, y]], "removed": n}
## (x, y = foot pixel; sheet "g" = grassland props, "f" = forest props).

const TILE := 16
const CELL := 8
const SPECIES := ["tree_pine", "tree_oak", "tree_maple", "tree_birch"]
## Tree crown box relative to the foot (the 48x80 sprite: crown = top 56 px).
const CROWN := Rect2(-22, -80, 44, 56)
## Player feet box (10x6): half extents used to inflate blockers for reachability.
const PLAYER_HALF := Vector2(5, 3)
## Density floor from which a boosted rect counts as wild land (forest props allowed on meadow).
const WILD := 0.45
const BASE_AREA := 640.0 * 368.0

const PARAMS := {
	"falloff_px": 120.0, "dens_floor": 0.05,
	"r_dense": 15.0, "r_sparse": 38.0, "single_r": 44.0,
	"groves": 10, "grove_min_dist": 80.0, "grove_radius_min": 26.0, "grove_radius_max": 46.0,
	"grove_trees_min": 4, "grove_trees_max": 8,
	"border_attempts": 1100, "border_pow": 1.3, "single_attempts": 240,
	"trunk_margin": 6.0, "prop_margin": 3.0,
	"road_margin_tree": 14.0, "road_margin_prop": 6.0,
	"pond_margin_tree": 14.0, "pond_margin_prop": 10.0, "tall_margin_tree": 6.0,
	"prop_tree_dist": 13.0, "prop_dist": 12.0,
	"repair_step": 4,
}
## [kind, count] per sheet. Flowers are placed as clumps of 1-3 of one family.
const MEADOW_PROPS := [["wildflowers_daisy", 3], ["wildflowers_gold", 2], ["wildflowers_blue", 2],
	["wildflowers_pink", 2], ["stones", 4], ["boulder", 1], ["shrub", 3]]
const FOREST_PROPS := [["bush", 4], ["bush_berry", 2], ["bush_flower", 2], ["stump", 2], ["log", 1],
	["mushrooms", 3], ["fern", 4], ["rock_small", 2], ["rock_large", 1]]
const FLOWERS := ["wildflowers_daisy", "wildflowers_gold", "wildflowers_blue", "wildflowers_pink"]
const DEFAULT_TRUNK := {"tree_oak": Vector2(14, 6), "tree_maple": Vector2(12, 6),
	"tree_birch": Vector2(8, 5), "tree_pine": Vector2(10, 5)}
const DEFAULT_PROP_SOLID := {"boulder": Vector2(18, 6), "stump": Vector2(14, 5), "log": Vector2(22, 6),
	"rock_large": Vector2(16, 6)}

var spec: Dictionary
var p: Dictionary
var rng := RandomNumberGenerator.new()
var size: Vector2
var gw: int
var gh: int
var tblock := PackedByteArray()
var pblock := PackedByteArray()
var dist_px := PackedFloat32Array()
var cw: int
var ch: int
var protect: Array = []
var trunk: Dictionary
var prop_solid: Dictionary
var groves: Array = []
var boost: Array = []
var scale_n: float = 1.0
var pond_centers: Array = []
var trees: Array = []   # [kind, Vector2]
var props: Array = []   # [sheet, kind, Vector2]


static func generate(spec_in: Dictionary, seed_value: int, params: Dictionary = {}) -> Dictionary:
	var g := FarmScatter.new()
	return g._run(spec_in, seed_value, params)


func _run(spec_in: Dictionary, seed_value: int, params: Dictionary) -> Dictionary:
	spec = spec_in
	p = PARAMS.duplicate()
	p.merge(params, true)
	rng.seed = seed_value
	size = spec.get("size", Vector2(640, 368))
	gw = ceili(size.x / CELL)
	gh = ceili(size.y / CELL)
	cw = ceili(size.x / TILE)
	ch = ceili(size.y / TILE)
	trunk = DEFAULT_TRUNK.duplicate()
	trunk.merge(spec.get("trunk", {}), true)
	prop_solid = DEFAULT_PROP_SOLID.duplicate()
	prop_solid.merge(spec.get("prop_solid", {}), true)
	protect = spec.get("protect", [])
	boost = spec.get("boost", [])
	scale_n = maxf(1.0, size.x * size.y / BASE_AREA)
	_build_blocks()
	_build_density()
	for c in spec.get("pond", {}):
		pond_centers.append(Vector2(c) * TILE + Vector2(8, 8))
	_make_groves()
	_place_trees()
	_ensure_species()
	_place_props()
	var removed := _repair_reachability()
	var out_trees: Array = []
	for t in trees:
		out_trees.append([t[0], int(t[1].x), int(t[1].y)])
	var out_props: Array = []
	for q in props:
		out_props.append([q[0], q[1], int(q[2].x), int(q[2].y)])
	return {"seed": seed_value, "trees": out_trees, "props": out_props, "removed": removed}


# --- exclusion grids ----------------------------------------------------------------

func _raster(grid: PackedByteArray, r: Rect2, margin: float) -> void:
	var g := r.grow(margin)
	var x0 := maxi(0, floori(g.position.x / CELL))
	var y0 := maxi(0, floori(g.position.y / CELL))
	var x1 := mini(gw - 1, floori((g.end.x - 0.001) / CELL))
	var y1 := mini(gh - 1, floori((g.end.y - 0.001) / CELL))
	for y in range(y0, y1 + 1):
		for x in range(x0, x1 + 1):
			grid[y * gw + x] = 1


func _build_blocks() -> void:
	tblock.resize(gw * gh)
	pblock.resize(gw * gh)
	for r in spec.get("keep", []):
		_raster(tblock, r, p.trunk_margin)
		_raster(pblock, r, p.prop_margin)
	for c in spec.get("roads", {}):
		var r := Rect2(Vector2(c) * TILE, Vector2(TILE, TILE))
		_raster(tblock, r, p.road_margin_tree)
		_raster(pblock, r, p.road_margin_prop)
	for c in spec.get("pond", {}):
		var r := Rect2(Vector2(c) * TILE, Vector2(TILE, TILE))
		_raster(tblock, r, p.pond_margin_tree)
		_raster(pblock, r, p.pond_margin_prop)
	for c in spec.get("field", {}):
		var r := Rect2(Vector2(c) * TILE, Vector2(TILE, TILE))
		_raster(tblock, r, p.trunk_margin)
		_raster(pblock, r, 0.0)
	for c in spec.get("tall", {}):
		var r := Rect2(Vector2(c) * TILE, Vector2(TILE, TILE))
		_raster(tblock, r, p.tall_margin_tree)
		_raster(pblock, r, 0.0)


func _blocked(grid: PackedByteArray, r: Rect2) -> bool:
	var x0 := floori(r.position.x / CELL)
	var y0 := floori(r.position.y / CELL)
	var x1 := floori((r.end.x - 0.001) / CELL)
	var y1 := floori((r.end.y - 0.001) / CELL)
	for y in range(y0, y1 + 1):
		for x in range(x0, x1 + 1):
			if x < 0 or y < 0 or x >= gw or y >= gh:
				continue
			if grid[y * gw + x] != 0:
				return true
	return false


# --- density: distance to the forest ring / map edge --------------------------------

func _build_density() -> void:
	var forest: Dictionary = spec.get("forest", {})
	var dist := PackedInt32Array()
	dist.resize(cw * ch)
	dist.fill(1 << 20)
	var queue: Array = []
	for y in ch:
		for x in cw:
			var c := Vector2i(x, y)
			if forest.has(c) or x == 0 or y == 0 or x == cw - 1 or y == ch - 1:
				dist[y * cw + x] = 0
				queue.append(c)
	var head := 0
	while head < queue.size():
		var c: Vector2i = queue[head]
		head += 1
		var d: int = dist[c.y * cw + c.x]
		for dy in range(-1, 2):
			for dx in range(-1, 2):
				var n := c + Vector2i(dx, dy)
				if n.x < 0 or n.y < 0 or n.x >= cw or n.y >= ch:
					continue
				if dist[n.y * cw + n.x] > d + 1:
					dist[n.y * cw + n.x] = d + 1
					queue.append(n)
	dist_px.resize(cw * ch)
	for i in dist.size():
		dist_px[i] = float(dist[i]) * TILE


func density(pos: Vector2) -> float:
	var cx := clampi(floori(pos.x / TILE), 0, cw - 1)
	var cy := clampi(floori(pos.y / TILE), 0, ch - 1)
	var d: float = dist_px[cy * cw + cx]
	var v := clampf(1.0 - d / float(p.falloff_px), float(p.dens_floor), 1.0)
	for b in boost:
		if (b[0] as Rect2).has_point(pos):
			v = maxf(v, float(b[1]))
	return v


func _wild(pos: Vector2) -> bool:
	for b in boost:
		if float(b[1]) >= WILD and (b[0] as Rect2).has_point(pos):
			return true
	return false


func _in_forest(pos: Vector2) -> bool:
	return spec.get("forest", {}).has(Vector2i(floori(pos.x / TILE), floori(pos.y / TILE)))


# --- groves -------------------------------------------------------------------------

func _near_pond(pos: Vector2) -> float:
	var best := 1e9
	for c in pond_centers:
		best = minf(best, pos.distance_to(c))
	return best


func _random_point(margin: float = 4.0) -> Vector2:
	return Vector2(rng.randf_range(margin, size.x - margin), rng.randf_range(10.0, size.y + 4.0))


func _make_groves() -> void:
	var order := SPECIES.duplicate()
	# Shuffle so the dominant-species order differs per seed.
	for i in range(order.size() - 1, 0, -1):
		var j := rng.randi_range(0, i)
		var tmp = order[i]
		order[i] = order[j]
		order[j] = tmp
	var tries := 0
	var want := roundi(float(p.groves) * scale_n)
	while groves.size() < want and tries < 900 * int(ceil(scale_n)):
		tries += 1
		var pos := _random_point(12.0)
		if rng.randf() > 0.2 + 0.8 * density(pos):
			continue
		if _blocked(tblock, Rect2(pos - Vector2(8, 8), Vector2(16, 16))):
			continue
		var ok := true
		for g in groves:
			if pos.distance_to(g.pos) < float(p.grove_min_dist):
				ok = false
				break
		if not ok:
			continue
		var dom: String = order[groves.size() % order.size()]
		if _near_pond(pos) < 110.0 and rng.randf() < 0.8:
			dom = "tree_birch"
		groves.append({"pos": pos, "dom": dom,
			"radius": rng.randf_range(float(p.grove_radius_min), float(p.grove_radius_max)),
			"count": rng.randi_range(int(p.grove_trees_min), int(p.grove_trees_max))})


func _pick_species(pos: Vector2) -> String:
	var w := PackedFloat32Array()
	for sp in SPECIES:
		var v := 0.3
		for g in groves:
			var d: float = pos.distance_to(g.pos)
			var s: float = float(g.radius) * 1.7
			v += (3.0 if g.dom == sp else 0.5) * exp(-d * d / (2.0 * s * s))
		if sp == "tree_birch":
			var dp := _near_pond(pos)
			v += 3.0 * exp(-dp * dp / (2.0 * 60.0 * 60.0))
		w.append(v)
	return SPECIES[rng.rand_weighted(w)]


# --- trees --------------------------------------------------------------------------

func _try_tree(pos: Vector2, min_r: float, forced: String = "") -> bool:
	pos = Vector2(roundf(pos.x), roundf(pos.y))
	if pos.x < 4.0 or pos.x > size.x - 4.0 or pos.y < 10.0 or pos.y > size.y + 6.0:
		return false
	var r := lerpf(float(p.r_sparse), float(p.r_dense), density(pos))
	r = maxf(r, min_r)
	for t in trees:
		if pos.distance_to(t[1]) < r:
			return false
	var kind := forced if forced != "" else _pick_species(pos)
	var tb: Vector2 = trunk.get(kind, Vector2(12, 5))
	if _blocked(tblock, Rect2(pos.x - tb.x * 0.5, pos.y - tb.y, tb.x, tb.y)):
		return false
	var crown := Rect2(pos + CROWN.position, CROWN.size)
	for pr in protect:
		if crown.intersects(pr):
			return false
	trees.append([kind, pos])
	return true


func _place_trees() -> void:
	# Groves first, so they keep their shape; the border fill then packs around them.
	for g in groves:
		var placed := 0
		var tries := 0
		while placed < int(g.count) and tries < int(g.count) * 8:
			tries += 1
			var off := Vector2(rng.randfn(0.0, float(g.radius) * 0.55), rng.randfn(0.0, float(g.radius) * 0.45))
			if _try_tree(g.pos + off, 0.0):
				placed += 1
	for i in roundi(float(p.border_attempts) * scale_n):
		var pos := _random_point()
		var d := density(pos)
		if rng.randf() > pow(d, float(p.border_pow)) * 0.9:
			continue
		_try_tree(pos, 0.0)
	# Scattered singles: mostly in the open meadow, wider spacing.
	for i in roundi(float(p.single_attempts) * scale_n):
		var pos := _random_point(16.0)
		var d := density(pos)
		if rng.randf() > 0.05 + 0.9 * d * d:
			continue
		_try_tree(pos, float(p.single_r))


## Every farm shows all four species: swap a tree from the commonest one if a species is missing.
func _ensure_species() -> void:
	if trees.size() < SPECIES.size() * 2:
		return
	for sp in SPECIES:
		var counts := {}
		for s in SPECIES:
			counts[s] = 0
		for t in trees:
			counts[t[0]] += 1
		if counts[sp] > 0:
			continue
		var big: String = SPECIES[0]
		for s in SPECIES:
			if counts[s] > counts[big]:
				big = s
		var cand: Array = []
		for i in trees.size():
			if trees[i][0] == big:
				cand.append(i)
		var idx: int = cand[rng.randi_range(0, cand.size() - 1)]
		var pos: Vector2 = trees[idx][1]
		var tb: Vector2 = trunk.get(sp, Vector2(12, 5))
		if not _blocked(tblock, Rect2(pos.x - tb.x * 0.5, pos.y - tb.y, tb.x, tb.y)):
			trees[idx][0] = sp


# --- props --------------------------------------------------------------------------

func _prop_ok(pos: Vector2, min_d: float) -> bool:
	if pos.x < 6.0 or pos.x > size.x - 6.0 or pos.y < 16.0 or pos.y > size.y - 2.0:
		return false
	if _blocked(pblock, Rect2(pos - Vector2(6, 8), Vector2(12, 8))):
		return false
	for t in trees:
		if pos.distance_to(t[1]) < float(p.prop_tree_dist):
			return false
	for q in props:
		if pos.distance_to(q[2]) < min_d:
			return false
	return true


## Forest props on forest grass or wild (overgrown) land; meadow props on meadow.
func _sheet_ok(pos: Vector2, forest: bool) -> bool:
	if forest:
		return _in_forest(pos) or _wild(pos)
	return not _in_forest(pos)


func _place_props() -> void:
	for entry in MEADOW_PROPS:
		_scatter_kind("g", entry[0], roundi(float(entry[1]) * scale_n), false)
	for entry in FOREST_PROPS:
		_scatter_kind("f", entry[0], roundi(float(entry[1]) * scale_n), true)


func _scatter_kind(sheet: String, kind: String, count: int, forest: bool) -> void:
	var placed := 0
	var tries := 0
	while placed < count and tries < count * 80:
		tries += 1
		var pos := _random_point(8.0)
		pos = Vector2(roundf(pos.x), roundf(pos.y))
		if not _sheet_ok(pos, forest):
			continue
		# Open meadow props favour the middle; forest props favour deep forest.
		if not forest and not _wild(pos) and rng.randf() > 0.35 + 0.65 * (1.0 - density(pos)):
			continue
		if not _prop_ok(pos, float(p.prop_dist)):
			continue
		props.append([sheet, kind, pos])
		placed += 1
		if kind in FLOWERS:
			for k in rng.randi_range(0, 2):
				for a in 6:
					var o := Vector2.from_angle(rng.randf() * TAU) * rng.randf_range(10.0, 18.0)
					var q := Vector2(roundf(pos.x + o.x), roundf(pos.y + o.y))
					if _sheet_ok(q, forest) and _prop_ok(q, 9.0):
						props.append([sheet, kind, q])
						break


# --- reachability -------------------------------------------------------------------

func _scatter_boxes() -> Array:
	## [{rect, ref}] where ref is the index into trees (positive) or props (negative - 1).
	var out: Array = []
	for i in trees.size():
		var tb: Vector2 = trunk.get(trees[i][0], Vector2(12, 5))
		var pos: Vector2 = trees[i][1]
		out.append({"rect": Rect2(pos.x - tb.x * 0.5, pos.y - tb.y, tb.x, tb.y), "tree": i})
	for i in props.size():
		if prop_solid.has(props[i][1]):
			var sb: Vector2 = prop_solid[props[i][1]]
			var pos: Vector2 = props[i][2]
			out.append({"rect": Rect2(pos.x - sb.x * 0.5, pos.y - sb.y, sb.x, sb.y), "prop": i})
	return out


func _repair_reachability() -> int:
	var goals: Array = spec.get("goals", [])
	if goals.is_empty() or not spec.has("spawn"):
		return 0
	var step: int = int(p.repair_step)
	var bounds: Rect2 = spec.get("bounds", Rect2(8, 32, size.x - 16, size.y - 48))
	var sw := ceili(size.x / step)
	var sh := ceili(size.y / step)
	var base := PackedByteArray()
	base.resize(sw * sh)
	for y in sh:
		for x in sw:
			var c := Rect2(x * step, y * step, step, step)
			if not bounds.encloses(c):
				base[y * sw + x] = 1
	for r in spec.get("solid", []):
		_fill(base, sw, sh, step, r)
	var spawn_c := _cell_of(spawn_pos(), step)
	var reach0 := _bfs(base, sw, sh, spawn_c)
	if reach0.is_empty():
		return 0
	var goal_cells: Array = []
	for g in goals:
		var gc := _nearest_reached(reach0, sw, _cell_of(g, step), 8)
		if gc.x >= 0:
			goal_cells.append([g, gc])
	var removed := 0
	for _iter in 400:
		var grid := base.duplicate()
		var boxes := _scatter_boxes()
		for b in boxes:
			_fill(grid, sw, sh, step, b.rect.grow_individual(PLAYER_HALF.x, PLAYER_HALF.y, PLAYER_HALF.x, PLAYER_HALF.y))
		var reach := _bfs(grid, sw, sh, spawn_c)
		var missing: Variant = null
		for gcell in goal_cells:
			if not reach.has(gcell[1].y * sw + gcell[1].x):
				missing = gcell
				break
		if missing == null:
			break
		# Remove the blocker next to the reachable region that is nearest the lost goal.
		var best := -1
		var best_d := 1e18
		for i in boxes.size():
			var r: Rect2 = boxes[i].rect.grow(PLAYER_HALF.x + step + 1.0)
			if not _touches(reach, sw, sh, step, r):
				continue
			var d: float = boxes[i].rect.get_center().distance_squared_to(missing[0])
			if d < best_d:
				best_d = d
				best = i
		if best < 0:
			break
		var b: Dictionary = boxes[best]
		if b.has("tree"):
			trees.remove_at(int(b.tree))
		else:
			props.remove_at(int(b.prop))
		removed += 1
	return removed


func spawn_pos() -> Vector2:
	return spec.get("spawn", Vector2.ZERO)


static func _cell_of(pos: Vector2, step: int) -> Vector2i:
	return Vector2i(floori(pos.x / step), floori(pos.y / step))


static func _fill(grid: PackedByteArray, sw: int, sh: int, step: int, r: Rect2) -> void:
	var x0 := maxi(0, floori(r.position.x / step))
	var y0 := maxi(0, floori(r.position.y / step))
	var x1 := mini(sw - 1, floori((r.end.x - 0.001) / step))
	var y1 := mini(sh - 1, floori((r.end.y - 0.001) / step))
	for y in range(y0, y1 + 1):
		for x in range(x0, x1 + 1):
			grid[y * sw + x] = 1


## Flood fill (4-neighbour) from `start`; returns {index: true}. A blocked start moves to the nearest free cell.
static func _bfs(grid: PackedByteArray, sw: int, sh: int, start: Vector2i) -> Dictionary:
	var seen := {}
	var s := start
	if s.x < 0 or s.y < 0 or s.x >= sw or s.y >= sh:
		return seen
	if grid[s.y * sw + s.x] != 0:
		var found := false
		for rad in range(1, 8):
			for dy in range(-rad, rad + 1):
				for dx in range(-rad, rad + 1):
					var n := s + Vector2i(dx, dy)
					if n.x >= 0 and n.y >= 0 and n.x < sw and n.y < sh and grid[n.y * sw + n.x] == 0:
						s = n
						found = true
						break
				if found:
					break
			if found:
				break
		if not found:
			return seen
	var queue: Array = [s]
	seen[s.y * sw + s.x] = true
	var head := 0
	while head < queue.size():
		var c: Vector2i = queue[head]
		head += 1
		for d in [Vector2i(1, 0), Vector2i(-1, 0), Vector2i(0, 1), Vector2i(0, -1)]:
			var n: Vector2i = c + d
			if n.x < 0 or n.y < 0 or n.x >= sw or n.y >= sh:
				continue
			var k := n.y * sw + n.x
			if grid[k] != 0 or seen.has(k):
				continue
			seen[k] = true
			queue.append(n)
	return seen


static func _nearest_reached(reach: Dictionary, sw: int, c: Vector2i, radius: int) -> Vector2i:
	for rad in range(0, radius + 1):
		for dy in range(-rad, rad + 1):
			for dx in range(-rad, rad + 1):
				var n := c + Vector2i(dx, dy)
				if n.x >= 0 and n.y >= 0 and reach.has(n.y * sw + n.x):
					return n
	return Vector2i(-1, -1)


static func _touches(reach: Dictionary, sw: int, sh: int, step: int, r: Rect2) -> bool:
	var x0 := maxi(0, floori(r.position.x / step))
	var y0 := maxi(0, floori(r.position.y / step))
	var x1 := mini(sw - 1, floori((r.end.x - 0.001) / step))
	var y1 := mini(sh - 1, floori((r.end.y - 0.001) / step))
	for y in range(y0, y1 + 1):
		for x in range(x0, x1 + 1):
			if reach.has(y * sw + x):
				return true
	return false
