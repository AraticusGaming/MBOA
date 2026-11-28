extends SceneTree
## Slice 4 preview: the farm with the Nursery (two eggs inside) on the left,
## and the Nursery window with a pair picked on the right. Needs a display:
##   xvfb-run -a godot --path . --rendering-driver opengl3 \
##     --script res://tools/godot/render_slice4_preview.gd -- /tmp/s4.png

func _initialize() -> void:
	var args := OS.get_cmdline_user_args()
	var out := args[0] if args.size() > 0 else "user://slice4_preview.png"
	var main := (load("res://scenes/main/main.tscn") as PackedScene).instantiate()
	root.add_child(main)
	await process_frame
	var clock := root.get_node("Clock") as GameClock
	clock.pause(&"preview")
	clock.from_dict({"day": 9, "time_minutes": 9 * 60.0})
	var ps := root.get_node("PlayerState")
	ps.breeding_config = ps.breeding_config.duplicate()
	ps.breeding_config.nursery_slots = 3
	var rng := RandomNumberGenerator.new()
	rng.seed = 21
	var cat = load("res://resources/monsters/species_catalog.tres")
	var mk := func(id: StringName, rank: String, gender: int, bond: float):
		var m = MonsterFactory.create(cat.get_species(id), rank, rng)
		m.origin_biome = 1
		m.gender = gender
		m.bond = bond
		m.home = &"barn"
		ps.monsters.append(m)
		return m
	ps.complete_assessment(mk.call(&"cinderkin", "C", Monster.Gender.FEMALE, 100.0))
	var a = mk.call(&"cinderkin", "B", Monster.Gender.MALE, 100.0)
	var b = mk.call(&"robin", "C", Monster.Gender.FEMALE, 100.0)
	var c = mk.call(&"crow", "B", Monster.Gender.MALE, 100.0)
	var d = mk.call(&"blue_jay", "D", Monster.Gender.FEMALE, 100.0)
	mk.call(&"crow", "D", Monster.Gender.MALE, 60.0)
	ps.breed(b, c)
	ps.breed(d, c)
	ps.tick_nursery()
	ps.care_changed.emit()
	var player := main.get_node("Farm/Player") as Player
	player.global_position = Vector2(424, 104)
	player.facing = Vector2i.UP
	for i in 40:
		await process_frame
	var farm_img := root.get_texture().get_image()
	var ui := main.get_node("NurseryUI") as NurseryUI
	ui.open()
	ui.pick_pedigree(ps.monsters[0])
	ui.pick_partner(a)
	for i in 10:
		await process_frame
	var ui_img := root.get_texture().get_image()
	var w := farm_img.get_width() + ui_img.get_width()
	var h := maxi(farm_img.get_height(), ui_img.get_height())
	var img := Image.create(w, h, false, farm_img.get_format())
	img.blit_rect(farm_img, Rect2i(Vector2i.ZERO, farm_img.get_size()), Vector2i.ZERO)
	img.blit_rect(ui_img, Rect2i(Vector2i.ZERO, ui_img.get_size()), Vector2i(farm_img.get_width(), 0))
	img.save_png(out)
	print("saved ", out, " ", img.get_size())
	ui.close()
	main.free()
	quit()
