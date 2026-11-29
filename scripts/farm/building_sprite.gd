class_name BuildingSprite
extends Sprite2D
## ART's building art (assets/sprites/farm_buildings_{season}.png, rects and
## anchors in farm_buildings.json) for one farm building, following the
## Clock's season. Put it as a child named "Sprite" of the building node at
## the building's bottom-centre; the parent's placeholder drawing turns off
## when it finds a child called "Sprite".

const SHEET := "res://assets/sprites/farm_buildings_%s.png"
const META := "res://assets/sprites/farm_buildings.json"
const SEASONS := ["spring", "summer", "fall", "winter"]

## Rect key in farm_buildings.json: house, nursery, shipping_bin, barn_0..barn_4.
@export var key: String = "house"
## Fixed season (0-3), or -1 to follow the Clock.
@export var season: int = -1

var _rects: Dictionary = {}
var _anchors: Dictionary = {}


func _ready() -> void:
	centered = false
	region_enabled = true
	if FileAccess.file_exists(META):
		var d = JSON.parse_string(FileAccess.get_file_as_string(META))
		if d is Dictionary:
			_rects = d.get("farm_buildings_{season}.png", {})
			var meta: Dictionary = d.get("meta", {})
			for k in meta:
				_anchors[k] = meta[k].get("anchor", [0, 0])
	var clock := get_node_or_null("/root/Clock") as GameClock
	if clock and season < 0 and not clock.season_changed.is_connected(_on_season_changed):
		clock.season_changed.connect(_on_season_changed)
	apply(season if season >= 0 else (int(clock.season) if clock else 1))


func apply(s: int) -> void:
	if not _rects.has(key):
		return
	texture = load(SHEET % SEASONS[clampi(s, 0, 3)])
	var r: Array = _rects[key]
	region_rect = Rect2(r[0], r[1], r[2], r[3])
	var a: Array = _anchors.get(key, [r[2] * 0.5, r[3]])
	offset = -Vector2(a[0], a[1])


func _on_season_changed(new_season: int, _year: int) -> void:
	if season < 0:
		apply(new_season)
