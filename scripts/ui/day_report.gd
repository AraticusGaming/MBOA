class_name DayReport
extends CanvasLayer
## End-of-day report (Stardew's shipping summary), shown when the new day
## starts: what the shipping bin paid, the day's farm work, and any pass-out
## penalty. Time waits until the player presses Continue (or interact).
##
## Also counts the day's farm work into PlayerState.day_stats by listening to
## the FarmGrid (group "farm_grid") signals.

const STAT_LINES := [
	[&"harvested", "Crops harvested"], [&"planted", "Seeds planted"], [&"tiles_tilled", "Soil tilled"],
	[&"watered", "Tiles watered"], [&"trees_felled", "Trees felled"], [&"debris_cleared", "Debris cleared"],
	[&"wood", "Wood gathered"], [&"stone", "Stone gathered"],
]

var player_state: Node
var clock: GameClock
var _root: Control
var _pending: Dictionary = {}
var _grid: FarmGrid


func _ready() -> void:
	layer = 15
	add_to_group(&"day_report")
	if player_state == null:
		player_state = get_node_or_null("/root/PlayerState")
	if clock == null:
		clock = get_node_or_null("/root/Clock") as GameClock
	if player_state:
		player_state.day_report_ready.connect(_on_report)
	if clock:
		clock.day_started.connect(_on_day_started)
	_hook_grid.call_deferred()


func is_open() -> bool:
	return _root != null


func _hook_grid() -> void:
	if not is_inside_tree():
		return
	_grid = get_tree().get_first_node_in_group(&"farm_grid") as FarmGrid
	if _grid == null:
		return
	_grid.harvested.connect(func(_id, _c): _stat(&"harvested"))
	_grid.tree_felled.connect(func(_c, _id): _stat(&"trees_felled"))
	_grid.obstacle_cleared.connect(func(_c, _id): _stat(&"debris_cleared"))
	_grid.tree_removed.connect(func(_c, _id, _s): _stat(&"debris_cleared"))
	_grid.items_dropped.connect(_on_items_dropped)
	_grid.action_performed.connect(_on_action)


const ACTION_STATS := {&"till": &"tiles_tilled", &"water": &"watered", &"plant": &"planted"}


func _on_items_dropped(_c: Vector2i, id: StringName, n: int) -> void:
	if id == &"wood" or id == &"stone":
		_stat(id, n)


func _on_action(_c: Vector2i, action: StringName, ok: bool) -> void:
	if ok and ACTION_STATS.has(action):
		_stat(ACTION_STATS[action])


func _stat(key: StringName, n: int = 1) -> void:
	if player_state and player_state.has_method(&"record_stat"):
		player_state.record_stat(key, n)


## Reports arrive on day_ended; show them once the new morning has started
## (after the HUD's sleep fade), so the farm behind is the new day.
func _on_report(report: Dictionary) -> void:
	_pending = report


func _on_day_started(_day: int) -> void:
	if _pending.is_empty():
		return
	var r := _pending
	_pending = {}
	show_report(r)


func show_report(r: Dictionary) -> void:
	close()
	if clock:
		clock.pause(&"day_report")
	_root = Control.new()
	_root.set_anchors_preset(Control.PRESET_FULL_RECT)
	_root.theme = UIStyle.theme(10)
	add_child(_root)
	var vb := UIStyle.modal(_root, 0.6, Vector2(300, 0))
	var head := UIStyle.label("Day %d complete" % int(r.get("day", 0)), 14)
	head.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	vb.add_child(head)
	if r.get("pass_out", false):
		var po := UIStyle.label("You passed out and were carried home.", 10, UIStyle.RED)
		po.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		vb.add_child(po)
	vb.add_child(HSeparator.new())
	vb.add_child(UIStyle.label("Shipped", 11))
	var shipped: Array = r.get("shipped", [])
	if shipped.is_empty():
		vb.add_child(UIStyle.label("  Nothing in the shipping bin today.", 9))
	else:
		var grid := GridContainer.new()
		grid.columns = 3
		grid.add_theme_constant_override(&"h_separation", 10)
		for line in shipped:
			grid.add_child(UIStyle.label("  %s" % line.name))
			grid.add_child(UIStyle.label("%d x %dc" % [line.count, line.price], 9))
			var t := UIStyle.label("%dc" % line.total, 10, UIStyle.GOLD)
			t.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
			t.size_flags_horizontal = Control.SIZE_EXPAND_FILL
			grid.add_child(t)
		vb.add_child(grid)
	var total := HBoxContainer.new()
	var tl := UIStyle.label("Total earned", 11)
	tl.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	total.add_child(tl)
	total.add_child(UIStyle.label("%dc" % int(r.get("earned", 0)), 12, UIStyle.GOLD))
	vb.add_child(total)
	var stats: Dictionary = r.get("stats", {})
	var work: Array = []
	for s in STAT_LINES:
		var n := int(stats.get(s[0], 0))
		if n > 0:
			work.append("%s: %d" % [s[1], n])
	if not work.is_empty():
		vb.add_child(HSeparator.new())
		vb.add_child(UIStyle.label("Farm work", 11))
		var wg := GridContainer.new()
		wg.columns = 2
		wg.add_theme_constant_override(&"h_separation", 14)
		for w in work:
			wg.add_child(UIStyle.label("  " + w, 9))
		vb.add_child(wg)
	var pen: Dictionary = r.get("penalties", {})
	if int(pen.get("coins_lost", 0)) > 0:
		vb.add_child(UIStyle.label("Lost %dc while passed out." % int(pen.coins_lost), 9, UIStyle.RED))
	vb.add_child(HSeparator.new())
	var purse := UIStyle.label("Coins: %d" % int(r.get("coins_after", player_state.coins if player_state else 0)), 11, UIStyle.GOLD)
	purse.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	vb.add_child(purse)
	var ok := UIStyle.button("Continue", close)
	vb.add_child(ok)
	ok.grab_focus.call_deferred()


func close() -> void:
	if _root == null:
		return
	_root.queue_free()
	_root = null
	if clock:
		clock.resume(&"day_report")


func _unhandled_input(event: InputEvent) -> void:
	if _root and (event.is_action_pressed(&"interact") or event.is_action_pressed(&"cancel")):
		close()
		get_viewport().set_input_as_handled()
