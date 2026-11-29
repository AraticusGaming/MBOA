class_name ShippingBin
extends Area2D
## The shipping bin's drop spot (child "Drop" of the ShippingBin building).
## Stand in front of the bin and press interact:
##  * with a sellable item selected on the hotbar, the whole stack goes in;
##  * with a tool selected, the last stack shipped comes back out (Stardew
##    lets you undo the last item).
## The bin pays at the end of the day (PlayerState.build_day_report) at the
## items' sell prices, and the DayReport shows what it paid.

signal shipped(item_id: StringName, count: int)

## Interaction spot size (local, centred on this node).
@export var size: Vector2 = Vector2(32, 16)

var player_state: Node


func _ready() -> void:
	add_to_group(&"shipping_bin")
	if player_state == null:
		player_state = get_node_or_null("/root/PlayerState")
	var cs := CollisionShape2D.new()
	var box := RectangleShape2D.new()
	box.size = size
	cs.shape = box
	add_child(cs)
	body_entered.connect(func(b: Node): if b.has_method(&"register_interactable"): b.register_interactable(self, true))
	body_exited.connect(func(b: Node): if b.has_method(&"register_interactable"): b.register_interactable(self, false))


## Called by Player.interact().
func use(by: Node = null) -> bool:
	if player_state == null:
		return false
	var slot: int = by.current_item_slot if by and "current_item_slot" in by else -1
	if slot >= 0:
		var item = player_state.inventory.get_item_in_slot(slot)
		if item == null:
			return false
		if not item.can_sell():
			_say("Can't ship %s" % item.display_name, Color(1, 0.6, 0.5))
			return false
		var n: int = player_state.ship_slot(slot)
		if n > 0:
			_say("+%d %s  (%dc tonight)" % [n, item.display_name, player_state.get_shipping_value()])
			_bounce()
			shipped.emit(item.id, n)
			return true
		return false
	if player_state.shipping.is_empty():
		_say("The bin is empty", Color(0.9, 0.9, 0.9))
		return false
	var last: Dictionary = player_state.shipping[-1]
	var back: int = player_state.take_back_last()
	if back > 0:
		var it = player_state._items().get_item(StringName(last.id))
		_say("Took back %d %s" % [back, it.display_name if it else last.id], Color(0.85, 0.95, 1))
		return true
	_say("No room to take it back", Color(1, 0.6, 0.5))
	return false


func _say(text: String, color: Color = Color(1, 0.92, 0.6)) -> void:
	if is_inside_tree():
		FloatText.spawn(get_parent(), global_position + Vector2(0, -40), text, color)


## Little lid hop on the bin sprite.
func _bounce() -> void:
	var sp := get_parent().get_node_or_null(^"Sprite") as Node2D
	if sp == null or not is_inside_tree():
		return
	var t := create_tween()
	t.tween_property(sp, "scale", Vector2(1.08, 0.92), 0.06)
	t.tween_property(sp, "scale", Vector2(0.96, 1.06), 0.08)
	t.tween_property(sp, "scale", Vector2.ONE, 0.08)
