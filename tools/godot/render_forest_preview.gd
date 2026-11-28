extends SceneTree
## Forest biome in the game: the Woodland Assessment room painted by BiomeMap
## from ART's season sheets. Writes one PNG per season plus a 2x2 overview.
##   xvfb-run -a godot --path . --rendering-driver opengl3 \
##     --script res://tools/godot/render_forest_preview.gd -- /tmp/forest

func _initialize() -> void:
	var args := OS.get_cmdline_user_args()
	var out := args[0] if args.size() > 0 else "user://forest"
	var main := (load("res://scenes/main/main.tscn") as PackedScene).instantiate()
	root.add_child(main)
	await process_frame
	var clock := root.get_node("Clock") as GameClock
	clock.pause(&"preview")
	clock.from_dict({"day": 3, "time_minutes": 11 * 60.0})
	var player := main.get_node("Farm/Player") as Player
	var door := main.get_node("Farm/AssessmentDoor") as AssessmentDoor
	door.use(player)
	var room: AssessmentRoom
	for n in main.get_children():
		if n is AssessmentRoom:
			room = n
	room.place_trap(Vector2(200, 250))
	room.place_trap(Vector2(430, 150))
	player.global_position = Vector2(300, 214)
	player.facing = Vector2i.DOWN
	var shots: Array[Image] = []
	for s in 4:
		room.biome.show_season(s)
		for i in 12:
			await process_frame
		var img := root.get_texture().get_image()
		img.save_png("%s_%s.png" % [out, BiomeMap.season_key(s)])
		shots.append(img)
	var w := shots[0].get_width()
	var h := shots[0].get_height()
	var grid := Image.create(w * 2, h * 2, false, shots[0].get_format())
	for i in 4:
		grid.blit_rect(shots[i], Rect2i(Vector2i.ZERO, Vector2i(w, h)), Vector2i((i % 2) * w, (i / 2) * h))
	grid.save_png("%s_seasons.png" % out)
	print("saved ", out, "_*.png")
	room.leave()
	main.free()
	quit()
