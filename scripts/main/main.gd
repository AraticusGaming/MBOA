extends Node2D
## Root of the game scene (scenes/main/main.tscn). Hands over to SaveManager
## once the farm and UIs exist, so a New Game / Continue picked on the title
## screen is applied (fresh farm or loaded slot). Loading main.tscn directly
## (tests, the editor's Play Scene) just runs with the current state.

func _ready() -> void:
	var sm := get_node_or_null("/root/SaveManager")
	if sm and sm.has_method(&"on_main_ready"):
		sm.on_main_ready.call_deferred()
