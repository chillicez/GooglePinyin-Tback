#!/usr/bin/env python3
"""Apply TouchPal-style T+ dual-letter layout and stroke-filter patches.

Isolated from apply_patches.py so upstream ComebackGooglePinyinInput updates
can be merged or rebased with minimal conflict surface.
"""

from __future__ import annotations

import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _replace_once(path: Path, old: str, new: str) -> None:
    text = path.read_text(encoding="utf-8")
    count = text.count(old)
    if count != 1:
        raise RuntimeError(
            f"Expected 1 occurrence in {path}, found {count}:\n{old[:200]}"
        )
    path.write_text(text.replace(old, new, 1), encoding="utf-8", newline="\n")


def apply_tplus_patches(decoded: Path) -> None:
    """Apply all T+ layout and stroke-filter modifications to a decoded tree."""

    # Wire the native Simplified/Traditional Chinese Header shortcut into the
    # T+ Chinese keyboard, matching QWERTY, 9-key and stroke layouts.
    tplus_keyboard_xml = decoded / "res/xml/keyboard_zh_cn_pinyin_tplus.xml"
    _replace_once(
        tplus_keyboard_xml,
        '        <view layout="@layout/keyboard_prime_header" scalable="false" type="header">\n'
        '            <softkeys href="@xml/softkeys_header_prime" />',
        '        <view layout="@layout/keyboard_prime_header_chinese" scalable="false" type="header">\n'
        '            <softkeys href="@xml/softkeys_header_prime" />\n'
        '            <softkeys href="@xml/softkeys_header_simplified_traditional_toggle" />',
    )
    qwerty_header_marker = '            <include href="@xml/keymapping_header_zh_cn_pinyin_qwerty" />'
    _replace_once(
        tplus_keyboard_xml,
        qwerty_header_marker,
        qwerty_header_marker
        + '\n            <include href="@xml/keymapping_header_simplified_traditional_toggle" />',
    )

    # Register T+ alongside the original QWERTY, 9-key, stroke and handwriting
    # Chinese IMEs. The dashboard discovers available layouts from this list.
    _replace_once(
        decoded / "res/xml/framework_chinese_soft.xml",
        '    <include href="@xml/ime_zh_cn_pinyin_qwerty" />\n'
        '    <include href="@xml/ime_zh_cn_pinyin_9key" />',
        '    <include href="@xml/ime_zh_cn_pinyin_qwerty" />\n'
        '    <include href="@xml/ime_zh_cn_pinyin_9key" />\n'
        '    <include href="@xml/ime_zh_cn_pinyin_tplus" />',
    )

    # Reuse the original T9 HMM path, but expand a T+ press into the two
    # same-score QWERTY letters represented by that key. Regular 9-key digit
    # mapping remains unchanged.
    t9_processor = decoded / (
        "smali/com/google/android/apps/inputmethod/pinyin/ime/hmm/"
        "HmmPinyinT9DecodeProcessor.smali"
    )
    _replace_once(
        t9_processor,
        "    :cond_2\n"
        "    invoke-static {v2}, Lcom/google/android/apps/inputmethod/libs/hmm/"
        "T9KeyMapping;->containsKey(Lcom/google/android/apps/inputmethod/libs/"
        "framework/core/KeyData;)Z\n\n"
        "    move-result v0\n\n"
        "    if-eqz v0, :cond_3\n\n"
        "    .line 28\n"
        "    invoke-static {}, Lcom/google/android/apps/inputmethod/libs/framework/"
        "core/Event;->b()Lcom/google/android/apps/inputmethod/libs/framework/core/"
        "Event;\n\n"
        "    move-result-object v0\n\n"
        "    invoke-virtual {v0}, Lcom/google/android/apps/inputmethod/libs/"
        "framework/core/Event;->a()Lcom/google/android/apps/inputmethod/libs/"
        "framework/core/Event;\n\n"
        "    move-result-object v1\n\n"
        "    .line 30\n"
        "    invoke-static {v2, v4}, Lcom/google/android/apps/inputmethod/libs/hmm/"
        "T9KeyMapping;->mapKeyData(Lcom/google/android/apps/inputmethod/libs/"
        "framework/core/KeyData;Z)[Lcom/google/android/apps/inputmethod/libs/"
        "framework/core/KeyData;\n\n"
        "    move-result-object v0\n\n"
        "    .line 31\n"
        "    invoke-static {v2}, Lcom/google/android/apps/inputmethod/libs/hmm/"
        "T9KeyMapping;->mapScores(Lcom/google/android/apps/inputmethod/libs/"
        "framework/core/KeyData;)[F\n\n"
        "    move-result-object v2",
        "    :cond_2\n"
        "    invoke-static {v2}, Lcom/google/android/apps/inputmethod/libs/hmm/"
        "TPlusKeyMapping;->containsKey(Lcom/google/android/apps/inputmethod/libs/"
        "framework/core/KeyData;)Z\n\n"
        "    move-result v0\n\n"
        "    if-eqz v0, :check_t9_mapping\n\n"
        "    const/4 v3, 0x1\n\n"
        "    goto :ambiguous_mapping\n\n"
        "    :check_t9_mapping\n"
        "    invoke-static {v2}, Lcom/google/android/apps/inputmethod/libs/hmm/"
        "T9KeyMapping;->containsKey(Lcom/google/android/apps/inputmethod/libs/"
        "framework/core/KeyData;)Z\n\n"
        "    move-result v0\n\n"
        "    if-eqz v0, :cond_3\n\n"
        "    const/4 v3, 0x0\n\n"
        "    :ambiguous_mapping\n"
        "    .line 28\n"
        "    invoke-static {}, Lcom/google/android/apps/inputmethod/libs/framework/"
        "core/Event;->b()Lcom/google/android/apps/inputmethod/libs/framework/core/"
        "Event;\n\n"
        "    move-result-object v0\n\n"
        "    invoke-virtual {v0}, Lcom/google/android/apps/inputmethod/libs/"
        "framework/core/Event;->a()Lcom/google/android/apps/inputmethod/libs/"
        "framework/core/Event;\n\n"
        "    move-result-object v1\n\n"
        "    if-eqz v3, :map_t9_key\n\n"
        "    invoke-static {v2}, Lcom/google/android/apps/inputmethod/libs/hmm/"
        "TPlusKeyMapping;->mapKeyData(Lcom/google/android/apps/inputmethod/libs/"
        "framework/core/KeyData;)[Lcom/google/android/apps/inputmethod/libs/"
        "framework/core/KeyData;\n\n"
        "    move-result-object v0\n\n"
        "    invoke-static {v2}, Lcom/google/android/apps/inputmethod/libs/hmm/"
        "TPlusKeyMapping;->mapScores(Lcom/google/android/apps/inputmethod/libs/"
        "framework/core/KeyData;)[F\n\n"
        "    move-result-object v2\n\n"
        "    goto :mapping_ready\n\n"
        "    :map_t9_key\n"
        "    .line 30\n"
        "    invoke-static {v2, v4}, Lcom/google/android/apps/inputmethod/libs/hmm/"
        "T9KeyMapping;->mapKeyData(Lcom/google/android/apps/inputmethod/libs/"
        "framework/core/KeyData;Z)[Lcom/google/android/apps/inputmethod/libs/"
        "framework/core/KeyData;\n\n"
        "    move-result-object v0\n\n"
        "    .line 31\n"
        "    invoke-static {v2}, Lcom/google/android/apps/inputmethod/libs/hmm/"
        "T9KeyMapping;->mapScores(Lcom/google/android/apps/inputmethod/libs/"
        "framework/core/KeyData;)[F\n\n"
        "    move-result-object v2\n\n"
        "    :mapping_ready",
    )
    _replace_once(
        t9_processor,
        ".method protected onHandleEvent(Lcom/google/android/apps/inputmethod/libs/"
        "framework/core/Event;)Z\n"
        "    .locals 5\n\n"
        "    .prologue\n"
        "    const/4 v4, 0x0\n\n"
        "    const/4 v1, 0x1\n\n"
        "    .line 14",
        ".method protected onHandleEvent(Lcom/google/android/apps/inputmethod/libs/"
        "framework/core/Event;)Z\n"
        "    .locals 5\n\n"
        "    .prologue\n"
        "    const/4 v4, 0x0\n\n"
        "    const/4 v1, 0x1\n\n"
        "    iget-object v0, p1, Lcom/google/android/apps/inputmethod/libs/framework/"
        "core/Event;->a:[Lcom/google/android/apps/inputmethod/libs/framework/core/KeyData;\n\n"
        "    if-eqz v0, :stroke_filter_original_t9_event\n\n"
        "    array-length v2, v0\n\n"
        "    if-lez v2, :stroke_filter_original_t9_event\n\n"
        "    aget-object v2, v0, v4\n\n"
        "    iget v0, v2, Lcom/google/android/apps/inputmethod/libs/framework/core/KeyData;->a:I\n\n"
        "    const v3, -0x9c45\n\n"
        "    if-lt v0, v3, :stroke_filter_not_stroke_event\n\n"
        "    const v3, -0x9c41\n\n"
        "    if-gt v0, v3, :stroke_filter_not_stroke_event\n\n"
        "    const v3, -0x9c40\n\n"
        "    sub-int/2addr v3, v0\n\n"
        "    invoke-static {v3}, Lcom/google/android/apps/inputmethod/libs/hmm/"
        "StrokeFilterCompat;->appendStroke(I)Z\n\n"
        "    return v1\n\n"
        "    :stroke_filter_not_stroke_event\n"
        "    const/16 v3, 0x43\n\n"
        "    if-ne v0, v3, :stroke_filter_not_delete\n\n"
        "    invoke-static {}, Lcom/google/android/apps/inputmethod/libs/hmm/"
        "StrokeFilterCompat;->deleteStroke()Z\n\n"
        "    move-result v3\n\n"
        "    if-eqz v3, :stroke_filter_original_t9_event\n\n"
        "    return v1\n\n"
        "    :stroke_filter_not_delete\n"
        "    const/16 v3, -0x2722\n\n"
        "    if-eq v0, v3, :stroke_filter_try_ime_action\n\n"
        "    const/16 v3, 0x42\n\n"
        "    if-ne v0, v3, :stroke_filter_original_t9_event\n\n"
        "    :stroke_filter_try_ime_action\n"
        "    invoke-static {p0}, Lcom/google/android/apps/inputmethod/libs/hmm/"
        "StrokeFilterCompat;->handleFilteredCommit(Lcom/google/android/apps/inputmethod/"
        "libs/chinese/ime/hmm/AbstractHmmChineseDecodeProcessor;)Z\n\n"
        "    move-result v3\n\n"
        "    if-eqz v3, :stroke_filter_original_t9_event\n\n"
        "    return v1\n\n"
        "    :stroke_filter_original_t9_event\n"
        "    .line 14",
    )
    _replace_once(
        t9_processor,
        ".method public shouldHandle(Lcom/google/android/apps/inputmethod/libs/"
        "framework/core/Event;)Z\n"
        "    .locals 3\n\n"
        "    .prologue\n"
        "    const/4 v0, 0x0\n\n"
        "    .line 13",
        ".method public shouldHandle(Lcom/google/android/apps/inputmethod/libs/"
        "framework/core/Event;)Z\n"
        "    .locals 3\n\n"
        "    .prologue\n"
        "    const/4 v0, 0x0\n\n"
        "    iget-object v1, p1, Lcom/google/android/apps/inputmethod/libs/framework/"
        "core/Event;->a:[Lcom/google/android/apps/inputmethod/libs/framework/core/KeyData;\n\n"
        "    if-eqz v1, :stroke_filter_original_should_handle\n\n"
        "    array-length v2, v1\n\n"
        "    if-lez v2, :stroke_filter_original_should_handle\n\n"
        "    aget-object v1, v1, v0\n\n"
        "    iget v1, v1, Lcom/google/android/apps/inputmethod/libs/framework/core/KeyData;->a:I\n\n"
        "    const v2, -0x9c45\n\n"
        "    if-lt v1, v2, :stroke_filter_original_should_handle\n\n"
        "    const v2, -0x9c41\n\n"
        "    if-gt v1, v2, :stroke_filter_original_should_handle\n\n"
        "    const/4 v0, 0x1\n\n"
        "    return v0\n\n"
        "    :stroke_filter_original_should_handle\n"
        "    .line 13",
    )

    # Basic remains live in automatic mode so taps and stationary long presses
    # retain native semantics. Only a stale target at the start of a new touch
    # is released; StrokeFilterMotionEventHandler then observes the same DOWN
    # before Basic and claims only after movement crosses system touch slop.
    motion_dispatcher = decoded / "smali/atu.smali"
    _replace_once(
        motion_dispatcher,
        ".method public final preHandleTouchEvent(Landroid/view/MotionEvent;)Z\n"
        "    .locals 1\n\n"
        "    .prologue\n"
        "    .line 43",
        ".method public final preHandleTouchEvent(Landroid/view/MotionEvent;)Z\n"
        "    .locals 1\n\n"
        "    invoke-virtual {p1}, Landroid/view/MotionEvent;->getActionMasked()I\n\n"
        "    move-result v0\n\n"
        "    if-nez v0, :stroke_filter_capture_original_prehandle\n\n"
        "    invoke-static {}, Lcom/google/android/apps/inputmethod/libs/hmm/"
        "StrokeFilterCompat;->isCaptureActive()Z\n\n"
        "    move-result v0\n\n"
        "    if-eqz v0, :stroke_filter_capture_original_prehandle\n\n"
        "    const/4 v0, 0x0\n\n"
        "    iput-object v0, p0, Latu;->a:Lcom/google/android/apps/inputmethod/"
        "libs/framework/keyboard/IMotionEventHandler;\n\n"
        "    return v0\n\n"
        "    :stroke_filter_capture_original_prehandle\n"
        "    .prologue\n"
        "    .line 43",
    )
    _replace_once(
        motion_dispatcher,
        ".method public final handleTouchEvent(Landroid/view/MotionEvent;)V\n"
        "    .locals 3\n\n"
        "    .prologue\n"
        "    const/4 v2, 0x1",
        ".method public final handleTouchEvent(Landroid/view/MotionEvent;)V\n"
        "    .locals 3\n\n"
        "    invoke-virtual {p1}, Landroid/view/MotionEvent;->getActionMasked()I\n\n"
        "    move-result v0\n\n"
        "    if-nez v0, :stroke_filter_capture_original_handle\n\n"
        "    invoke-static {}, Lcom/google/android/apps/inputmethod/libs/hmm/"
        "StrokeFilterCompat;->isCaptureActive()Z\n\n"
        "    move-result v0\n\n"
        "    if-eqz v0, :stroke_filter_capture_original_handle\n\n"
        "    const/4 v0, 0x0\n\n"
        "    iput-object v0, p0, Latu;->a:Lcom/google/android/apps/inputmethod/"
        "libs/framework/keyboard/IMotionEventHandler;\n\n"
        "    :stroke_filter_capture_original_handle\n"
        "    .prologue\n"
        "    const/4 v2, 0x1",
    )

    pinyin_gesture = decoded / (
        "smali/com/google/android/apps/inputmethod/pinyin/keyboard/"
        "PinyinGestureHandler.smali"
    )
    _replace_once(
        pinyin_gesture,
        "    .line 9\n"
        "    return-void\n"
        ".end method\n\n"
        ".method private static a([II)V",
        "    .line 9\n"
        "    return-void\n"
        ".end method\n\n"
        ".method public handle(Landroid/view/MotionEvent;)V\n"
        "    .locals 1\n\n"
        "    invoke-static {}, Lcom/google/android/apps/inputmethod/libs/hmm/"
        "StrokeFilterCompat;->shouldDisableTPlusGesture()Z\n\n"
        "    move-result v0\n\n"
        "    if-nez v0, :stroke_filter_setting_skip_pinyin_gesture\n\n"
        "    invoke-super {p0, p1}, Lcom/google/android/apps/inputmethod/libs/gestureui/"
        "AbstractGestureMotionEventHandler;->handle(Landroid/view/MotionEvent;)V\n\n"
        "    :stroke_filter_setting_skip_pinyin_gesture\n"
        "    return-void\n"
        ".end method\n\n"
        ".method private static a([II)V",
    )

    pinyin_layout = decoded / (
        "smali/com/google/android/apps/inputmethod/pinyin/keyboard/"
        "PinyinKeyboardLayoutHandler.smali"
    )
    _replace_once(
        pinyin_layout,
        "    return-void\n"
        ".end method\n\n\n"
        "# virtual methods",
        "    return-void\n"
        ".end method\n\n"
        ".method public handle(Landroid/view/MotionEvent;)V\n"
        "    .locals 1\n\n"
        "    invoke-static {}, Lcom/google/android/apps/inputmethod/libs/hmm/"
        "StrokeFilterCompat;->shouldDisableTPlusGesture()Z\n\n"
        "    move-result v0\n\n"
        "    if-nez v0, :stroke_filter_setting_skip_pinyin_layout\n\n"
        "    invoke-super {p0, p1}, Lcom/google/android/apps/inputmethod/pinyin/keyboard/"
        "AbstractPinyinKeyboardLayoutHandler;->handle(Landroid/view/MotionEvent;)V\n\n"
        "    :stroke_filter_setting_skip_pinyin_layout\n"
        "    return-void\n"
        ".end method\n\n\n"
        "# virtual methods",
    )

    tplus_mapping_src = ROOT / "patches/smali/TPlusKeyMapping.smali"
    tplus_mapping_dst = decoded / (
        "smali/com/google/android/apps/inputmethod/libs/hmm/TPlusKeyMapping.smali"
    )
    if tplus_mapping_dst.exists():
        raise RuntimeError(f"Refusing to overwrite existing helper: {tplus_mapping_dst}")
    tplus_mapping_dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(tplus_mapping_src, tplus_mapping_dst)

    # Install the replayable stroke-filter candidate session and keep the
    # shared HMM base class dormant unless a T+ lifecycle token, setting and
    # non-empty prefix are all active.
    stroke_helpers = sorted((ROOT / "patches/smali").glob("StrokeFilter*.smali"))
    if len(stroke_helpers) < 5:
        raise RuntimeError("Missing generated stroke-filter helpers")
    stroke_helper_dir = decoded / "smali/com/google/android/apps/inputmethod/libs/hmm"
    for helper_src in stroke_helpers:
        helper_dst = stroke_helper_dir / helper_src.name
        if helper_dst.exists():
            raise RuntimeError(f"Refusing to overwrite existing helper: {helper_dst}")
        shutil.copyfile(helper_src, helper_dst)

    abstract_hmm = decoded / (
        "smali/com/google/android/apps/inputmethod/libs/hmm/AbstractHmmDecodeProcessor.smali"
    )
    _replace_once(
        abstract_hmm,
        "    .line 4\n"
        "    invoke-virtual {p0}, Lcom/google/android/apps/inputmethod/libs/hmm/"
        "AbstractHmmDecodeProcessor;->getHmmEngineFactory()Lcom/google/android/apps/inputmethod/"
        "libs/hmm/AbstractHmmEngineFactory;",
        "    invoke-virtual {p1}, Landroid/content/Context;->getApplicationContext()"
        "Landroid/content/Context;\n\n"
        "    move-result-object v0\n\n"
        "    invoke-static {v0}, Lcom/google/android/apps/inputmethod/libs/hmm/"
        "StrokeFilterCompat;->initialize(Landroid/content/Context;)V\n\n"
        "    .line 4\n"
        "    invoke-virtual {p0}, Lcom/google/android/apps/inputmethod/libs/hmm/"
        "AbstractHmmDecodeProcessor;->getHmmEngineFactory()Lcom/google/android/apps/inputmethod/"
        "libs/hmm/AbstractHmmEngineFactory;",
    )
    _replace_once(
        abstract_hmm,
        "    .line 48\n"
        "    iput-object p1, p0, Lcom/google/android/apps/inputmethod/libs/hmm/"
        "AbstractHmmDecodeProcessor;->mTextCandidateIterator:Ljava/util/Iterator;",
        "    .line 48\n"
        "    iput-object p1, p0, Lcom/google/android/apps/inputmethod/libs/hmm/"
        "AbstractHmmDecodeProcessor;->mTextCandidateIterator:Ljava/util/Iterator;\n\n"
        "    invoke-static {p0, p1}, Lcom/google/android/apps/inputmethod/libs/hmm/"
        "StrokeFilterCompat;->onSetTextCandidates(Lcom/google/android/apps/inputmethod/"
        "libs/hmm/AbstractHmmDecodeProcessor;Ljava/util/Iterator;)V",
    )
    _replace_once(
        abstract_hmm,
        ".method protected final onRequestCandidates(I)Z\n"
        "    .locals 5\n\n"
        "    .prologue\n"
        "    .line 69\n"
        "    new-instance v2, Ljava/util/ArrayList;",
        ".method protected final onRequestCandidates(I)Z\n"
        "    .locals 5\n\n"
        "    .prologue\n"
        "    invoke-static {p0, p1}, Lcom/google/android/apps/inputmethod/libs/hmm/"
        "StrokeFilterCompat;->requestCandidates(Lcom/google/android/apps/inputmethod/"
        "libs/hmm/AbstractHmmDecodeProcessor;I)Z\n\n"
        "    move-result v0\n\n"
        "    if-eqz v0, :stroke_filter_original_candidates\n\n"
        "    const/4 v0, 0x1\n\n"
        "    return v0\n\n"
        "    :stroke_filter_original_candidates\n"
        "    .line 69\n"
        "    new-instance v2, Ljava/util/ArrayList;",
    )
    _replace_once(
        abstract_hmm,
        ".method private resetInternalStates()V\n"
        "    .locals 2\n\n"
        "    .prologue\n"
        "    const/4 v1, 0x0",
        ".method private resetInternalStates()V\n"
        "    .locals 2\n\n"
        "    .prologue\n"
        "    invoke-static {p0}, Lcom/google/android/apps/inputmethod/libs/hmm/"
        "StrokeFilterCompat;->onResetInternalStates(Lcom/google/android/apps/"
        "inputmethod/libs/hmm/AbstractHmmDecodeProcessor;)V\n\n"
        "    const/4 v1, 0x0",
    )

    chinese_decode = decoded / (
        "smali/com/google/android/apps/inputmethod/libs/chinese/ime/hmm/"
        "AbstractHmmChineseDecodeProcessor.smali"
    )
    _replace_once(
        chinese_decode,
        ".method public final a(Ljava/lang/String;)Z\n"
        "    .locals 2\n\n"
        "    .prologue\n"
        "    const/4 v0, 0x1",
        ".method public final a(Ljava/lang/String;)Z\n"
        "    .locals 2\n\n"
        "    .prologue\n"
        "    invoke-static {p0}, Lcom/google/android/apps/inputmethod/libs/hmm/"
        "StrokeFilterCompat;->handleFilteredCommit(Lcom/google/android/apps/"
        "inputmethod/libs/chinese/ime/hmm/AbstractHmmChineseDecodeProcessor;)Z\n\n"
        "    move-result v1\n\n"
        "    if-eqz v1, :stroke_filter_original_space\n\n"
        "    const/4 v0, 0x1\n\n"
        "    return v0\n\n"
        "    :stroke_filter_original_space\n"
        "    const/4 v0, 0x1",
    )
    _replace_once(
        chinese_decode,
        ".method public final a(Ljava/lang/String;Ljava/lang/String;)Z\n"
        "    .locals 13\n\n"
        "    .prologue\n"
        "    const/4 v9, 0x0",
        ".method public final a(Ljava/lang/String;Ljava/lang/String;)Z\n"
        "    .locals 13\n\n"
        "    .prologue\n"
        "    invoke-static {p0}, Lcom/google/android/apps/inputmethod/libs/hmm/"
        "StrokeFilterCompat;->handleFilteredCommit(Lcom/google/android/apps/"
        "inputmethod/libs/chinese/ime/hmm/AbstractHmmChineseDecodeProcessor;)Z\n\n"
        "    move-result v0\n\n"
        "    if-eqz v0, :stroke_filter_original_enter\n\n"
        "    const/4 v0, 0x1\n\n"
        "    return v0\n\n"
        "    :stroke_filter_original_enter\n"
        "    const/4 v9, 0x0",
    )

    # Refresh the explicit stroke toggle after every candidate-holder append,
    # directly after the HeaderPlatform notification hook.
    fixed_candidates = decoded / (
        "smali/com/google/android/apps/inputmethod/libs/framework/keyboard/widget/"
        "FixedSizeCandidatesHolderView.smali"
    )
    _replace_once(
        fixed_candidates,
        "    .line 135\n"
        "    :cond_0\n"
        "    :goto_0\n"
        "    invoke-direct {p0}, Lcom/google/android/apps/inputmethod/libs/framework/"
        "keyboard/widget/FixedSizeCandidatesHolderView;"
        "->notifyHeaderPlatformCandidateState()V\n\n"
        "    return v2",
        "    .line 135\n"
        "    :cond_0\n"
        "    :goto_0\n"
        "    invoke-direct {p0}, Lcom/google/android/apps/inputmethod/libs/framework/"
        "keyboard/widget/FixedSizeCandidatesHolderView;"
        "->notifyHeaderPlatformCandidateState()V\n\n"
        "    invoke-virtual {p0}, Lcom/google/android/apps/inputmethod/libs/framework/"
        "keyboard/widget/FixedSizeCandidatesHolderView;->getRootView()Landroid/view/View;\n\n"
        "    move-result-object v0\n\n"
        "    invoke-static {v0}, Lcom/google/android/apps/inputmethod/libs/hmm/"
        "StrokeFilterCompat;->updateToggle(Landroid/view/View;)V\n\n"
        "    return v2",
    )

    # Insert the default-off option into the Chinese-input category without
    # replacing Google's settings resource wholesale.
    setting_input = decoded / "res/xml/setting_input.xml"
    _replace_once(
        setting_input,
        '        <ListPreference android:entries="@array/entries_pinyin_scheme" '
        'android:title="@string/setting_pinyin_scheme_title" android:key="@string/'
        'pref_key_pinyin_scheme" android:summary="%s" android:defaultValue="@string/'
        'pref_def_value_pinyin_scheme" android:dialogTitle="@string/'
        'setting_pinyin_scheme_title" android:entryValues="@array/'
        'entryvalues_pinyin_scheme" />',
        '        <ListPreference android:entries="@array/entries_pinyin_scheme" '
        'android:title="@string/setting_pinyin_scheme_title" android:key="@string/'
        'pref_key_pinyin_scheme" android:summary="%s" android:defaultValue="@string/'
        'pref_def_value_pinyin_scheme" android:dialogTitle="@string/'
        'setting_pinyin_scheme_title" android:entryValues="@array/'
        'entryvalues_pinyin_scheme" />\n'
        '        <CheckBoxPreference android:persistent="true" android:title="@string/'
        'stroke_filter_setting_title" android:key="tplus_stroke_filter_enabled" '
        'android:summary="@string/stroke_filter_setting_summary" '
        'android:defaultValue="false" />',
    )

    # PinyinKeyboardLayoutHandler normally publishes only the first code point
    # of a DECODE key to the gesture engine. T+ keys carry one or two ASCII
    # letters, so publish every code point at the same key geometry. QWERTY
    # remains unchanged because its keys contain one letter each.
    gesture_layout_extractor = decoded / "smali/bdy.smali"
    _replace_once(
        gesture_layout_extractor,
        "    .line 9\n"
        "    :cond_1\n"
        "    iget-object v0, v0, Lcom/google/android/apps/inputmethod/libs/framework/core/KeyData;->a:Ljava/lang/Object;\n\n"
        "    check-cast v0, Ljava/lang/String;\n\n"
        "    const/4 v1, 0x0\n\n"
        "    invoke-virtual {v0, v1}, Ljava/lang/String;->codePointAt(I)I\n\n"
        "    move-result v0\n\n"
        "    .line 10\n"
        "    iput v0, p2, Lcom/google/android/apps/inputmethod/libs/gestureui/KeyboardLayoutProtoBuilder$KeyProtoBuilder;->b:I\n\n"
        "    .line 11\n"
        "    invoke-virtual {p2}, Lcom/google/android/apps/inputmethod/libs/gestureui/KeyboardLayoutProtoBuilder$KeyProtoBuilder;->a()Lcff;\n\n"
        "    move-result-object v0\n\n"
        "    invoke-interface {p3, v0}, Ljava/util/List;->add(Ljava/lang/Object;)Z\n\n"
        "    goto :goto_0",
        "    .line 9\n"
        "    :cond_1\n"
        "    iget-object v0, v0, Lcom/google/android/apps/inputmethod/libs/framework/core/KeyData;->a:Ljava/lang/Object;\n\n"
        "    check-cast v0, Ljava/lang/String;\n\n"
        "    const/4 v1, 0x0\n\n"
        "    :tplus_gesture_loop\n"
        "    invoke-virtual {v0}, Ljava/lang/String;->length()I\n\n"
        "    move-result v2\n\n"
        "    if-ge v1, v2, :goto_0\n\n"
        "    invoke-virtual {v0, v1}, Ljava/lang/String;->codePointAt(I)I\n\n"
        "    move-result v2\n\n"
        "    .line 10\n"
        "    iput v2, p2, Lcom/google/android/apps/inputmethod/libs/gestureui/KeyboardLayoutProtoBuilder$KeyProtoBuilder;->b:I\n\n"
        "    .line 11\n"
        "    invoke-virtual {p2}, Lcom/google/android/apps/inputmethod/libs/gestureui/KeyboardLayoutProtoBuilder$KeyProtoBuilder;->a()Lcff;\n\n"
        "    move-result-object v2\n\n"
        "    invoke-interface {p3, v2}, Ljava/util/List;->add(Ljava/lang/Object;)Z\n\n"
        "    add-int/lit8 v1, v1, 0x1\n\n"
        "    goto :tplus_gesture_loop",
    )

    # Preserve the original AccessPointsManager decision first, but fail open
    # only for a SOFT prime keyboard whose Header actually contains both
    # required native views so the top-left Access Points menu remains reachable.
    access_points_manager = decoded / (
        "smali/com/google/android/apps/inputmethod/libs/framework/core/"
        "AccessPointsManager.smali"
    )
    _replace_once(
        access_points_manager,
        "    :cond_8\n"
        "    move v0, v3\n\n"
        "    .line 333\n"
        "    goto :goto_5\n"
        ".end method",
        "    :cond_8\n"
        "    iget-object v0, p0, Lcom/google/android/apps/inputmethod/libs/"
        "framework/core/AccessPointsManager;->a:Lcom/google/android/apps/"
        "inputmethod/libs/framework/core/AccessPointsManager$Delegate;\n\n"
        "    invoke-interface {v0}, Lcom/google/android/apps/inputmethod/libs/"
        "framework/core/AccessPointsManager$Delegate;->getCurrentPrimeKeyboardType()"
        "Lcom/google/android/apps/inputmethod/libs/framework/core/metadata/"
        "ImeDef$PrimeKeyboardType;\n\n"
        "    move-result-object v0\n\n"
        "    sget-object v1, Lcom/google/android/apps/inputmethod/libs/framework/"
        "core/metadata/ImeDef$PrimeKeyboardType;->SOFT:Lcom/google/android/apps/"
        "inputmethod/libs/framework/core/metadata/ImeDef$PrimeKeyboardType;\n\n"
        "    if-ne v0, v1, :access_points_compat_original_false\n\n"
        "    iget-object v0, p0, Lcom/google/android/apps/inputmethod/libs/"
        "framework/core/AccessPointsManager;->a:Lcom/google/android/apps/"
        "inputmethod/libs/framework/core/AccessPointsViewHelper;\n\n"
        "    iget-object v1, v0, Lcom/google/android/apps/inputmethod/libs/"
        "framework/core/AccessPointsViewHelper;->a:Lcom/google/android/apps/"
        "inputmethod/libs/framework/keyboard/widget/AccessPointsBar;\n\n"
        "    if-eqz v1, :access_points_compat_original_false\n\n"
        "    iget-object v0, v0, Lcom/google/android/apps/inputmethod/libs/"
        "framework/core/AccessPointsViewHelper;->a:Lcom/google/android/apps/"
        "inputmethod/libs/framework/keyboard/SoftKeyView;\n\n"
        "    if-eqz v0, :access_points_compat_original_false\n\n"
        "    move v0, v2\n\n"
        "    goto :goto_5\n\n"
        "    :access_points_compat_original_false\n"
        "    move v0, v3\n\n"
        "    .line 333\n"
        "    goto :goto_5\n"
        ".end method",
    )

    # Intercept direct commits from T+ up-slide paired punctuation such as ()
    # and quotes so the caret is placed between the pair.
    framework = decoded / (
        "smali/com/google/android/apps/inputmethod/libs/framework/core/"
        "GoogleInputMethodService.smali"
    )
    _replace_once(
        framework,
        ".method public commitText(Ljava/lang/CharSequence;ZI)V\n"
        "    .locals 7\n\n"
        "    .prologue\n"
        "    const/4 v6, 0x2",
        ".method public commitText(Ljava/lang/CharSequence;ZI)V\n"
        "    .locals 7\n\n"
        "    .prologue\n"
        "    invoke-static {p0, p1, p2, p3}, Lcom/google/android/apps/inputmethod/"
        "libs/framework/core/PairedPunctuationCompat;->handle(Lcom/google/android/"
        "apps/inputmethod/libs/framework/core/GoogleInputMethodService;Ljava/lang/"
        "CharSequence;ZI)Z\n\n"
        "    move-result v0\n\n"
        "    if-eqz v0, :paired_punctuation_continue\n\n"
        "    return-void\n\n"
        "    :paired_punctuation_continue\n"
        "    const/4 v6, 0x2",
    )

    punctuation_src = ROOT / "patches/smali/PairedPunctuationCompat.smali"
    punctuation_dst = decoded / (
        "smali/com/google/android/apps/inputmethod/libs/framework/core/"
        "PairedPunctuationCompat.smali"
    )
    if punctuation_dst.exists():
        raise RuntimeError(f"Refusing to overwrite existing helper: {punctuation_dst}")
    shutil.copyfile(punctuation_src, punctuation_dst)
