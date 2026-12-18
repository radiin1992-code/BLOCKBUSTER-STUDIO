-- Monsteria Bridge 1.0
-- Install once as a Roblox Studio plugin. It works in any place/project.
-- This plugin only reads generated mesh assets from the paired Monsteria MCP session.
local HttpService = game:GetService("HttpService")
local AssetService = game:GetService("AssetService")
local EncodingService = game:GetService("EncodingService")
local Selection = game:GetService("Selection")
local ChangeHistoryService = game:GetService("ChangeHistoryService")
local Workspace = game:GetService("Workspace")
local RunService = game:GetService("RunService")

local API = "https://monsteria-ai-engine.onrender.com"
local toolbar = plugin:CreateToolbar("Monsteria")
local openButton = toolbar:CreateButton("Monsteria Bridge", "Open the universal Monsteria asset bridge", "")
openButton.ClickableWhenViewportHidden = true

local widgetInfo = DockWidgetPluginGuiInfo.new(
	Enum.InitialDockState.Right,
	false,
	false,
	390,
	520,
	320,
	360
)
local widget = plugin:CreateDockWidgetPluginGuiAsync("MonsteriaUniversalBridge", widgetInfo)
widget.Title = "Monsteria Bridge"

local root = Instance.new("Frame")
root.Name = "Root"
root.Size = UDim2.fromScale(1, 1)
root.BackgroundColor3 = Color3.fromRGB(25, 29, 36)
root.BorderSizePixel = 0
root.Parent = widget

local padding = Instance.new("UIPadding")
padding.PaddingTop = UDim.new(0, 12)
padding.PaddingBottom = UDim.new(0, 12)
padding.PaddingLeft = UDim.new(0, 12)
padding.PaddingRight = UDim.new(0, 12)
padding.Parent = root

local function label(parent, text, size, position, height, color)
	local item = Instance.new("TextLabel")
	item.BackgroundTransparency = 1
	item.Size = UDim2.new(1, 0, 0, height)
	item.Position = position
	item.Font = Enum.Font.Gotham
	item.TextSize = size
	item.TextColor3 = color or Color3.fromRGB(230, 235, 242)
	item.TextXAlignment = Enum.TextXAlignment.Left
	item.TextWrapped = true
	item.Text = text
	item.Parent = parent
	return item
end

label(root, "UNIVERSAL 3D ASSET IMPORT", 15, UDim2.fromOffset(0, 0), 26, Color3.fromRGB(111, 208, 178))
label(root, "Pair once with ChatGPT's Monsteria MCP session. The same plugin can be used in any Roblox place.", 12, UDim2.fromOffset(0, 28), 38)

local tokenBox = Instance.new("TextBox")
tokenBox.Name = "BridgeToken"
tokenBox.Size = UDim2.new(1, 0, 0, 34)
tokenBox.Position = UDim2.fromOffset(0, 72)
tokenBox.BackgroundColor3 = Color3.fromRGB(39, 45, 55)
tokenBox.BorderSizePixel = 0
tokenBox.ClearTextOnFocus = false
tokenBox.PlaceholderText = "Paste the read-only bridge token from ChatGPT"
tokenBox.Text = plugin:GetSetting("MonsteriaBridgeToken") or ""
tokenBox.TextSize = 12
tokenBox.Font = Enum.Font.Code
tokenBox.TextColor3 = Color3.fromRGB(235, 239, 245)
tokenBox.Parent = root

local function button(parent, text, x, y, width)
	local b = Instance.new("TextButton")
	b.Size = UDim2.fromOffset(width, 34)
	b.Position = UDim2.fromOffset(x, y)
	b.BackgroundColor3 = Color3.fromRGB(61, 119, 105)
	b.BorderSizePixel = 0
	b.Font = Enum.Font.GothamSemibold
	b.TextSize = 12
	b.TextColor3 = Color3.new(1, 1, 1)
	b.Text = text
	b.Parent = parent
	return b
end

local connectButton = button(root, "SAVE TOKEN", 0, 116, 112)
local refreshButton = button(root, "REFRESH BUILDS", 120, 116, 132)
local clearButton = button(root, "CLEAR", 260, 116, 70)
local status = label(root, "Not connected. Paste a bridge token and press SAVE TOKEN.", 11, UDim2.fromOffset(0, 156), 36, Color3.fromRGB(190, 198, 210))

local animationPanel = Instance.new("ScrollingFrame")
animationPanel.Name = "AnimationControls"
animationPanel.Size = UDim2.new(1, -122, 0, 38)
animationPanel.Position = UDim2.fromOffset(0, 198)
animationPanel.BackgroundColor3 = Color3.fromRGB(31, 36, 45)
animationPanel.BorderSizePixel = 0
animationPanel.ScrollBarThickness = 4
animationPanel.ScrollingDirection = Enum.ScrollingDirection.X
animationPanel.CanvasSize = UDim2.fromOffset(0, 0)
animationPanel.Parent = root
local animationLayout = Instance.new("UIListLayout")
animationLayout.FillDirection = Enum.FillDirection.Horizontal
animationLayout.Padding = UDim.new(0, 6)
animationLayout.SortOrder = Enum.SortOrder.LayoutOrder
animationLayout.Parent = animationPanel
local autoImportEnabled = plugin:GetSetting("MonsteriaAutoImport") == true
local autoImportCursor = tonumber(plugin:GetSetting("MonsteriaAutoImportCursor")) or 0
local autoImportedJobs = {}
local autoImportButton = button(root, autoImportEnabled and "AUTO IMPORT ON" or "AUTO IMPORT OFF", 244, 198, 122)
autoImportButton.BackgroundColor3 = autoImportEnabled and Color3.fromRGB(61, 119, 105) or Color3.fromRGB(70, 76, 88)
local activeAnimationTracks = {}
local activeObjectAnimations = {}
local activeAnimatedModel = nil
local activeAnimationPivot = Vector3.zero
local objectAnimationConnection = nil
local objectAnimationBases = {}
local function stopObjectAnimation(restore)
	if objectAnimationConnection then objectAnimationConnection:Disconnect(); objectAnimationConnection = nil end
	if restore then
		for part, base in pairs(objectAnimationBases) do
			if part and part.Parent then part.CFrame = base end
		end
	end
	table.clear(objectAnimationBases)
end
local function playObjectAnimations(clips, model, pivot)
	stopObjectAnimation(true)
	if not model or type(clips) ~= "table" or #clips == 0 then return false end
	local bySource = {}
	for _, part in ipairs(model:GetDescendants()) do
		if part:IsA("MeshPart") then
			local source = part:GetAttribute("Monsteria_SourceObject")
			if source then
				bySource[source] = bySource[source] or {}
				table.insert(bySource[source], part)
				objectAnimationBases[part] = part.CFrame
			end
		end
	end
	local usable = {}
	for _, clip in ipairs(clips) do
		if type(clip.frames) == "table" and #clip.frames > 0 and bySource[clip.object] then
			table.insert(usable, {clip = clip, parts = bySource[clip.object]})
		end
	end
	if #usable == 0 then return false end
	local started = os.clock()
	local duration = 0
	for _, entry in ipairs(usable) do duration = math.max(duration, tonumber(entry.clip.duration_seconds) or 0) end
	if duration <= 0 then duration = 2 end
	objectAnimationConnection = RunService.Heartbeat:Connect(function()
		local elapsedGlobal = os.clock() - started
		for _, entry in ipairs(usable) do
			local clipDuration = math.max(0.001, tonumber(entry.clip.duration_seconds) or duration)
			local elapsed = entry.clip.looped == true and (elapsedGlobal % clipDuration) or math.min(elapsedGlobal, clipDuration)
			local frames = entry.clip.frames
			local left = frames[1]; local right = frames[#frames]
			for index = 1, #frames - 1 do
				if elapsed >= (frames[index].time or 0) and elapsed <= (frames[index + 1].time or 0) then
					left = frames[index]; right = frames[index + 1]; break
				end
			end
			local leftValues = left.delta; local rightValues = right.delta
			if leftValues and rightValues then
				local leftDelta = CFrame.fromMatrix(Vector3.new(leftValues[1],leftValues[2],leftValues[3]),Vector3.new(leftValues[4],leftValues[5],leftValues[6]),Vector3.new(leftValues[7],leftValues[8],leftValues[9]),Vector3.new(leftValues[10],leftValues[11],leftValues[12]))
				local rightDelta = CFrame.fromMatrix(Vector3.new(rightValues[1],rightValues[2],rightValues[3]),Vector3.new(rightValues[4],rightValues[5],rightValues[6]),Vector3.new(rightValues[7],rightValues[8],rightValues[9]),Vector3.new(rightValues[10],rightValues[11],rightValues[12]))
				local t0 = left.time or 0; local t1 = right.time or t0
				local alpha = t1 > t0 and math.clamp((elapsed-t0)/(t1-t0),0,1) or 0
				local delta = leftDelta:Lerp(rightDelta,alpha)
				for _, part in ipairs(entry.parts) do
					local base = objectAnimationBases[part]
					if base and part.Parent then part.CFrame = base * delta end
				end
			end
		end
	end)
	return true
end
local function showAnimationControls(tracks, objectClips, importedModel, pivotCFrame)
	activeAnimationTracks = tracks or {}
	activeObjectAnimations = objectClips or {}
	activeAnimatedModel = importedModel
	activeAnimationPivot = pivotCFrame and pivotCFrame.Position or Vector3.zero
	stopObjectAnimation(true)
	for _, child in ipairs(animationPanel:GetChildren()) do
		if child:IsA("TextButton") or child:IsA("TextLabel") then child:Destroy() end
	end
	local function addClipButton(title, track, order, custom)
		local clipButton = Instance.new("TextButton")
		clipButton.Size = UDim2.fromOffset(78, 30)
		clipButton.BackgroundColor3 = Color3.fromRGB(61, 119, 105)
		clipButton.BorderSizePixel = 0
		clipButton.Font = Enum.Font.GothamSemibold
		clipButton.TextSize = 11
		clipButton.TextColor3 = Color3.new(1, 1, 1)
		clipButton.Text = title
		clipButton.LayoutOrder = order
		clipButton.Parent = animationPanel
		clipButton.MouseButton1Click:Connect(function()
			stopObjectAnimation(true)
			for _, entry in ipairs(activeAnimationTracks) do
				pcall(function() entry.track:Stop(0.12) end)
			end
			if custom then
				local ok, played = pcall(playObjectAnimations, activeObjectAnimations, activeAnimatedModel, activeAnimationPivot)
				if not ok or not played then status.Text = "Custom object animation preview failed or has no matching mesh parts." end
			elseif track then
				local ok, err = pcall(function() track:Play(0.12) end)
				if not ok then status.Text = "Animation preview failed: " .. tostring(err) end
			end
		end)
	end
	if #activeAnimationTracks == 0 and #activeObjectAnimations == 0 then
		local empty = Instance.new("TextLabel")
		empty.BackgroundTransparency = 1
		empty.Size = UDim2.fromOffset(280, 30)
		empty.Font = Enum.Font.Gotham
		empty.TextSize = 11
		empty.TextColor3 = Color3.fromRGB(150, 160, 175)
		empty.TextXAlignment = Enum.TextXAlignment.Left
		empty.Text = "Import an animated asset to preview its animations"
		empty.Parent = animationPanel
	else
		addClipButton("STOP", nil, 0)
		if #activeObjectAnimations > 0 then addClipButton("CUSTOM OBJECT", nil, 1, true) end
		for index, entry in ipairs(activeAnimationTracks) do
			local shortName = string.gsub(entry.name or ("CLIP " .. index), "^Monsteria_", "")
			addClipButton(string.upper(shortName), entry.track, index)
		end
	end
	task.defer(function()
		animationPanel.CanvasSize = UDim2.fromOffset(animationLayout.AbsoluteContentSize.X + 8, 0)
	end)
end
showAnimationControls({})

local currentImportedModel = nil
local audioIdBox = Instance.new("TextBox")
audioIdBox.Name = "AudioAssetId"
audioIdBox.Size = UDim2.new(1, -162, 0, 32)
audioIdBox.Position = UDim2.fromOffset(0, 242)
audioIdBox.BackgroundColor3 = Color3.fromRGB(39, 45, 55)
audioIdBox.BorderSizePixel = 0
audioIdBox.ClearTextOnFocus = false
audioIdBox.PlaceholderText = "Uploaded Roblox audio asset ID"
audioIdBox.Text = plugin:GetSetting("MonsteriaAudioAssetId") or ""
audioIdBox.TextSize = 11
audioIdBox.Font = Enum.Font.Code
audioIdBox.TextColor3 = Color3.fromRGB(235, 239, 245)
audioIdBox.Parent = root
local applyAudioButton = button(root, "APPLY / PLAY", 210, 242, 120)
local exportRbxmButton = button(root, "SAVE SELECTED .RBXM", 0, 282, 180)
exportRbxmButton.BackgroundColor3 = Color3.fromRGB(105, 88, 158)
local function applyAudioAsset()
 local function audioStatus(message, isError)
  status.Text = message
  status.TextColor3 = isError and Color3.fromRGB(255, 142, 142) or Color3.fromRGB(190, 220, 207)
 end
 local id = audioIdBox.Text:gsub("%s+", ""):gsub("^rbxassetid://", "")
 if id == "" or not id:match("^%d+$") then
  audioStatus("Enter the numeric Roblox audio asset ID after uploading the generated WAV.", true)
  return
 end
 plugin:SetSetting("MonsteriaAudioAssetId", id)
 if not currentImportedModel or not currentImportedModel.Parent then
  audioStatus("Audio ID saved. Import an asset with generated SFX, then press APPLY / PLAY.")
  return
 end
 local sound = currentImportedModel:FindFirstChild("Monsteria_SFX_UPLOAD_REQUIRED", true)
 if not sound or not sound:IsA("Sound") then
  audioStatus("This asset has no generated SFX emitter. Generate it with a sound-effect request.", true)
  return
 end
 sound.SoundId = "rbxassetid://" .. id
 sound.Name = "Monsteria_SFX"
 sound:SetAttribute("Monsteria_UploadRequired", false)
 local ok, err = pcall(function() sound:Play() end)
 if not ok then audioStatus("Sound configured but preview failed: " .. tostring(err), true)
 else audioStatus("SFX asset ID applied. Preview requested; Roblox audio permissions still apply.") end
end
applyAudioButton.MouseButton1Click:Connect(applyAudioAsset)

local list = Instance.new("ScrollingFrame")
list.Name = "BuildList"
list.Size = UDim2.new(1, 0, 1, -334)
list.Position = UDim2.fromOffset(0, 326)
list.BackgroundColor3 = Color3.fromRGB(31, 36, 45)
list.BorderSizePixel = 0
list.ScrollBarThickness = 6
list.CanvasSize = UDim2.fromOffset(0, 0)
list.Parent = root

local layout = Instance.new("UIListLayout")
layout.Padding = UDim.new(0, 7)
layout.SortOrder = Enum.SortOrder.LayoutOrder
layout.Parent = list

local function setStatus(message, isError)
	status.Text = message
	status.TextColor3 = isError and Color3.fromRGB(255, 142, 142) or Color3.fromRGB(190, 220, 207)
end

exportRbxmButton.MouseButton1Click:Connect(function()
 local target = currentImportedModel
 if not target or not target.Parent then
  for _, selected in ipairs(Selection:Get()) do
   if selected:IsA("Model") and selected:GetAttribute("Monsteria_JobId") then
    target = selected
    break
   end
  end
 end
 if not target or not target.Parent then
  setStatus("Import a Monsteria build first, then save its Model as .rbxm.", true)
  return
 end
 local descendants = target:GetDescendants()
 local meshCount = 0
 for _, item in ipairs(descendants) do
  if item:IsA("MeshPart") or item:IsA("BasePart") then meshCount += 1 end
 end
 if meshCount == 0 then
  setStatus("The selected model contains no exportable parts.", true)
  return
 end
 Selection:Set({target})
 local suggestedName = target.Name:gsub("[^%w_%-]", "_")
 local ok, saved = pcall(function()
  return plugin:PromptSaveSelectionAsync(suggestedName)
 end)
 if not ok then
  setStatus("This Studio runtime does not expose the native .rbxm save dialog: " .. tostring(saved), true)
 elseif saved then
  setStatus("Saved " .. suggestedName .. " as a Roblox model file (.rbxm).")
 else
  setStatus("RBXM export cancelled.")
 end
end)

local function request(path)
	if not HttpService.HttpEnabled then
		error("Monsteria Bridge needs HTTP requests enabled for this place. Open Game Settings > Security and enable Allow HTTP Requests, then retry.")
	end
	local token = tostring(plugin:GetSetting("MonsteriaBridgeToken") or "")
	assert(#token > 20, "Paste a valid Monsteria bridge token first.")
	local response = HttpService:RequestAsync({
		Url = API .. path,
		Method = "GET",
		Headers = { Authorization = "Bearer " .. token }
	})
	if not response.Success then
		error("Monsteria API returned HTTP " .. tostring(response.StatusCode) .. ": " .. string.sub(response.Body or "", 1, 220))
	end
	return HttpService:JSONDecode(response.Body)
end

local function clearRows()
	for _, child in ipairs(list:GetChildren()) do
		if child:IsA("Frame") then child:Destroy() end
	end
end

local function colorFromHex(hex)
	local value = string.gsub(tostring(hex or "#FFFFFF"), "#", "")
	if #value ~= 6 then return Color3.new(1, 1, 1) end
	local r = tonumber(string.sub(value, 1, 2), 16) or 255
	local g = tonumber(string.sub(value, 3, 4), 16) or 255
	local b = tonumber(string.sub(value, 5, 6), 16) or 255
	return Color3.fromRGB(r, g, b)
end

local function applyEffects(model, effectManifest)
	if type(effectManifest) ~= "table" or effectManifest.enabled ~= true or type(effectManifest.layers) ~= "table" then return 0 end
	local rootPart = model.PrimaryPart or model:FindFirstChildWhichIsA("MeshPart")
	if not rootPart then return 0 end
	local attachment = Instance.new("Attachment")
	attachment.Name = "Monsteria_VFX_Core"
	attachment.Parent = rootPart
	local colors = effectManifest.colors or {"#7A42E8", "#28C9E8", "#F1D8FF"}
	local textureMap = {
		spark = "rbxasset://textures/particles/sparkles_main.dds",
		ring = "rbxasset://textures/particles/flare_main.dds",
		flame = "rbxasset://textures/particles/fire_main.dds",
		smoke = "rbxasset://textures/particles/smoke_main.dds"
	}
	local made = 0
	for index, layer in ipairs(effectManifest.layers) do
		local emitter = Instance.new("ParticleEmitter")
		emitter.Name = "Monsteria_" .. string.gsub(layer.name or ("VFX_" .. index), "%W", "_")
		emitter.Texture = textureMap[layer.texture] or textureMap.spark
		emitter.Rate = math.clamp(tonumber(layer.rate) or 20, 0, 250)
		local life = layer.lifetime or {0.3, 0.8}
		emitter.Lifetime = NumberRange.new(math.max(0.05, life[1] or 0.3), math.max(0.06, life[2] or 0.8))
		local speed = layer.speed or {1, 4}
		emitter.Speed = NumberRange.new(math.max(0, speed[1] or 1), math.max(0, speed[2] or 4))
		local spread = math.clamp(tonumber(layer.spread) or 180, 0, 180)
		emitter.SpreadAngle = Vector2.new(spread, spread)
		local sizes = layer.size or {0.25, 0}
		emitter.Size = NumberSequence.new({NumberSequenceKeypoint.new(0, math.max(0, sizes[1] or 0.25)), NumberSequenceKeypoint.new(1, math.max(0, sizes[2] or 0))})
		local fades = layer.transparency or {0, 1}
		emitter.Transparency = NumberSequence.new({NumberSequenceKeypoint.new(0, math.clamp(fades[1] or 0, 0, 1)), NumberSequenceKeypoint.new(1, math.clamp(fades[2] or 1, 0, 1))})
		emitter.Color = ColorSequence.new(colorFromHex(colors[(index - 1) % #colors + 1]))
		emitter.LightEmission = math.clamp(tonumber(layer.light) or 1, 0, 1)
		local acceleration = layer.acceleration or {0, 0, 0}
		emitter.Acceleration = Vector3.new(
			math.clamp(tonumber(acceleration[1]) or 0, -100, 100),
			math.clamp(tonumber(acceleration[2]) or 0, -100, 100),
			math.clamp(tonumber(acceleration[3]) or 0, -100, 100)
		)
		emitter.Drag = math.clamp(tonumber(layer.drag) or 0, 0, 20)
		emitter.LockedToPart = layer.locked == true
		emitter.LightInfluence = 0.15
		emitter.Rotation = NumberRange.new(0, 360)
		emitter.RotSpeed = NumberRange.new(-90, 90)
		emitter.Parent = attachment
		local burst = math.clamp(tonumber(layer.emit) or 0, 0, 100)
		if burst > 0 then emitter:Emit(burst) end
		made += 1
	end
	local light = Instance.new("PointLight")
	light.Name = "Monsteria_VFX_Light"
	light.Color = colorFromHex(colors[1])
	light.Brightness = 2.2
	light.Range = 16
	light.Shadows = true
	light.Parent = attachment
	local audio = Instance.new("Sound")
	audio.Name = "Monsteria_SFX_UPLOAD_REQUIRED"
	audio.Volume = 0.8
	audio.RollOffMaxDistance = 70
	audio:SetAttribute("Monsteria_AudioFile", effectManifest.sound and effectManifest.sound.filename or "Audio/Monsteria_SFX.wav")
	audio:SetAttribute("Monsteria_UploadRequired", true)
	audio.Parent = rootPart
	model:SetAttribute("Monsteria_VFX_Kind", tostring(effectManifest.kind or "arcane"))
	model:SetAttribute("Monsteria_VFX_Layers", made)
	model:SetAttribute("Monsteria_SFX_File", "Audio/Monsteria_SFX.wav")
	return made
end

local function importMeshAsset(job)
	setStatus("Downloading mesh data for " .. string.sub(job.job_id, 1, 8) .. "…")
	local meshPath = "/api/roblox/bridge/jobs/" .. job.job_id .. "/mesh"
	local manifest = request(meshPath .. "?part_index=1")
	local rigManifest = request("/api/roblox/bridge/jobs/" .. job.job_id .. "/rig")
	local effectsManifest = nil
	pcall(function() effectsManifest = request("/api/roblox/bridge/jobs/" .. job.job_id .. "/effects") end)
	assert(manifest.schema == "monsteria.roblox.mesh.v1", "Unsupported Monsteria mesh format.")
	assert(type(manifest.part_count) == "number" and manifest.part_count >= 1, "This build contains no importable mesh parts.")
	assert(manifest.part_count <= 120, "This asset has too many mesh components for one import.")

	local recording = nil
	pcall(function()
		recording = ChangeHistoryService:TryBeginRecording("Monsteria Import")
	end)

	local model = Instance.new("Model")
	model.Name = "Monsteria_" .. string.sub(job.job_id, 1, 8)
	model:SetAttribute("Monsteria_JobId", job.job_id)
	local pivot = manifest.pivot or {0, 0, 0}
	local pivotCFrame = CFrame.new(pivot[1] or 0, pivot[2] or 0, pivot[3] or 0)
	local created = 0
	local boneCount = 0
	local animationCount = 0
	local animationTracks = {}

	local ok, err = pcall(function()
		for index = 1, manifest.part_count do
			local component = index == 1 and manifest or request(meshPath .. "?part_index=" .. tostring(index))
			local partData = component.part
			assert(type(partData) == "table" and type(partData.vertices) == "table" and type(partData.triangles) == "table", "Malformed mesh component.")
			assert(#partData.vertices >= 3 and #partData.vertices <= 60000, "Mesh vertex count is outside supported limits.")
			assert(#partData.triangles >= 1 and #partData.triangles <= 20000, "Mesh triangle count is outside the safe import limit.")

			local editable = AssetService:CreateEditableMesh()
			local vertexIds = table.create(#partData.vertices)
			for vertexIndex, point in ipairs(partData.vertices) do
				vertexIds[vertexIndex] = editable:AddVertex(Vector3.new(point[1], point[2], point[3]))
			end

			for faceIndex, tri in ipairs(partData.triangles) do
				local a, b, c = tri[1], tri[2], tri[3]
				assert(vertexIds[a] and vertexIds[b] and vertexIds[c], "Triangle references an invalid vertex.")
				local faceId = editable:AddTriangle(vertexIds[a], vertexIds[b], vertexIds[c])
				local faceUVs = partData.face_uvs and partData.face_uvs[faceIndex]
				if type(faceUVs) == "table" and #faceUVs == 3 then
					local uvIds = {}
					for _, uv in ipairs(faceUVs) do
						table.insert(uvIds, editable:AddUV(Vector2.new(uv[1], uv[2])))
					end
					editable:SetFaceUVs(faceId, uvIds)
				end
			end

			-- Native EditableMesh skinning: store up to four normalized bone influences per vertex.
			local meshBoneIds = {}
			local restBoneFrames = {}
			local rig = rigManifest.rig
			if rig and type(rig.bones) == "table" and #rig.bones > 0 then
				local pending = table.clone(rig.bones)
				local passes = 0
				while #pending > 0 and passes < #rig.bones + 2 do
					passes += 1
					local nextPending = {}
					for _, boneData in ipairs(pending) do
						local parentId = boneData.parent and meshBoneIds[boneData.parent] or nil
						if not boneData.parent or parentId then
							local head = boneData.head or {0, 0, 0}
							local localHead = Vector3.new(head[1] - (pivot[1] or 0), head[2] - (pivot[2] or 0), head[3] - (pivot[3] or 0))
							local axes = boneData.axes or {1,0,0,0,1,0,0,0,1}
							local restFrame = CFrame.fromMatrix(localHead,
								Vector3.new(axes[1], axes[2], axes[3]),
								Vector3.new(axes[4], axes[5], axes[6]),
								Vector3.new(axes[7], axes[8], axes[9]))
							local parentName = boneData.parent
							local localBoneFrame = parentId and restBoneFrames[parentName]:ToObjectSpace(restFrame) or restFrame
							local boneProperties = {Name = boneData.name, CFrame = localBoneFrame, Virtual = false}
							if parentId then boneProperties.ParentId = parentId end
							meshBoneIds[boneData.name] = editable:AddBone(boneProperties)
							restBoneFrames[boneData.name] = restFrame
						else
							table.insert(nextPending, boneData)
						end
					end
					pending = nextPending
				end
				assert(#pending == 0, "EditableMesh rig contains missing or cyclic bone parents.")
				for vertexIndex, influences in ipairs(partData.vertex_weights or {}) do
					local ids, weights = {}, {}
					for _, influence in ipairs(influences) do
						local boneId = meshBoneIds[influence[1]]
						local weight = tonumber(influence[2]) or 0
						if boneId and weight > 0 then
							table.insert(ids, boneId)
							table.insert(weights, weight)
						end
					end
					if #ids == 0 and partData.bone and meshBoneIds[partData.bone] then
						table.insert(ids, meshBoneIds[partData.bone])
						table.insert(weights, 1)
					end
					if #ids > 0 then
						local total = 0
						for _, weight in ipairs(weights) do total += weight end
						for weightIndex = 1, #weights do weights[weightIndex] /= total end
						editable:SetVertexBones(vertexIds[vertexIndex], ids)
						editable:SetVertexBoneWeights(vertexIds[vertexIndex], weights)
					end
				end
			end

			local contentResult, persistentContent = AssetService:CreateDataModelContentAsync(Content.fromObject(editable))
			assert(contentResult == Enum.CreateContentResult.Success, "Roblox could not store generated mesh content in this place.")
			local meshPart = AssetService:CreateMeshPartAsync(persistentContent)
			editable:Destroy()
			meshPart.Name = string.sub(partData.name or ("Mesh_" .. index), 1, 90)
			meshPart:SetAttribute("Monsteria_SourceObject", tostring(partData.source_object or partData.name or ""))
			meshPart.Anchored = true
			meshPart.CanCollide = true
			meshPart.Material = Enum.Material.SmoothPlastic
			local rgb = partData.color or {0.68, 0.70, 0.74}
			meshPart.Color = Color3.new(rgb[1], rgb[2], rgb[3])
			meshPart.Transparency = math.clamp(tonumber(partData.transparency) or 0, 0, 0.85)
			meshPart.CFrame = pivotCFrame
			meshPart.Parent = model

			-- Rebuild the packed procedural albedo texture and PBR scalar maps in Studio.
			local textureData = partData.texture
			if type(textureData) == "table" and type(textureData.rgba_base64) == "string" then
				local textureOk, textureError = pcall(function()
					local width = math.clamp(tonumber(textureData.width) or 0, 1, 512)
					local height = math.clamp(tonumber(textureData.height) or 0, 1, 512)
					assert(width * height <= 262144, "Texture resolution exceeds the safe bridge limit.")
					local colorImage = AssetService:CreateEditableImage({Size = Vector2.new(width, height)})
					assert(colorImage, "Roblox could not allocate the texture image.")
					local pixels = EncodingService:Base64Decode(buffer.fromstring(textureData.rgba_base64))
					assert(buffer.len(pixels) == width * height * 4, "Texture pixel buffer has an invalid length.")
					colorImage:WritePixelsBuffer(Vector2.zero, Vector2.new(width, height), pixels)
					local pbr = partData.pbr or {}
					local function scalarMap(value)
						local image = AssetService:CreateEditableImage({Size = Vector2.new(2, 2)})
						assert(image, "Roblox could not allocate a PBR map.")
						local data = buffer.create(16)
						local byte = math.floor(math.clamp(tonumber(value) or 0.5, 0, 1) * 255 + 0.5)
						for pixel = 0, 3 do
							buffer.writeu8(data, pixel * 4, byte)
							buffer.writeu8(data, pixel * 4 + 1, byte)
							buffer.writeu8(data, pixel * 4 + 2, byte)
							buffer.writeu8(data, pixel * 4 + 3, 255)
						end
						image:WritePixelsBuffer(Vector2.zero, Vector2.new(2, 2), data)
						return image
					end
					local roughImage = scalarMap(pbr.roughness or 0.55)
					local metalImage = scalarMap(pbr.metallic or 0)
					local surface = AssetService:CreateSurfaceAppearanceAsync({
						ColorMap = Content.fromObject(colorImage),
						RoughnessMap = Content.fromObject(roughImage),
						MetalnessMap = Content.fromObject(metalImage)
					})
					surface.Name = "Monsteria_PBR_Surface"
				surface.Parent = meshPart
					meshPart.Color = Color3.new(1, 1, 1)
					meshPart:SetAttribute("Monsteria_Texture_Resolution", tostring(width) .. "x" .. tostring(height))
				end)
				if not textureOk then
					meshPart:SetAttribute("Monsteria_Texture_Error", tostring(textureError):sub(1, 180))
				end
			end

			-- Mirror the mesh's bind-pose bones as Bone instances for Roblox animation playback.
			if rig and #rig.bones > 0 then
				local pending = table.clone(rig.bones)
				local boneInstances = {}
				local passes = 0
				while #pending > 0 and passes < #rig.bones + 2 do
					passes += 1
					local nextPending = {}
					for _, boneData in ipairs(pending) do
						local parentBone = boneData.parent and boneInstances[boneData.parent] or nil
						if not boneData.parent or parentBone then
							local head = boneData.head or {0, 0, 0}
							local localHead = Vector3.new(head[1] - (pivot[1] or 0), head[2] - (pivot[2] or 0), head[3] - (pivot[3] or 0))
							local axes = boneData.axes or {1,0,0,0,1,0,0,0,1}
							local restFrame = CFrame.fromMatrix(localHead,
								Vector3.new(axes[1], axes[2], axes[3]),
								Vector3.new(axes[4], axes[5], axes[6]),
								Vector3.new(axes[7], axes[8], axes[9]))
							local bone = Instance.new("Bone")
							bone.Name = boneData.name
							bone.CFrame = parentBone and parentBone.WorldCFrame:ToObjectSpace(pivotCFrame * restFrame) or restFrame
							bone.Parent = parentBone or meshPart
							boneInstances[boneData.name] = bone
						else
							table.insert(nextPending, boneData)
						end
					end
					pending = nextPending
				end
				assert(#pending == 0, "Roblox Bone hierarchy contains missing or cyclic parents.")
			end
			created += 1
		end
		local rig = rigManifest.rig
		if rig and type(rig.bones) == "table" then boneCount = #rig.bones end
		model.Parent = Workspace
		-- Build local KeyframeSequences and preview the idle clip when present.
		if rig and boneCount > 0 and type(rigManifest.animations) == "table" and #rigManifest.animations > 0 then
			local animationOk, animationError = pcall(function()
				local controller = Instance.new("AnimationController")
				controller.Name = "Monsteria_AnimationController"
				controller.Parent = model
				local animator = Instance.new("Animator")
				animator.Parent = controller
				local provider = game:GetService("KeyframeSequenceProvider")
				local previewTrack = nil
				for _, clip in ipairs(rigManifest.animations) do
					if type(clip.frames) == "table" and #clip.frames > 0 then
						local sequence = Instance.new("KeyframeSequence")
						sequence.Name = "Monsteria_" .. string.sub(clip.name or ("Clip_" .. animationCount), 1, 70)
						sequence.Loop = clip.looped == true
						local lowerName = string.lower(clip.name or "")
						sequence.Priority = (string.find(lowerName, "attack") or string.find(lowerName, "roar") or string.find(lowerName, "victory")) and Enum.AnimationPriority.Action or Enum.AnimationPriority.Movement
						for _, frameData in ipairs(clip.frames) do
							local keyframe = Instance.new("Keyframe")
							keyframe.Time = frameData.time or 0
							local poseMap = {}
							for _, boneData in ipairs(rig.bones) do
								local values = frameData.poses and frameData.poses[boneData.name]
								if values then
									local pose = Instance.new("Pose")
									pose.Name = boneData.name
									local position = Vector3.new(values[1], values[2], values[3])
									local right = Vector3.new(values[4], values[5], values[6])
									local up = Vector3.new(values[7], values[8], values[9])
									local back = Vector3.new(values[10], values[11], values[12])
									pose.CFrame = CFrame.fromMatrix(position, right, up, back)
									local parentPose = boneData.parent and poseMap[boneData.parent] or nil
									pose.Parent = parentPose or keyframe
									poseMap[boneData.name] = pose
								end
							end
							keyframe.Parent = sequence
						end
						sequence.Parent = model
						local animationId = provider:RegisterActiveKeyframeSequence(sequence)
						local animation = Instance.new("Animation")
						animation.Name = "Animation_" .. string.sub(clip.name or ("Clip_" .. animationCount), 1, 70)
						animation.AnimationId = animationId
						animation.Parent = model
						animationCount += 1
						local track = animator:LoadAnimation(animation)
						track.Looped = clip.looped == true
						table.insert(animationTracks, {name = clip.name or ("Clip_" .. animationCount), track = track})
						if not previewTrack or string.find(lowerName, "idle") then
							previewTrack = track
						end
					end
				end
				if previewTrack and previewTrack.IsPlaying == false then previewTrack:Play() end
			end)
			if not animationOk then
				setStatus("Rig imported, but local animation preview failed: " .. tostring(animationError), true)
			end
		end
		model:SetAttribute("MonsteriaAnimationCount", animationCount)
		local firstPart = model:FindFirstChildWhichIsA("MeshPart")
		if firstPart then
			model.PrimaryPart = firstPart
			Selection:Set({model})
		end
		local effectCount = applyEffects(model, effectsManifest)
		model:SetAttribute("Monsteria_VFX_Layers", effectCount)
	end)

	if recording then
		pcall(function()
			ChangeHistoryService:FinishRecording(recording, ok and Enum.FinishRecordingOperation.Commit or Enum.FinishRecordingOperation.Cancel)
		end)
	end

	if not ok then
		model:Destroy()
		error(err)
	end
	return created, boneCount, animationCount, animationTracks, rigManifest.object_animations or {}, model, pivotCFrame
end

local function refreshBuilds()
	clearRows()
	setStatus("Loading builds from the paired ChatGPT session…")
	local ok, result = pcall(function()
		return request("/api/roblox/bridge/jobs")
	end)
	if not ok then
		setStatus(tostring(result), true)
		return
	end
	local jobs = result.jobs or {}
	local autoImportedMessage = nil
	if autoImportEnabled and #jobs > 0 then
		local newest = jobs[1]
		local createdAt = tonumber(newest.created_at) or 0
		if createdAt > autoImportCursor and not autoImportedJobs[newest.job_id] then
			setStatus("New Monsteria asset detected · importing into the current place…")
			local success, imported, importedBones, importedAnimations, importedTracks, importedObjectAnimations, importedModel, importedPivot = pcall(importMeshAsset, newest)
			if success then
				autoImportedJobs[newest.job_id] = true
				autoImportCursor = math.max(autoImportCursor, createdAt)
				plugin:SetSetting("MonsteriaAutoImportCursor", autoImportCursor)
				currentImportedModel = importedModel
				showAnimationControls(importedTracks, importedObjectAnimations, importedModel, importedPivot)
				if audioIdBox.Text:gsub("%s+", "") ~= "" then applyAudioAsset() end
				autoImportedMessage = "AUTO IMPORTED " .. tostring(imported) .. " mesh part(s) from the newest build."
			else
				autoImportedMessage = "Auto import failed: " .. tostring(imported)
			end
		end
	end
	if #jobs == 0 then
		setStatus("Connected. No completed mesh builds found in this ChatGPT session yet.")
		return
	end
	for index, job in ipairs(jobs) do
		local row = Instance.new("Frame")
		row.Size = UDim2.new(1, -8, 0, 82)
		row.BackgroundColor3 = Color3.fromRGB(42, 49, 60)
		row.BorderSizePixel = 0
		row.LayoutOrder = index
		row.Parent = list

		local title = Instance.new("TextLabel")
		title.BackgroundTransparency = 1
		title.Position = UDim2.fromOffset(9, 6)
		title.Size = UDim2.new(1, -105, 0, 38)
		title.Font = Enum.Font.Gotham
		title.TextSize = 11
		title.TextWrapped = true
		title.TextXAlignment = Enum.TextXAlignment.Left
		title.TextYAlignment = Enum.TextYAlignment.Top
		title.TextColor3 = Color3.fromRGB(230, 235, 242)
		title.Text = string.sub(job.prompt or "Monsteria 3D Asset", 1, 105)
		title.Parent = row

		local stats = Instance.new("TextLabel")
		stats.BackgroundTransparency = 1
		stats.Position = UDim2.fromOffset(9, 47)
		stats.Size = UDim2.new(1, -105, 0, 25)
		stats.Font = Enum.Font.Code
		stats.TextSize = 10
		stats.TextXAlignment = Enum.TextXAlignment.Left
		stats.TextColor3 = Color3.fromRGB(160, 190, 180)
		local s = job.mesh_stats or {}
		local rig = job.rig_stats or {}
		stats.Text = string.format("%s parts · %s triangles · %s bones · %s clips", tostring(s.parts or "?"), tostring(s.triangles or "?"), tostring(rig.bones or 0), tostring(rig.animations or 0))
		stats.Parent = row

		local importButton = Instance.new("TextButton")
		importButton.Size = UDim2.fromOffset(82, 34)
		importButton.Position = UDim2.new(1, -91, 0, 24)
		importButton.BackgroundColor3 = Color3.fromRGB(61, 119, 105)
		importButton.BorderSizePixel = 0
		importButton.Font = Enum.Font.GothamSemibold
		importButton.TextSize = 11
		importButton.TextColor3 = Color3.new(1, 1, 1)
		importButton.Text = "IMPORT"
		importButton.Parent = row
		importButton.MouseButton1Click:Connect(function()
			importButton.Active = false
			importButton.Text = "…"
			local success, imported, importedBones, importedAnimations, importedTracks, importedObjectAnimations, importedModel, importedPivot = pcall(importMeshAsset, job)
			if success then
				autoImportedJobs[job.job_id] = true
				autoImportCursor = math.max(autoImportCursor, tonumber(job.created_at) or 0)
				plugin:SetSetting("MonsteriaAutoImportCursor", autoImportCursor)
				currentImportedModel = importedModel
				showAnimationControls(importedTracks, importedObjectAnimations, importedModel, importedPivot)
				if audioIdBox.Text:gsub("%s+", "") ~= "" then applyAudioAsset() end
				local rigMessage = importedBones > 0 and (" with " .. tostring(importedBones) .. " native weighted skinning bones") or ""
				local animationMessage = importedAnimations > 0 and (" and " .. tostring(importedAnimations) .. " local animation previews") or ""
				local effectMessage = (importedModel:GetAttribute("Monsteria_VFX_Layers") or 0) > 0 and " with generated VFX emitters" or ""
				local audioMessage = importedModel:FindFirstChild("Monsteria_SFX_UPLOAD_REQUIRED", true) and " · upload the included WAV, then apply its Roblox audio ID above" or ""
				setStatus("Imported " .. tostring(imported) .. " editable mesh part(s)" .. rigMessage .. animationMessage .. effectMessage .. audioMessage .. ". The place was not published.")
				importButton.Text = "DONE"
			else
				setStatus(tostring(imported), true)
				importButton.Text = "RETRY"
				importButton.Active = true
			end
		end)
	end
	list.CanvasSize = UDim2.fromOffset(0, layout.AbsoluteContentSize.Y + 12)
	setStatus(autoImportedMessage or ("Connected · " .. tostring(#jobs) .. " completed build(s) available."))
end

autoImportButton.MouseButton1Click:Connect(function()
	if autoImportEnabled then
		autoImportEnabled = false
		plugin:SetSetting("MonsteriaAutoImport", false)
		autoImportButton.Text = "AUTO IMPORT OFF"
		autoImportButton.BackgroundColor3 = Color3.fromRGB(70, 76, 88)
		setStatus("Auto import paused.")
		return
	end
	local ok, result = pcall(function() return request("/api/roblox/bridge/jobs") end)
	if not ok then setStatus(tostring(result), true); return end
	autoImportCursor = 0
	for _, job in ipairs(result.jobs or {}) do
		autoImportCursor = math.max(autoImportCursor, tonumber(job.created_at) or 0)
	end
	plugin:SetSetting("MonsteriaAutoImportCursor", autoImportCursor)
	autoImportEnabled = true
	plugin:SetSetting("MonsteriaAutoImport", true)
	autoImportButton.Text = "AUTO IMPORT ON"
	autoImportButton.BackgroundColor3 = Color3.fromRGB(61, 119, 105)
	setStatus("Auto import armed. New assets created by ChatGPT will be imported into this open place.")
end)

task.spawn(function()
	while true do
		task.wait(12)
		if autoImportEnabled and widget.Enabled and plugin:GetSetting("MonsteriaBridgeToken") then
			pcall(refreshBuilds)
		end
	end
end)

connectButton.MouseButton1Click:Connect(function()
	local token = tokenBox.Text:gsub("%s+", "")
	if #token < 20 then
		setStatus("The bridge token looks incomplete.", true)
		return
	end
	plugin:SetSetting("MonsteriaBridgeToken", token)
	setStatus("Token saved. Checking connection…")
	refreshBuilds()
end)

refreshButton.MouseButton1Click:Connect(refreshBuilds)
clearButton.MouseButton1Click:Connect(function()
	plugin:SetSetting("MonsteriaBridgeToken", nil)
	tokenBox.Text = ""
	clearRows()
	currentImportedModel = nil
	setStatus("Bridge token cleared.")
end)

openButton.Click:Connect(function()
	widget.Enabled = not widget.Enabled
	if widget.Enabled and plugin:GetSetting("MonsteriaBridgeToken") then
		refreshBuilds()
	end
end)

widget:BindToClose(function()
	widget.Enabled = false
end)
