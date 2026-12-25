extends Node
## Platform abstraction autoload isolating Android, iOS, Web, and Desktop differences.

signal back_requested
signal app_paused
signal app_resumed

const SafeAreaResolverScript = preload("res://src/platform/safe_area_resolver.gd")
const MiniGameAdapterScript = preload("res://src/platform/minigame_platform_adapter.gd")
const SAVE_DIR := "user://saves/"

var _is_app_paused: bool = false
var _minigame_adapter := MiniGameAdapterScript.new()
var _safe_area_providers: Array[Callable] = []


func _ready() -> void:
	DirAccess.make_dir_recursive_absolute(SAVE_DIR)


func _notification(what: int) -> void:
	match what:
		NOTIFICATION_WM_GO_BACK_REQUEST:
			back_requested.emit()
		NOTIFICATION_APPLICATION_PAUSED:
			_emit_app_paused()
		NOTIFICATION_APPLICATION_RESUMED:
			_emit_app_resumed()
		NOTIFICATION_APPLICATION_FOCUS_OUT:
			if OS.has_feature("android") or OS.has_feature("ios"):
				_emit_app_paused()
		NOTIFICATION_APPLICATION_FOCUS_IN:
			if OS.has_feature("android") or OS.has_feature("ios"):
				_emit_app_resumed()


func _emit_app_paused() -> void:
	if _is_app_paused:
		return
	_is_app_paused = true
	app_paused.emit()


func _emit_app_resumed() -> void:
	if not _is_app_paused:
		return
	_is_app_paused = false
	app_resumed.emit()


func is_mini_game(tree_override: SceneTree = null) -> bool:
	var tree: SceneTree = tree_override if tree_override != null else (get_tree() if is_inside_tree() else null)
	return _minigame_adapter.is_active(tree)


func register_safe_area_provider(provider: Callable) -> void:
	if provider.is_valid() and not _safe_area_providers.has(provider):
		_safe_area_providers.append(provider)


func clear_safe_area_providers() -> void:
	_safe_area_providers.clear()


func get_ui_safe_insets(viewport: Viewport) -> Dictionary:
	return get_ui_safe_layout(viewport, SafeAreaResolverScript.CapsuleMode.BELOW)["insets"] as Dictionary


func get_ui_safe_layout(
	viewport: Viewport,
	capsule_mode: int = SafeAreaResolverScript.CapsuleMode.INLINE,
) -> Dictionary:
	if viewport == null:
		return SafeAreaResolverScript.empty_layout()
	var vp_size: Vector2 = viewport.get_visible_rect().size
	var insets: Dictionary = SafeAreaResolverScript.resolve_display_insets(
		get_safe_area(),
		DisplayServer.window_get_size(),
		vp_size,
	)
	var tree: SceneTree = get_tree() if is_inside_tree() else (viewport.get_tree() if viewport.is_inside_tree() else null)
	var mg_layout: Dictionary = _minigame_adapter.get_ui_layout(tree, vp_size, capsule_mode)
	var capsule_rect := Rect2()
	var top_right_cutout: int = 0
	var top_bar_height: int = 0
	if not mg_layout.is_empty():
		insets = SafeAreaResolverScript.merge_insets(insets, mg_layout.get("insets", {}) as Dictionary)
		capsule_rect = mg_layout.get("capsule_rect", Rect2()) as Rect2
		top_right_cutout = int(mg_layout.get("top_right_cutout", 0))
		top_bar_height = int(mg_layout.get("top_bar_height", 0))
	for provider: Callable in _safe_area_providers:
		if not provider.is_valid():
			continue
		var extra: Variant = provider.call(vp_size)
		if extra is Dictionary and not (extra as Dictionary).is_empty():
			var extra_dict := extra as Dictionary
			if extra_dict.has("insets") and extra_dict["insets"] is Dictionary:
				insets = SafeAreaResolverScript.merge_insets(insets, extra_dict["insets"] as Dictionary)
				top_right_cutout = maxi(top_right_cutout, int(extra_dict.get("top_right_cutout", 0)))
				top_bar_height = maxi(top_bar_height, int(extra_dict.get("top_bar_height", 0)))
			else:
				insets = SafeAreaResolverScript.merge_insets(insets, extra_dict)
	return {
		"insets": insets,
		"capsule_rect": capsule_rect,
		"top_right_cutout": top_right_cutout,
		"top_bar_height": top_bar_height,
	}


func apply_safe_area_margins(
	margin_container: MarginContainer,
	base_left: int = 0,
	base_top: int = 0,
	base_right: int = 0,
	base_bottom: int = 0,
) -> Dictionary:
	if margin_container == null:
		return SafeAreaResolverScript.empty_insets()
	var insets: Dictionary = get_ui_safe_insets(margin_container.get_viewport())
	return SafeAreaResolverScript.apply_to_margin_container(
		margin_container,
		insets,
		base_left,
		base_top,
		base_right,
		base_bottom,
	)


func apply_safe_area_layout(
	margin_container: MarginContainer,
	base_left: int = 0,
	base_top: int = 0,
	base_right: int = 0,
	base_bottom: int = 0,
	capsule_mode: int = SafeAreaResolverScript.CapsuleMode.INLINE,
) -> Dictionary:
	if margin_container == null:
		return SafeAreaResolverScript.empty_layout()
	var layout: Dictionary = get_ui_safe_layout(margin_container.get_viewport(), capsule_mode)
	var align_top_exact: bool = (capsule_mode == SafeAreaResolverScript.CapsuleMode.INLINE and int(layout["top_right_cutout"]) > 0)
	var applied: Dictionary = SafeAreaResolverScript.apply_to_margin_container(
		margin_container,
		layout["insets"] as Dictionary,
		base_left,
		base_top,
		base_right,
		base_bottom,
		align_top_exact,
	)
	layout["applied"] = applied
	return layout


func get_platform_tag() -> String:
	if is_mini_game():
		return "minigame"
	if OS.has_feature("android"):
		return "android"
	if OS.has_feature("ios"):
		return "ios"
	if OS.has_feature("web"):
		return "web"
	if OS.has_feature("windows"):
		return "windows"
	if OS.has_feature("macos"):
		return "macos"
	return "linux"


func save_data(key: String, data: Dictionary) -> bool:
	DirAccess.make_dir_recursive_absolute(SAVE_DIR)
	var clean_key: String = key.validate_filename()
	var final_path: String = SAVE_DIR + clean_key + ".json"
	var tmp_path: String = final_path + ".tmp"
	var file := FileAccess.open(tmp_path, FileAccess.WRITE)
	if file == null:
		push_error("Platform.save_data failed to open %s" % tmp_path)
		return false
	file.store_string(JSON.stringify(data, "\t"))
	file.close()
	var err: Error = DirAccess.rename_absolute(
		ProjectSettings.globalize_path(tmp_path),
		ProjectSettings.globalize_path(final_path)
	)
	if err != OK:
		# Fallback if atomic rename fails on a restricted filesystem (e.g. Web IndexedDB).
		var direct := FileAccess.open(final_path, FileAccess.WRITE)
		if direct == null:
			return false
		direct.store_string(JSON.stringify(data, "\t"))
		direct.close()
	return true


func load_data(key: String) -> Dictionary:
	var clean_key: String = key.validate_filename()
	var path: String = SAVE_DIR + clean_key + ".json"
	if not FileAccess.file_exists(path):
		return {}
	var text: String = FileAccess.get_file_as_string(path)
	var parsed: Variant = JSON.parse_string(text)
	if parsed is Dictionary:
		return parsed
	push_warning("Platform.load_data invalid JSON in %s" % path)
	return {}


func get_safe_area() -> Rect2i:
	return DisplayServer.get_display_safe_area()


func vibrate(duration_ms: int = 30) -> void:
	if OS.has_feature("android") or OS.has_feature("ios"):
		Input.vibrate_handheld(duration_ms)


func share_text(text: String) -> bool:
	# Adaptation slot: wire native Android/iOS share plugin, Web Share API, or
	# optional WeChat/Douyin MiniGameSDK share API here.
	if OS.has_feature("web"):
		DisplayServer.clipboard_set(text)
		return true
	DisplayServer.clipboard_set(text)
	return false


func show_ad(_placement: String) -> bool:
	# Adaptation slot: integrate mobile ad SDK or optional MiniGameSDK rewarded/interstitial ads.
	return false


func purchase(_product_id: String) -> bool:
	# Adaptation slot: integrate Google Play Billing / StoreKit / Steamworks / optional MiniGameSDK IAP.
	return false
