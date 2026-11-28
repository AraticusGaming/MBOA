class_name FarmLayout
extends RefCounted
## The open farm's layout (docs/FARM_REBUILD.md section 1), read from the
## "layout" block ART bakes into assets/maps/farm_ground.json
## (tools/art/farm_layout.py). One source of truth for the map size, the
## tillable mask, building footprints and doors, the pasture, exits, the lane
## and the debris-free areas, so farm.tscn carries no magic numbers.
## All rects are in tiles (16 px).

const TILE := 16
const DEFAULT_PATH := "res://assets/maps/farm_ground.json"

var version: int = 0
var size: Vector2i = Vector2i.ZERO
## Ground glyph rows: F forest, . grass, = dirt, ~ water.
var rows: PackedStringArray = PackedStringArray()
## 1 = tillable dirt (every dirt cell except roads, pasture, buildings).
var tillable: PackedByteArray = PackedByteArray()
## id -> {"rect": Rect2i, "door": Rect2i, "spur": Rect2i}
var buildings: Dictionary = {}
var pasture: Rect2i
var pasture_gate: Rect2i
var home_clearing: Rect2i
var starter_patch: Rect2i
var lane: Rect2i
var portal: Rect2i
## id -> {"rect": Rect2i, "to": String, "closed": bool}
var exits: Dictionary = {}
var roads: Array[Rect2i] = []
## [{"id", "center": Vector2i, "size": Vector2i}]
var ponds: Array = []


static func load_from(path: String = DEFAULT_PATH) -> FarmLayout:
	if not FileAccess.file_exists(path):
		push_warning("FarmLayout: %s not found" % path)
		return null
	var data = JSON.parse_string(FileAccess.get_file_as_string(path))
	if not data is Dictionary or not (data as Dictionary).has("layout"):
		push_warning("FarmLayout: %s has no layout block" % path)
		return null
	return from_map_data(data)


static func from_map_data(data: Dictionary) -> FarmLayout:
	var L := FarmLayout.new()
	var lay: Dictionary = data["layout"]
	L.version = int(lay.get("version", 0))
	var s: Array = lay.get("size", data.get("size", [0, 0]))
	L.size = Vector2i(int(s[0]), int(s[1]))
	L.rows = PackedStringArray(data.get("rows", []))
	L.tillable.resize(L.size.x * L.size.y)
	var mask: Array = lay.get("tillable", [])
	for y in mini(mask.size(), L.size.y):
		var row := String(mask[y])
		for x in mini(row.length(), L.size.x):
			L.tillable[y * L.size.x + x] = 1 if row[x] == "1" else 0
	for b in lay.get("buildings", []):
		L.buildings[StringName(b.id)] = {"rect": _r(b.get("rect")), "door": _r(b.get("door")),
			"spur": _r(b.get("spur"))}
	var past: Dictionary = lay.get("pasture", {})
	L.pasture = _r(past.get("rect"))
	L.pasture_gate = _r(past.get("gate"))
	L.home_clearing = _r(lay.get("home_clearing"))
	L.starter_patch = _r(lay.get("starter_patch"))
	L.lane = _r(lay.get("lane"))
	L.portal = _r(lay.get("portal"))
	for e in lay.get("exits", []):
		L.exits[StringName(e.id)] = {"rect": _r(e.get("rect")), "to": String(e.get("to", "")),
			"closed": bool(e.get("closed", false))}
	for r in lay.get("roads", []):
		L.roads.append(_r(r))
	for p in lay.get("ponds", []):
		L.ponds.append({"id": String(p.id), "center": Vector2i(int(p.center[0]), int(p.center[1])),
			"size": Vector2i(int(p.size[0]), int(p.size[1]))})
	return L


static func _r(a) -> Rect2i:
	if a is Array and (a as Array).size() >= 4:
		return Rect2i(int(a[0]), int(a[1]), int(a[2]), int(a[3]))
	return Rect2i()


static func tiles_to_px(r: Rect2i) -> Rect2:
	return Rect2(Vector2(r.position * TILE), Vector2(r.size * TILE))


func in_bounds(c: Vector2i) -> bool:
	return c.x >= 0 and c.y >= 0 and c.x < size.x and c.y < size.y


func glyph(c: Vector2i) -> String:
	if not in_bounds(c) or c.y >= rows.size() or c.x >= rows[c.y].length():
		return "F"
	return rows[c.y][c.x]


func is_tillable(c: Vector2i) -> bool:
	return in_bounds(c) and tillable[c.y * size.x + c.x] == 1


func is_forest(c: Vector2i) -> bool:
	return glyph(c) == "F"


func is_water(c: Vector2i) -> bool:
	return glyph(c) == "~"


func is_road(c: Vector2i) -> bool:
	for r in roads:
		if r.has_point(c):
			return true
	return false


func get_building(id: StringName) -> Dictionary:
	return buildings.get(id, {})


## Bottom-centre anchor of a building footprint, in px.
func building_anchor_px(id: StringName) -> Vector2:
	var r: Rect2i = get_building(id).get("rect", Rect2i())
	return Vector2((r.position.x + r.size.x * 0.5) * TILE, r.end.y * TILE)


## Centre of a rect, in px.
static func center_px(r: Rect2i) -> Vector2:
	return tiles_to_px(r).get_center()


func get_pixel_size() -> Vector2:
	return Vector2(size * TILE)


## Cells the player must always be able to walk to: every door spur, exit,
## the lane and a pond-shore cell per pond.
func get_reach_goals() -> Array[Vector2i]:
	var out: Array[Vector2i] = []
	for id in buildings:
		var b: Dictionary = buildings[id]
		var spur: Rect2i = b.spur if b.spur.has_area() else b.door
		if spur.has_area():
			out.append(spur.position)
	if pasture_gate.has_area():
		out.append(pasture_gate.position + Vector2i(0, 1))
	for id in exits:
		var er: Rect2i = exits[id].rect
		if er.has_area():
			out.append(er.position)
	if lane.has_area():
		out.append(lane.position)
		out.append(lane.end - Vector2i.ONE)
	for p in ponds:
		# Walk up from the pond centre to the first dry cell north of it.
		var c: Vector2i = p.center
		while in_bounds(c) and is_water(c):
			c.y -= 1
		if in_bounds(c):
			out.append(c)
	return out
