extends MboaTestBase
## Art integration: TileSet / SpriteFrames / crop sheet load and match
## assets/ART_NOTES.md; farm soil tiles follow plot state; crop frame mapping;
## player animations follow facing and movement.

const TILESET := "res://resources/farm_tileset.tres"
const MAPPING := "res://resources/farm_tile_mapping.tres"
const FRAMES := "res://resources/player_frames.tres"
const CROP := "res://resources/crops/placeholder_crop.tres"
## Slice 3 Woodland Assessment art (ART_NOTES "Woodland"): path -> expected size.
const WOODLAND_ART := {
	"res://assets/tilesets/woodland_tiles.png": Vector2i(128, 144),
	"res://assets/backgrounds/woodland_room.png": Vector2i(640, 360),
	"res://assets/sprites/trap_basic.png": Vector2i(64, 16),
	"res://assets/sprites/item_bait.png": Vector2i(16, 16),
}
## Slice 3 Woodland creatures: Cinderkin-layout sheets (8x4 cells) + 64x64 portraits.
const WOODLAND_CREATURES := ["moss_bun", "blue_jay", "bramble_cub"]
## Creature size classes (ART_NOTES "Creature size classes"): species -> [cell px, min h, max h],
## where h = visible height of the idle-down frame (ears/crest/tail included).
## Tiny ~8-12 px body, Small ~16, Medium ~24-32, Large ~48+ (64x64 cells, everything else 32x32).
const CREATURE_SIZES := {
	"cinderkin": [32, 12, 20],
	"moss_bun": [32, 14, 18],
	"blue_jay": [32, 22, 30],
	"bramble_cub": [64, 44, 56],
}
const BUILDING_ART := {
	"res://assets/tilesets/pasture_tiles.png": Vector2i(128, 48),
	"res://assets/sprites/habitat_woodland.png": Vector2i(64, 64),
	"res://assets/sprites/habitat_woodland_ground.png": Vector2i(64, 64),
	"res://assets/sprites/habitat_woodland_objects.png": Vector2i(64, 64),
	"res://assets/sprites/barn_stages.png": Vector2i(400, 80),
}
## Woodland trees (ART_NOTES "Woodland trees"): 240x320, 48x80 cells,
## columns = TreeData.Stage (seed..stump), rows = GameClock.Season.
const TREE_SPECIES := ["oak", "pine", "birch", "maple"]
const TREE_CELL := Vector2i(48, 80)


func _run_tests() -> void:
	_test_tileset()
	_test_player_frames()
	_test_autotile_mapping()
	_test_decor_layer()
	_test_new_assets()
	_test_crop_frames()
	_test_farm_tiles()
	_test_woodland_art()
	_test_woodland_creatures()
	_test_creature_size_classes()
	_test_cinderkin_actions()
	_test_buildings()
	_test_trees()
	await _test_player_animation()


func _test_tileset() -> void:
	var ts := load(TILESET) as TileSet
	check(ts != null, "farm tileset loads")
	if ts == null:
		return
	check_eq(ts.tile_size, Vector2i(16, 16), "tile size 16x16")
	var src := ts.get_source(0) as TileSetAtlasSource
	check(src != null and src.texture != null, "atlas source 0 has farm_tiles.png")
	if src == null:
		return
	check_eq(src.texture.get_size(), Vector2(128, 112), "farm_tiles.png is 128x112 (8 cols; M1b rows appended)")
	check_eq(src.get_tiles_count(), 51, "51 tiles defined (ART_NOTES 0-55 minus empty 19-23)")
	var missing := []
	for i in 56:
		var has := src.has_tile(Vector2i(i % 8, i / 8))
		if has == (i >= 19 and i <= 23):
			missing.append(i)
	check(missing.is_empty(), "tiles 0-18 and 24-55 exist, 19-23 skipped (bad: %s)" % str(missing))
	var map := load(MAPPING) as FarmTileMapping
	check(map != null, "tile mapping loads")
	for coords in [map.empty_tile, map.tilled_tile, map.watered_tile]:
		check(src.has_tile(coords), "mapped tile %s exists" % str(coords))


func _test_woodland_art() -> void:
	for path in WOODLAND_ART:
		var tex := load(path) as Texture2D
		check(tex != null, "%s loads" % path)
		if tex == null:
			continue
		check_eq(Vector2i(tex.get_size()), WOODLAND_ART[path], "%s size" % path.get_file())
		var img := tex.get_image()
		if img.is_compressed():
			img.decompress()
		var alpha_ok := true
		for y in img.get_height():
			for x in img.get_width():
				var a := img.get_pixel(x, y).a8
				if a != 0 and a != 255:
					alpha_ok = false
		check(alpha_ok, "%s alpha is only 0 or 255" % path.get_file())
	# The room background equals the Assessment room's draw area and is fully opaque.
	var room := (load("res://assets/backgrounds/woodland_room.png") as Texture2D).get_image()
	check(not room.detect_alpha(), "woodland_room.png is opaque")
	var cfg := load("res://resources/assessment/woodland.tres") as AssessmentConfig
	var lay := load("res://resources/biomes/woodland_training.tres") as BiomeLayout
	check(cfg != null and lay != null and Rect2(Vector2.ZERO, Vector2(lay.get_size() * 16)).encloses(cfg.room_rect),
		"room_rect fits inside the training-ground map")


func _alpha_binary(img: Image) -> bool:
	for y in img.get_height():
		for x in img.get_width():
			var a := img.get_pixel(x, y).a8
			if a != 0 and a != 255:
				return false
	return true


func _img(path: String) -> Image:
	var tex := load(path) as Texture2D
	if tex == null:
		return null
	var img := tex.get_image()
	if img.is_compressed():
		img.decompress()
	return img


func _test_buildings() -> void:
	for path in BUILDING_ART:
		var img := _img(path)
		check(img != null, "%s loads" % path)
		if img == null:
			continue
		check_eq(Vector2i(img.get_size()), BUILDING_ART[path], "%s size" % path.get_file())
		check(_alpha_binary(img), "%s alpha is only 0 or 255" % path.get_file())
	var past := _img("res://assets/tilesets/pasture_tiles.png")
	if past != null:
		var empty := 0
		for i in 23:  # 0-15 fence mask tiles, 16-19 gates, 20-22 props
			if past.get_region(Rect2i((i % 8) * 16, (i / 8) * 16, 16, 16)).get_used_rect().size == Vector2i.ZERO:
				empty += 1
		check_eq(empty, 0, "pasture tiles 0-22 all drawn")
		# Rails reach the tile edge exactly where the mask says (E bit -> x=15 opaque on rail row 3).
		var edges_ok := true
		for m in 16:
			var t := past.get_region(Rect2i((m % 8) * 16, (m / 8) * 16, 16, 16))
			edges_ok = edges_ok and (t.get_pixel(15, 3).a8 > 0) == bool(m & 2)
			edges_ok = edges_ok and (t.get_pixel(0, 3).a8 > 0) == bool(m & 8)
			edges_ok = edges_ok and (t.get_pixel(7, 15).a8 > 0) == bool(m & 4)
		check(edges_ok, "pasture fence autotile edges follow the N=1,E=2,S=4,W=8 mask")
	var ground := _img("res://assets/sprites/habitat_woodland_ground.png")
	if ground != null:
		check(ground.detect_alpha() == Image.ALPHA_NONE, "habitat ground layer is fully opaque")
	var hab := _img("res://assets/sprites/habitat_woodland.png")
	if hab != null:
		# gate opening: bottom-centre x 24-39 on the last row is ground, not fence
		check(hab.get_pixel(31, 63) == ground.get_pixel(31, 63), "habitat gate opening is clear")
	var barn := _img("res://assets/sprites/barn_stages.png")
	if barn != null:
		var grounded := true
		for i in 5:  # frame = barn_upgrades (0-4); bottom-centre anchor (40, 80)
			var r := barn.get_region(Rect2i(i * 80, 0, 80, 80)).get_used_rect()
			grounded = grounded and r.size != Vector2i.ZERO and r.end.y == 80
			grounded = grounded and barn.get_pixel(i * 80 + 40, 79).a8 == 255  # door sill
		check(grounded, "barn: 5 stages drawn, standing on the bottom row with the door at x=40")


func _palette_colors() -> Dictionary:
	# Swatch is 8 columns of 16x16 cells; sample each cell's centre.
	var sw := Image.load_from_file(ProjectSettings.globalize_path("res://tools/art/palette.png"))
	var cols := {}
	if sw == null:
		return cols
	for y in range(8, sw.get_height(), 16):
		for x in range(8, sw.get_width(), 16):
			var p := sw.get_pixel(x, y)
			if p.a8 == 255:
				cols[p.to_html(false)] = true
	return cols


func _test_trees() -> void:
	check_eq(TreeData.Stage.size(), 5, "5 tree sheet columns = TreeData.Stage (seed..stump)")
	check_eq(GameClock.Season.size(), 4, "4 tree sheet rows = GameClock.Season")
	var pal := _palette_colors()
	check(pal.size() >= 48, "palette swatch has the 48 colors")
	for sp in TREE_SPECIES:
		var path := "res://assets/sprites/tree_%s.png" % sp
		var img := _img(path)
		check(img != null, "%s loads" % path)
		if img == null:
			continue
		check_eq(Vector2i(img.get_size()), Vector2i(240, 320), "tree_%s.png size (5x4 cells of 48x80)" % sp)
		var alpha_ok := true
		var pal_ok := true
		for y in img.get_height():
			for x in img.get_width():
				var p := img.get_pixel(x, y)
				if p.a8 != 0 and p.a8 != 255:
					alpha_ok = false
				elif p.a8 == 255 and not pal.has(p.to_html(false)):
					pal_ok = false
		check(alpha_ok, "tree_%s alpha is only 0 or 255" % sp)
		check(pal_ok, "tree_%s uses palette colors only" % sp)
		# Every cell is drawn, stands on its bottom row (anchor bottom-centre (24, 80)),
		# and its base row sits inside the trunk tile column x 16-31.
		var grounded := true
		var base_ok := true
		for row in 4:
			for col in 5:
				var cell := Rect2i(col * TREE_CELL.x, row * TREE_CELL.y, TREE_CELL.x, TREE_CELL.y)
				var used := img.get_region(cell).get_used_rect()
				grounded = grounded and used.size != Vector2i.ZERO and used.end.y == TREE_CELL.y
				for x in TREE_CELL.x:
					var on := img.get_pixel(cell.position.x + x, cell.end.y - 1).a8 > 0
					if on and (x < 16 or x > 31):
						base_ok = false
		check(grounded, "tree_%s: all 20 cells drawn and touch y = 79" % sp)
		check(base_ok, "tree_%s: base row stays inside the trunk tile (x 16-31)" % sp)
		# Grown trees are full size: canopy reaches near the cell top in every season.
		var tall := true
		for row in 4:
			var used := img.get_region(Rect2i(3 * TREE_CELL.x, row * TREE_CELL.y, TREE_CELL.x, TREE_CELL.y)).get_used_rect()
			tall = tall and used.position.y <= 12 and used.size.x >= 32
		check(tall, "tree_%s: grown frames fill the 48x80 cell" % sp)


func _test_woodland_creatures() -> void:
	for n in WOODLAND_CREATURES:
		var cell: int = CREATURE_SIZES[n][0]
		var sheet := load("res://assets/sprites/%s.png" % n) as Texture2D
		var portrait := load("res://assets/portraits/%s_portrait.png" % n) as Texture2D
		check(sheet != null and portrait != null, "%s sheet + portrait load" % n)
		if sheet == null or portrait == null:
			continue
		check_eq(Vector2i(sheet.get_size()), Vector2i(cell * 8, cell * 4),
			"%s.png size (8x4 frames of %dx%d)" % [n, cell, cell])
		check_eq(Vector2i(portrait.get_size()), Vector2i(64, 64), "%s_portrait.png size" % n)
		var img := sheet.get_image()
		if img.is_compressed():
			img.decompress()
		var pimg := portrait.get_image()
		if pimg.is_compressed():
			pimg.decompress()
		check(_alpha_binary(img) and _alpha_binary(pimg), "%s alpha is only 0 or 255" % n)
		check(pimg.detect_alpha() != Image.ALPHA_NONE, "%s portrait background is transparent" % n)
		_check_creature_sheet(n, img, cell)


## Shared sheet checks: 32 drawn frames, right row mirrors left, idle frames grounded.
func _check_creature_sheet(n: String, img: Image, cell: int) -> void:
	var empty := 0
	for i in 32:
		var r := img.get_region(Rect2i((i % 8) * cell, (i / 8) * cell, cell, cell))
		if r.get_used_rect().size == Vector2i.ZERO:
			empty += 1
	check_eq(empty, 0, "%s: all 32 frames drawn" % n)
	# Row 2 (right) is the mirror of row 1 (left).
	var w := cell * 8
	var left := img.get_region(Rect2i(0, cell, w, cell))
	var right := img.get_region(Rect2i(0, cell * 2, w, cell))
	left.flip_x()  # frame i of the flipped row is frame 7 - i, so compare frame-wise
	var mirrored := true
	for y in cell:
		for x in w:
			var src := left.get_pixel((7 - x / cell) * cell + x % cell, y)
			var dst := right.get_pixel(x, y)
			# fix_alpha_border changes RGB under transparent pixels; compare visible ones
			if src.a8 != dst.a8 or (src.a8 > 0 and src != dst):
				mirrored = false
	check(mirrored, "%s: right row mirrors left" % n)
	# Idle frames stand on the bottom row (pivot bottom-center (cell/2, cell)).
	var grounded := true
	for row in 4:
		var f := img.get_region(Rect2i(0, row * cell, cell, cell)).get_used_rect()
		if f.end.y != cell:
			grounded = false
	check(grounded, "%s: idle frames touch y = %d" % [n, cell - 1])


func _test_creature_size_classes() -> void:
	for n in CREATURE_SIZES:
		var spec: Array = CREATURE_SIZES[n]
		var cell: int = spec[0]
		var sheet := load("res://assets/sprites/%s.png" % n) as Texture2D
		check(sheet != null, "%s sheet loads" % n)
		if sheet == null:
			continue
		check_eq(Vector2i(sheet.get_size()), Vector2i(cell * 8, cell * 4), "%s: %dx%d cells" % [n, cell, cell])
		var img := sheet.get_image()
		if img.is_compressed():
			img.decompress()
		var h := img.get_region(Rect2i(0, 0, cell, cell)).get_used_rect().size.y
		check(h >= spec[1] and h <= spec[2], "%s: idle-down height %d px within %d-%d" % [n, h, spec[1], spec[2]])
	# The classes stay ordered: Tiny < Small < Medium < Large.
	var hs := []
	for n in ["cinderkin", "moss_bun", "blue_jay", "bramble_cub"]:
		var t := load("res://assets/sprites/%s.png" % n) as Texture2D
		var c: int = CREATURE_SIZES[n][0]
		var im := t.get_image()
		if im.is_compressed():
			im.decompress()
		hs.append(im.get_region(Rect2i(0, 0, c, c)).get_used_rect().size.y)
	check(hs[0] <= hs[1] + 4 and hs[1] < hs[2] and hs[2] < hs[3], "size classes ordered tiny<small<medium<large")


## Cinderkin action sheet (ART_NOTES "cinderkin_actions.png"): 8x4 cells of 32x32, every frame drawn,
## binary alpha, defense flare bigger than the calm puff; plus the defense portrait.
func _test_cinderkin_actions() -> void:
	var t := load("res://assets/sprites/cinderkin_actions.png") as Texture2D
	check(t != null, "cinderkin_actions sheet loads")
	if t == null:
		return
	check_eq(Vector2i(t.get_size()), Vector2i(256, 128), "cinderkin_actions: 8x4 cells of 32x32")
	var img := t.get_image()
	if img.is_compressed():
		img.decompress()
	var empty := 0
	var soft := 0
	for i in 32:
		var r := img.get_region(Rect2i((i % 8) * 32, (i / 8) * 32, 32, 32))
		if r.get_used_rect().size == Vector2i.ZERO:
			empty += 1
	for y in 128:
		for x in 256:
			var a := img.get_pixel(x, y).a8
			if a != 0 and a != 255:
				soft += 1
	check_eq(empty, 0, "cinderkin_actions: all 32 frames drawn")
	check_eq(soft, 0, "cinderkin_actions: alpha is 0/255 only")
	var calm := img.get_region(Rect2i(0, 0, 32, 32)).get_used_rect().size
	var flare := img.get_region(Rect2i(192, 0, 32, 32)).get_used_rect().size
	check(flare.x > calm.x and flare.y > calm.y, "cinderkin defense flare (frame 6) is bigger than the puff (frame 0)")
	var pd := load("res://assets/portraits/cinderkin_portrait_defense.png") as Texture2D
	check(pd != null and Vector2i(pd.get_size()) == Vector2i(64, 64), "cinderkin defense portrait 64x64")


func _test_player_frames() -> void:
	var sf := load(FRAMES) as SpriteFrames
	check(sf != null, "player SpriteFrames loads")
	if sf == null:
		return
	check(not sf.has_animation(&"default"), "no stray 'default' animation")
	for anim in ["idle", "walk"]:
		for dir in ["down", "left", "right", "up"]:
			var n := StringName("%s_%s" % [anim, dir])
			check(sf.has_animation(n) and sf.get_frame_count(n) == 4 and sf.get_animation_loop(n),
				"%s: 4 looping frames" % n)
	var f := sf.get_frame_texture(&"walk_left", 0) as AtlasTexture
	check(f != null and f.region == Rect2(64, 32, 16, 32), "walk_left frame 0 = sheet index 12 (16x32)")
	var u := sf.get_frame_texture(&"idle_up", 3) as AtlasTexture
	check(u != null and u.region == Rect2(48, 96, 16, 32), "idle_up frame 3 = sheet index 27")
	check_eq(sf.get_animation_speed(&"walk_down"), 8.0, "walk 8 fps")


func _test_crop_frames() -> void:
	var crop := load(CROP) as CropData
	check(crop.sprite_sheet != null and crop.sprite_sheet.get_size() == Vector2(64, 16),
		"crop sheet crop_basic.png 64x16")
	check_eq(crop.get_days_to_mature(), 3, "placeholder crop: 3 watered days (1 per stage)")
	var frames: Array = []
	for d in crop.get_days_to_mature() + 2:
		frames.append(crop.get_frame_for_growth(d))
	check_eq(frames, [0, 1, 2, 3, 3], "growth days -> seed, sprout, leafy, ready, ready")
	check_eq(crop.get_frame_region(3), Rect2(48, 0, 16, 16), "frame 3 region")
	var long_crop := crop.duplicate() as CropData
	long_crop.stage_days = PackedInt32Array([2, 1, 3])
	var stages: Array = []
	for d in 7:
		stages.append(long_crop.get_stage(d))
	check_eq(stages, [0, 0, 1, 2, 2, 2, 3], "per-stage day data drives the 4 stages")


func _test_farm_tiles() -> void:
	var clock := make_clock()
	var grid := FarmGrid.new()
	grid.crops = [load(CROP) as CropData]
	grid.tileset = load(TILESET)
	grid.tile_mapping = load(MAPPING)
	grid.clock = clock
	root.add_child(grid)
	grid._ready()
	check(grid.uses_tiles(), "grid renders soil with the TileSet")
	var map := grid.tile_mapping
	var c := Vector2i(2, 2)
	var at := func() -> Vector2i: return grid.soil_layer.get_cell_atlas_coords(c)
	check_eq(at.call(), map.get_atlas_coords(grid.get_plot(c), c), "empty plot -> its dirt tile")
	check(at.call() == map.empty_tile or map.empty_variants.has(at.call()), "empty plot is dirt or a dirt variant")
	var variants := 0
	for cell in grid.soil_layer.get_used_cells():
		if map.empty_variants.has(grid.soil_layer.get_cell_atlas_coords(cell)):
			variants += 1
	check(variants > 5 and variants < 60, "some (not all) dirt cells use variants 17/18 (%d)" % variants)
	check_eq(grid.soil_layer.get_used_cells().size(), 96, "every plot has a soil tile")
	grid.till(c)
	check_eq(at.call(), map.tilled_tile, "tilled -> tilled_soil")
	grid.plant(c, &"placeholder_crop")
	grid.water(c)
	check_eq(at.call(), map.watered_tile, "watered -> watered_soil")
	clock.sleep()
	check_eq(at.call(), map.tilled_tile, "watered tile reverts after day rollover")
	check_eq(grid.get_plot(c).growth_days, 1, "grid logic unchanged with tiles")
	grid.free()
	clock.free()


func _test_player_animation() -> void:
	var main := (load("res://scenes/main/main.tscn") as PackedScene).instantiate()
	root.add_child(main)
	await process_frame
	var player := main.get_node("Farm/Player") as Player
	var sprite := player.sprite
	check(sprite != null and sprite.sprite_frames != null, "player has AnimatedSprite2D with frames")
	if sprite == null:
		return
	check_eq(sprite.offset, Vector2(0, -16), "sprite offset (0,-16): feet on origin")
	check(sprite.centered, "sprite centered (16x32 frame bottom at origin)")
	check_eq(sprite.animation, &"idle_down", "starts idle_down")
	Input.action_press(&"move_left")
	for i in 3:
		await physics_frame
	check_eq(sprite.animation, &"walk_left", "walking left plays walk_left")
	check(sprite.is_playing(), "animation playing")
	Input.action_release(&"move_left")
	Input.action_press(&"move_up")
	for i in 3:
		await physics_frame
	check_eq(sprite.animation, &"walk_up", "walking up plays walk_up")
	Input.action_release(&"move_up")
	for i in 2:
		await physics_frame
	check_eq(sprite.animation, &"idle_up", "stopping keeps facing: idle_up")
	# Feet alignment: a player standing at a cell's bottom edge has feet in that cell.
	var grid := main.get_node("Farm/FarmGrid") as FarmGrid
	player.global_position = grid.cell_to_world_center(Vector2i(4, 2)) + Vector2(0, 8)
	check_eq(player.get_feet_cell(), Vector2i(4, 2), "feet cell matches grid cell")
	main.queue_free()
	await process_frame


func _test_autotile_mapping() -> void:
	var map := load(MAPPING) as FarmTileMapping
	check_eq([FarmTileMapping.N, FarmTileMapping.E, FarmTileMapping.S, FarmTileMapping.W], [1, 2, 4, 8],
		"ART bitmask N=1 E=2 S=4 W=8")
	var ok := true
	for mask in 16:
		var f := map.fence_coords(mask)
		var p := map.path_coords(mask)
		if f != Vector2i((24 + mask) % 8, (24 + mask) / 8) or p != Vector2i((40 + mask) % 8, (40 + mask) / 8):
			ok = false
	check(ok, "fence = 24 + mask, path = 40 + mask for all 16 masks")
	check_eq(map.fence_coords(0), Vector2i(0, 3), "fence lone post = tile 24 (0,3)")
	check_eq(map.fence_coords(10), Vector2i(2, 4), "fence E+W straight = tile 34")
	check_eq(map.path_coords(15), Vector2i(7, 6), "path cross = tile 55")
	var c := Vector2i(5, 5)
	var set := {c + Vector2i.UP: true, c + Vector2i.RIGHT: true}
	check_eq(FarmTileMapping.mask_for(c, set), 3, "N+E neighbours -> mask 3 (corner)")
	set[c + Vector2i.DOWN] = true
	set[c + Vector2i.LEFT] = true
	check_eq(FarmTileMapping.mask_for(c, set), 15, "all neighbours -> 15")
	check_eq(FarmTileMapping.mask_for(c, {Vector2i(6, 6): true}), 0, "diagonals don't count")
	check_eq(map.get_atlas_coords(null), map.empty_tile, "no cell -> plain dirt")
	var stable := map.empty_coords(Vector2i(3, 4)) == map.empty_coords(Vector2i(3, 4))
	check(stable, "dirt variant is stable per cell")


func _test_decor_layer() -> void:
	var d := FarmDecor.new()
	d.tile_set = load(TILESET)
	d.tile_mapping = load(MAPPING)
	d.fence_rects = [Rect2i(0, 0, 4, 3)]
	d.fence_gaps = [Vector2i(3, 1)]
	d.path_rects = [Rect2i(6, 0, 3, 1)]
	d.path_cells = [Vector2i(7, 1)]
	root.add_child(d)
	d.rebuild()  # _ready doesn't run during _initialize
	var map := d.tile_mapping
	check_eq(d.fences.size(), 9, "fence border of a 4x3 rect minus one gap")
	check_eq(d.get_cell_atlas_coords(Vector2i(0, 0)), map.fence_coords(FarmTileMapping.E | FarmTileMapping.S),
		"top-left fence corner = E+S (tile 30)")
	check_eq(d.get_cell_atlas_coords(Vector2i(1, 0)), map.fence_coords(10), "top fence = E+W straight")
	check_eq(d.get_cell_atlas_coords(Vector2i(0, 1)), map.fence_coords(5), "left fence = N+S straight")
	check_eq(d.get_cell_atlas_coords(Vector2i(3, 0)), map.fence_coords(FarmTileMapping.W), "gate: fence end cap W")
	check_eq(d.get_cell_atlas_coords(Vector2i(3, 1)), Vector2i(-1, -1), "gate cell is open")
	check_eq(d.get_cell_atlas_coords(Vector2i(7, 0)), map.path_coords(FarmTileMapping.E | FarmTileMapping.S | FarmTileMapping.W),
		"path T-junction (E+S+W)")
	check_eq(d.get_cell_atlas_coords(Vector2i(7, 1)), map.path_coords(FarmTileMapping.N), "path end cap N")
	d.free()
	var farm := (load("res://scenes/farm/farm.tscn") as PackedScene).instantiate()
	root.add_child(farm)
	var decor := farm.get_node_or_null("Decor") as FarmDecor
	if decor:
		decor.rebuild()
	check(decor != null and decor.fences.size() > 20, "farm has the pasture fence")
	var used := 0
	if decor:
		used = decor.get_used_cells().size()
	var drawn_paths := decor.paths.size() if decor and decor.draw_paths else 0
	check(decor != null and used == decor.fences.size() + drawn_paths, "every fence cell (and drawn path cell) has a tile")
	farm.free()


func _test_new_assets() -> void:
	var bed := (load("res://scenes/world/bed.tscn") as PackedScene).instantiate()
	var spr := bed.get_node_or_null("Sprite2D") as Sprite2D
	check(spr != null and spr.texture != null and spr.texture.get_size() == Vector2(16, 32), "bed uses bed.png (16x32)")
	var shape := (bed.get_node("CollisionShape2D") as CollisionShape2D).shape as RectangleShape2D
	check_eq(shape.size, Vector2(16, 32), "bed collision 16x32")
	bed.free()
	for t in ["pulaski", "sickle", "pickaxe", "watering_can"]:
		var td := load("res://resources/tools/%s.tres" % t) as ToolData
		check(td.icon != null and td.icon.get_size() == Vector2(16, 16), "%s has its 16x16 icon" % t)
	var wax := load("res://resources/items/wet_waxweed.tres") as ItemData
	check(wax.icon != null and wax.icon.get_size() == Vector2(16, 16), "Wet Waxweed item icon")
	var tree := load("res://resources/trees/placeholder_tree.tres") as TreeData
	check(tree.sprite_sheet != null and tree.sprite_sheet.get_size() == Vector2(160, 48), "tree_stages.png 160x48")
	check_eq(tree.get_frame_region(TreeData.Stage.GROWN), Rect2(96, 0, 32, 48), "grown tree = frame 3")
	check_eq(tree.get_frame_region(TreeData.Stage.STUMP), Rect2(128, 0, 32, 48), "stump = frame 4")
	# Loaded untyped by path: naming SpeciesCatalog in this suite trips the
	# engine's "resources still in use at exit" quirk.
	var cinder = load("res://resources/monsters/species/cinderkin.tres")
	var sf: SpriteFrames = cinder.sprite_frames
	check(sf != null, "Cinderkin has SpriteFrames")
	if sf:
		var ok := true
		for anim in ["idle", "walk"]:
			for dir in ["down", "left", "right", "up"]:
				var n := StringName("%s_%s" % [anim, dir])
				if not sf.has_animation(n) or sf.get_frame_count(n) != 4:
					ok = false
		check(ok, "Cinderkin idle/walk x 4 directions, 4 frames each")
		var f := sf.get_frame_texture(&"walk_left", 0) as AtlasTexture
		check(f != null and f.region == Rect2(128, 32, 32, 32), "walk_left frame 0 = sheet index 12 (32x32)")
		check_eq(sf.get_animation_speed(&"idle_down"), 6.0, "Cinderkin idle 6 fps")
	check(cinder.portrait != null and cinder.portrait.get_size() == Vector2(64, 64), "Cinderkin portrait 64x64")
	var hud := (load("res://scenes/ui/hud.tscn") as PackedScene).instantiate()
	var panel := hud.get_node("Root/InfoPanel") as PanelContainer
	var sb := panel.get_theme_stylebox(&"panel") as StyleBoxTexture
	check(sb != null and sb.texture.resource_path.ends_with("hud_panel.png"), "HUD panel uses hud_panel.png")
	var bar := hud.get_node("%StaminaBar") as ProgressBar
	var bg := bar.get_theme_stylebox(&"background") as StyleBoxTexture
	check(bg != null and bg.texture.resource_path.ends_with("bar_frame.png"), "bars use bar_frame.png")
	var tb := (hud.get_node("%Toolbar") as PanelContainer).get_theme_stylebox(&"panel") as StyleBoxTexture
	check(tb != null and tb.texture.resource_path.ends_with("toolbar_frame.png"), "hotbar uses toolbar_frame.png")
	hud.free()
