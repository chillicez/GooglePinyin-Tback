.class public final Lcom/google/android/apps/inputmethod/libs/framework/core/PairedPunctuationCompat;
.super Ljava/lang/Object;
.source "PairedPunctuationCompat.java"


# static fields
.field private static handling:Z


# direct methods
.method public static handle(Lcom/google/android/apps/inputmethod/libs/framework/core/GoogleInputMethodService;Ljava/lang/CharSequence;ZI)Z
    .locals 3

    sget-boolean v0, Lcom/google/android/apps/inputmethod/libs/framework/core/PairedPunctuationCompat;->handling:Z

    if-nez v0, :not_handled

    if-eqz p1, :not_handled

    invoke-interface {p1}, Ljava/lang/CharSequence;->toString()Ljava/lang/String;

    move-result-object v0

    const-string v1, "（）"

    invoke-virtual {v1, v0}, Ljava/lang/String;->equals(Ljava/lang/Object;)Z

    move-result v1

    if-nez v1, :commit_pair

    const-string v1, "“”"

    invoke-virtual {v1, v0}, Ljava/lang/String;->equals(Ljava/lang/Object;)Z

    move-result v1

    if-nez v1, :commit_pair

    const-string v1, "\"\""

    invoke-virtual {v1, v0}, Ljava/lang/String;->equals(Ljava/lang/Object;)Z

    move-result v1

    if-eqz v1, :not_handled

    :commit_pair
    const/4 v1, 0x1

    sput-boolean v1, Lcom/google/android/apps/inputmethod/libs/framework/core/PairedPunctuationCompat;->handling:Z

    invoke-virtual {p0, p1, p2, p3}, Lcom/google/android/apps/inputmethod/libs/framework/core/GoogleInputMethodService;->commitText(Ljava/lang/CharSequence;ZI)V

    const/4 v2, -0x1

    invoke-virtual {p0, v2, v2}, Lcom/google/android/apps/inputmethod/libs/framework/core/GoogleInputMethodService;->offsetSelection(II)V

    const/4 v1, 0x0

    sput-boolean v1, Lcom/google/android/apps/inputmethod/libs/framework/core/PairedPunctuationCompat;->handling:Z

    const/4 v0, 0x1

    return v0

    :not_handled
    const/4 v0, 0x0

    return v0
.end method
