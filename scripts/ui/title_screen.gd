class_name TitleScreen
extends Control
## Title screen (the game's main scene): Continue (newest save), New Game,
## Load Game, Quit. New Game and Load Game open the slot list
## (SaveManager.SLOT_COUNT local slots). Everything is built in code with the
## HUD's panel style (UIStyle); the background is a still of the farm.

const BG := "res://assets/backgrounds/title_farm.png"

var save_manager: Node
var _menu: VBoxContainer
var _slots_layer: Control
var _confirm_layer: Control


func _ready() -> void:
	save_manager = get_node_or_null("/root/SaveManager")
	var clock := get_node_or_null("/root/Clock") as GameClock
	if clock and not clock.get_pause_reasons().has(&"title"):
		clock.pause(&"title")  # time stands still on the title screen
	set_anchors_preset(Control.PRESET_FULL_RECT)
	theme = UIStyle.theme(10)
	_build()


func _build() -> void:
	if ResourceLoader.exists(BG):
		var bg := TextureRect.new()
		bg.texture = load(BG)
		bg.set_anchors_preset(Control.PRESET_FULL_RECT)
		bg.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
		bg.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_COVERED
		add_child(bg)
	else:
		var fill := ColorRect.new()
		fill.color = Color(0.2, 0.32, 0.18)
		fill.set_anchors_preset(Control.PRESET_FULL_RECT)
		add_child(fill)
	var shade := ColorRect.new()
	shade.color = Color(0.05, 0.08, 0.04, 0.35)
	shade.set_anchors_preset(Control.PRESET_FULL_RECT)
	shade.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(shade)
	var col := VBoxContainer.new()
	col.set_anchors_preset(Control.PRESET_FULL_RECT)
	col.alignment = BoxContainer.ALIGNMENT_CENTER
	col.add_theme_constant_override(&"separation", 6)
	add_child(col)
	for line in [["Monster Breeders", 30], ["of Ahymn", 18]]:
		var t := UIStyle.label(line[0], line[1], Color(1.0, 0.86, 0.45))
		t.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		t.add_theme_color_override(&"font_outline_color", Color(0.22, 0.12, 0.06))
		t.add_theme_constant_override(&"outline_size", 6)
		col.add_child(t)
	var gap := Control.new()
	gap.custom_minimum_size = Vector2(0, 14)
	col.add_child(gap)
	var center := CenterContainer.new()
	col.add_child(center)
	_menu = VBoxContainer.new()
	_menu.add_theme_constant_override(&"separation", 4)
	center.add_child(_menu)
	var newest := get_newest_slot()
	var cont := UIStyle.button("Continue", _on_continue, 130)
	cont.name = "Continue"
	cont.disabled = newest < 0
	_menu.add_child(cont)
	var new_b := UIStyle.button("New Game", _show_slots.bind(true), 130)
	new_b.name = "NewGame"
	_menu.add_child(new_b)
	var load_b := UIStyle.button("Load Game", _show_slots.bind(false), 130)
	load_b.name = "LoadGame"
	load_b.disabled = newest < 0
	_menu.add_child(load_b)
	var quit := UIStyle.button("Quit", func() -> void: get_tree().quit(), 130)
	quit.name = "Quit"
	_menu.add_child(quit)
	(cont if not cont.disabled else new_b).grab_focus.call_deferred()


## Slot with the most recent save, or -1 if there are none.
func get_newest_slot() -> int:
	if save_manager == null:
		return -1
	var best := -1
	var best_t := -1
	for i in save_manager.SLOT_COUNT:
		var info: Dictionary = save_manager.get_slot_info(i)
		if info.exists and int(info.saved_at) > best_t:
			best_t = int(info.saved_at)
			best = i
	return best


func _on_continue() -> void:
	var slot := get_newest_slot()
	if slot >= 0:
		save_manager.continue_game(slot)


func _show_slots(new_game: bool) -> void:
	_close_slots()
	_slots_layer = Control.new()
	_slots_layer.set_anchors_preset(Control.PRESET_FULL_RECT)
	add_child(_slots_layer)
	var vb := UIStyle.modal(_slots_layer, 0.45, Vector2(320, 0))
	var head := UIStyle.label("New Game: pick a slot" if new_game else "Load Game", 12)
	head.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	vb.add_child(head)
	var first: Button
	for i in save_manager.SLOT_COUNT:
		var info: Dictionary = save_manager.get_slot_info(i)
		var row := HBoxContainer.new()
		row.add_theme_constant_override(&"separation", 6)
		var text := "Slot %d   " % (i + 1)
		if info.exists:
			text += "%s   %dc" % [info.date, info.coins]
			if int(info.monsters) > 0:
				text += "   %d monster%s" % [info.monsters, "" if int(info.monsters) == 1 else "s"]
		else:
			text += "Empty"
		var l := UIStyle.label(text)
		l.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		row.add_child(l)
		var b: Button
		if new_game:
			b = UIStyle.button("Start", _on_new_slot.bind(i, info.exists), 52)
		else:
			b = UIStyle.button("Load", func() -> void: save_manager.continue_game(i), 52)
			b.disabled = not info.exists
		row.add_child(b)
		if info.exists:
			row.add_child(UIStyle.button("Delete", _confirm.bind("Delete slot %d? This can't be undone." % (i + 1),
				func() -> void:
					save_manager.delete_slot(i)
					_show_slots(new_game)
					_refresh_menu()), 52))
		vb.add_child(row)
		if first == null and not b.disabled:
			first = b
	vb.add_child(UIStyle.button("Back", func() -> void: _close_slots()))
	if first:
		first.grab_focus.call_deferred()


func _on_new_slot(slot: int, exists: bool) -> void:
	if exists:
		_confirm("Slot %d has a farm. Start over and replace it?" % (slot + 1),
			func() -> void: save_manager.start_new_game(slot))
	else:
		save_manager.start_new_game(slot)


func _confirm(text: String, yes: Callable) -> void:
	_close_confirm()
	_confirm_layer = Control.new()
	_confirm_layer.set_anchors_preset(Control.PRESET_FULL_RECT)
	add_child(_confirm_layer)
	var vb := UIStyle.modal(_confirm_layer, 0.4, Vector2(220, 0))
	var l := UIStyle.label(text)
	l.autowrap_mode = TextServer.AUTOWRAP_WORD
	l.custom_minimum_size = Vector2(200, 0)
	vb.add_child(l)
	var row := HBoxContainer.new()
	row.alignment = BoxContainer.ALIGNMENT_CENTER
	var no := UIStyle.button("No", func() -> void: _close_confirm(), 60)
	row.add_child(no)
	row.add_child(UIStyle.button("Yes", func() -> void:
		_close_confirm()
		yes.call(), 60))
	vb.add_child(row)
	no.grab_focus.call_deferred()


func _refresh_menu() -> void:
	var newest := get_newest_slot()
	(_menu.get_node("Continue") as Button).disabled = newest < 0
	(_menu.get_node("LoadGame") as Button).disabled = newest < 0


func _close_slots() -> void:
	if _slots_layer and is_instance_valid(_slots_layer):
		_slots_layer.queue_free()
	_slots_layer = null


func _close_confirm() -> void:
	if _confirm_layer and is_instance_valid(_confirm_layer):
		_confirm_layer.queue_free()
	_confirm_layer = null


func _unhandled_input(event: InputEvent) -> void:
	if event.is_action_pressed(&"cancel") or event.is_action_pressed(&"ui_cancel"):
		if _confirm_layer:
			_close_confirm()
		elif _slots_layer:
			_close_slots()
		else:
			return
		get_viewport().set_input_as_handled()
