"""One build option resolver for full profiles, local edits and previews.

Power requests are axes, not a bundle of implicit defaults. Firmware spellings
(e.g. stock vs 256) stay in the adapter, never in the UI.
"""
from __future__ import annotations

if __package__:
    from . import common, feature_catalog as catalog, feature_evidence, target_identity, ttl_groups
else:
    import common
    import feature_catalog as catalog
    import feature_evidence
    import target_identity
    import ttl_groups


MINIMUM = ("stock", "256", "512", "1024", "2048", "4096", "8192")
MAXIMUM = ("stock", "1.1", "1.3")
AXES = {"min_power": MINIMUM, "max_power": MAXIMUM}
DOMAIN = {k: spec[0] for k, spec in catalog.OPTIONS.items()}
POWER_FIELDS = {k for k, domain in DOMAIN.items() if domain in ("power_min", "power_max")}


def _choices(spec: dict) -> set[str]:
    return {str(v["value"] if isinstance(v, dict) else v) for v in spec.get("choices", ())}


def _minimum(did: str, specs: dict, value: str) -> tuple[dict, str | None]:
    """Return an exact spelling or the supported range containing the request."""
    if "min_power" in specs:
        values = _choices(specs["min_power"])
        pick = value
        if value == "stock" and "stock" not in values:
            pick = "256"
        elif value == "512" and "512" not in values and did in catalog.NATIVE_512:
            pick = "stock"
        if pick in values:
            return {"min_power": pick}, "512" if pick == "stock" and did in catalog.NATIVE_512 else pick
        return {}, None
    # 256 is never an alias for disabling unlock flags. No known enum,
    # no change. A request beyond a build's ceiling must not get brighter.
    if value == "256":
        return {}, None
    low = {k: False for k in ("unlock_512", "unlock_1024", "unlock_8192") if k in specs}
    native = did in catalog.NATIVE_512
    if not low:
        return {}, None
    if value == "stock" or (native and value == "512"):
        return low, "512" if native else "stock"
    if value == "512" and "unlock_512" in low:
        return {**low, "unlock_512": True}, "512"
    if value in ("512", "1024") and "unlock_1024" in low:
        actual = "1024"
    elif value in ("2048", "4096", "8192") and "unlock_8192" in low:
        low["unlock_8192"] = True
        actual = "8192"
    else:
        return {}, None
    if "unlock_1024" in low:
        low["unlock_1024"] = True
    if "unlock_512" in low:
        low["unlock_512"] = bool(specs["unlock_512"].get("default", False))
    return low, actual


def _maximum(specs: dict, value: str) -> tuple[dict, str | None]:
    changes = {}
    if "overdrive_level" in specs:
        level = "off" if value == "stock" else value
        if level in _choices(specs["overdrive_level"]):
            changes["overdrive_level"] = level
        elif level != "off" or "overdrive_11" not in specs:
            return {}, None
    elif value == "1.3":
        return {}, None
    if "overdrive_11" in specs:
        changes["overdrive_11"] = value != "stock"
    return changes, value if changes else None


def power_axis(info: dict, axis: str, request: str) -> dict:
    value = str(request).strip().lower()
    if axis not in AXES or value not in AXES[axis]:
        raise common.PatchError(f"无效功率选项 {axis}={value}")
    specs = {o["id"]: o for o in info.get("options", ()) if isinstance(o, dict) and o.get("id")}
    if ("sha256" in info or "original_sha256" in info) and not target_identity.identify(info)["matched"]:
        return {"requested": value, "actual": None, "status": "unmapped", "patch": {}}
    if axis == "min_power":
        patch, actual = _minimum(info.get("id", ""), specs, value)
    else:
        patch, actual = _maximum(specs, value)
    status = "unmapped" if not patch else "exact" if actual == value or value == "stock" else "range"
    return {"requested": value, "actual": actual, "status": status, "patch": patch}


def power_table(info: dict) -> dict:
    """Small, deterministic UI table. Nothing in it is an optical measurement."""
    return {axis: {v: power_axis(info, axis, v) for v in values} for axis, values in AXES.items()}


def power_change(info: dict, minimum=None, maximum=None) -> dict:
    patch, results = {}, {}
    for axis, value in (("min_power", minimum), ("max_power", maximum)):
        if value is not None:
            item = power_axis(info, axis, value)
            patch.update(item["patch"])
            results[axis] = item
    return {"patch": patch, "axes": results}


def map_unified_options(info: dict, request: dict | None) -> dict:
    """Translate only submitted fields, including explicit legacy power_ext."""
    if request is None:
        return {}
    if not isinstance(request, dict):
        raise common.PatchError("统一配置必须是对象")
    req = common.canonical_option_inputs(info, request)
    for k in ("native_ttl", "power_ext", "anti_replay", "touch_ui", "led_suite", "led_mgr", "led_prog", "usb_trigger"):
        if k in req and not isinstance(req[k], bool):
            raise common.PatchError(f"{k} 必须是布尔值")
    if "led_mgr" in req:
        req["led_suite"] = req["led_mgr"]
    elif "led_prog" in req and any("program" in o.get("lighting_features", ()) for o in info.get("options", ())):
        req.setdefault("led_suite", req["led_prog"])
    if "power_ext" in req:
        req.setdefault("min_power", "1024" if req["power_ext"] else "stock")
        req.setdefault("max_power", "1.1" if req["power_ext"] else "stock")
    for k in AXES:
        if k in req and req[k] is None:
            raise common.PatchError(f"{k} 不能为空")
    patch = power_change(info, req.get("min_power"), req.get("max_power"))["patch"]
    for opt in info.get("options", ()):
        k = opt["id"]
        if k == "tx_id" and "tx_id" in req:
            tx_id = str(req["tx_id"])
            if tx_id not in _choices(opt):
                raise common.PatchError("机位编号不在可选范围内")
            patch[k] = tx_id
        elif k in ("native_ttl", "touch_ui", "ui_redesign", "anti_replay", "led_mgr", "usb_trigger"):
            name = {"ui_redesign": "touch_ui", "led_mgr": "led_suite"}.get(k, k)
            if name in req:
                patch[k] = req[name]
    return patch


def option_states(info: dict, requested: dict, explicit: dict, normalized: dict) -> dict:
    """Explain build effects without overwriting the user's choices or promising output."""
    did = info["id"] if target_identity.identify(info)["matched"] else ""
    base = catalog.panel_base_options(did, normalized)
    prerequisites = catalog.KEY_MENU_DEPENDENCIES.get(did, {})
    result = {}
    for key, value in requested.items():
        state = "selected" if key in explicit else "default"
        effective, reason, via = normalized[key], "", []
        if not did:
            state, effective, reason = "unverified", None, "底包未核实，仅保留构建选择"
        elif effective != value:
            state = "derived"
            via = [o["id"] for o in info["options"] if key in o.get("implies", ())
                   and common._is_option_active(o, normalized[o["id"]])]
            reason = "由" + "、".join(catalog.OPTIONS.get(k, (None, k))[1] for k in via) + "联动开启"
        elif key == "id99_ttl" and not catalog.id_switch(did, normalized):
            state, effective, reason, via = "unavailable", None, "选用 ID=99 兼容构建后生效", ["mode"]
        elif catalog.id_switch(did, normalized) and key in catalog.ID99_TTL:
            missing = [k for k in catalog.ID99_TTL if k != key and not normalized.get(k)]
            if missing:
                state, effective, reason, via = (
                    "unavailable", None, "此兼容配置需同时开启 ID=99 线性 TTL 和 TTL 发射", missing
                )
        elif key == "ui_redesign":
            via = [k for k in catalog.UI_OVERRIDES.get(did, ()) if normalized.get(k)]
            if via:
                reason = "由" + "、".join(catalog.OPTIONS[k][1] for k in via) + "接管界面"
                state, effective = "overridden", None
        elif key == "unlock_512" and did in catalog.NATIVE_512:
            state, effective, reason = "compatibility", None, "本版原生支持 1/512，仅保留旧配置字段"
        elif key == "tx_id" and not normalized.get("anti_replay"):
            state, effective, reason, via = "unavailable", None, "开启抗重放后使用机位编号", ["anti_replay"]
        elif key in prerequisites and not normalized.get(prerequisites[key]):
            state, effective, reason, via = "unavailable", None, "已保留选择，操作需要第 14 项 KEY 菜单", [prerequisites[key]]
        elif key == "overdrive_level" and normalized.get("overdrive_11") is False:
            state, effective, reason, via = "unavailable", None, "超频开关关闭", ["overdrive_11"]
        elif key == "overdrive_11" and normalized.get("overdrive_level") == "off":
            state, effective, reason, via = "overridden", False, "上限设为 1/1", ["overdrive_level"]
        result[key] = {"label": catalog.OPTIONS.get(key, (None, key))[1],
                       "requested": value, "explicit": key in explicit, "effective": effective,
                       "state": state, "reason": reason, "via": via}
        if base[key] != normalized[key] and key in ("unlock_512", "unlock_1024"):
            result[key].update(base=True, effective=True, via=["unlock_8192"], state="derived",
                               reason="实验低档已包含此档，保留原面板选择")
        elif base[key] != normalized[key]:
            result[key].update(base=base[key], via=["unlock_8192"], state="layered",
                               reason="实验低档共用底层实现，面板单独记录选择")
    return result


def edit_options(info: dict, current: dict, edits: dict, *, reset=()) -> dict:
    """Preview an atomic sparse edit. Omission, reset and explicit False are distinct."""
    if not isinstance(current, dict) or not isinstance(edits, dict):
        raise common.PatchError("选项更新必须为对象")
    _, old_saved, before = common.resolve_options(info, current)
    edits = common.canonical_option_inputs(info, edits)
    if not isinstance(reset, (list, tuple)) or any(not isinstance(k, str) for k in reset):
        raise common.PatchError("复位项无效或与编辑冲突")
    aliases = common.option_aliases(info)
    reset = tuple(aliases.get(k, k) for k in reset)
    if (any(k not in before for k in reset) or set(reset).intersection(edits)
            or ("led_mgr" in reset and "led_prog" in edits)):
        raise common.PatchError("复位项无效或与编辑冲突")
    base = {k: v for k, v in old_saved.items() if k not in reset}
    # A legacy program choice is only an import fallback. It cannot override
    # an explicit suite choice, including an explicit False from an earlier edit.
    requested, saved, after = common.resolve_options(info, {**base, **edits})
    changed = {k: v for k, v in after.items() if before[k] != v}
    submitted = set(edits) | set(reset)
    if "led_prog" in edits:
        submitted.add("led_mgr")
    dependencies = {k: v for k, v in changed.items() if k not in submitted or requested[k] != v}
    states = option_states(info, requested, saved, after)
    for k, item in states.items():
        if item["state"] == "derived" and any(name in changed for name in item["via"]):
            dependencies[k] = item["effective"]
    return {"before": before, "requested": requested, "after": after, "changed": changed,
            "dependencies": dependencies, "saved": saved,
            "states": states}


PROFILE_SCHEMA = 1


def _binding(info: dict) -> dict:
    identity = target_identity.identify(info)
    if not identity["matched"]:
        raise common.PatchError("当前版本未经核实，不能导入或保存设置")
    return {"schema": PROFILE_SCHEMA, "target_id": identity["target_id"],
            "input_sha256": identity["input_sha256"]}


def build_profile(info: dict, current: dict) -> dict:
    """Only explicit build options. Never include pairing material, scene or shot data."""
    return {**_binding(info), "options": common.resolve_options(info, current)[1]}


def import_options(info: dict, data: dict) -> dict:
    """Read a pinned profile or an explicitly supplied flat legacy option map."""
    binding = _binding(info)
    if not isinstance(data, dict):
        raise common.PatchError("配置必须是对象")
    if not set(data).intersection((*binding, "options")):
        return common.resolve_options(info, data)[1]
    if (set(data) != set(binding) | {"options"} or type(data.get("schema")) is not int
            or any(data.get(k) != v for k, v in binding.items()) or not isinstance(data["options"], dict)):
        raise common.PatchError("配置格式、目标或底包摘要不匹配")
    return common.resolve_options(info, data["options"])[1]


def preview_profile(info: dict, current: dict, *, edits=None, profile=None, reset=()) -> dict:
    """Common caller for read-only previews, imports, explicit edits and reset."""
    if profile is not None:
        if edits is not None or reset:
            raise common.PatchError("导入与局部编辑必须分别预览")
        choices = import_options(info, profile)
        if "schema" in profile:
            # Restoring an exact snapshot removes stale overrides. A legacy
            # flat object, on the other hand, only supplies a partial edit.
            reset = list(common.option_choices(info, current)[1].keys() - choices.keys())
        # An explicit switch takes precedence over the retired field on import.
        if "led_prog" in profile and "led_mgr" not in profile and "led_mgr" in current:
            choices.pop("led_mgr", None)
        edits = choices
    result = edit_options(info, current, {} if edits is None else edits, reset=reset)
    row = presentation(project(info, result["saved"]))
    return {**result, "identity": row["identity"], "capabilities": row["capabilities"],
            "summary": row["summary"], "lines": option_lines(row), "usage": row.get("usage", {}),
            "profile": build_profile(info, result["saved"]) if row["identity"]["matched"] else None}


def preview_request(info: dict, data: dict) -> dict:
    allowed = {"device", "current", "edits", "profile", "reset"}
    if (not isinstance(data, dict) or set(data) - allowed or data.get("device", info["id"]) != info["id"]
            or not isinstance(data.get("reset", []), list)
            or any(not isinstance(data[k], dict) for k in ("current", "edits", "profile") if k in data)):
        raise common.PatchError("预览请求包含无效字段或目标不匹配")
    return preview_profile(info, data.get("current", {}), edits=data.get("edits"),
                           profile=data.get("profile"), reset=data.get("reset", ()))


def preview(info: dict, current: dict, *, minimum=None, maximum=None) -> dict:
    result = power_change(info, minimum, maximum)
    previewed = edit_options(info, current, result["patch"])
    allowed = {DOMAIN[k] for k in result["patch"]}
    if any(DOMAIN.get(k) not in allowed for k in previewed["changed"]):
        raise common.PatchError("此设置会影响另一项功能，请单独核对")
    return {**result, **previewed}


def _value(value):
    if value is None:
        return "当前不生效"
    return ("开" if value else "关") if type(value) is bool else str(value)


def option_lines(row: dict, *, warnings_only=False) -> list[str]:
    lines = []
    for key, entry in row["option_states"].items():
        if warnings_only and not entry["reason"]:
            continue
        label = entry["label"]
        value = _value(entry["requested"])
        text = f"{label} · " + ("选择" if entry["explicit"] else "默认") + value
        if entry["requested"] != entry["effective"]:
            text += " → " + _value(entry["effective"])
        if "base" in entry:
            text += " · 底层 " + _value(entry["base"])
        if entry["reason"]:
            text += " · " + entry["reason"]
        lines.append(text)
    return lines


def panel_summary(row: dict) -> str:
    caps = row["capabilities"]
    if not row["identity"]["matched"]:
        return "版本待核，未列机内入口"
    labels = {o["id"]: o.get("label") or o["id"] for o in row["options"]}
    parts = []
    for code in ("A03", "A04", "B06", "C02", "C03"):
        control = caps["controls"].get(code)
        if not control:
            continue
        if control["state"] == "unavailable":
            state = control["condition"]["hint"]
        elif control["missing"]:
            state = "需开启" + "和".join(f"「{labels.get(k, k)}」" for k in control["missing"])
        elif code == "B06":
            state = f" P1–P{caps['presets']}"
        else:
            state = "已编入" if control["requires"] else "内置"
        parts.append(control["label"] + state)
    radio = caps["radio"]
    if radio["mode_link_tx"]:
        # Display the current build's location and Chinese body caption without
        # passing the raw device-route token to the Chinese build summary.
        did = row["id"]
        entry = radio["mode_link_entry"]
        if did in catalog.X5:
            entry = "本次构建：TTL 页第二行，中文机身显示「同步」"
        elif did in catalog.X3:
            entry = "无线配对页底部" if radio["touch_key"] else "分组设置"
        elif did in catalog.IT30 | catalog.V100 | catalog.V480:
            entry = "机身设置"
        parts.append("主控模式联动（默认关）：" + entry)
    if radio["mode_link_rx"]:
        parts.append("无线接收时按频道和 ID 跟随模式")
    if radio["touch_switch"] == "disabled":
        parts.append("触屏快捷入口关闭")
        if radio["entry"]:
            parts.append(radio["entry"])
    if caps["controls"].get("A13", {}).get("state") == "disabled":
        parts.append("当前未编入抗重放")
    if radio["ar_limit"]:
        parts.append(radio["ar_limit"])
    if radio["pairing"] == "id99":
        parts.append(radio["entry"])
    if radio["pairing"] == "unavailable":
        parts.append("KEY 菜单未编入")
    parts.extend(item["detail"] for item in radio["resources"] if item["use"] == "replaced")
    return " · ".join(parts)


def _localize_properties(row: dict, keys, *, ttl_device: str = "") -> None:
    for key in keys:
        if isinstance(row.get(key), str):
            row[key] = (catalog.localize_ttl_instructions(ttl_device, row[key]) if ttl_device
                        else catalog.localize_radio_copy(row[key]))


def presentation(row: dict) -> dict:
    """Copy user-facing fields for a client; keep the raw build projection reusable."""
    view = dict(row)
    did = row["id"] if row["identity"]["matched"] else ""
    _localize_properties(view, ("notes", "danger_warning", "summary"))
    if isinstance(view.get("usage"), dict):
        view["usage"] = dict(view["usage"])
        for key in view["usage"]:
            _localize_properties(view["usage"], (key,), ttl_device=did if key == "native_ttl" else "")
    view["options"] = [dict(o) for o in row["options"]]
    for option in view["options"]:
        _localize_properties(option, ("label", "risk"))
        _localize_properties(option, ("description", "desc", "help"),
                             ttl_device=did if option["id"] == "native_ttl" else "")
    return view


def project(info: dict, current: dict | None = None) -> dict:
    """One projection for a default or edited build. Leave the device record intact."""
    identity = target_identity.identify(info)
    # New content with a reused ID may have different menu or storage layouts.
    # Keep its build schema; withhold our image-specific claims until reviewed.
    reviewed = identity["matched"]
    did = info["id"] if reviewed else ""
    row = catalog.describe(info, reviewed=reviewed)
    requested, explicit, options = common.resolve_options(info, current)
    row["option_states"] = option_states(info, requested, explicit, options)
    row["identity"] = identity
    lighting = next((o.get("lighting_features", ()) for o in row["options"] if o["id"] == "led_mgr"), ())
    row["capabilities"] = catalog.capabilities(did, options, lighting=lighting)
    row["capabilities"]["radio"] = catalog.radio_profile(row, row["capabilities"], options)
    radio = row["capabilities"]["radio"]
    if radio.get("pairing") == "id99":
        row["usage"] = {**row["usage"], "toggle": radio["entry"], "side_effect": radio["impact"],
                        "tip": ("默认使用原版 TTL 发射。触摸界面从设置切换，简洁界面在 STEP 页点按 TTL。"
                                if row["capabilities"]["ttl_menu"]["tx"]["enabled"]
                                else "此构建保留原版 TTL 发射。")}
    row["capabilities"]["assessments"] = feature_evidence.assessments(did)
    if did in catalog.TX:
        row["capabilities"]["ttl_profiles"] = {
            mount: {
                protocol: {sync: ttl_groups.limits(identity, protocol, sync, mount=mount)
                           for sync in ("FRONT", "REAR", "HSS")}
                for protocol in ("standard", "linear")
            }
            for mount in identity["mount"].split("/")
        }
    if did in ttl_groups.C_PACKETS and target_identity.verified(identity):
        row["capabilities"]["ttl_packet_layouts"] = {
            layout: {"simultaneous": count, "input_route": route}
            for layout, (count, route) in ttl_groups.C_LAYOUTS.items()
        }
    row["power"] = power_table(info) if reviewed else {}
    row["summary"] = panel_summary(row)
    return row
