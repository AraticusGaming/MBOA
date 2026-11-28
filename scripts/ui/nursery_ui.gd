class_name NurseryUI
extends CanvasLayer
## Placeholder Nursery window (Slice 4), built in code like CareUI. Left: every
## owned monster with a star (GDD: both parents need one) with buttons to pick
## it as the Pedigree (first parent: decides the family and supplies the base
## stats) or the second parent. Below: the preview of what the pair gives
## (species, egg or pregnancy, days) or why they can't breed, and Breed.
## Right: the eggs and pregnancies in progress. Time pauses while open.
## Close with the button or cancel (Esc).

signal closed
signal bred(incubation: RefCounted)

const PAUSE_REASON := &"nursery"
const PANEL_TEX := "res://assets/ui/hud_panel.png"

var clock: GameClock
## PlayerState autoload; injectable for tests.
var player_state: Node
var pedigree: RefCounted
var partner: RefCounted
## Breeding modifier to add (&"" = none; GDD modifier items don't exist yet).
var modifier: StringName = &""

var _panel: PanelContainer
var _title: Label
var _pair: Label
var _preview: Label
var _breed: Button
var _list: VBoxContainer
var _eggs: VBoxContainer
var _message: Label


func _ready() -> void:
	layer = 21
	add_to_group(&"nursery_ui")
	if clock == null:
		clock = get_node_or_null("/root/Clock") as GameClock
	if player_state == null:
		player_state = get_node_or_null("/root/PlayerState")
	_build()
	visible = false


func _unhandled_input(event: InputEvent) -> void:
	if visible and event.is_action_pressed(&"cancel"):
		close()
		get_viewport().set_input_as_handled()


func is_open() -> bool:
	return visible


func open() -> void:
	if _panel == null:
		_build()
	if clock and not visible:
		clock.pause(PAUSE_REASON)
	visible = true
	_message.text = ""
	pedigree = null
	partner = null
	if player_state and not player_state.nursery_changed.is_connected(refresh):
		player_state.nursery_changed.connect(refresh)
		player_state.care_changed.connect(refresh)
	refresh()


func close() -> void:
	if not visible:
		return
	visible = false
	if clock:
		clock.resume(PAUSE_REASON)
	if player_state and player_state.nursery_changed.is_connected(refresh):
		player_state.nursery_changed.disconnect(refresh)
		player_state.care_changed.disconnect(refresh)
	closed.emit()


## Monsters that can be picked (owned, starred, not pregnant).
func get_candidates() -> Array:
	return player_state.get_breeding_candidates() if player_state else []


func pick_pedigree(m: RefCounted) -> void:
	if partner == m:
		partner = null
	pedigree = m
	_message.text = ""
	refresh()


func pick_partner(m: RefCounted) -> void:
	if pedigree == m:
		pedigree = null
	partner = m
	_message.text = ""
	refresh()


## Swaps which parent is the Pedigree.
func swap() -> void:
	var t := pedigree
	pedigree = partner
	partner = t
	refresh()


## Why Breed is disabled ("" = it isn't).
func get_block() -> String:
	if player_state == null:
		return "No player"
	if pedigree == null or partner == null:
		return "Pick a Pedigree and a second parent"
	return player_state.get_breed_block(pedigree, partner, modifier)


## One-line description of what the pair would give.
func get_preview_text() -> String:
	if pedigree == null or partner == null:
		return "Pick two monsters with a star."
	var why := get_block()
	if why != "":
		return "Can't breed: %s" % why
	var p: Dictionary = player_state.preview_breeding(pedigree, partner, modifier)
	var sp := SpeciesCatalog.get_default().get_species(p.species_id)
	var name := sp.display_name if sp else String(p.species_id)
	var count := "" if p.count <= 1 else "%d x " % p.count
	var how := "an egg" if p.kind == Incubation.EGG else "a pregnancy"
	if p.count > 1:
		how = "eggs" if p.kind == Incubation.EGG else "a pregnancy"
	return "Gives %s%s (%s): %s, %d day%s." % [count, name, Breeding.SOURCE_NAMES[p.source], how,
		p.days, "" if p.days == 1 else "s"]


func breed_selected() -> bool:
	var r: Dictionary = player_state.breed(pedigree, partner, modifier)
	if not r.ok:
		_message.text = r.reason
		refresh()
		return false
	var inc = r.incubation
	var sp := SpeciesCatalog.get_default().get_species(inc.species_id)
	_message.text = ("%s and %s made %s." % [pedigree.get_display_name(), partner.get_display_name(),
		("an egg" if inc.is_egg() else "a baby on the way")]) + \
		(" (%s)" % sp.display_name if sp else "")
	pedigree = null
	partner = null
	bred.emit(inc)
	refresh()
	return true


func refresh() -> void:
	if _panel == null or player_state == null:
		return
	_title.text = "Nursery  %d/%d" % [player_state.incubations.size(), player_state.get_nursery_slots()]
	var cands := get_candidates()
	if pedigree and not cands.has(pedigree):
		pedigree = null
	if partner and not cands.has(partner):
		partner = null
	_pair.text = "Pedigree: %s    Second parent: %s" % [_short(pedigree), _short(partner)]
	_preview.text = get_preview_text()
	var why := get_block()
	_breed.disabled = why != ""
	_breed.tooltip_text = why
	for c in _list.get_children():
		_list.remove_child(c)
		c.queue_free()
	for m in cands:
		_list.add_child(_candidate_row(m))
	if cands.is_empty():
		_list.add_child(_label("No monster has a star yet (100% bond)."))
	for c in _eggs.get_children():
		_eggs.remove_child(c)
		c.queue_free()
	for inc in player_state.incubations:
		var l := _label(_incubation_text(inc), 140)
		l.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		_eggs.add_child(l)
	if player_state.incubations.is_empty():
		_eggs.add_child(_label("Empty"))


func _incubation_text(inc: RefCounted) -> String:
	var sp := SpeciesCatalog.get_default().get_species(inc.species_id)
	var name := sp.display_name if sp else String(inc.species_id)
	var what := "%s egg" % name if inc.is_egg() else "%s on the way" % name
	if inc.babies.size() > 1:
		what += " x%d" % inc.babies.size()
	if not inc.is_egg():
		var mom = player_state.get_monster(inc.carrier_uid)
		if mom:
			what += " (%s)" % mom.get_display_name()
	if inc.is_ready():
		return "%s: waiting for room" % what
	return "%s: %d day%s" % [what, inc.days_left, "" if inc.days_left == 1 else "s"]


func _short(m: RefCounted) -> String:
	if m == null:
		return "-"
	return "%s (%s %s)" % [m.get_display_name(), "M" if m.gender == Monster.Gender.MALE else "F", m.get_rank()]


func _candidate_row(m: RefCounted) -> HBoxContainer:
	var row := HBoxContainer.new()
	row.add_theme_constant_override(&"separation", 3)
	var sp = m.get_species()
	var tag := ""
	if m == pedigree:
		tag = "  [Pedigree]"
	elif m == partner:
		tag = "  [2nd]"
	var name := _label("%s%s" % [m.get_display_name(), tag], 150)
	row.add_child(name)
	row.add_child(_label("%s %s %s" % [sp.get_family_name() if sp else "?", m.get_rank(),
		"M" if m.gender == Monster.Gender.MALE else "F"], 70))
	var letters: Array = m.get_stat_letters()
	row.add_child(_label(" ".join(letters), 70))
	var pb := _button("Pedigree", pick_pedigree.bind(m))
	pb.disabled = m == pedigree
	row.add_child(pb)
	var sb := _button("2nd parent", pick_partner.bind(m))
	sb.disabled = m == partner
	row.add_child(sb)
	return row


# --- UI construction -----------------------------------------------------------

func _build() -> void:
	var root := Control.new()
	root.name = "Root"
	root.set_anchors_preset(Control.PRESET_FULL_RECT)
	var theme := Theme.new()
	theme.default_font_size = 9
	theme.set_color(&"font_color", &"Label", Color(0.29, 0.18, 0.16))
	root.theme = theme
	add_child(root)
	var dim := ColorRect.new()
	dim.color = Color(0, 0, 0, 0.4)
	dim.set_anchors_preset(Control.PRESET_FULL_RECT)
	root.add_child(dim)
	_panel = PanelContainer.new()
	_panel.name = "Panel"
	_panel.position = Vector2(28, 24)
	_panel.custom_minimum_size = Vector2(584, 290)
	var sb := StyleBoxTexture.new()
	sb.texture = load(PANEL_TEX)
	sb.set_texture_margin_all(6)
	sb.set_content_margin_all(8)
	_panel.add_theme_stylebox_override(&"panel", sb)
	root.add_child(_panel)
	var v := VBoxContainer.new()
	_panel.add_child(v)
	var head := HBoxContainer.new()
	v.add_child(head)
	_title = _label("Nursery")
	_title.add_theme_font_size_override(&"font_size", 11)
	_title.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	head.add_child(_title)
	head.add_child(_button("Swap", swap))
	_breed = _button("Breed", breed_selected)
	head.add_child(_breed)
	head.add_child(_button("Close", close))
	_pair = _label("")
	v.add_child(_pair)
	_preview = _label("")
	v.add_child(_preview)
	var body := HBoxContainer.new()
	body.size_flags_vertical = Control.SIZE_EXPAND_FILL
	v.add_child(body)
	var scroll := ScrollContainer.new()
	scroll.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	scroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	body.add_child(scroll)
	_list = VBoxContainer.new()
	_list.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	scroll.add_child(_list)
	var side := VBoxContainer.new()
	side.custom_minimum_size = Vector2(140, 0)
	body.add_child(side)
	var eh := _label("In the Nursery")
	eh.add_theme_font_size_override(&"font_size", 10)
	side.add_child(eh)
	_eggs = VBoxContainer.new()
	side.add_child(_eggs)
	_message = _label("")
	v.add_child(_message)


func _label(text: String, min_width: float = 0.0) -> Label:
	var l := Label.new()
	l.text = text
	l.custom_minimum_size.x = min_width
	return l


func _button(text: String, cb: Callable) -> Button:
	var b := Button.new()
	b.text = text
	b.focus_mode = Control.FOCUS_NONE
	b.pressed.connect(cb)
	return b
