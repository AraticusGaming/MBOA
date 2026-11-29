class_name PauseMenu
extends CanvasLayer
## Esc (the "cancel" action) during play: Resume, Quit to Title, Quit Game.
## Time stops while it is open. Only opens when no other window (shop, care,
## nursery, day report) has paused the clock.
## Tim ruling (Stardew rule): the game saves only when a new day starts after
## sleeping, so there is no manual save; quitting keeps this morning's save.

var clock: GameClock
var save_manager: Node
var _root: Control
var _status: Label


func _ready() -> void:
	layer = 20
	add_to_group(&"pause_menu")
	clock = get_node_or_null("/root/Clock") as GameClock
	save_manager = get_node_or_null("/root/SaveManager")
	process_mode = Node.PROCESS_MODE_ALWAYS


func is_open() -> bool:
	return _root != null


func open() -> void:
	if _root:
		return
	if clock:
		clock.pause(&"pause_menu")
	_root = Control.new()
	_root.set_anchors_preset(Control.PRESET_FULL_RECT)
	_root.theme = UIStyle.theme(10)
	add_child(_root)
	var vb := UIStyle.modal(_root, 0.5, Vector2(170, 0))
	var head := UIStyle.label("Paused", 14)
	head.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	vb.add_child(head)
	var resume := UIStyle.button("Resume", close)
	vb.add_child(resume)
	vb.add_child(UIStyle.button("Quit to Title", _on_quit_title))
	vb.add_child(UIStyle.button("Quit Game", _on_quit_game))
	_status = UIStyle.label("The game saves each morning after you sleep.\nQuitting now loses today's progress.", 8)
	_status.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	vb.add_child(_status)
	resume.grab_focus.call_deferred()


func close() -> void:
	if _root == null:
		return
	_root.queue_free()
	_root = null
	if clock:
		clock.resume(&"pause_menu")


func _on_quit_title() -> void:
	close()
	if save_manager:
		save_manager.quit_to_title(false)


func _on_quit_game() -> void:
	get_tree().quit()


func _unhandled_input(event: InputEvent) -> void:
	if not event.is_action_pressed(&"cancel"):
		return
	if _root:
		close()
	elif clock == null or (not clock.is_paused() and not clock.is_sleeping):
		open()
	else:
		return
	get_viewport().set_input_as_handled()
