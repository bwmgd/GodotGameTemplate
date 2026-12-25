class_name SafeAreaResolver
extends RefCounted
## Pure static math helper converting OS display safe areas and mini-game host
## layout metrics (statusBar, safeArea, capsule menuButtonRect) into Godot UI
## canvas margins and optional inline top-bar avoidance metrics.

enum CapsuleMode { INLINE, BELOW }


static func empty_insets() -> Dictionary:
	return {"top": 0, "bottom": 0, "left": 0, "right": 0}


static func empty_layout() -> Dictionary:
	return {
		"insets": empty_insets(),
		"capsule_rect": Rect2(),
		"top_right_cutout": 0,
		"top_bar_height": 0,
	}


static func resolve_display_insets(
	safe_rect: Rect2i,
	window_size: Vector2i,
	viewport_size: Vector2,
) -> Dictionary:
	if (
		window_size.x <= 0
		or window_size.y <= 0
		or viewport_size.x <= 0.0
		or viewport_size.y <= 0.0
		or safe_rect.size == Vector2i.ZERO
	):
		return empty_insets()
	var scale_x: float = viewport_size.x / float(window_size.x)
	var scale_y: float = viewport_size.y / float(window_size.y)
	return {
		"top": maxi(0, ceili(float(maxi(0, safe_rect.position.y)) * scale_y)),
		"left": maxi(0, ceili(float(maxi(0, safe_rect.position.x)) * scale_x)),
		"right": maxi(0, ceili(float(maxi(0, window_size.x - safe_rect.end.x)) * scale_x)),
		"bottom": maxi(0, ceili(float(maxi(0, window_size.y - safe_rect.end.y)) * scale_y)),
	}


static func resolve_minigame_insets(
	window_info: Dictionary,
	menu_button_rect: Dictionary,
	viewport_size: Vector2,
	capsule_padding_css: float = 8.0,
	fallback_top_ratio: float = 0.11,
) -> Dictionary:
	var layout: Dictionary = resolve_minigame_layout(
		window_info,
		menu_button_rect,
		viewport_size,
		CapsuleMode.BELOW,
		capsule_padding_css,
		fallback_top_ratio,
	)
	return layout["insets"] as Dictionary


static func resolve_minigame_layout(
	window_info: Dictionary,
	menu_button_rect: Dictionary,
	viewport_size: Vector2,
	capsule_mode: int = CapsuleMode.INLINE,
	capsule_padding_css: float = 10.0,
	fallback_top_ratio: float = 0.06,
) -> Dictionary:
	if viewport_size.x <= 0.0 or viewport_size.y <= 0.0:
		return empty_layout()

	var win_w: float = float(window_info.get("windowWidth", 0.0))
	var win_h: float = float(window_info.get("windowHeight", 0.0))
	var dpr: float = maxf(1.0, float(window_info.get("pixelRatio", 1.0)))
	var status_bar: float = maxf(0.0, float(window_info.get("statusBarHeight", 0.0)))

	if win_w <= 0.0 or win_h <= 0.0:
		var fb_top: int = ceili(viewport_size.y * clampf(fallback_top_ratio, 0.0, 0.25))
		var fb_cutout: int = ceili(viewport_size.x * 0.28) if capsule_mode == CapsuleMode.INLINE else 0
		var fb_height: int = 58 if capsule_mode == CapsuleMode.INLINE else 0
		return {
			"insets": {"top": fb_top, "bottom": 0, "left": 0, "right": 0},
			"capsule_rect": Rect2(),
			"top_right_cutout": fb_cutout,
			"top_bar_height": fb_height,
		}

	var safe_top_css: float = status_bar
	var safe_left_css: float = 0.0
	var safe_right_css: float = 0.0
	var safe_bottom_css: float = 0.0

	var safe_raw: Variant = window_info.get("safeArea", {})
	if safe_raw is Dictionary:
		var safe_area: Dictionary = safe_raw as Dictionary
		var sa_top: float = float(safe_area.get("top", 0.0))
		var sa_left: float = float(safe_area.get("left", 0.0))
		var sa_right: float = float(safe_area.get("right", 0.0))
		var sa_bottom: float = float(safe_area.get("bottom", 0.0))
		if (sa_right > win_w + 2.0 or sa_bottom > win_h + 2.0) and dpr > 1.0:
			sa_top /= dpr
			sa_left /= dpr
			sa_right /= dpr
			sa_bottom /= dpr
		safe_top_css = maxf(safe_top_css, maxf(0.0, sa_top))
		safe_left_css = maxf(0.0, sa_left)
		if sa_right > 0.0:
			safe_right_css = maxf(0.0, win_w - sa_right)
		if sa_bottom > 0.0:
			safe_bottom_css = maxf(0.0, win_h - sa_bottom)

	var menu_left_css: float = float(menu_button_rect.get("left", 0.0))
	var menu_top_css: float = float(menu_button_rect.get("top", 0.0))
	var menu_width_css: float = float(menu_button_rect.get("width", 0.0))
	var menu_height_css: float = float(menu_button_rect.get("height", 0.0))
	var menu_right_css: float = float(menu_button_rect.get("right", 0.0))
	var menu_bottom_css: float = float(menu_button_rect.get("bottom", 0.0))

	if menu_bottom_css <= 0.0 and menu_height_css > 0.0:
		menu_bottom_css = menu_top_css + menu_height_css
	if menu_right_css <= 0.0 and menu_left_css > 0.0 and menu_width_css > 0.0:
		menu_right_css = menu_left_css + menu_width_css
	if menu_left_css <= 0.0 and menu_right_css > 0.0 and menu_width_css > 0.0:
		menu_left_css = maxf(0.0, menu_right_css - menu_width_css)

	if (menu_right_css > win_w + 2.0 or menu_bottom_css > win_h + 2.0) and dpr > 1.0:
		menu_left_css /= dpr
		menu_top_css /= dpr
		menu_width_css /= dpr
		menu_height_css /= dpr
		menu_right_css /= dpr
		menu_bottom_css /= dpr

	if menu_width_css <= 0.0 and menu_right_css > menu_left_css:
		menu_width_css = menu_right_css - menu_left_css
	if menu_height_css <= 0.0 and menu_bottom_css > menu_top_css:
		menu_height_css = menu_bottom_css - menu_top_css

	var scale_x: float = viewport_size.x / win_w
	var scale_y: float = viewport_size.y / win_h

	var capsule_rect_ui := Rect2()
	if menu_width_css > 0.0 and menu_height_css > 0.0:
		capsule_rect_ui = Rect2(
			menu_left_css * scale_x,
			menu_top_css * scale_y,
			menu_width_css * scale_x,
			menu_height_css * scale_y,
		)

	var top_right_cutout: int = 0
	var top_bar_height: int = 0

	if capsule_mode == CapsuleMode.INLINE:
		if menu_top_css > 0.0:
			safe_top_css = maxf(safe_top_css, menu_top_css)
		if menu_left_css > 0.0:
			top_right_cutout = maxi(0, ceili((win_w - menu_left_css + maxf(0.0, capsule_padding_css)) * scale_x))
		else:
			top_right_cutout = ceili(viewport_size.x * 0.28)
		if menu_height_css > 0.0:
			top_bar_height = maxi(48, ceili(menu_height_css * scale_y))
		else:
			top_bar_height = 58
		top_right_cutout = mini(top_right_cutout, ceili(viewport_size.x * 0.45))
	else:
		if menu_bottom_css > 0.0:
			safe_top_css = maxf(safe_top_css, menu_bottom_css + maxf(0.0, capsule_padding_css))

	var top_ui: int = maxi(0, ceili(safe_top_css * scale_y))
	if top_ui == 0:
		top_ui = ceili(viewport_size.y * clampf(fallback_top_ratio, 0.0, 0.25))

	var max_top: int = ceili(viewport_size.y * 0.25)
	var max_bottom: int = ceili(viewport_size.y * 0.20)
	var max_side: int = ceili(viewport_size.x * 0.20)

	return {
		"insets": {
			"top": mini(top_ui, max_top),
			"bottom": mini(maxi(0, ceili(safe_bottom_css * scale_y)), max_bottom),
			"left": mini(maxi(0, ceili(safe_left_css * scale_x)), max_side),
			"right": mini(maxi(0, ceili(safe_right_css * scale_x)), max_side),
		},
		"capsule_rect": capsule_rect_ui,
		"top_right_cutout": top_right_cutout,
		"top_bar_height": top_bar_height,
	}


static func merge_insets(a: Dictionary, b: Dictionary) -> Dictionary:
	return {
		"top": maxi(int(a.get("top", 0)), int(b.get("top", 0))),
		"bottom": maxi(int(a.get("bottom", 0)), int(b.get("bottom", 0))),
		"left": maxi(int(a.get("left", 0)), int(b.get("left", 0))),
		"right": maxi(int(a.get("right", 0)), int(b.get("right", 0))),
	}


static func apply_to_margin_container(
	margin_container: MarginContainer,
	insets: Dictionary,
	base_left: int = 0,
	base_top: int = 0,
	base_right: int = 0,
	base_bottom: int = 0,
	align_top_exact: bool = false,
) -> Dictionary:
	var inset_top: int = maxi(0, int(insets.get("top", 0)))
	var final_top: int = maxi(base_top, inset_top) if (align_top_exact and inset_top > 0) else (base_top + inset_top)
	var applied := {
		"left": base_left + maxi(0, int(insets.get("left", 0))),
		"top": final_top,
		"right": base_right + maxi(0, int(insets.get("right", 0))),
		"bottom": base_bottom + maxi(0, int(insets.get("bottom", 0))),
	}
	if margin_container != null:
		margin_container.add_theme_constant_override("margin_left", int(applied["left"]))
		margin_container.add_theme_constant_override("margin_top", int(applied["top"]))
		margin_container.add_theme_constant_override("margin_right", int(applied["right"]))
		margin_container.add_theme_constant_override("margin_bottom", int(applied["bottom"]))
	return applied
