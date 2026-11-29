class_name InventoryUI
extends CanvasLayer
## The backpack (Tab or I, or the bag button on the hotbar): all inventory
## slots in an 8-wide grid. The top row's first slots are the hotbar's item
## slots (keys 5-9), so moving something there puts it in hand.
##
## Click a slot to pick it up, click another to put it down: into an empty
## slot it moves, onto the same item it stacks, onto another item they swap.
## Right-click a stack to pick up half of it. Sort stacks and orders the bag
## (hotbar slots stay put). Time stops while it is open (Stardew, single player).

const COLUMNS := 8
const SLOT_TEXTURE := "res://assets/ui/toolbar_slot.png"
const SLOT_SELECTED_TEXTURE := "res://assets/ui/toolbar_slot_selected.png"

var player_state: Node
var clock: GameClock
var player: Player
var _root: Control
var _grid: GridContainer
var _info: Label
var _coins: Label
## Slot picked up (index) and how many (-1 = the whole stack).
var held: int = -1
var held_amount: int = -1
var _hud_icons: Node


func _ready() -> void:
	layer = 12
	add_to_group(&"inventory_ui")
	if player_state == null:
		player_state = get_node_or_null("/root/PlayerState")
	if clock == null:
		clock = get_node_or_null("/root/Clock") as GameClock


func is_open() -> bool:
	return _root != null


func toggle() -> void:
	if is_open():
		close()
	else:
		open()


func open() -> void:
	if _root or player_state == null:
		return
	if player == null:
		player = get_tree().get_first_node_in_group(&"player") as Player
	if clock:
		clock.pause(&"inventory")
	held = -1
	held_amount = -1
	_root = Control.new()
	_root.set_anchors_preset(Control.PRESET_FULL_RECT)
	_root.theme = UIStyle.theme(10)
	add_child(_root)
	var vb := UIStyle.modal(_root, 0.45, Vector2(0, 0))
	var head := HBoxContainer.new()
	var title := UIStyle.label("Backpack", 13)
	title.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	head.add_child(title)
	_coins = UIStyle.label("", 10, UIStyle.GOLD)
	head.add_child(_coins)
	vb.add_child(head)
	_grid = GridContainer.new()
	_grid.columns = COLUMNS
	_grid.add_theme_constant_override(&"h_separation", 2)
	_grid.add_theme_constant_override(&"v_separation", 2)
	vb.add_child(_grid)
	var inv: Inventory = player_state.inventory
	for i in inv.size():
		_grid.add_child(_make_slot(i))
	_info = UIStyle.label("", 9)
	_info.custom_minimum_size = Vector2(COLUMNS * 26, 24)
	_info.autowrap_mode = TextServer.AUTOWRAP_WORD
	vb.add_child(_info)
	var row := HBoxContainer.new()
	row.alignment = BoxContainer.ALIGNMENT_CENTER
	row.add_theme_constant_override(&"separation", 6)
	row.add_child(UIStyle.button("Sort", _on_sort, 60))
	row.add_child(UIStyle.button("Close", close, 60))
	vb.add_child(row)
	var hint := UIStyle.label("Click to pick up, click to place. Right-click: half. Top-left %d slots = hotbar." % _hotbar_slots(), 8)
	hint.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	vb.add_child(hint)
	if not inv.changed.is_connected(refresh):
		inv.changed.connect(refresh)
	refresh()


func close() -> void:
	if _root == null:
		return
	if player_state and player_state.inventory.changed.is_connected(refresh):
		player_state.inventory.changed.disconnect(refresh)
	_root.queue_free()
	_root = null
	_grid = null
	held = -1
	if clock:
		clock.resume(&"inventory")


func _hotbar_slots() -> int:
	if player:
		return player.get_hotbar_size() - player.tools.size()
	return int(player_state.economy_config.hotbar_item_slots) if player_state else 5


func _make_slot(i: int) -> Button:
	var b := Button.new()
	b.name = "Slot%d" % i
	b.focus_mode = Control.FOCUS_NONE
	b.custom_minimum_size = Vector2(24, 24)
	b.icon_alignment = HORIZONTAL_ALIGNMENT_CENTER
	b.expand_icon = false
	var count := Label.new()
	count.name = "Count"
	count.add_theme_font_size_override(&"font_size", 7)
	count.add_theme_color_override(&"font_color", Color.WHITE)
	count.add_theme_color_override(&"font_outline_color", Color(0.29, 0.18, 0.16))
	count.add_theme_constant_override(&"outline_size", 2)
	count.position = Vector2(12, 13)
	count.mouse_filter = Control.MOUSE_FILTER_IGNORE
	b.add_child(count)
	if i < _hotbar_slots():
		var key := Label.new()
		key.text = str(i + 1 + (player.tools.size() if player else 4))
		key.add_theme_font_size_override(&"font_size", 6)
		key.add_theme_color_override(&"font_color", Color(1, 0.9, 0.6))
		key.add_theme_color_override(&"font_outline_color", Color(0.29, 0.18, 0.16))
		key.add_theme_constant_override(&"outline_size", 2)
		key.position = Vector2(2, 0)
		key.mouse_filter = Control.MOUSE_FILTER_IGNORE
		b.add_child(key)
	b.gui_input.connect(_on_slot_input.bind(i))
	b.mouse_entered.connect(func() -> void: _describe(i))
	return b


func refresh() -> void:
	if _grid == null:
		return
	var inv: Inventory = player_state.inventory
	var normal := _style(SLOT_TEXTURE)
	var picked := _style(SLOT_SELECTED_TEXTURE)
	for i in _grid.get_child_count():
		var b := _grid.get_child(i) as Button
		var slot = inv.get_slot(i)
		b.icon = _icon_for(i)
		var st := picked if i == held else normal
		for s in [&"normal", &"hover", &"pressed", &"focus"]:
			b.add_theme_stylebox_override(s, st)
		b.modulate = Color(1, 1, 1) if i >= _hotbar_slots() else Color(1.0, 0.97, 0.85)
		(b.get_node(^"Count") as Label).text = str(slot.count) if slot and int(slot.count) > 1 else ""
	_coins.text = "%dc" % int(player_state.coins)
	if held >= 0:
		_describe(held)


func _style(path: String) -> StyleBoxTexture:
	var sb := StyleBoxTexture.new()
	sb.texture = load(path) as Texture2D
	sb.set_content_margin_all(3.0)
	return sb


func _icon_for(i: int) -> Texture2D:
	var item = player_state._items().get_item(StringName(player_state.inventory.get_slot(i).id)) \
		if player_state.inventory.get_slot(i) else null
	if item == null:
		return null
	if item.icon:
		return item.icon
	var img := Image.create(16, 16, false, Image.FORMAT_RGBA8)
	img.fill(Color(0, 0, 0, 0))
	img.fill_rect(Rect2i(3, 3, 10, 10), item.color.darkened(0.5))
	img.fill_rect(Rect2i(4, 4, 8, 8), item.color)
	return ImageTexture.create_from_image(img)


func _describe(i: int) -> void:
	if _info == null:
		return
	var slot = player_state.inventory.get_slot(i)
	if slot == null:
		_info.text = "Holding: move it here" if held >= 0 else ""
		return
	var item = player_state._items().get_item(StringName(slot.id))
	if item == null:
		_info.text = String(slot.id)
		return
	var t := "%s x%d" % [item.display_name, slot.count]
	if item.can_sell():
		t += "   sells %dc each" % item.sell_price
	_info.text = t


func _on_slot_input(event: InputEvent, i: int) -> void:
	if not (event is InputEventMouseButton and event.pressed):
		return
	if event.button_index == MOUSE_BUTTON_LEFT:
		click_slot(i)
	elif event.button_index == MOUSE_BUTTON_RIGHT:
		click_slot(i, true)


## Pick up / put down (also used by tests). `half` picks up half a stack.
func click_slot(i: int, half: bool = false) -> void:
	var inv: Inventory = player_state.inventory
	if held < 0:
		var slot = inv.get_slot(i)
		if slot == null:
			return
		held = i
		held_amount = int(ceil(slot.count / 2.0)) if half and int(slot.count) > 1 else -1
	elif held == i:
		held = -1
	else:
		var from := held
		held = -1
		inv.move(from, i, held_amount)
	refresh()
	_describe(i)


func _on_sort() -> void:
	held = -1
	player_state.inventory.sort(_hotbar_slots())


func _unhandled_input(event: InputEvent) -> void:
	if event.is_action_pressed(&"inventory"):
		if _root:
			close()
		elif clock == null or (not clock.is_paused() and not clock.is_sleeping):
			open()
		else:
			return
		get_viewport().set_input_as_handled()
	elif _root and event.is_action_pressed(&"cancel"):
		close()
		get_viewport().set_input_as_handled()
