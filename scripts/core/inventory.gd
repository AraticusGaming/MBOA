class_name Inventory
extends RefCounted
## Player inventory: a fixed number of slots, each empty or holding one stack
## {id, count} of an ItemData from the ItemCatalog. The first slots double as
## the item part of the hotbar (see Player). Slot count and stack sizes are
## NOT GDD, PLACEHOLDER (EconomyConfig / ItemData.max_stack).

signal changed

var catalog: ItemCatalog
## Array of {"id": StringName, "count": int} or null for an empty slot.
var slots: Array = []


func _init(slot_count: int = 24, item_catalog: ItemCatalog = null) -> void:
	catalog = item_catalog if item_catalog else ItemCatalog.get_default()
	slots.resize(maxi(slot_count, 1))


func size() -> int:
	return slots.size()


## Stack in `index` ({id, count}) or null.
func get_slot(index: int):
	return slots[index] if index >= 0 and index < slots.size() else null


func get_item_in_slot(index: int) -> ItemData:
	var s = get_slot(index)
	return catalog.get_item(s.id) if s else null


func count(id: StringName) -> int:
	var n := 0
	for s in slots:
		if s and s.id == id:
			n += s.count
	return n


## How many of `id` would fit right now.
func space_for(id: StringName) -> int:
	var item := catalog.get_item(id)
	if item == null:
		return 0
	var free := 0
	for s in slots:
		if s == null:
			free += item.max_stack
		elif s.id == id:
			free += maxi(item.max_stack - s.count, 0)
	return free


func can_add(id: StringName, amount: int = 1) -> bool:
	return amount > 0 and space_for(id) >= amount


## Adds up to `amount` of `id`: tops up existing stacks first, then fills empty
## slots. Returns how many were added (less than amount when full; unknown
## items add nothing).
func add(id: StringName, amount: int = 1, dry_days: int = 0) -> int:
	var item := catalog.get_item(id)
	if item == null or amount <= 0:
		return 0
	var left := amount
	var age := maxi(dry_days, 0)
	for s in slots:
		if left <= 0:
			break
		if s and s.id == id and s.count < item.max_stack and int(s.get("dry_days", 0)) == age:
			var n := mini(item.max_stack - s.count, left)
			s.count += n
			left -= n
	for i in slots.size():
		if left <= 0:
			break
		if slots[i] == null:
			var n := mini(item.max_stack, left)
			var slot := {"id": id, "count": n}
			if item.dries_in_inventory() or age > 0:
				slot["dry_days"] = age
			slots[i] = slot
			left -= n
	if left != amount:
		changed.emit()
	return amount - left


## Removes `amount` of `id` from any slots (last slots first). All or nothing.
func remove(id: StringName, amount: int = 1) -> bool:
	if amount <= 0 or count(id) < amount:
		return false
	var left := amount
	for i in range(slots.size() - 1, -1, -1):
		var s = slots[i]
		if left > 0 and s and s.id == id:
			var n := mini(s.count, left)
			s.count -= n
			left -= n
			if s.count <= 0:
				slots[i] = null
	changed.emit()
	return true


## Removes up to `amount` from slot `index`. Returns how many were removed.
func remove_from_slot(index: int, amount: int = 1) -> int:
	var s = get_slot(index)
	if s == null or amount <= 0:
		return 0
	var n := mini(s.count, amount)
	s.count -= n
	if s.count <= 0:
		slots[index] = null
	changed.emit()
	return n


## Moves slot `from` onto slot `to` (backpack screen): into an empty slot it
## moves (all, or `amount`), onto the same item it stacks up to max_stack, onto
## a different item the two swap. Returns true if anything changed.
func move(from: int, to: int, amount: int = -1) -> bool:
	if from == to or from < 0 or to < 0 or from >= slots.size() or to >= slots.size():
		return false
	var a = slots[from]
	if a == null:
		return false
	var n: int = a.count if amount < 0 else clampi(amount, 1, a.count)
	var b = slots[to]
	if b == null:
		var moved: Dictionary = a.duplicate()
		moved.count = n
		slots[to] = moved
		a.count -= n
		if a.count <= 0:
			slots[from] = null
	elif b.id == a.id and int(b.get("dry_days", 0)) == int(a.get("dry_days", 0)):
		var item := catalog.get_item(StringName(a.id))
		var room: int = (item.max_stack if item else 99) - int(b.count)
		if room <= 0:
			if amount >= 0:
				return false
			slots[from] = b
			slots[to] = a
		else:
			var k := mini(room, n)
			b.count += k
			a.count -= k
			if a.count <= 0:
				slots[from] = null
	else:
		if amount >= 0 and n < a.count:
			return false  # a partial stack can't swap with another item
		slots[from] = b
		slots[to] = a
	changed.emit()
	return true


## Stacks matching items together and orders the slots by item id, keeping
## the first `keep_first` slots (the hotbar) where they are.
func sort(keep_first: int = 0) -> void:
	var loose: Array = []
	for i in range(keep_first, slots.size()):
		if slots[i] != null:
			loose.append(slots[i])
		slots[i] = null
	loose.sort_custom(func(x, y): return String(x.id) < String(y.id) if x.id != y.id else int(x.get("dry_days", 0)) < int(y.get("dry_days", 0)))
	var merged: Array = []
	for s in loose:
		var item := catalog.get_item(StringName(s.id))
		var cap: int = item.max_stack if item else 99
		if not merged.is_empty() and merged[-1].id == s.id and int(merged[-1].get("dry_days", 0)) == int(s.get("dry_days", 0)) and merged[-1].count < cap:
			var k := mini(cap - int(merged[-1].count), int(s.count))
			merged[-1].count += k
			s.count -= k
		if s.count > 0:
			merged.append(s)
	for i in merged.size():
		if keep_first + i < slots.size():
			slots[keep_first + i] = merged[i]
	changed.emit()


func clear() -> void:
	for i in slots.size():
		slots[i] = null
	changed.emit()


func to_array() -> Array:
	var arr: Array = []
	for s in slots:
		if s:
			var d := {"id": String(s.id), "count": s.count}
			if int(s.get("dry_days", 0)) > 0:
				d["dry_days"] = int(s.dry_days)
			arr.append(d)
		else:
			arr.append(null)
	return arr


## Restores slots from to_array() data. Unknown item ids are dropped.
func from_array(arr: Array) -> void:
	for i in slots.size():
		slots[i] = null
	for i in mini(arr.size(), slots.size()):
		var d = arr[i]
		if d is Dictionary and catalog.has_item(StringName(d.get("id", ""))) \
				and int(d.get("count", 0)) > 0:
			var slot := {"id": StringName(d.id), "count": int(d.count)}
			if int(d.get("dry_days", 0)) > 0:
				slot["dry_days"] = int(d.dry_days)
			slots[i] = slot
	changed.emit()


## Advances drying items by one day rollover. Stacks that reach days_to_dry
## become dries_into (same counts; leftover is lost if the bag is full).
## Returns how many items converted.
func tick_drying() -> int:
	var conversions: Array = []
	var aged := false
	for i in slots.size():
		var s = slots[i]
		if s == null:
			continue
		var item := catalog.get_item(s.id)
		if item == null or not item.dries_in_inventory():
			continue
		var days := int(s.get("dry_days", 0)) + 1
		if days >= item.days_to_dry:
			conversions.append({"count": s.count, "dest": item.dries_into})
			slots[i] = null
			aged = true
		else:
			s.dry_days = days
			aged = true
	var converted := 0
	for c in conversions:
		converted += add(c.dest, c.count)
	if aged and conversions.is_empty():
		changed.emit()
	return converted
