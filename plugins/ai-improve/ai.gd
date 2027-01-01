extends Node

## Sends a picture and a prompt to an image service the user holds a key for. Pawlette's "script"
## plugins are a Node with start(picture, params, folder), cancel() and done(image, error).

signal done(image: Image, error: String)

const SETTINGS := "user://ai_image.cfg"  # the keys: on this device only, never in a drawing
const PROVIDERS := {"gemini": "Google Gemini", "openai": "OpenAI"}
const COMPANY := {"gemini": "Google", "openai": "OpenAI"}
const LONGEST := 2048  # px of the side sent
const SAFETY_OFF := [  # Gemini's adjustable filters at their loosest; its fixed ones still apply
	{"category": "HARM_CATEGORY_SEXUALLY_EXPLICIT", "threshold": "OFF"},
	{"category": "HARM_CATEGORY_HARASSMENT", "threshold": "OFF"},
	{"category": "HARM_CATEGORY_HATE_SPEECH", "threshold": "OFF"},
	{"category": "HARM_CATEGORY_DANGEROUS_CONTENT", "threshold": "OFF"},
	{"category": "HARM_CATEGORY_CIVIC_INTEGRITY", "threshold": "OFF"}]

var _http: HTTPRequest
var _provider := ""
var _cancelled := false


## What the user set, kept between sessions.
class Kept:
	static func read(key: String, fallback: String) -> String:
		var cfg := ConfigFile.new()
		return str(cfg.get_value("ai", key, fallback)) if cfg.load(SETTINGS) == OK else fallback

	static func write(values: Dictionary) -> void:
		var cfg := ConfigFile.new()
		cfg.load(SETTINGS)
		for key: String in values:
			cfg.set_value("ai", key, values[key])
		cfg.save(SETTINGS)


## Whether an action can run without asking: a service, model and key are kept.
func ready_to_run() -> bool:
	var provider := Kept.read("provider", "gemini")
	return Kept.read("model:" + provider, "") != "" and Kept.read("key:" + provider, "") != ""


func setup(manifest: Dictionary, ui_scale: float) -> Control:
	var panel := Setup.new()
	panel.manifest = manifest
	panel.ui = ui_scale
	return panel


func start(picture: Image, params: Dictionary, _folder: String) -> void:
	var provider := Kept.read("provider", "gemini")
	var words := str(params.get("prompt", ""))
	var error := await _send(provider, Kept.read("model:" + provider, ""), Kept.read("key:" + provider, ""), Kept.read("prompt:" + str(params.get("title", "")), words), picture)
	if error != "" and not _cancelled:
		done.emit(null, error)


func _ready() -> void:
	_http = HTTPRequest.new()
	_http.use_threads = true
	_http.timeout = 240.0
	_http.request_completed.connect(_on_reply)
	add_child(_http)


## "" once it is on its way, else what is wrong. The answer comes in `done`.
func _send(provider: String, model: String, key: String, prompt: String, picture: Image) -> String:
	_provider = provider
	var png: PackedByteArray = await _off_thread(func() -> Variant: return _png_of(picture))
	if _cancelled:
		return ""
	var err: Error
	if provider == "gemini":
		var body := {"contents": [{"parts": [{"text": prompt}, {"inline_data": {"mime_type": "image/png", "data": Marshalls.raw_to_base64(png)}}]}],
				"generationConfig": {"responseModalities": ["IMAGE"]},
				"safetySettings": SAFETY_OFF}
		err = _http.request("https://generativelanguage.googleapis.com/v1beta/models/%s:generateContent" % model.uri_encode(),
				PackedStringArray(["Content-Type: application/json", "x-goog-api-key: " + key]), HTTPClient.METHOD_POST, JSON.stringify(body))
	elif provider == "openai":
		var edge := "pawlette-%d" % Time.get_ticks_usec()
		var form := PackedByteArray()
		for field: Array in [["model", model], ["prompt", prompt]]:
			form.append_array(("--%s\r\nContent-Disposition: form-data; name=\"%s\"\r\n\r\n%s\r\n" % [edge, field[0], field[1]]).to_utf8_buffer())
		form.append_array(("--%s\r\nContent-Disposition: form-data; name=\"image\"; filename=\"picture.png\"\r\nContent-Type: image/png\r\n\r\n" % edge).to_utf8_buffer())
		form.append_array(png)
		form.append_array(("\r\n--%s--\r\n" % edge).to_utf8_buffer())
		err = _http.request_raw("https://api.openai.com/v1/images/edits",
				PackedStringArray(["Content-Type: multipart/form-data; boundary=" + edge, "Authorization: Bearer " + key]), HTTPClient.METHOD_POST, form)
	else:
		return "Unknown service"
	return "" if err == OK else "The request could not start"


static func _png_of(picture: Image) -> PackedByteArray:
	var flat := Image.create(picture.get_width(), picture.get_height(), false, Image.FORMAT_RGBA8)
	flat.fill(Color.WHITE)  # clear paper would reach the model as black
	flat.blend_rect(picture, Rect2i(Vector2i.ZERO, picture.get_size()), Vector2i.ZERO)
	var long := maxi(flat.get_width(), flat.get_height())
	if long > LONGEST:
		flat.resize(maxi(1, flat.get_width() * LONGEST / long), maxi(1, flat.get_height() * LONGEST / long), Image.INTERPOLATE_LANCZOS)
	return flat.save_png_to_buffer()


## `work`'s result, worked out on a worker thread while the frames go on.
func _off_thread(work: Callable) -> Variant:
	var job := {}
	var task := WorkerThreadPool.add_task(func() -> void: job["out"] = work.call())
	while not WorkerThreadPool.is_task_completed(task):
		await get_tree().process_frame
	WorkerThreadPool.wait_for_task_completion(task)
	return job["out"]


func cancel() -> void:
	_cancelled = true
	_http.cancel_request()


## The reply read (its JSON and picture decoded) on a worker thread, `done` told here.
func _on_reply(result: int, code: int, _headers: PackedStringArray, body: PackedByteArray) -> void:
	var read: Array = await _off_thread(_read_reply.bind(_provider, result, code, body))
	if not _cancelled:
		done.emit(read[0], read[1])


## [Image or null, error]: touches nothing shared, so a worker thread can run it.
static func _read_reply(provider: String, result: int, code: int, body: PackedByteArray) -> Array:
	if result != HTTPRequest.RESULT_SUCCESS:
		return [null, "No answer: check the connection"]
	var v: Variant = JSON.parse_string(body.get_string_from_utf8())
	var reply: Dictionary = v if v is Dictionary else {}
	if code != 200:
		var said: Variant = reply.get("error")
		return [null, "%s says: %s" % [COMPANY[provider], str(said.get("message", code)).left(200) if said is Dictionary else str(code)]]
	var data := ""
	var why := ""  # the service's own reason when no picture comes
	if provider == "openai":
		var items: Array = reply.get("data", [])
		if not items.is_empty():
			data = str(items[0].get("b64_json", ""))
	else:
		why = str(reply.get("promptFeedback", {}).get("blockReason", ""))
		for candidate: Dictionary in reply.get("candidates", []):
			if str(candidate.get("finishReason", "STOP")) != "STOP":
				why = str(candidate.get("finishReason"))
			for part: Dictionary in candidate.get("content", {}).get("parts", []):
				var inline: Dictionary = part.get("inlineData", part.get("inline_data", {}))
				if not inline.is_empty():
					data = str(inline.get("data", ""))
				elif part.has("text") and why == "":
					why = str(part["text"]).left(160)
	var bytes := Marshalls.base64_to_raw(data) if data != "" else PackedByteArray()
	var image := Image.new()
	var read := ERR_PARSE_ERROR
	if bytes.size() > 12 and bytes.slice(1, 4).get_string_from_ascii() == "PNG":
		read = image.load_png_from_buffer(bytes)
	elif bytes.size() > 12 and bytes[0] == 0xFF:
		read = image.load_jpg_from_buffer(bytes)
	elif bytes.size() > 12:
		read = image.load_webp_from_buffer(bytes)
	if read != OK:
		return [null, "%s sent no picture back%s" % [COMPANY[provider], (": " + why) if why != "" else ""]]
	image.convert(Image.FORMAT_RGBA8)
	return [image, ""]


## Its settings: which service, its model, the user's own key and the words for each action.
class Setup extends Control:
	signal saved
	signal closed

	var manifest := {}
	var ui := 1.0
	var _provider := "gemini"
	var _models := {}  # provider -> the plugin's suggested model
	var _service: Button
	var _model: LineEdit
	var _key: LineEdit
	var _prompts := {}  # action name -> its words
	var _notice: Label

	func _ready() -> void:
		var ui_scale := ui
		var providers: Dictionary = manifest.get("providers", {})
		for p: String in PROVIDERS:
			_models[p] = str(providers.get(p, {}).get("model", ""))
		_provider = Kept.read("provider", "gemini")
		if not _provider in PROVIDERS:
			_provider = "gemini"
		position = Vector2.ZERO
		size = get_viewport_rect().size
		mouse_filter = Control.MOUSE_FILTER_STOP
		var dim := ColorRect.new()
		dim.color = Color(0, 0, 0, 0.45)
		dim.set_anchors_preset(Control.PRESET_FULL_RECT)
		dim.mouse_filter = Control.MOUSE_FILTER_IGNORE
		add_child(dim)
		var panel := PanelContainer.new()
		add_child(panel)
		var box := VBoxContainer.new()
		box.custom_minimum_size.x = 440 * ui_scale
		box.add_theme_constant_override("separation", roundi(8 * ui_scale))
		panel.add_child(box)
		var heading := Label.new()
		heading.text = str(manifest["name"])
		heading.theme_type_variation = "Heading"
		box.add_child(heading)
		_service = _button(box, "", "Ai_service", func() -> void:
			var ids: Array = PROVIDERS.keys()
			PickPanel.of(self, "Service", ids, PROVIDERS.values(), _provider, _show_provider))
		Dropdown.mark(_service)
		_model = _field(box, "Model", "Ai_model", ui_scale)
		_key = _field(box, "Your API key", "Ai_key", ui_scale)
		_key.secret = true
		for a: Dictionary in manifest["actions"]:
			var said := Label.new()
			said.text = str(a["name"])
			said.theme_type_variation = "Caption"
			box.add_child(said)
			var words := TextEdit.new()
			words.text = Kept.read("prompt:" + str(a["name"]), str(a.get("params", {}).get("prompt", "")))
			words.wrap_mode = TextEdit.LINE_WRAPPING_BOUNDARY
			words.custom_minimum_size.y = 90 * ui_scale
			words.set_meta("ui_name", "Ai_prompt_" + str(a["name"]).replace(" ", "_"))
			box.add_child(words)
			_prompts[str(a["name"])] = words
		_notice = Label.new()
		_notice.theme_type_variation = "Caption"
		_notice.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		box.add_child(_notice)
		var row := HBoxContainer.new()
		box.add_child(row)
		_button(row, "Cancel", "Ai_cancel", close).size_flags_horizontal = Control.SIZE_EXPAND_FILL
		_button(row, "Save", "Ai_save", _save).size_flags_horizontal = Control.SIZE_EXPAND_FILL
		_show_provider(_provider)
		await get_tree().process_frame
		panel.reset_size()
		UiTheme.place(self, panel, "dialog")

	func _button(into: Container, text: String, ui_name: String, act: Callable) -> Button:
		var b := Button.new()
		b.text = text
		b.focus_mode = Control.FOCUS_NONE
		b.custom_minimum_size.y = 36.0
		b.set_meta("ui_name", ui_name)
		b.pressed.connect(act)
		into.add_child(b)
		return b

	func _field(into: Container, hint: String, ui_name: String, ui_scale: float) -> LineEdit:
		var f := LineEdit.new()
		f.placeholder_text = hint
		f.custom_minimum_size.y = 36 * ui_scale
		f.set_meta("ui_name", ui_name)
		into.add_child(f)
		return f

	func _show_provider(id: String) -> void:
		_provider = id
		_service.text = "Service: " + str(PROVIDERS[id])
		_model.text = Kept.read("model:" + id, _models[id])
		_key.text = Kept.read("key:" + id, "")
		_notice.text = "Your picture is sent to this company, which may charge your account. Your key stays on this device and goes only to them."

	func _save() -> void:
		var model := _model.text.strip_edges()
		var key := _key.text.strip_edges()
		if model == "" or key == "":
			_notice.text = "A model and your API key are both needed."
			return
		var keep := {"provider": _provider, "model:" + _provider: model, "key:" + _provider: key}
		for name: String in _prompts:
			keep["prompt:" + name] = (_prompts[name] as TextEdit).text.strip_edges()
		Kept.write(keep)
		saved.emit()
		close()

	func close() -> void:
		closed.emit()
		queue_free()

	func _gui_input(_e: InputEvent) -> void:
		accept_event()
