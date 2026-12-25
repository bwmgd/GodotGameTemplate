# res://tests/capture/capture_runner.gd
# Run WINDOWED (not --headless):
#   godot --path game -s res://tests/capture/capture_runner.gd -- --scene=res://scenes/main.tscn --frames=120 --inputs=res://tests/capture/inputs.json --out=production/qa/evidence/T-001
# Always pass a .json file path to --inputs (avoid inline JSON strings on Windows PowerShell).
# Supported inputs.json entries:
#   {"frame": 10, "action": "primary_action", "pressed": true, "strength": 1.0}
#   {"frame": 20, "tap": [0.5, 0.72]}                          # normalized [0..1] auto-release on frame+1
#   {"frame": 25, "click": [360, 920], "button": 1, "touch": false}
#   {"frame": 30, "capture": "hud.png"}                        # mid-run multi-state capture
extends SceneTree

var _pending_releases: Array[Dictionary] = []


func _initialize() -> void:
	var opts: Dictionary = _parse_user_args()
	var scene_path: String = opts.get("scene", "res://scenes/main.tscn")
	var frames: int = maxi(2, int(opts.get("frames", "60")))
	var out_dir: String = opts.get("out", "production/qa/evidence/capture")
	var inputs_spec: String = opts.get("inputs", "")
	var no_final_shot: bool = str(opts.get("no-final-shot", "false")).to_lower() == "true"

	var packed: Resource = load(scene_path)
	if packed == null or not (packed is PackedScene):
		push_error("Capture failed: cannot load scene %s" % scene_path)
		quit(1)
		return

	var instance: Node = (packed as PackedScene).instantiate()
	root.add_child(instance)

	var scheduled: Array = _load_inputs(inputs_spec)
	var saved_final_explicitly: bool = false
	for f: int in range(frames):
		_flush_pending_releases(f)
		_dispatch_inputs_for_frame(f, scheduled)
		await process_frame
		for name: String in _captures_for_frame(f, scheduled):
			if name == "screenshot.png" and f == frames - 1:
				saved_final_explicitly = true
			if not _save_viewport_png(out_dir, name):
				quit(1)
				return

	if not no_final_shot and not saved_final_explicitly:
		if not _save_viewport_png(out_dir, "screenshot.png"):
			quit(1)
			return

	quit(0)


func _save_viewport_png(out_dir: String, file_name: String) -> bool:
	var safe_name: String = file_name.get_file().strip_edges()
	if safe_name.is_empty():
		safe_name = "screenshot.png"
	if not safe_name.to_lower().ends_with(".png"):
		safe_name += ".png"
	DirAccess.make_dir_recursive_absolute(out_dir)
	var out_file: String = out_dir.path_join(safe_name)
	var tex: Texture2D = root.get_texture()
	if tex == null:
		push_error("Capture failed: viewport texture is null (did you pass --headless?)")
		return false
	var img: Image = tex.get_image()
	var err: Error = img.save_png(out_file)
	if err != OK:
		push_error("Capture failed: save_png error %d at %s" % [err, out_file])
		return false
	print("CAPTURED: %s" % out_file)
	return true


func _parse_user_args() -> Dictionary:
	var out: Dictionary = {}
	for raw: String in OS.get_cmdline_user_args():
		if raw.begins_with("--") and "=" in raw:
			var parts: PackedStringArray = raw.substr(2).split("=", true, 1)
			out[parts[0]] = parts[1]
	return out


func _load_inputs(spec: String) -> Array:
	if spec.is_empty():
		return []
	var text: String = spec
	if FileAccess.file_exists(spec):
		text = FileAccess.get_file_as_string(spec)
	var parsed: Variant = JSON.parse_string(text)
	return parsed if parsed is Array else []


func _captures_for_frame(frame_idx: int, scheduled: Array) -> Array[String]:
	var names: Array[String] = []
	for item: Variant in scheduled:
		if not (item is Dictionary):
			continue
		var d := item as Dictionary
		if int(d.get("frame", -1)) == frame_idx and d.has("capture"):
			names.append(str(d["capture"]))
	return names


func _resolve_pointer_pos(raw_coords: Array, item: Dictionary) -> Vector2:
	var x: float = float(raw_coords[0]) if raw_coords.size() > 0 else 0.0
	var y: float = float(raw_coords[1]) if raw_coords.size() > 1 else 0.0
	var is_norm: bool = false
	if item.has("normalized"):
		is_norm = bool(item["normalized"])
	elif x >= 0.0 and x <= 1.0 and y >= 0.0 and y <= 1.0:
		is_norm = true
	if is_norm:
		var vp_size: Vector2 = root.get_visible_rect().size
		return Vector2(x * vp_size.x, y * vp_size.y)
	return Vector2(x, y)


func _emit_pointer_event(pos: Vector2, pressed: bool, button_idx: int, emit_touch: bool) -> void:
	var mb := InputEventMouseButton.new()
	mb.position = pos
	mb.global_position = pos
	mb.button_index = button_idx as MouseButton
	mb.pressed = pressed
	Input.parse_input_event(mb)
	if emit_touch:
		var touch := InputEventScreenTouch.new()
		touch.index = 0
		touch.position = pos
		touch.pressed = pressed
		Input.parse_input_event(touch)


func _flush_pending_releases(frame_idx: int) -> void:
	var keep: Array[Dictionary] = []
	for pending: Dictionary in _pending_releases:
		if int(pending["frame"]) <= frame_idx:
			_emit_pointer_event(
				pending["pos"] as Vector2,
				false,
				int(pending["button"]),
				bool(pending["touch"]),
			)
		else:
			keep.append(pending)
	_pending_releases = keep


func _dispatch_inputs_for_frame(frame_idx: int, scheduled: Array) -> void:
	for item: Variant in scheduled:
		if not (item is Dictionary):
			continue
		var d := item as Dictionary
		if int(d.get("frame", -1)) != frame_idx:
			continue
		if d.has("action"):
			var ev := InputEventAction.new()
			ev.action = StringName(str(d["action"]))
			ev.pressed = bool(d.get("pressed", true))
			ev.strength = float(d.get("strength", 1.0))
			Input.parse_input_event(ev)
		if d.has("tap") or d.has("click"):
			var raw_pos: Variant = d.get("tap", d.get("click"))
			if raw_pos is Array:
				var pos: Vector2 = _resolve_pointer_pos(raw_pos as Array, d)
				var button_idx: int = int(d.get("button", MOUSE_BUTTON_LEFT))
				var emit_touch: bool = bool(d.get("touch", d.has("tap")))
				var has_explicit_pressed: bool = d.has("pressed")
				var pressed: bool = bool(d.get("pressed", true))
				_emit_pointer_event(pos, pressed, button_idx, emit_touch)
				if pressed and not has_explicit_pressed:
					_pending_releases.append({
						"frame": frame_idx + 1,
						"pos": pos,
						"button": button_idx,
						"touch": emit_touch,
					})
