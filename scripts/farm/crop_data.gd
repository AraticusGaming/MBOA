class_name CropData
extends Resource
## Data definition for one crop type. One .tres per crop in res://resources/crops/.
##
## GDD: each crop has four growth stages and crops are tied to seasons.
## OPEN QUESTIONS (GDD): crop types, days per growth stage, season assignments.
## Not GDD, placeholder (Ledan ruling): every crop, its stage days and its
## seasons in resources/crops/*.tres are placeholders until those are decided.
##
## Starter-set art: ART is drawing assets/sprites/crops_starter.png (one row
## per crop, 4 columns, 16x16). When that file is present, crops with
## sheet_row >= 0 use it (frames = row * 4 + stage). Until it lands, they
## fall back to sprite_sheet / stage_frames (crop_basic.png, tinted).

## The GDD fixes four growth stages; the 4th is harvest-ready.
const STAGE_COUNT := 4
## Planned ART sheet (one row per starter crop, four 16x16 stage columns).
const STARTER_SHEET_PATH := "res://assets/sprites/crops_starter.png"
## Columns on crops_starter.png (seed, sprout, growing, ripe).
const STARTER_SHEET_COLUMNS := 4

## Unique id used in plots, saves and harvested signals.
@export var id: StringName = &""
@export var display_name: String = ""
## Seasons this crop can be planted in (bit per GameClock.Season). PLACEHOLDER.
@export_flags("Spring", "Summer", "Fall", "Winter") var seasons: int = 0b1111
## Watered days spent in stages 1-3 before reaching stage 4 (harvest-ready).
## Size must be STAGE_COUNT - 1. PLACEHOLDER (GDD open question).
@export var stage_days: PackedInt32Array = PackedInt32Array([1, 1, 1])
## Item put in the inventory on harvest (&"" = the item with the crop's id).
@export var harvest_item_id: StringName = &""
## Items per harvest. Not GDD, placeholder.
@export_range(1, 20) var harvest_amount: int = 1
## Watered days from the growing stage back to ripe after a harvest.
## 0 = the plot returns to tilled soil (no regrow). PLACEHOLDER.
@export_range(0, 30) var regrow_days: int = 0
@export_group("Placement")
## The crop may only be planted near a tree (DECISIONS / cinderkin.md: Wet
## Waxweed is farmable but must be placed near trees). Checked when planting
## only; felling the tree later does not kill the crop (placeholder).
@export var requires_adjacent_tree: bool = false
## "Near" = a tree within this many cells (Chebyshev: 1 = the 8 neighbours).
## PLACEHOLDER.
@export_range(1, 5) var tree_search_radius: int = 1
## Lowest TreeData.Stage that counts as a tree (2 = sapling). PLACEHOLDER:
## sapling, grown tree or stump count; buried seeds and seedlings don't.
@export_range(0, 4) var min_tree_stage: int = 2
@export_group("")

## Placeholder draw color of the mature crop when there is no sprite sheet.
@export var placeholder_color: Color = Color(0.9, 0.75, 0.2)

@export_group("Sprite")
## Stage sheet for this crop (e.g. assets/sprites/crop_basic.png). null = draw
## a placeholder rectangle in placeholder_color instead. Ignored when the
## starter sheet is present and sheet_row >= 0.
@export var sprite_sheet: Texture2D
## Size of one frame in the sheet; frames are indexed row-major.
@export var frame_size: Vector2i = Vector2i(16, 16)
## Sheet frame for each of the four stages when not using crops_starter.png.
## crop_basic.png: [0 seed, 1 sprout, 2 leafy, 3 harvest-ready].
@export var stage_frames: PackedInt32Array = PackedInt32Array([0, 1, 2, 3])
## Row in crops_starter.png (0 = first row). -1 = never use that sheet
## (parked / test crops stay on sprite_sheet). PLACEHOLDER row order:
## 0 Wet Waxweed, 1 Carrot, 2 Strawberry, 3 Potato, 4 Cabbage.
@export var sheet_row: int = -1
## Modulate applied to the sheet so placeholder crops sharing crop_basic.png
## look different (white = unchanged).
@export var sprite_tint: Color = Color.WHITE


func get_harvest_item_id() -> StringName:
	return harvest_item_id if harvest_item_id != &"" else id


func can_regrow() -> bool:
	return regrow_days > 0


## Total watered days from planting to harvest-ready (first harvest).
func get_days_to_mature() -> int:
	var total := 0
	for d in stage_days:
		total += maxi(d, 0)
	return maxi(total, 1)


## Growth stage 0..3 (0 = just planted, 3 = harvest-ready) for growth_days.
## After a regrow harvest, the plant stays on the growing stage (2) until ripe.
func get_stage(growth_days: int, regrow_cycle: bool = false) -> int:
	if regrow_cycle and can_regrow():
		return STAGE_COUNT - 1 if growth_days >= maxi(regrow_days, 1) else 2
	var acc := 0
	for i in mini(stage_days.size(), STAGE_COUNT - 1):
		acc += maxi(stage_days[i], 0)
		if growth_days < acc:
			return i
	return STAGE_COUNT - 1


func is_mature(growth_days: int, regrow_cycle: bool = false) -> bool:
	if regrow_cycle and can_regrow():
		return growth_days >= maxi(regrow_days, 1)
	return growth_days >= get_days_to_mature()


## True if the crop can be planted in `season` (GameClock.Season value).
func grows_in(season: int) -> bool:
	return (seasons & (1 << season)) != 0


## Season names this crop grows in, e.g. ["Spring", "Fall"].
func get_season_names() -> PackedStringArray:
	var names := PackedStringArray()
	var all := ["Spring", "Summer", "Fall", "Winter"]
	for i in all.size():
		if grows_in(i):
			names.append(all[i])
	return names


## True when this crop should sample ART's crops_starter.png (the file is
## loaded and this crop has a row on it).
func uses_starter_sheet() -> bool:
	if sheet_row < 0:
		return false
	var sheet := get_active_sheet()
	return _is_starter_sheet(sheet) and sheet.get_width() > 0


## Sheet to draw: the starter atlas when it has landed and loads, otherwise
## sprite_sheet (tinted crop_basic.png). Prefer the exported sprite_sheet when
## it already is that atlas, so the texture is loaded with the CropData
## resource instead of first being load()'d inside FarmGrid._draw.
func get_active_sheet() -> Texture2D:
	if sheet_row >= 0:
		if _is_starter_sheet(sprite_sheet) and sprite_sheet.get_width() > 0:
			return sprite_sheet
		if ResourceLoader.exists(STARTER_SHEET_PATH):
			var loaded := load(STARTER_SHEET_PATH) as Texture2D
			if loaded != null and loaded.get_width() > 0:
				return loaded
	return sprite_sheet


func _is_starter_sheet(tex: Texture2D) -> bool:
	return tex != null and tex.resource_path == STARTER_SHEET_PATH


## Frame indices for the four stages on the active sheet.
func get_active_frames() -> PackedInt32Array:
	if uses_starter_sheet():
		var base := sheet_row * STARTER_SHEET_COLUMNS
		return PackedInt32Array([base, base + 1, base + 2, base + 3])
	return stage_frames


## Sheet frame for a crop that has grown `growth_days` watered days.
func get_frame_for_growth(growth_days: int, regrow_cycle: bool = false) -> int:
	var stage := get_stage(growth_days, regrow_cycle)
	var frames := get_active_frames()
	return frames[stage] if stage < frames.size() else stage


## Pixel region of `frame` inside the active sheet (empty Rect2 if no sheet).
func get_frame_region(frame: int) -> Rect2:
	var sheet := get_active_sheet()
	if sheet == null or frame_size.x <= 0 or frame_size.y <= 0:
		return Rect2()
	var columns := maxi(int(sheet.get_width()) / frame_size.x, 1)
	return Rect2(Vector2((frame % columns) * frame_size.x, (frame / columns) * frame_size.y),
		Vector2(frame_size))
