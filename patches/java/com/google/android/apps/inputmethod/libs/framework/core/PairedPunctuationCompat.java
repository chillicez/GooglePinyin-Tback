package com.google.android.apps.inputmethod.libs.framework.core;

/** Commits explicit punctuation pairs and leaves the caret between them. */
public final class PairedPunctuationCompat {
    private static boolean handling;

    private PairedPunctuationCompat() {}

    public static boolean handle(
            GoogleInputMethodService service,
            CharSequence text,
            boolean asCorrection,
            int newCursorPosition) {
        if (handling || text == null) {
            return false;
        }
        String value = text.toString();
        if (!"（）".equals(value) && !"“”".equals(value) && !"\"\"".equals(value)) {
            return false;
        }
        handling = true;
        service.commitText(text, asCorrection, newCursorPosition);
        service.offsetSelection(-1, -1);
        handling = false;
        return true;
    }
}
