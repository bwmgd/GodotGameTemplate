class_name MiniGamePlatformAdapter
extends RefCounted
## Optional runtime-only adapter for WeChat/Douyin/TikTok mini-game hosts.
## Discovers /root/MiniGameSDK dynamically so removing addons/godot_mini_game/
## never breaks parsing or execution on Android, iOS, Web, or Desktop builds.

const SafeAreaResolverScript = preload("res://src/platform/safe_area_resolver.gd")
const SDK_NODE_PATH := "MiniGameSDK"


func _get_sdk(tree: SceneTree) -> Node:
	if tree == null or tree.root == null:
		return null
	return tree.root.get_node_or_null(SDK_NODE_PATH)


func is_active(tree: SceneTree) -> bool:
	var sdk: Node = _get_sdk(tree)
	if sdk == null:
		return false
	return bool(sdk.get("is_mini_game"))


func get_ui_safe_insets(tree: SceneTree, viewport_size: Vector2) -> Dictionary:
	var layout: Dictionary = get_ui_layout(tree, viewport_size, SafeAreaResolverScript.CapsuleMode.BELOW)
	if layout.is_empty():
		return {}
	return layout["insets"] as Dictionary


func get_ui_layout(
	tree: SceneTree,
	viewport_size: Vector2,
	capsule_mode: int = SafeAreaResolverScript.CapsuleMode.INLINE,
) -> Dictionary:
	var sdk: Node = _get_sdk(tree)
	if sdk == null or not bool(sdk.get("is_mini_game")):
		return {}

	var window_info: Dictionary = {}
	if sdk.has_method("get_window_info"):
		var raw_win: Variant = sdk.call("get_window_info")
		if raw_win is Dictionary:
			window_info = raw_win as Dictionary
	if window_info.is_empty() and sdk.has_method("get_system_info"):
		var raw_sys: Variant = sdk.call("get_system_info")
		if raw_sys is Dictionary:
			window_info = raw_sys as Dictionary

	var menu_rect: Dictionary = {}
	if sdk.has_method("get_menu_button_rect"):
		var raw_menu: Variant = sdk.call("get_menu_button_rect")
		if raw_menu is Dictionary:
			menu_rect = raw_menu as Dictionary

	return SafeAreaResolverScript.resolve_minigame_layout(window_info, menu_rect, viewport_size, capsule_mode)
