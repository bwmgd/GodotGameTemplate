extends Node3D
## Root 3D scene entry point; wires safe-area layout (including mini-game capsule avoidance).

@onready var safe_margin: MarginContainer = $HUD/SafeArea
var last_safe_layout: Dictionary = {}


func _ready() -> void:
	_apply_safe_area()
	call_deferred("_apply_safe_area")
	get_viewport().size_changed.connect(_apply_safe_area)


func _apply_safe_area() -> void:
	if safe_margin == null:
		return
	last_safe_layout = Platform.apply_safe_area_layout(safe_margin)
	# Optional top-bar hook: when targeting WeChat/Douyin mini-games, forward
	# int(last_safe_layout.get("top_right_cutout", 0)) and
	# int(last_safe_layout.get("top_bar_height", 0)) to your HUD/overlay top bar
	# so utility buttons align inline to the left of the native capsule button.
