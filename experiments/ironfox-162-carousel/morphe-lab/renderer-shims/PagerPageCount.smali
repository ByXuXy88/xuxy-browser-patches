.class public final Lapp/template/extension/ironfoxlab/PagerPageCount;
.super Ljava/lang/Object;

# Function0 in the stock APK.
.implements Ly77;

.field private final tabs:Ljava/util/List;

.method public constructor <init>(Ljava/lang/Object;B)V
    .locals 0

    invoke-direct {p0}, Ljava/lang/Object;-><init>()V
    check-cast p1, Ljava/util/List;
    iput-object p1, p0, Lapp/template/extension/ironfoxlab/PagerPageCount;->tabs:Ljava/util/List;
    return-void
.end method

.method public final invoke()Ljava/lang/Object;
    .locals 1

    iget-object v0, p0, Lapp/template/extension/ironfoxlab/PagerPageCount;->tabs:Ljava/util/List;
    invoke-interface {v0}, Ljava/util/List;->size()I
    move-result v0
    invoke-static {v0}, Ljava/lang/Integer;->valueOf(I)Ljava/lang/Integer;
    move-result-object v0
    return-object v0
.end method
