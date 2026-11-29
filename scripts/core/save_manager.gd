extends Node
## Autoload "SaveManager": versioned save data for the Clock, PlayerState and
## the farm (plots, crops and trees - trees are stored on their plot), written
## as JSON to user://. GDD technical requirement: saving across seasons.
##
## Save layout (SAVE_VERSION 2):
##   {"version": 2, "clock": {...}, "player_state": {...}, "farm": {...}}
## farm = FarmGrid.to_dict(): sparse "cells" [[x, y, plot]] (plots carry their
## tree and obstacle) plus grid_size and layout_version.
## v1 -> v2 (the open 80x64 farm, docs/FARM_REBUILD.md): clock and player_state
## (inventory, coins, monsters, bonds) are kept; the old 12x8 farm and its
## scenery are dropped, so a fresh open farm (with new debris) is generated.
## Optional "farm_scatter" (added without a version bump; older saves simply lack it):
## the random scenery of the farm (BakedBiomeMap.to_dict(): seed + placed trees/props),
## found through the group "farm_scatter".
##
## The game saves only at the start of each day (after sleeping, once the farm
## has grown and the player has woken in bed), to the current slot: Stardew's
## rule (Tim ruling). There is no manual save outside debug keys.
##
## Save slots: SLOT_COUNT local files user://save_slot_<n>.json. The title
## screen (scenes/main/title.tscn) picks a slot and calls start_new_game() or
## continue_game(); both switch to the main scene, whose root (main.gd) calls
## on_main_ready() to finish the job once the farm exists. Each save carries a
## small "meta" block (date, coins, monsters, save time) for the slot list.

signal saved(path: String)
signal loaded(path: String)

const SAVE_VERSION := 2
const DEFAULT_PATH := "user://save_slot_0.json"
const SLOT_COUNT := 3
const SLOT_PATH := "user://save_slot_%d.json"
const MAIN_SCENE := "res://scenes/main/main.tscn"
const TITLE_SCENE := "res://scenes/main/title.tscn"

## Slot the running game saves to (autosave, pause menu).
var current_slot: int = 0
## What the main scene should do when it is ready: &"" (nothing, e.g. tests
## that load main.tscn directly), &"new" or &"continue".
var pending_action: StringName = &""

## Save to DEFAULT_PATH whenever a new day starts.
var autosave_on_new_day: bool = true
var clock: GameClock
var player_state: Node


func _ready() -> void:
	if clock == null:
		clock = get_node_or_null("/root/Clock") as GameClock
	if player_state == null:
		player_state = get_node_or_null("/root/PlayerState")
	if clock:
		clock.day_started.connect(_on_day_started)


# --- Pure data (used by tests and by the file helpers) ----------------------

## Builds the save dictionary. Any argument may be null (its key is omitted).
## `scatter` = a node with to_dict() (the farm's BakedBiomeMap), saved as "farm_scatter".
func build_save_data(c: GameClock, ps: Node, grid: FarmGrid, scatter: Node = null) -> Dictionary:
	var data := {"version": SAVE_VERSION}
	if c:
		data["clock"] = c.to_dict()
	if ps:
		data["player_state"] = ps.to_dict()
	if grid:
		data["farm"] = grid.to_dict()
	if scatter:
		data["farm_scatter"] = scatter.to_dict()
	if c and ps:
		data["meta"] = {"date": "%s %d, Year %d" % [c.get_season_name().capitalize(), c.get_day_of_season(), c.year],
			"day": c.day, "coins": ps.coins, "monsters": ps.monsters.size(),
			"saved_at": int(Time.get_unix_time_from_system())}
	return data


## Applies save data to the given objects. Returns false (and changes nothing)
## if the data is missing a version or comes from a newer game version.
## A save without "farm_scatter" leaves the freshly generated scenery as it is.
func apply_save_data(data: Dictionary, c: GameClock, ps: Node, grid: FarmGrid, scatter: Node = null) -> bool:
	var migrated := migrate(data)
	if migrated.is_empty():
		return false
	if c and migrated.has("clock"):
		c.from_dict(migrated["clock"])
	if ps and migrated.has("player_state"):
		ps.from_dict(migrated["player_state"])
	if grid and migrated.has("farm"):
		grid.from_dict(migrated["farm"])
	if scatter and migrated.get("farm_scatter") is Dictionary:
		scatter.from_dict(migrated["farm_scatter"])
	return true


## Upgrades older save layouts to SAVE_VERSION. Returns {} if unusable.
func migrate(data: Dictionary) -> Dictionary:
	if not data.has("version"):
		push_warning("SaveManager: save has no version")
		return {}
	var version := int(data["version"])
	if version > SAVE_VERSION:
		push_warning("SaveManager: save version %d is newer than %d" % [version, SAVE_VERSION])
		return {}
	var out := data.duplicate(true)
	if version < 2:
		# The 12x8 farm and its scenery don't fit the open farm: start a new one.
		out.erase("farm")
		out.erase("farm_scatter")
	out["version"] = SAVE_VERSION
	return out


# --- Files ------------------------------------------------------------------

func write_file(data: Dictionary, path: String = DEFAULT_PATH) -> bool:
	var f := FileAccess.open(path, FileAccess.WRITE)
	if f == null:
		push_warning("SaveManager: can't write %s (%s)" % [path, FileAccess.get_open_error()])
		return false
	f.store_string(JSON.stringify(data, "\t"))
	f.close()
	return true


## Returns the parsed save, or {} if the file is missing or invalid.
func read_file(path: String = DEFAULT_PATH) -> Dictionary:
	if not FileAccess.file_exists(path):
		return {}
	var parsed = JSON.parse_string(FileAccess.get_file_as_string(path))
	return parsed if parsed is Dictionary else {}


func has_save(path: String = DEFAULT_PATH) -> bool:
	return FileAccess.file_exists(path)


func slot_path(slot: int) -> String:
	return SLOT_PATH % slot


## Slot list entry: {"exists": bool, "date", "day", "coins", "monsters",
## "saved_at"} (only "exists" for an empty slot).
func get_slot_info(slot: int) -> Dictionary:
	var data := read_file(slot_path(slot))
	if data.is_empty():
		return {"exists": false}
	var meta: Dictionary = data.get("meta", {})
	var info := {"exists": true, "date": String(meta.get("date", "Day %d" % int(data.get("clock", {}).get("day", 1)))),
		"day": int(meta.get("day", 1)), "coins": int(meta.get("coins", data.get("player_state", {}).get("coins", 0))),
		"monsters": int(meta.get("monsters", 0)), "saved_at": int(meta.get("saved_at", 0))}
	return info


func delete_slot(slot: int) -> bool:
	var path := slot_path(slot)
	if not FileAccess.file_exists(path):
		return false
	return DirAccess.remove_absolute(ProjectSettings.globalize_path(path)) == OK


## Title screen: start a new game in `slot` (an existing save there is
## replaced at the first save).
func start_new_game(slot: int) -> void:
	current_slot = slot
	pending_action = &"new"
	get_tree().change_scene_to_file(MAIN_SCENE)


## Title screen: load the save in `slot`.
func continue_game(slot: int) -> void:
	current_slot = slot
	pending_action = &"continue"
	get_tree().change_scene_to_file(MAIN_SCENE)


## Pause menu: back to the title screen (keeps this morning's save).
func quit_to_title(save_first: bool = false) -> void:
	if save_first:
		save_game()
	pending_action = &""
	get_tree().change_scene_to_file(TITLE_SCENE)


## Called by the main scene's root once the farm is ready.
func on_main_ready() -> void:
	var action := pending_action
	pending_action = &""
	if clock:
		clock.clear_pauses()
	match action:
		&"new":
			if player_state and player_state.has_method(&"reset_for_new_game"):
				player_state.reset_for_new_game()
			if clock:
				clock.start_new_game()  # day_started -> autosave creates the slot file
		&"continue":
			if not load_game():
				push_warning("SaveManager: slot %d could not be loaded; starting fresh" % current_slot)


## Saves the running game (autoloads + the farm grid in group "farm_grid").
## Empty path = the current slot.
func save_game(path: String = "") -> bool:
	if path == "":
		path = slot_path(current_slot)
	var ok := write_file(build_save_data(clock, player_state, _find_grid(), _find_scatter()), path)
	if ok:
		saved.emit(path)
	return ok


## Loads into the running game and puts the player at the bed's wake spot.
## Empty path = the current slot.
func load_game(path: String = "") -> bool:
	if path == "":
		path = slot_path(current_slot)
	var data := read_file(path)
	if data.is_empty() or not apply_save_data(data, clock, player_state, _find_grid(), _find_scatter()):
		return false
	if is_inside_tree():
		var bed := get_tree().get_first_node_in_group(&"bed")
		if bed and bed.has_method(&"wake_player"):
			bed.wake_player(get_tree().get_first_node_in_group(&"player"))
	loaded.emit(path)
	return true


func _find_grid() -> FarmGrid:
	return get_tree().get_first_node_in_group(&"farm_grid") as FarmGrid if is_inside_tree() else null


func _find_scatter() -> Node:
	return get_tree().get_first_node_in_group(&"farm_scatter") if is_inside_tree() else null


func _on_day_started(_day: int) -> void:
	if autosave_on_new_day:
		# Deferred so the farm (also on day_started) has grown first.
		_autosave.call_deferred()


func _autosave() -> void:
	if _find_grid() != null:
		save_game()
