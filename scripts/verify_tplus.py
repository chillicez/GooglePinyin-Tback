#!/usr/bin/env python3
"""Static consistency checks for the independently rebuilt T+ layout."""

from __future__ import annotations

import argparse
import string
import xml.etree.ElementTree as ET
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
RES = ROOT / "patches" / "res"
ANDROID_ID = "{http://schemas.android.com/apk/res/android}id"

PAIR_ROWS = (
    ("qw", "er", "ty", "ui", "op"),
    ("as", "df", "gh", "jk"),
    ("zx", "cv", "bn"),
)
EXPECTED_PAIRS = tuple(pair for row in PAIR_ROWS for pair in row)
EXPECTED_NORMAL_IDS = tuple(f"@id/softkey_tplus_{pair}" for pair in EXPECTED_PAIRS)
PAIR_ALTERNATES = tuple("123456789@！？")
PAIR_ALTERNATE_KEYCODES = (
    "KEYCODE_1", "KEYCODE_2", "KEYCODE_3", "KEYCODE_4", "KEYCODE_5",
    "KEYCODE_6", "KEYCODE_7", "KEYCODE_8", "KEYCODE_9", "AT",
    "PLAIN_TEXT", "PLAIN_TEXT",
)
PAIR_UP_DATA = ("*", "+", "-", "=", "/", "\\#", "、", "：", "（）", "～", "“”", "_")
PAIR_UP_KEYCODES = (
    "STAR", "PLUS", "MINUS", "EQUALS", "SLASH", "POUND",
    "PLAIN_TEXT", "PLAIN_TEXT", "PLAIN_TEXT", "PLAIN_TEXT",
    "PLAIN_TEXT", "PLAIN_TEXT",
)


def require(condition: bool, message: str) -> None:
    if not condition:
        raise AssertionError(message)


def parse(path: Path) -> ET.Element:
    require(path.is_file(), f"Missing XML resource: {path}")
    return ET.parse(path).getroot()


def verify_xml_syntax() -> None:
    files = sorted((RES / "layout").glob("*tplus*.xml"))
    files += sorted((RES / "xml").glob("*tplus*.xml"))
    files += sorted(RES.glob("values*/tplus.xml"))
    require(len(files) == 11, f"Expected 11 T+ XML resources, found {len(files)}")
    for path in files:
        parse(path)


def verify_softkeys() -> None:
    root = parse(RES / "xml" / "softkeys_input_zh_cn_pinyin_tplus.xml")
    lists = root.findall("./softkeys/softkey_list")
    require(len(lists) == 4, "Expected pair and single-key T+ lists for both cases")
    pair_lists = lists[:2]
    single_lists = lists[2:]
    require(
        [item.get("template_id") for item in pair_lists]
        == ["@id/softkey_template_tplus_pair", "@id/softkey_template_tplus_pair_upper"],
        "T+ pair lists use unexpected templates",
    )
    require(
        all(item.get("splitter") == " " for item in lists),
        "Every T+ long-press list must split popup candidates on spaces",
    )
    require(
        all(item.get("template_id") is None for item in single_lists),
        "Single-letter T+ lists must contain their full softkey definitions",
    )
    require(
        not root.findall("./softkeys/softkey"),
        "Direct T+ softkeys bypass popup candidate splitting",
    )

    for index, expected_upper in enumerate((False, True)):
        keys = pair_lists[index].findall("softkey")
        require(len(keys) == len(EXPECTED_PAIRS), "Unexpected T+ pair count")
        for key, expected_pair, alternate, alternate_keycode, up_data, up_keycode in zip(
            keys,
            EXPECTED_PAIRS,
            PAIR_ALTERNATES,
            PAIR_ALTERNATE_KEYCODES,
            PAIR_UP_DATA,
            PAIR_UP_KEYCODES,
            strict=True,
        ):
            pair = expected_pair.upper() if expected_upper else expected_pair
            prefix = "@id/softkey_tplus_up_" if expected_upper else "@id/softkey_tplus_"
            require(key.get("id") == prefix + expected_pair, f"Wrong key id for {pair}")
            require(key.get("press_data") == pair, f"Wrong press data for {pair}")
            require(key.get("left_data") == pair[0], f"Wrong left slide for {pair}")
            require(key.get("right_data") == pair[1], f"Wrong right slide for {pair}")
            require(key.get("keycode_left") == pair[0].upper(), f"Wrong left keycode for {pair}")
            require(key.get("keycode_right") == pair[1].upper(), f"Wrong right keycode for {pair}")
            expected_popup = f"{alternate} {up_data} {expected_pair[0]} {expected_pair[1]} " \
                f"{expected_pair[0].upper()} {expected_pair[1].upper()}"
            require(key.get("alternate_data") == alternate, f"Wrong corner label for {pair}")
            require(key.get("keycode_alternate") == alternate_keycode, f"Wrong down-slide keycode for {pair}")
            require(key.get("long_press_data") == expected_popup, f"Wrong long-press menu for {pair}")
            require(key.get("up_data") == up_data, f"Wrong up-slide data for {pair}")
            require(key.get("keycode_up") == up_keycode, f"Wrong up-slide keycode for {pair}")

    templates = root.findall("./softkeys/softkey_template")
    for template in templates:
        require(template.get("layout") == "@layout/softkey_tplus", "T+ pair template lacks dual-corner labels")
        long_press = template.find("action[@type='LONG_PRESS']")
        require(long_press is not None, "T+ pair template lacks long press")
        require(long_press.get("data") == "$long_press_data$", "T+ pair popup does not use its menu data")
        require(long_press.get("keycode") == "PLAIN_TEXT", "T+ pair popup lacks a text keycode")
        require(long_press.get("intention") == "COMMIT", "T+ pair popup must commit text")
        require(
            long_press.get("popup_layout") == "@attr/PopupBubbleRectangularLayout",
            "T+ pair popup must use the multi-candidate rectangular layout",
        )
        slide_down = template.find("action[@type='SLIDE_DOWN']")
        require(slide_down is not None, "T+ pair template lacks down-slide symbols")
        require(slide_down.get("data") == "$alternate_data$", "Down slide must use the printed corner symbol")
        require(slide_down.get("keycode") == "$keycode_alternate$", "Down slide lacks its symbol keycode")
        require(slide_down.get("intention") == "COMMIT", "Down slide must commit its symbol")
        slide_up = template.find("action[@type='SLIDE_UP']")
        require(slide_up is not None, "T+ pair template lacks up-slide punctuation")
        require(slide_up.get("data") == "$up_data$", "Up slide does not use per-key punctuation")
        labels = {label.get("location"): label.get("value") for label in template.findall("label")}
        require(labels.get("@id/label_footer") == "$up_data$", "Upper-left label does not show up-slide data")
        require(labels.get("@id/label_sup") == "$alternate_data$", "Upper-right label does not show down-slide data")

    single_keys = {
        key.get("id"): key
        for single_list in single_lists
        for key in single_list.findall("softkey")
    }
    require(
        [len(single_list.findall("softkey")) for single_list in single_lists] == [2, 2],
        "Expected lowercase and uppercase L/M popup lists",
    )
    for suffix, letter, punctuation, popup, down, up in (
        ("l", "l", "-", "0 —— l L", "0", "——"),
        ("m", "m", "'", "→ …… m M", "→", "……"),
        ("up_l", "L", "-", "0 —— l L", "0", "——"),
        ("up_m", "M", "'", "→ …… m M", "→", "……"),
    ):
        key = single_keys.get(f"@id/softkey_tplus_{suffix}")
        require(key is not None, f"Missing single-letter key {suffix}")
        require(key.get("layout") == "@layout/softkey_tplus", f"Single key {suffix} lacks dual-corner labels")
        press = key.find("action[@type='PRESS']")
        long_press = key.find("action[@type='LONG_PRESS']")
        slide = key.find("action[@type='SLIDE_RIGHT']")
        slide_down = key.find("action[@type='SLIDE_DOWN']")
        slide_up = key.find("action[@type='SLIDE_UP']")
        require(press is not None and press.get("data") == letter, f"Wrong press for {suffix}")
        require(long_press is not None, f"Missing popup for {suffix}")
        require(long_press.get("data") == popup, f"Wrong long-press menu for {suffix}")
        require(long_press.get("popup_label") == popup, f"Wrong popup label for {suffix}")
        require(long_press.get("keycode") == "PLAIN_TEXT", f"Wrong popup keycode for {suffix}")
        require(long_press.get("intention") == "COMMIT", f"Wrong popup intention for {suffix}")
        require(
            long_press.get("popup_layout") == "@attr/PopupBubbleRectangularLayout",
            f"Wrong popup layout for {suffix}",
        )
        require(slide is not None and slide.get("data") == punctuation, f"Wrong slide for {suffix}")
        require(slide_down is not None and slide_down.get("data") == down, f"Wrong down slide for {suffix}")
        require(slide_up is not None and slide_up.get("data") == up, f"Wrong up slide for {suffix}")
        labels = {label.get("location"): label.get("value") for label in key.findall("label")}
        require(labels.get("@id/label_footer") == up, f"Wrong upper-left label for {suffix}")
        require(labels.get("@id/label_sup") == down, f"Wrong upper-right label for {suffix}")

    covered = "".join(EXPECTED_PAIRS) + "lm"
    require(len(covered) == 26, "T+ layout does not contain 26 letter positions")
    require(set(covered) == set(string.ascii_lowercase), "T+ layout does not cover A-Z exactly once")


def verify_layout_and_mapping() -> None:
    softkey_layout = parse(RES / "layout" / "softkey_tplus.xml")
    corner_labels = {
        child.get(ANDROID_ID): child
        for child in softkey_layout
        if child.get(ANDROID_ID) in {"@id/label_footer", "@id/label_sup"}
    }
    require(set(corner_labels) == {"@id/label_footer", "@id/label_sup"}, "T+ corner labels are incomplete")
    android_gravity = "{http://schemas.android.com/apk/res/android}layout_gravity"
    require(
        corner_labels["@id/label_footer"].get(android_gravity) == "left|top",
        "Up-slide label must be placed in the upper-left corner",
    )

    layout = parse(RES / "layout" / "keyboard_tplus_input_area.xml")
    rows = layout.findall("LinearLayout")
    require([len(list(row)) for row in rows] == [5, 5, 6], "Expected T+ row geometry 5/5/6")

    expected_views = (
        "qw", "er", "ty", "ui", "op",
        "as", "df", "gh", "jk", "l",
        "zx", "cv", "bn", "m",
    )
    actual_views = []
    for element in layout.iter():
        resource_id = element.get(ANDROID_ID, "")
        if resource_id.startswith("@id/key_pos_tplus_"):
            actual_views.append(resource_id.removeprefix("@id/key_pos_tplus_"))
    require(tuple(actual_views) == expected_views, "T+ visual key order changed")

    mapping = parse(RES / "xml" / "keymapping_body_zh_cn_pinyin_tplus.xml")
    # Framework XML represents NORMAL with the first state-less key_mapping.
    normal = mapping.find("key_mapping")
    require(normal is not None and normal.get("state") is None, "Missing default T+ key mapping")
    mapped = {
        item.get("key_id")
        for item in normal.findall("mapping")
        if item.get("view_id", "").startswith("@id/key_pos_tplus_")
    }
    require(mapped == set(EXPECTED_NORMAL_IDS) | {
        "@id/softkey_tplus_l",
        "@id/softkey_tplus_m",
    }, "NORMAL T+ key mapping is incomplete")

    keyboard = parse(RES / "xml" / "keyboard_zh_cn_pinyin_tplus.xml")
    handler_nodes = keyboard.findall("./keyboard/view[@type='body']/motion_event_handler")
    handlers = {handler.get("class") for handler in handler_nodes}
    require(
        handler_nodes[0].get("class")
        == "com.google.android.apps.inputmethod.libs.hmm.StrokeFilterMotionEventHandler",
        "Stroke capture handler must be registered before BasicMotionEventHandler",
    )
    require(
        handler_nodes[0].get("preference_key")
        == "@string/tplus_stroke_filter_preference_key",
        "Stroke capture handler must use the stable default-off preference",
    )
    require(
        "com.google.android.apps.inputmethod.pinyin.keyboard.PinyinGestureHandler" in handlers,
        "T+ gesture motion handler is missing",
    )
    require(
        "com.google.android.apps.inputmethod.pinyin.keyboard.PinyinKeyboardLayoutHandler" in handlers,
        "T+ gesture layout handler is missing",
    )


def verify_decoded(decoded: Path) -> None:
    framework = (decoded / "res" / "xml" / "framework_chinese_soft.xml").read_text(encoding="utf-8")
    require(framework.count('@xml/ime_zh_cn_pinyin_tplus') == 1, "Decoded IME list lacks one T+ entry")

    processor = decoded / (
        "smali/com/google/android/apps/inputmethod/pinyin/ime/hmm/"
        "HmmPinyinT9DecodeProcessor.smali"
    )
    processor_text = processor.read_text(encoding="utf-8")
    require(processor_text.count("TPlusKeyMapping;->containsKey") == 1, "T+ processor hook missing or duplicated")
    require(processor_text.count("T9KeyMapping;->containsKey") == 1, "Original T9 branch missing or duplicated")

    helper = decoded / "smali/com/google/android/apps/inputmethod/libs/hmm/TPlusKeyMapping.smali"
    require(helper.is_file(), "Decoded TPlusKeyMapping helper is missing")
    punctuation_helper = decoded / (
        "smali/com/google/android/apps/inputmethod/libs/framework/core/"
        "PairedPunctuationCompat.smali"
    )
    require(punctuation_helper.is_file(), "Decoded paired-punctuation helper is missing")
    punctuation_text = punctuation_helper.read_text(encoding="utf-8")
    for pair, escaped in (
        ("（）", r"\uff08\uff09"),
        ("“”", r"\u201c\u201d"),
        ('\"\"', r'\"\"'),
    ):
        require(
            pair in punctuation_text or escaped in punctuation_text,
            f"Paired-punctuation helper lacks {pair}",
        )
    service = decoded / (
        "smali/com/google/android/apps/inputmethod/libs/framework/core/"
        "GoogleInputMethodService.smali"
    )
    require(
        service.read_text(encoding="utf-8").count("PairedPunctuationCompat;->handle") == 1,
        "Paired-punctuation service hook is missing or duplicated",
    )
    gesture_extractor = (decoded / "smali/bdy.smali").read_text(encoding="utf-8")
    for instruction in (
        "Ljava/lang/String;->length()I",
        "Ljava/lang/String;->codePointAt(I)I",
        "add-int/lit8 v1, v1, 0x1",
        "Ljava/util/List;->add(Ljava/lang/Object;)Z",
    ):
        require(
            gesture_extractor.count(instruction) == 1,
            f"T+ multi-letter gesture instruction is missing or duplicated: {instruction}",
        )
    for relative in (
        "res/xml/ime_zh_cn_pinyin_tplus.xml",
        "res/xml/keyboard_zh_cn_pinyin_tplus.xml",
        "res/xml/softkeys_input_zh_cn_pinyin_tplus.xml",
        "res/layout/keyboard_tplus_input_area.xml",
    ):
        require((decoded / relative).is_file(), f"Decoded resource missing: {relative}")

    decoded_softkeys = parse(
        decoded / "res" / "xml" / "softkeys_input_zh_cn_pinyin_tplus.xml"
    )
    decoded_lists = decoded_softkeys.findall("./softkeys/softkey_list")
    require(len(decoded_lists) == 4, "Final APK does not contain all four T+ split lists")
    require(
        all(item.get("splitter") == " " for item in decoded_lists),
        "Final APK lost a T+ popup candidate splitter",
    )
    require(
        not decoded_softkeys.findall("./softkeys/softkey"),
        "Final APK still contains direct L/M keys that bypass popup splitting",
    )
    require(
        [len(item.findall("softkey")) for item in decoded_lists[2:]] == [2, 2],
        "Final APK has incomplete lowercase or uppercase L/M popup lists",
    )

    # A fresh patch keeps values/tplus.xml, while apktool merges value resources
    # into strings.xml and ids.xml when a rebuilt APK is decoded again.
    value_files = sorted((decoded / "res").glob("values*/*.xml"))
    values_text = "\n".join(path.read_text(encoding="utf-8") for path in value_files)
    require('name="pinyin_tplus_ime_label"' in values_text, "Decoded T+ label resource is missing")
    require('name="keyboard_zh_cn_pinyin_tplus"' in values_text, "Decoded T+ keyboard id is missing")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("decoded", nargs="?", type=Path, help="Optional post-patch apktool directory")
    args = parser.parse_args()

    verify_xml_syntax()
    verify_softkeys()
    verify_layout_and_mapping()
    if args.decoded is not None:
        verify_decoded(args.decoded.resolve())
    print("T+ static verification passed")


if __name__ == "__main__":
    main()
