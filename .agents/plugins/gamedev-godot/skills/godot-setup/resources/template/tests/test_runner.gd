# res://tests/test_runner.gd
# Run: godot --headless --path game --script res://tests/test_runner.gd
# Filter: godot --headless --path game --script res://tests/test_runner.gd -- --filter=<substring>
# Auto-discovers res://tests/**/test_*.gd (excluding test_runner.gd and res://tests/capture/*).
# Each discovered script should extend RefCounted (or Object/Node) and implement either:
#   - `func run(runner: Object) -> void` (calling runner.call("assert_true", ...) / assert_eq)
#   - or one or more `func test_*() -> bool|void` methods.
extends SceneTree

const SafeAreaResolverScript = preload("res://src/platform/safe_area_resolver.gd")
const MiniGameAdapterScript = preload("res://src/platform/minigame_platform_adapter.gd")

const CORE_TESTS: Array[String] = [
	"test_platform_save_load",
	"test_platform_lifecycle_signals",
	"test_safe_area_resolver_and_minigame_adapter",
	"test_audio_buses_loaded",
	"test_main_scene_loads",
]

var passed: int = 0
var failed: int = 0


func _initialize() -> void:
	var filter_text: String = _parse_filter_arg()
	var ran_any: int = 0

	for test_name: String in CORE_TESTS:
		if not filter_text.is_empty() and not test_name.contains(filter_text):
			continue
		ran_any += 1
		if call(test_name) != true:
			failed += 1
			push_error("FAIL %s: did not finish cleanly" % test_name)

	var discovered: Array[String] = _discover_test_scripts("res://tests")
	for script_path: String in discovered:
		if not filter_text.is_empty() and not script_path.contains(filter_text):
			continue
		ran_any += 1
		_run_discovered_script(script_path)

	if not filter_text.is_empty() and ran_any == 0:
		failed += 1
		push_error("FAIL filter '%s' matched zero tests" % filter_text)

	print("Results: %d passed, %d failed" % [passed, failed])
	quit(1 if failed > 0 else 0)


func _parse_filter_arg() -> String:
	for raw: String in OS.get_cmdline_user_args():
		if raw.begins_with("--filter="):
			return raw.substr(9).strip_edges()
	return ""


func _discover_test_scripts(dir_path: String) -> Array[String]:
	var results: Array[String] = []
	var dir := DirAccess.open(dir_path)
	if dir == null:
		return results
	dir.list_dir_begin()
	var entry: String = dir.get_next()
	while not entry.is_empty():
		if not entry.begins_with("."):
			var full_path: String = dir_path.path_join(entry)
			if dir.current_is_dir():
				if full_path != "res://tests/capture":
					results.append_array(_discover_test_scripts(full_path))
			elif entry.begins_with("test_") and entry.ends_with(".gd") and full_path != "res://tests/test_runner.gd":
				results.append(full_path)
		entry = dir.get_next()
	dir.list_dir_end()
	results.sort()
	return results


func _run_discovered_script(script_path: String) -> void:
	var loaded: Resource = load(script_path)
	if loaded == null or not (loaded is GDScript):
		failed += 1
		push_error("FAIL %s: failed to load GDScript" % script_path)
		return
	var gd := loaded as GDScript
	if gd.get_instance_base_type() == "SceneTree":
		return
	var instance: Variant = gd.new()
	if instance == null or not (instance is Object):
		failed += 1
		push_error("FAIL %s: failed to instantiate" % script_path)
		return
	var obj := instance as Object
	if obj.has_method("run"):
		obj.call("run", self)
	else:
		var test_methods: Array[String] = []
		for method_info: Dictionary in obj.get_method_list():
			var mname: String = str(method_info.get("name", ""))
			if mname.begins_with("test_"):
				test_methods.append(mname)
		test_methods.sort()
		if test_methods.is_empty():
			failed += 1
			push_error("FAIL %s: no run(runner) or test_*() methods found" % script_path)
		else:
			for mname: String in test_methods:
				var res: Variant = obj.call(mname)
				if res is bool and not bool(res):
					failed += 1
					push_error("FAIL %s.%s returned false" % [script_path, mname])
	if obj is Node:
		(obj as Node).free()


func assert_true(cond: bool, label: String) -> void:
	if cond:
		passed += 1
	else:
		failed += 1
		push_error("FAIL %s" % label)


func assert_eq(actual: Variant, expected: Variant, label: String) -> void:
	if actual == expected:
		passed += 1
	else:
		failed += 1
		push_error("FAIL %s: expected %s, got %s" % [label, str(expected), str(actual)])


func test_platform_save_load() -> bool:
	var platform: Node = root.get_node_or_null("Platform")
	assert_true(platform != null, "Platform autoload attached to root")
	if platform == null:
		return true
	var sample := {"score": 42, "level": 2}
	assert_true(platform.call("save_data", "smoke_test", sample) == true, "platform save_data")
	var loaded: Dictionary = platform.call("load_data", "smoke_test")
	assert_eq(int(loaded.get("score", -1)), 42, "platform load_data score")
	return true


func test_platform_lifecycle_signals() -> bool:
	var platform: Node = root.get_node_or_null("Platform")
	assert_true(platform != null, "Platform autoload available for lifecycle")
	if platform == null:
		return true
	var counts := {"back": 0, "paused": 0, "resumed": 0}
	var on_back := func() -> void: counts["back"] = int(counts["back"]) + 1
	var on_paused := func() -> void: counts["paused"] = int(counts["paused"]) + 1
	var on_resumed := func() -> void: counts["resumed"] = int(counts["resumed"]) + 1
	platform.connect("back_requested", on_back)
	platform.connect("app_paused", on_paused)
	platform.connect("app_resumed", on_resumed)

	platform.notification(Node.NOTIFICATION_WM_GO_BACK_REQUEST)
	platform.notification(Node.NOTIFICATION_APPLICATION_PAUSED)
	platform.notification(Node.NOTIFICATION_APPLICATION_PAUSED)
	platform.notification(Node.NOTIFICATION_APPLICATION_RESUMED)

	assert_eq(int(counts["back"]), 1, "platform back_requested emitted once")
	assert_eq(int(counts["paused"]), 1, "platform app_paused deduplicated")
	assert_eq(int(counts["resumed"]), 1, "platform app_resumed emitted once")

	platform.disconnect("back_requested", on_back)
	platform.disconnect("app_paused", on_paused)
	platform.disconnect("app_resumed", on_resumed)
	return true


func test_safe_area_resolver_and_minigame_adapter() -> bool:
	var zero: Dictionary = SafeAreaResolverScript.resolve_display_insets(
		Rect2i(0, 0, 0, 0), Vector2i(1080, 2340), Vector2(720, 1560)
	)
	assert_eq(int(zero["top"]), 0, "zero safe rect top == 0")
	assert_eq(int(zero["bottom"]), 0, "zero safe rect bottom == 0")

	var android: Dictionary = SafeAreaResolverScript.resolve_display_insets(
		Rect2i(0, 96, 1080, 2172), Vector2i(1080, 2340), Vector2(720, 1560)
	)
	assert_eq(int(android["top"]), 64, "android notch scales to 64 UI px")
	assert_eq(int(android["bottom"]), 48, "android gesture bar scales to 48 UI px")

	var win_info := {
		"windowWidth": 393,
		"windowHeight": 852,
		"pixelRatio": 3,
		"statusBarHeight": 47,
		"safeArea": {"top": 47, "bottom": 818, "left": 0, "right": 393},
	}
	var menu_rect := {"top": 51, "bottom": 83, "left": 296, "right": 383, "width": 87, "height": 32}

	var inline_layout: Dictionary = SafeAreaResolverScript.resolve_minigame_layout(
		win_info, menu_rect, Vector2(720, 1560), SafeAreaResolverScript.CapsuleMode.INLINE
	)
	var inline_insets: Dictionary = inline_layout["insets"] as Dictionary
	var expected_inline_top: int = ceili(51.0 * (1560.0 / 852.0))
	var expected_cutout: int = ceili((393.0 - 296.0 + 10.0) * (720.0 / 393.0))
	var expected_bar_h: int = maxi(48, ceili(32.0 * (1560.0 / 852.0)))
	assert_eq(int(inline_insets["top"]), expected_inline_top, "INLINE aligns top to menuButton.top")
	assert_eq(int(inline_layout["top_right_cutout"]), expected_cutout, "INLINE computes top_right_cutout")
	assert_eq(int(inline_layout["top_bar_height"]), expected_bar_h, "INLINE computes top_bar_height")
	assert_true((inline_layout["capsule_rect"] as Rect2).size.x > 0.0, "INLINE populates capsule_rect")

	var mc_inline := MarginContainer.new()
	var applied_inline: Dictionary = SafeAreaResolverScript.apply_to_margin_container(
		mc_inline, inline_insets, 16, 12, 16, 16, true
	)
	assert_eq(int(applied_inline["top"]), expected_inline_top, "align_top_exact avoids double-adding base_top")
	mc_inline.free()

	var below_insets: Dictionary = SafeAreaResolverScript.resolve_minigame_insets(
		win_info, menu_rect, Vector2(720, 1560)
	)
	var expected_below_top: int = ceili((83.0 + 8.0) * (1560.0 / 852.0))
	var expected_below_bottom: int = ceili((852.0 - 818.0) * (1560.0 / 852.0))
	assert_eq(int(below_insets["top"]), expected_below_top, "BELOW clears capsule bottom")
	assert_eq(int(below_insets["bottom"]), expected_below_bottom, "BELOW keeps bottom safe inset")

	var win_info_phys := {
		"windowWidth": 393,
		"windowHeight": 852,
		"pixelRatio": 3,
		"statusBarHeight": 47,
		"safeArea": {"top": 141, "bottom": 2454, "left": 0, "right": 1179},
	}
	var menu_rect_phys := {"top": 153, "bottom": 249, "left": 888, "right": 1149, "width": 261, "height": 96}
	var phys_insets: Dictionary = SafeAreaResolverScript.resolve_minigame_insets(
		win_info_phys, menu_rect_phys, Vector2(720, 1560)
	)
	assert_eq(int(phys_insets["top"]), expected_below_top, "physical pixel menuButton normalizes by pixelRatio")
	assert_eq(int(phys_insets["bottom"]), expected_below_bottom, "physical pixel safeArea normalizes by pixelRatio")

	var empty_insets: Dictionary = SafeAreaResolverScript.resolve_minigame_insets({}, {}, Vector2(720, 1560))
	assert_eq(int(empty_insets["top"]), ceili(1560.0 * 0.11), "empty host info uses fallback_top_ratio")

	var extreme: Dictionary = SafeAreaResolverScript.resolve_minigame_insets(
		{"windowWidth": 400, "windowHeight": 800, "safeArea": {"top": 350, "bottom": 400, "left": 180, "right": 200}},
		{"bottom": 400},
		Vector2(720, 1560),
	)
	assert_eq(int(extreme["top"]), ceili(1560.0 * 0.25), "top inset clamped to 25%")
	assert_eq(int(extreme["bottom"]), ceili(1560.0 * 0.20), "bottom inset clamped to 20%")
	assert_eq(int(extreme["left"]), ceili(720.0 * 0.20), "left inset clamped to 20%")
	assert_eq(int(extreme["right"]), ceili(720.0 * 0.20), "right inset clamped to 20%")

	var adapter := MiniGameAdapterScript.new()
	assert_eq(adapter.is_active(self), false, "MiniGamePlatformAdapter inactive without MiniGameSDK")
	assert_true(adapter.get_ui_layout(self, Vector2(720, 1560)).is_empty(), "inactive adapter returns empty layout")

	var platform: Node = root.get_node_or_null("Platform")
	assert_true(platform != null, "Platform autoload available for safe-area tests")
	if platform == null:
		return true
	assert_eq(platform.call("is_mini_game", self), false, "Platform.is_mini_game false in headless Godot")

	platform.call("clear_safe_area_providers")
	platform.call("register_safe_area_provider", func(_vp_size: Vector2) -> Dictionary:
		return {"top": 120, "bottom": 40, "left": 0, "right": 0}
	)
	platform.call("register_safe_area_provider", func(_vp_size: Vector2) -> Dictionary:
		return {
			"insets": {"top": 150, "bottom": 20, "left": 8, "right": 0},
			"top_right_cutout": 180,
			"top_bar_height": 58,
		}
	)
	var mc_plat := MarginContainer.new()
	var plat_layout: Dictionary = platform.call("get_ui_safe_layout", root)
	var plat_applied: Dictionary = SafeAreaResolverScript.apply_to_margin_container(
		mc_plat, plat_layout["insets"] as Dictionary, 16, 12, 16, 16, true
	)
	assert_true(int(plat_applied["top"]) >= 150, "provider merges full layout top inset")
	assert_true(int(plat_applied["bottom"]) >= 56, "provider merges plain inset bottom + base")
	assert_eq(int(plat_layout["top_right_cutout"]), 180, "provider merges top_right_cutout")
	assert_eq(int(plat_layout["top_bar_height"]), 58, "provider merges top_bar_height")
	assert_eq(mc_plat.get_theme_constant("margin_top"), int(plat_applied["top"]), "MarginContainer receives margin_top")
	mc_plat.free()
	platform.call("clear_safe_area_providers")
	return true


func test_audio_buses_loaded() -> bool:
	assert_eq(AudioServer.get_bus_index("Master"), 0, "Master audio bus at index 0")
	assert_true(AudioServer.get_bus_index("Music") >= 1, "Music audio bus present")
	assert_true(AudioServer.get_bus_index("SFX") >= 1, "SFX audio bus present")
	return true


func test_main_scene_loads() -> bool:
	var packed: PackedScene = load("res://scenes/main.tscn")
	assert_true(packed != null, "main.tscn loads")
	return true
